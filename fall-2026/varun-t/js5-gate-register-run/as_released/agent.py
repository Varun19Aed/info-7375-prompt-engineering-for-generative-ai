"""Command line for the JS5 agent. Run `python3 -B agent.py -h`.

screen   offline: screen saved records and freeze the decisions
refetch  LIVE, needs --execute-live: re-check shortlisted postings, at most 5 requests
propose  build proposal.json and proposal.md for the owner to read
check    would this decision release the proposal? changes nothing
release  release one local file if, and only if, the gate allows it
"""
import argparse
import difflib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
import cautions
import gate
import records
import screen
from common import load_budgets, pretty_json, sha256_file, write_new
from fetch import Allowance, RealTransport, build_url, fetch, rows_from_budgets

HERE = gate.HERE
ROW = {"GitLab": "gitlab-detail", "Palantir": "palantir-detail"}
LIVE_FIELDS = ("title", "location", "workplace_type", "commitment", "description_text")


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def load_run(root, run_id):
    folder = Path(root) / "runs" / run_id / "postings"
    return {p.stem: gate.load_strict(p) for p in sorted(folder.glob("*.json"))}


def screen_run(root, run_id, recs):
    """Save the records, screen them, and freeze the result. Never reads the owner's labels."""
    run = Path(root) / "runs" / run_id
    persona = json.loads((HERE / "persona.json").read_text())
    for ref, rec in recs.items():
        write_new(run / "postings" / (ref + ".json"), pretty_json(rec))
    out = {ref: screen.screen(rec, persona) for ref, rec in recs.items()}
    write_new(run / "decisions_frozen.json", pretty_json(out))
    write_new(run / "decisions_frozen.sha256", (sha256_file(run / "decisions_frozen.json") + "  decisions_frozen.json\n").encode())
    return out


def queue(recs, decisions):
    """(to review now, deferred to a separate review): JS3 score, then posting id."""
    keep = sorted((r for r in decisions if decisions[r]["decision"] == "KEEP"),
                  key=lambda r: (-decisions[r]["js3_score"], recs[r]["posting_id"]))
    return keep[:gate.BUDGET], keep[gate.BUDGET:]


def refetch(root, run_id, new_run_id, transport, sleeper=None):
    """Re-fetch the shortlisted postings with one allowance of 5 requests, retries included."""
    recs = load_run(root, run_id)
    frozen = gate.load_strict(Path(root) / "runs" / run_id / "decisions_frozen.json")
    now_refs, _ = queue(recs, frozen)
    budgets = load_budgets(HERE / "reused/budgets.json")
    rows = rows_from_budgets(budgets)
    run = Path(root) / "runs" / new_run_id
    allow = Allowance("refetch", gate.BUDGET, gate.BUDGET, budgets["byte_allowance_per_worker"]["gitlab"], run / "requests.jsonl")
    notes = []
    for ref in now_refs:
        old = recs[ref]
        note = {"ref": ref, "reason": "not_on_allow_list", "changed_fields": []}
        new = dict(old, http_status=None)
        if old["company"] in ROW:
            url = build_url(rows, ROW[old["company"]], old["posting_id"])
            kw = {"sleeper": sleeper} if sleeper else {}
            res = fetch(url, rows, allow, budgets["response_caps_bytes"]["detail"], transport, budgets, **kw)
            note.update(reason=res.reason, status=res.status, attempts=res.attempts, fetched_at=res.fetched_at)
            if res.body is not None:  # the exact bytes received, saved before anything reads them
                write_new(run / "raw" / (ref + ".json"), res.body)
                note.update(raw_sha256=sha256_file(run / "raw" / (ref + ".json")), content_type=res.headers.get("content-type"))
            if res.ok:
                raw = json.loads(res.body)
                if str(raw.get("id")) != old["posting_id"]:
                    note["reason"] = "wrong_posting_returned"
                else:
                    new = records.make(old["company"], raw, res.status, old["in_board_list"], old["in_complete_list"], res.fetched_at, "JS5 re-fetch")
                    note["changed_fields"] = [k for k in LIVE_FIELDS if new[k] != old[k]]
                    note["before_and_after"] = {k: [old[k], new[k]] for k in note["changed_fields"] if k != "description_text"}
                    note["text_diff"] = [x for x in difflib.unified_diff(old["description_text"].splitlines(), new["description_text"].splitlines(), lineterm="", n=0)]
            elif res.status in (404, 410):
                new = dict(old, http_status=res.status, fetched_at=res.fetched_at)
        recs[ref] = new
        notes.append(note)
    decisions = screen_run(root, new_run_id, recs)
    write_new(run / "refetch.json", pretty_json({"from_run": run_id, "requests_made": allow.requests_made, "limit": gate.BUDGET, "postings": notes}))
    return notes, decisions


def liveness(rec):
    if rec["http_status"] == 200:
        return "Found at fetch time, %s" % rec["fetched_at"][:10]
    if rec["http_status"] in (404, 410):
        return "Not found at fetch time, %s" % rec["fetched_at"][:10]
    if rec["in_board_list"]:
        return "Listed on 2026-12-03; page not checked"
    return "Liveness unknown"


