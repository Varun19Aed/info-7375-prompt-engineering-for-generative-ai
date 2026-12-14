"""The approval gate (APPROVAL.md sections 2 to 5). It can refuse or release. It cannot create a decision.

check()   reads only, and returns every condition that fails
release() runs check(), voids the approval if content changed, claims it once, then writes one file
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / "reused"))

import cautions
from common import ZERO_HASH, append_line, canon_json, read_lines, sha256_bytes, sha256_file, write_new  # JS4
from memory import entry_sha256  # JS4 hash chain

REVIEWER = "Varun Tadimeti"
ACTION = "release_local_shortlist"
BUDGET = 5
LIFETIME = timedelta(hours=24)
LABELS = HERE / "evaluation/human_labels.csv"
SCOPE_FILES = ["persona.json", "APPROVAL.md", "screen.py", "cautions.py", "reused/engine.py", "gate.py", "agent.py", "records.py",
               "reused/common.py", "reused/memory.py", "reused/fetch.py", "reused/budgets.json"]
FIELDS = {"decision_id": str, "proposal_id": str, "proposal_fingerprint": str, "decision": str, "reviewer": str,
          "decided_at": str, "reviewed_refs": list, "minutes_spent": int, "reason": str}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


# ------------------------------------------------------------ canonical JSON and fingerprints
def _no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key %r" % k)
        out[k] = v
    return out


def _no_float(x):
    raise ValueError("floats are not allowed: %s" % x)


def load_strict(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates,
                      parse_float=_no_float, parse_constant=_no_float)


def fingerprint(obj):
    return sha256_bytes(canon_json(obj))


def scope_hashes(labels=LABELS):
    """Hashes of everything whose change must end an approval."""
    out = {name: sha256_file(HERE / name) for name in SCOPE_FILES}
    out["owner_labels"] = sha256_file(labels)
    return out


def parse_time(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def owner_labels(path=LABELS):
    rows = [x.split(",") for x in Path(path).read_text(encoding="utf-8").splitlines()[1:] if x]
    return {r[1]: r[2] for r in rows}  # posting_id -> label


# ------------------------------------------------------------ the predicate
def _well_formed(d):
    if not isinstance(d, dict):
        return "no readable decision record"
    allowed = set(FIELDS) | {"escalate_to"}
    if set(FIELDS) - set(d) or set(d) - allowed:
        return "missing %s, unexpected %s" % (sorted(set(FIELDS) - set(d)), sorted(set(d) - allowed))
    for k, t in FIELDS.items():
        if type(d[k]) is not t:
            return "%s must be %s" % (k, t.__name__)
    if not SAFE_ID.fullmatch(d["decision_id"]) or not all(isinstance(r, str) for r in d["reviewed_refs"]):
        return "bad decision_id or reviewed_refs"
    if d["decision"] == "ESCALATE" and not d.get("escalate_to"):
        return "an escalation must name who should answer"
    return None


def _records_problem(run, proposal):
    """A5: rehash every posting record from disk and confirm the proposal describes it truthfully."""
    bad, refs, persona = [], [], json.loads((HERE / "persona.json").read_text())
    for item in proposal["postings"]:
        refs.append(item["ref"])
        try:
            rec = load_strict(run / "postings" / (item["ref"] + ".json"))
        except (OSError, ValueError) as exc:
            bad.append("%s unreadable (%s)" % (item["ref"], type(exc).__name__))
            continue
        if fingerprint(rec) != item["record_sha256"]:
            bad.append("%s hash differs" % item["ref"])
        elif any(item[k] != rec[k] for k in ("posting_id", "title", "location", "url")):
            bad.append("%s is misdescribed in the proposal" % item["ref"])
        elif any(r["quote"] is not None and r["quote"] not in str(rec.get(r["field"])) for r in item["reasons"]):
            bad.append("%s has a quote that is not in its record" % item["ref"])
        elif item.get("cautions") != cautions.find(rec, persona) or (item["decision"] == "KEEP" and item.get("requirements") != cautions.requirements(rec)):
            bad.append("%s hides or alters a warning or requirement" % item["ref"])
    on_disk = sorted(p.stem for p in (run / "postings").glob("*.json"))
    if on_disk != sorted(refs):
        bad.append("the set of posting records differs")
    return "; ".join(bad) or None


def check(root, run_id, decision_id, now, labels=LABELS):
    """Return [(code, detail)]. An empty list means a release would be allowed. Writes nothing."""
    root, fails = Path(root).resolve(), []
    if not (isinstance(decision_id, str) and SAFE_ID.fullmatch(decision_id) and SAFE_ID.fullmatch(run_id)):
        return [("MALFORMED", "unsafe run or decision id")]
    run = root / "runs" / run_id
    try:
        d = load_strict(root / "decisions" / (decision_id + ".json"))
    except FileNotFoundError:
        return [("MALFORMED", "no decision record exists; silence is not approval")]
    except (OSError, ValueError) as exc:
        return [("MALFORMED", str(exc))]
    problem = _well_formed(d)
    if problem or d["decision_id"] != decision_id:
        return [("MALFORMED", problem or "decision_id differs from the file name")]
    try:
        p = load_strict(run / "proposal.json")
        shortlist = [x for x in p["postings"] if x["decision"] == "KEEP"]
        fresh = fingerprint(p)
        times = [parse_time(x) for x in (p["created_at"], d["decided_at"], p["expires_at"])]
        records_problem = _records_problem(run, p)
        scope, action, target = p["scope"]["hashes"], p["action"], p["target"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [("MALFORMED", "proposal cannot be read: %r" % exc)]

    if d["decision"] != "APPROVE":  # A2: exact string; "approve", "yes" and "REFUSE" all stop here
        fails.append(("NOT_APPROVED", "decision is %r" % d["decision"]))
    if d["reviewer"] != REVIEWER:  # A3
        fails.append(("WRONG_REVIEWER", repr(d["reviewer"])))
    if d["proposal_id"] != p["proposal_id"] or p["run_id"] != run_id or d["proposal_fingerprint"] != fresh:  # A4
        fails.append(("FINGERPRINT_MISMATCH", "approved %s, now %s" % (d["proposal_fingerprint"][:12], fresh[:12])))
    if records_problem:  # A5
        fails.append(("RECORD_CHANGED", records_problem))
    created, decided, expires = times  # A6
    if not (created <= decided <= now) or expires - created > LIFETIME or expires <= created:
        fails.append(("BAD_TIME", "times are out of order or the lifetime is over 24 hours"))
    if now >= expires:
        fails.append(("EXPIRED", "expired at %s" % p["expires_at"]))
    want = "runs/%s/released/shortlist.md" % run_id  # A7
    current = scope_hashes(labels)
    changed = sorted(k for k in set(current) | set(scope) if current.get(k) != scope.get(k))
    if action != ACTION or target != want or root not in (root / want).resolve().parents:
        fails.append(("OUT_OF_SCOPE", "action or destination is not the permitted one: %r" % target))
    if changed:
        fails.append(("OUT_OF_SCOPE", "changed since the proposal: %s" % ", ".join(changed)))
    unread = sorted({x["ref"] for x in shortlist} - set(d["reviewed_refs"]))  # A8
    if unread or not 1 <= len(shortlist) <= BUDGET:
        fails.append(("NOT_REVIEWED", "unread %s; shortlist size %d, allowed 1 to %d" % (unread, len(shortlist), BUDGET)))
    if (root / "PAUSED").exists() or (HERE / "PAUSED").exists():  # A9
        fails.append(("PAUSED", "a PAUSED file exists"))
    if (root / "decisions" / (decision_id + ".revoked")).exists():
        fails.append(("REVOKED", "the owner revoked this decision"))
    if (root / "voids" / (decision_id + ".json")).exists():
        fails.append(("VOID", "content changed earlier; a new proposal and decision are needed"))
    mine = owner_labels(labels)  # A10
    conflict = [x["ref"] for x in shortlist if mine.get(x["posting_id"]) == "SKIP"]
    if conflict:
        fails.append(("LABEL_CONFLICT", "the owner labelled these SKIP: %s" % conflict))
    if (root / "consumed" / (decision_id + ".json")).exists() or (root / want).exists():  # A11, claimed in release()
        fails.append(("ALREADY_USED", "this approval or destination was already used"))
    return fails


# ------------------------------------------------------------ effects
def log(root, event, **detail):
    """Append to the hash-chained gate log."""
    path = Path(root) / "gate_log.jsonl"
    old = read_lines(path)
    n = len(old) + 1
    append_line(path, dict(detail, event=event, seq=n, version_written=n,
                           prev_entry_sha256=entry_sha256(old[-1]) if old else ZERO_HASH))


def shortlist_text(p, decision_id, approved):
    """The released file. Every warning and limitation in the approved proposal is repeated here."""
    out = ["# Approved shortlist", "", "For reliance on this list only. It authorizes no application, message or other external action.",
           "Approval %s, proposal %s, fingerprint `%s`." % (decision_id, p["proposal_id"], approved), ""]
    for x in p["postings"]:
        if x["decision"] == "KEEP":
            out += item_lines(x, "- **%s**%s" % (x["title"], tags(x))) + [""]
    return "\n".join(out + ["## Known limitations", ""] + ["- " + t for t in p["limitations"]]) + "\n"


def tags(x):
    return "".join(" [%s]" % c["tag"] for c in x["cautions"])


def item_lines(x, heading):
    """One shortlisted job: warnings first, then facts, then the posting's own requirements."""
    out = [heading]
    for c in x["cautions"]:
        out.append("  - **WARNING, %s.** %s%s" % (c["tag"], c["text"], ' Posting: "%s"' % c["quote"].lstrip("- ") if c["quote"] else ""))
    out.append("  - %s, %s. %s. Salary: %s. %s" % (x["company"], x["location"], x["liveness"], x["salary"], x["url"]))
    out.append("  - Requirements, quoted from the posting (the agent did not check the persona against them):" if x["requirements"]
               else "  - No requirements section was found. Read the full posting.")
    return out + ["    - " + r[2:] for r in x["requirements"]]


