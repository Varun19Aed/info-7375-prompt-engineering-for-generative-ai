"""List-response validation and the COMPLETE / INCOMPLETE rule (PLAN sections 5.4 and 7.4).

A list is COMPLETE only if every condition holds. Anything else is INCOMPLETE, with reasons.
An INCOMPLETE list never proves that a posting is absent.
"""
import sys

sys.dont_write_bytecode = True

import json
import re

GREENHOUSE_ID = re.compile(r"[0-9]{1,20}")
LEVER_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
ID_RE = {"gitlab": GREENHOUSE_ID, "palantir": LEVER_ID}


def parse_list(worker, body):
    """Return (records, meta_total_or_None, problem_or_None) from raw list bytes."""
    try:
        doc = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return [], None, "json"
    if worker == "gitlab":
        if not isinstance(doc, dict) or not isinstance(doc.get("jobs"), list):
            return [], None, "shape"
        meta = doc.get("meta")
        total = meta.get("total") if isinstance(meta, dict) else None
        return doc["jobs"], total, None
    if not isinstance(doc, list):
        return [], None, "shape"
    return doc, None, None


def check_list(worker, result, snapshot_count, budgets):
    """Validate a fetched list and decide COMPLETE or INCOMPLETE.

    result: fetch.FetchResult. Returns a dict that is written to listcheck.<worker>.json.
    `valid` False means the endpoint is suspect (STOP-ENDPOINT for that worker).
    """
    out = {"worker": worker, "valid": False, "complete": False, "reasons": [], "n": 0, "ids": [], "meta_total": None,
           "http_status": result.status, "fetch_reason": result.reason, "invalid_reason": None}
    if not result.ok:
        out["invalid_reason"] = result.reason if result.reason != "ok" else "http_error"
        out["reasons"].append("oversize" if result.reason == "oversize" else "http_error")
        return out
    ctype = (result.headers.get("content-type") or "").lower()
    if "json" not in ctype:
        out["invalid_reason"] = "content_type"
        out["reasons"].append("shape")
        return out
    records, total, problem = parse_list(worker, result.body)
    if problem:
        out["invalid_reason"] = problem
        out["reasons"].append("shape")
        return out
    ids = []
    for rec in records:
        if not isinstance(rec, dict) or "id" not in rec:
            out["invalid_reason"] = "record_without_id"
            out["reasons"].append("shape")
            return out
        if rec.get("synthetic"):
            out["invalid_reason"] = "synthetic_record"  # STOP-SYNTHETIC: fixtures never enter a real run
            out["reasons"].append("shape")
            return out
        ident = str(rec["id"])
        if not ID_RE[worker].fullmatch(ident):
            out["invalid_reason"] = "bad_id"
            out["reasons"].append("shape")
            return out
        ids.append(ident)
    if len(set(ids)) != len(ids):
        out["invalid_reason"] = "duplicate_ids"
        out["reasons"].append("shape")
        return out
    out.update(valid=True, n=len(ids), ids=sorted(ids), meta_total=total if isinstance(total, int) else None)
    reasons = []
    if worker == "palantir":
        reasons.append("no_completeness_signal")  # PLAN 7.4: the Lever list is always INCOMPLETE in v1.1
    else:
        if out["meta_total"] is None:
            reasons.append("no_completeness_signal")
        elif out["meta_total"] != len(ids):
            reasons.append("total_mismatch")
    if len(ids) == 0:
        reasons.append("no_completeness_signal")
    frac = budgets["owner_approved_heuristic_thresholds"]["suspicious_shrink_fraction_of_snapshot_count"]
    if snapshot_count and len(ids) < frac * snapshot_count:
        reasons.append("suspicious_shrink")
    out["reasons"] = sorted(set(reasons))
    out["complete"] = not reasons
    return out