def changes(root, run, proposal_id, created, recs):
    """What differs from the saved evidence (re-fetch) and from the latest earlier proposal."""
    out, notes = [], run / "refetch.json"
    if notes.exists():
        for x in gate.load_strict(notes)["postings"]:
            if x["reason"] != "ok":
                out.append("%s could not be confirmed at re-fetch (%s)" % (x["ref"], x["reason"]))
            else:
                out.append("%s re-fetched %s: %s" % (x["ref"], x["fetched_at"][:10], "changed " + ", ".join(x["changed_fields"]) if x["changed_fields"] else "no changes found"))
    earlier = [gate.load_strict(f) for f in (Path(root) / "runs").glob("*/proposal.json")]
    earlier = [p for p in earlier if p["proposal_id"] != proposal_id and p["created_at"] <= stamp(created)]
    if earlier:
        old = max(earlier, key=lambda p: (p["created_at"], p["proposal_id"]))
        was = {x["ref"]: x["record_sha256"] for x in old["postings"]}
        diff = sorted(r for r in set(was) | set(recs) if was.get(r) != (gate.fingerprint(recs[r]) if r in recs else None))
        out.append("Compared with %s, records that differ: %s" % (old["proposal_id"], ", ".join(diff) or "none"))
        for f in sorted((Path(root) / "decisions").glob("*.json")):
            d = gate.load_strict(f)
            if d.get("proposal_id") == old["proposal_id"]:
                out.append('%s was decided %s: "%s"' % (old["proposal_id"], d.get("decision"), d.get("reason")))
    return out


def build_proposal(root, run_id, proposal_id, created, labels=gate.LABELS):
    """Build the proposal from the run's saved records. Pure function of its inputs and the files on disk."""
    run = Path(root) / "runs" / run_id
    recs, persona = load_run(root, run_id), json.loads((HERE / "persona.json").read_text())
    res = {ref: screen.screen(rec, persona) for ref, rec in recs.items()}
    now_refs, later = queue(recs, res)
    rank = {"KEEP": 0, "DEFER": 1, "SKIP": 2}
    items = []
    for ref, rec in recs.items():
        r = res[ref]
        reasons, decision = list(r["reasons"]), r["decision"]
        if ref in later:
            decision = "DEFER"
            reasons.append({"code": "QUEUE_FULL", "result": "DEFER", "field": None, "quote": None, "note": "over the limit of 5; needs a separate review"})
        items.append({"ref": ref, "posting_id": rec["posting_id"], "company": rec["company"], "title": rec["title"], "location": rec["location"],
                      "url": rec["url"], "decision": decision, "reasons": reasons, "sponsorship": r["sponsorship"]["status"],
                      "clearance": r["clearance"]["status"], "salary": r["salary"]["text"], "liveness": liveness(rec),
                      "warnings": r["warnings"], "cautions": cautions.find(rec, persona),
                      "requirements": cautions.requirements(rec) if decision == "KEEP" else [], "record_sha256": gate.fingerprint(rec)})
    items.sort(key=lambda x: (rank[x["decision"]], now_refs.index(x["ref"]) if x["ref"] in now_refs else 99, x["ref"]))
    mine = gate.owner_labels(labels)  # read only now, after every decision above is fixed
    n = {d: sum(x["decision"] == d for x in items) for d in rank}
    return {"proposal_id": proposal_id, "run_id": run_id, "action": gate.ACTION, "target": "runs/%s/released/shortlist.md" % run_id,
            "reason": "Postings that passed every screening rule for the fictional persona Alex Morgan",
            "effects": "One new local file. No external effect.",
            "evidence": {str(f.relative_to(run)): sha256_file(f) for f in sorted([run / "decisions_frozen.json", *run.glob("refetch.json"),
                                                                                        *run.glob("requests.jsonl"), *run.glob("raw/*")])},
            "rollback": "Delete the local file. Copies already read or shared cannot be recalled.",
            "scope": {"boards": sorted({r["company"] for r in recs.values()}), "evidence_dates": sorted({r["fetched_at"][:10] for r in recs.values() if r["fetched_at"]}),
                      "hashes": gate.scope_hashes(labels)},
            "limitations": json.loads((HERE / "evaluation/limitations.json").read_text(encoding="utf-8")),
            "changes": changes(root, run, proposal_id, created, recs),
            "label_disagreements": ["%s: agent %s, owner %s" % (x["ref"], x["decision"], mine[x["posting_id"]])
                                    for x in items if x["posting_id"] in mine and mine[x["posting_id"]] != x["decision"]],
            "postings": items, "counts": {"evaluated": len(items), "kept": n["KEEP"], "skipped": n["SKIP"], "deferred": n["DEFER"]},
            "created_at": stamp(created), "expires_at": stamp(created + gate.LIFETIME)}


