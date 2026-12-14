"""The approval gate (APPROVAL.md sections 2 to 5). It can refuse or release. It cannot create a decision.

POST-AUDIT VERSION. PROP-2 was released by the earlier version kept in as_released/. No real approval has passed through this one.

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

import facts
from common import ZERO_HASH, append_line, canon_json, read_lines, sha256_bytes, sha256_file, write_new  # JS4
from memory import entry_sha256  # JS4 hash chain

REVIEWER = "Varun Tadimeti"
ACTION = "release_local_shortlist"
BUDGET = 5
LIFETIME = timedelta(hours=24)
LABELS = HERE / "evaluation/human_labels.csv"
SCOPE_FILES = ["persona.json", "APPROVAL.md", "screen.py", "cautions.py", "facts.py", "evaluation/limitations.json", "reused/engine.py", "gate.py", "agent.py", "records.py",
               "reused/common.py", "reused/memory.py", "reused/fetch.py", "reused/budgets.json"]
VOIDING = {"FINGERPRINT_MISMATCH", "RECORD_CHANGED", "PAGE_CHANGED", "OUT_OF_SCOPE"}  # something approved has changed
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


def _records_problem(run, p):
    """A5: rehash every posting record, then work out again what the proposal should say and compare."""
    bad, recs = [], {}
    for path in sorted((run / "postings").glob("*.json")):
        try:
            recs[path.stem] = load_strict(path)
        except (OSError, ValueError) as exc:
            bad.append("%s unreadable (%s)" % (path.stem, type(exc).__name__))
    refs = [x["ref"] for x in p["postings"]]
    if sorted(refs) != sorted(x.stem for x in (run / "postings").glob("*.json")):
        bad.append("the set of posting records differs")
    bad += ["%s hash differs" % x["ref"] for x in p["postings"] if x["ref"] in recs and fingerprint(recs[x["ref"]]) != x["record_sha256"]]
    if bad:
        return "; ".join(bad)
    persona = json.loads((HERE / "persona.json").read_text())
    want = facts.items(recs, facts.notes(run), persona, BUDGET)
    if p["postings"] != want:
        right = {x["ref"]: x for x in want}
        for x in p["postings"]:
            wrong = sorted(k for k in set(x) | set(right[x["ref"]]) if x.get(k) != right[x["ref"]].get(k))
            if wrong:
                bad.append("%s is misdescribed: %s" % (x["ref"], ", ".join(wrong)))
        bad = bad or ["the postings are in the wrong order"]
    if p["counts"] != facts.counts(want):
        bad.append("the counts are wrong")
    if p["evidence"] != facts.evidence(run):
        bad.append("the evidence files differ from their hashes")
    if p.get("limitations") != json.loads((HERE / "evaluation/limitations.json").read_text(encoding="utf-8")):
        bad.append("the known limitations differ")
    return "; ".join(bad) or None


def _page_problem(run, p, fresh):
    """The page the owner reads must be exactly what proposal.json renders to."""
    try:
        return None if (run / "proposal.md").read_text(encoding="utf-8") == render(p, fresh) else "proposal.md does not match proposal.json"
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return "proposal.md cannot be compared (%s)" % type(exc).__name__


def _ended(root, decision_id, proposal_id):
    """A9: revoked, voided or closed. A revocation file is honoured under any name containing "revok"."""
    out, files = [], sorted((root / "decisions").iterdir())
    names = [f.stem for f in files if f.suffix == ".json" and "revok" not in f.name.lower()]
    for f in files:
        if "revok" in f.name.lower():
            about = [n for n in names if re.search(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(n), f.name)]
            if not about or decision_id in about:  # an unclear file stops everything
                out.append(("REVOKED", "revocation file decisions/%s" % f.name))
    for f in sorted((root / "voids").glob("*.json")):
        v = json.loads(f.read_text(encoding="utf-8"))
        if v.get("decision_id") == decision_id or v.get("proposal_id") == proposal_id:
            out.append(("VOID", "approved content changed earlier; a new proposal id and decision are needed"))
            break
    for n in names:
        if n == decision_id:
            continue
        try:
            other = load_strict(root / "decisions" / (n + ".json"))
        except (OSError, ValueError):
            continue
        if isinstance(other, dict) and (other.get("proposal_id"), other.get("decision"), other.get("reviewer")) == (proposal_id, "REFUSE", REVIEWER):
            out.append(("CLOSED", "the owner refused this proposal in %s" % n))
    return out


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
    if d["proposal_id"] != p["proposal_id"] or p["run_id"] != run_id:  # A4: perhaps only a mistyped run, so nothing is voided
        fails.append(("WRONG_PROPOSAL", "%s is about %s, not %s" % (decision_id, d["proposal_id"], p["proposal_id"])))
    elif d["proposal_fingerprint"] != fresh:
        fails.append(("FINGERPRINT_MISMATCH", "approved %s, now %s" % (d["proposal_fingerprint"][:12], fresh[:12])))
    if records_problem:  # A5
        fails.append(("RECORD_CHANGED", records_problem))
    page_problem = _page_problem(run, p, fresh)
    if page_problem:
        fails.append(("PAGE_CHANGED", page_problem))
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
    fails += _ended(root, decision_id, p["proposal_id"])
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


def render(p, fp):
    """The page the owner reads, made only from proposal.json."""
    out = ["# Proposal %s" % p["proposal_id"], "", "**Action:** %s" % p["action"], "**Target:** `%s`" % p["target"], "**Effects:** %s" % p["effects"],
           "**Undo:** %s" % p["rollback"], "**Created / expires:** %s / %s" % (p["created_at"], p["expires_at"]), "**Fingerprint:** `%s`" % fp,
           "", "Evaluated {evaluated}, kept {kept}, skipped {skipped}, deferred {deferred}.".format(**p["counts"]),
           "Approving means relying on this list only. It authorizes no application, message or other external action.", "",
           "**Re-fetch results and changes since the last proposal:**", ""] + ["- " + x for x in p["changes"] or ["No re-fetch was made and there is no earlier proposal."]] + ["",
           "**Disagreements with the owner's labels:** " + ("; ".join(p["label_disagreements"]) or "none"), "",
           "**Known limitations:**", ""] + ["- " + x for x in p["limitations"]] + [""]
    for d, head in (("KEEP", "Shortlist: read each one in full"), ("DEFER", "Deferred: a person must find out more"), ("SKIP", "Skipped: check at least 2")):
        out += ["## " + head, ""]
        for x in (x for x in p["postings"] if x["decision"] == d):
            if d == "KEEP":
                out += item_lines(x, "### %s: %s%s\n" % (x["ref"], x["title"], tags(x))) + ["  - [full record](postings/%s.json)" % x["ref"], ""]
                continue
            out += ["### %s: %s%s" % (x["ref"], x["title"], tags(x)), "",
                    "%s, %s. %s. Salary: %s. Clearance: %s. Sponsorship: %s." % (x["company"], x["location"], x["liveness"], x["salary"], x["clearance"], x["sponsorship"]), ""]
            out += ["- `%s` %s: %s" % (r["code"], r["result"], '"%s"' % r["quote"] if r["quote"] else r["note"]) for r in x["reasons"]]
            out += ["- [full record](postings/%s.json), source: %s" % (x["ref"], x["url"]), ""]
    return "\n".join(out) + "\n"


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
    if VOIDING & set(codes) and not {"VOID", "WRONG_PROPOSAL"} & set(codes):
        proposal_id = load_strict(root / "decisions" / (decision_id + ".json"))["proposal_id"]
        try:
            write_new(root / "voids" / (decision_id + ".json"), canon_json({"decision_id": decision_id, "proposal_id": proposal_id, "at": at, "codes": codes}))
        except FileExistsError:
            pass  # another attempt voided it first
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
