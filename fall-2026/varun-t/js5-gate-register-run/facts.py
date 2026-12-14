"""What a proposal must say about its postings, worked out from the saved records. Added after the audit (findings 5 and 14).

The agent uses this to build a proposal. The gate uses it again to check that the approved proposal still says the same thing.
Because both use it, a mistake in here would not be noticed by comparing them.
"""
import json
from pathlib import Path

import cautions
import screen
from common import canon_json, sha256_bytes, sha256_file


def queue(recs, decisions, limit):
    """(to review now, deferred to a separate review): JS3 score, then posting id."""
    keep = sorted((r for r in decisions if decisions[r]["decision"] == "KEEP"),
                  key=lambda r: (-decisions[r]["js3_score"], recs[r]["posting_id"]))
    return keep[:limit], keep[limit:]


def liveness(rec, note=None):
    """note is this posting's entry in refetch.json, if a re-fetch was tried."""
    if rec["http_status"] == 200:
        return "Found at fetch time, %s" % rec["fetched_at"][:10]
    if rec["http_status"] in (404, 410):
        return "Not found at fetch time, %s" % rec["fetched_at"][:10]
    if note and note["reason"] != "ok":
        return "Liveness unknown: the re-fetch failed (%s)" % note["reason"].replace("_", " ")
    if rec["in_board_list"]:
        return "Listed on 2026-12-03; page not checked"
    return "Liveness unknown"


def notes(run):
    path = Path(run) / "refetch.json"
    return {x["ref"]: x for x in json.loads(path.read_text(encoding="utf-8"))["postings"]} if path.exists() else {}


def items(recs, refetched, persona, limit):
    """Every posting as the proposal must describe it, in order."""
    res = {ref: screen.screen(rec, persona) for ref, rec in recs.items()}
    now_refs, later = queue(recs, res, limit)
    rank, out = {"KEEP": 0, "DEFER": 1, "SKIP": 2}, []
    for ref, rec in recs.items():
        r = res[ref]
        reasons, decision = list(r["reasons"]), r["decision"]
        if ref in later:
            decision = "DEFER"
            reasons.append({"code": "QUEUE_FULL", "result": "DEFER", "field": None, "quote": None, "note": "over the limit of 5; needs a separate review"})
        out.append({"ref": ref, "posting_id": rec["posting_id"], "company": rec["company"], "title": rec["title"], "location": rec["location"],
                    "url": rec["url"], "decision": decision, "reasons": reasons, "sponsorship": r["sponsorship"]["status"],
                    "clearance": r["clearance"]["status"], "salary": r["salary"]["text"], "liveness": liveness(rec, refetched.get(ref)),
                    "warnings": r["warnings"], "cautions": cautions.find(rec, persona),
                    "requirements": cautions.requirements(rec) if decision == "KEEP" else [], "record_sha256": sha256_bytes(canon_json(rec))})
    return sorted(out, key=lambda x: (rank[x["decision"]], now_refs.index(x["ref"]) if x["ref"] in now_refs else 99, x["ref"]))


def counts(found):
    n = {d: sum(x["decision"] == d for x in found) for d in ("KEEP", "SKIP", "DEFER")}
    return {"evaluated": len(found), "kept": n["KEEP"], "skipped": n["SKIP"], "deferred": n["DEFER"]}


def evidence(run):
    """SHA-256 of every evidence file in the run."""
    run = Path(run)
    files = [run / "decisions_frozen.json", *run.glob("refetch.json"), *run.glob("requests.jsonl"), *run.glob("lineage.json"), *run.glob("raw/*")]
    return {str(f.relative_to(run)): sha256_file(f) for f in sorted(files)}