def release(root, run_id, decision_id, now, labels=LABELS):
    """Return (released_path or None, failures)."""
    root = Path(root).resolve()
    fails, at = check(root, run_id, decision_id, now, labels), now.strftime("%Y-%m-%dT%H:%M:%SZ")
    codes = [c for c, _ in fails]
    if {"FINGERPRINT_MISMATCH", "RECORD_CHANGED"} & set(codes) and "VOID" not in codes:
        write_new(root / "voids" / (decision_id + ".json"), canon_json({"decision_id": decision_id, "at": at, "codes": codes}))
    if not fails:
        try:  # the claim is one atomic create, so two runs cannot both pass
            write_new(root / "consumed" / (decision_id + ".json"), canon_json({"decision_id": decision_id, "run_id": run_id, "at": at}))
        except FileExistsError:
            fails = [("ALREADY_USED", "claimed by another run")]
    if fails:
        log(root, "REFUSED", at=at, run_id=run_id, decision_id=decision_id, codes=[c for c, _ in fails])
        return None, fails
    p = load_strict(root / "runs" / run_id / "proposal.json")
    d = load_strict(root / "decisions" / (decision_id + ".json"))
    if fingerprint(p) != d["proposal_fingerprint"]:  # changed between the check and the write
        log(root, "REFUSED", at=at, run_id=run_id, decision_id=decision_id, codes=["FINGERPRINT_MISMATCH"])
        return None, [("FINGERPRINT_MISMATCH", "changed during release")]
    text = shortlist_text(p, decision_id, d["proposal_fingerprint"])
    out = root / p["target"]
    write_new(out, text.encode("utf-8"))
    log(root, "RELEASED", at=at, run_id=run_id, decision_id=decision_id, sha256=sha256_file(out))
    return out, []