def not_ready(root, p, now, labels=gate.LABELS):
    """Why this proposal may not go to review (APPROVAL.md sections 6 to 8)."""
    why, c, mine = [], p["counts"], gate.owner_labels(labels)
    if not c["kept"]:
        why.append("nothing to shortlist")
    if 2 * c["skipped"] < c["evaluated"]:
        why.append("skip rate below 50%%: %d of %d" % (c["skipped"], c["evaluated"]))
    clash = [x["ref"] for x in p["postings"] if x["decision"] == "KEEP" and mine.get(x["posting_id"]) == "SKIP"]
    if clash:
        why.append("owner labelled SKIP: %s" % clash)
    decided = {}
    for f in (Path(root) / "decisions").glob("*.json"):
        try:
            d = gate.load_strict(f)
            decided[d["proposal_id"]] = d["decision"]
        except (ValueError, KeyError, TypeError):
            pass
    for f in (Path(root) / "runs").glob("*/proposal.json"):
        old = gate.load_strict(f)
        if old["proposal_id"] == p["proposal_id"]:
            why.append("proposal id already used")
        elif old["proposal_id"] not in decided and gate.parse_time(old["expires_at"]) > now:
            why.append("%s is still waiting for a decision" % old["proposal_id"])
        elif decided.get(old["proposal_id"]) == "REFUSE" and old["postings"] == p["postings"]:
            why.append("unchanged since %s was refused" % old["proposal_id"])
    return why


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
                out += gate.item_lines(x, "### %s: %s%s\n" % (x["ref"], x["title"], gate.tags(x))) + ["  - [full record](postings/%s.json)" % x["ref"], ""]
                continue
            out += ["### %s: %s%s" % (x["ref"], x["title"], gate.tags(x)), "",
                    "%s, %s. %s. Salary: %s. Clearance: %s. Sponsorship: %s." % (x["company"], x["location"], x["liveness"], x["salary"], x["clearance"], x["sponsorship"]), ""]
            out += ["- `%s` %s: %s" % (r["code"], r["result"], '"%s"' % r["quote"] if r["quote"] else r["note"]) for r in x["reasons"]]
            out += ["- [full record](postings/%s.json), source: %s" % (x["ref"], x["url"]), ""]
    return "\n".join(out) + "\n"


def propose(root, run_id, proposal_id, now, labels=gate.LABELS):
    if not gate.SAFE_ID.fullmatch(proposal_id):
        raise ValueError("unsafe proposal id")
    p = build_proposal(root, run_id, proposal_id, now, labels)
    why = not_ready(root, p, now, labels)
    if why:
        return None, why
    run = Path(root) / "runs" / run_id
    write_new(run / "proposal.json", pretty_json(p))
    write_new(run / "proposal.md", render(p, gate.fingerprint(p)).encode("utf-8"))
    return gate.fingerprint(p), []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["screen", "refetch", "propose", "check", "release"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--new-run")
    ap.add_argument("--from-run", help="screen: reuse the records of an earlier run, for recovery")
    ap.add_argument("--proposal")
    ap.add_argument("--decision")
    ap.add_argument("--root", default=str(HERE), help="folder holding runs/ and decisions/")
    ap.add_argument("--execute-live", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    if not all(x is None or gate.SAFE_ID.fullmatch(x) for x in (a.run, a.new_run, a.from_run)):
        ap.error("unsafe run id")
    if a.command != "check" and (HERE / "PAUSED").exists():
        print("PAUSED by the owner")
        return 3
    if a.command == "screen":
        recs = load_run(a.root, a.from_run) if a.from_run else {p.stem: gate.load_strict(p) for p in sorted((HERE / "evaluation/records").glob("*.json"))}
        for ref, r in screen_run(a.root, a.run, recs).items():
            print(ref, r["decision"], ",".join(x["code"] for x in r["reasons"]) or "-", ",".join(r["warnings"]))
        if a.from_run:  # carry the earlier re-fetch evidence over byte for byte; no new request
            old = Path(a.root) / "runs" / a.from_run
            for f in [*old.glob("refetch.json"), *old.glob("requests.jsonl"), *sorted(old.glob("raw/*"))]:
                write_new(Path(a.root) / "runs" / a.run / f.relative_to(old), f.read_bytes())
    elif a.command == "refetch":
        if not a.execute_live or not a.new_run:
            print("refused: this contacts job boards; it needs --execute-live and --new-run")
            return 2
        notes, _ = refetch(a.root, a.run, a.new_run, RealTransport())
        print(json.dumps(notes, indent=2))
    elif a.command == "propose":
        fp, why = propose(a.root, a.run, a.proposal or "", now)
        print("fingerprint %s" % fp if fp else "not ready for review: " + "; ".join(why))
        return 0 if fp else 1
    else:
        fails = gate.check(a.root, a.run, a.decision or "", now) if a.command == "check" else gate.release(a.root, a.run, a.decision or "", now)[1]
        for code, detail in fails:
            print("%s: %s" % (code, detail))
        print("REFUSED" if fails else ("would release; nothing was changed" if a.command == "check" else "RELEASED one local file"))
        return 1 if fails else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
