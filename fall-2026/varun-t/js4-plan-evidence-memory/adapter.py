"""Adapter from a live list record to the record shape engine.load() builds (PLAN 7.5).

The JS3 engine is imported and called unchanged. This module only maps fields, mirroring
engine.load() line by line, so a new posting is scored by exactly the same rules as a snapshot one.
Test T05 proves the mapping reproduces engine.load() on every snapshot record.
"""
import sys

sys.dont_write_bytecode = True

import engine  # the unchanged JS3 engine at the project root

COMPANY_INDEX = {"gitlab": ("GitLab", 0), "palantir": ("Palantir", 2), "stripe": ("Stripe", 1)}


def to_engine_record(worker, p):
    """Mirror of the per-record body of engine.load()."""
    company, i = COMPANY_INDEX[worker]
    loc = p.get("location") or p.get("categories", {}).get("location", "")
    if isinstance(loc, dict):
        loc = loc.get("name", "")
    if i == 2:
        desc = "\n".join([p.get("descriptionPlain") or engine.clean(p.get("description")),
                          *[engine.clean(x.get("text")) + " " + engine.clean(x.get("content")) for x in p.get("lists", [])],
                          p.get("additionalPlain") or engine.clean(p.get("additional"))])
    else:
        desc = engine.clean(p.get("content"))
    return dict(id=company + ":" + str(p["id"]), company=company, title=p.get("title") or p.get("text", ""), location=loc,
                url=p.get("absolute_url") or p.get("hostedUrl", ""), description=desc.strip(), source="live-list")


def score_record(rec, threshold=5):
    return engine.score(rec, threshold)
