"""Prominent warnings for the reviewer. They never change a decision: screen.py alone decides KEEP, SKIP or DEFER.

Each caution is {"tag", "text", "quote"}. The tag is printed beside the job title. A quote is exact posting text.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "reused"))
import screen

REQUIRE_HEADING = r"requir|qualification|must[- ]have|you'll bring|you will bring"
LIST_HEADING = r"^## "
MUST_NAME = re.compile(r"([A-Z][\w.+#]*(?: (?:(?:on|of|for) )?[A-Z][\w.+#]*)*)\s*\((?i:(?:a )?must[- ]have)\)")  # "Ruby on Rails (Must have)"
MUST = re.compile(r"\bmust[- ]have\b", re.I)
PLACE_LIMIT = re.compile(r"location-based eligibility|eligibility requirements", re.I)


def requirements(rec):
    """The posting's own requirement lines, word for word."""
    out, inside = [], False
    for line in (rec["description_text"] or "").splitlines():
        if re.match(LIST_HEADING, line):
            inside = bool(re.search(REQUIRE_HEADING, screen.plain(line), re.I))
        elif inside and line.startswith("- "):
            out.append(line)
    return out


def find(rec, persona):
    res, needs, out = screen.screen(rec, persona), requirements(rec), []

    def add(tag, text, quote=None):
        out.append({"tag": tag, "text": text, "quote": quote})

    if res["sponsorship"]["status"] == "unknown":
        add("SPONSORSHIP UNVERIFIED", "The posting does not say whether it sponsors visas, and the persona will need sponsorship. Confirm this before relying on it.")
    for line in (rec["description_text"] or "").splitlines():
        if MUST.search(line):
            name = MUST_NAME.search(line)
            add("MANDATORY SKILL: %s" % name.group(1).upper() if name else "MANDATORY SKILL STATED",
                "The posting calls this a must-have. The persona lists no skills, so the agent could not check it.", line)
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            if PLACE_LIMIT.search(sentence):
                add("LOCATION ELIGIBILITY", "The employer says some roles have location-based limits. Whether this one does is not stated.", sentence)
    if needs and not any(screen.has(screen.FRONTEND, screen.plain(x)) for x in needs):
        where = "Only the job title names frontend or full-stack work" if screen.has(screen.FRONTEND, rec["title"]) else "The title does not name frontend or full-stack work"
        add("ROLE FIT UNCERTAIN", where + "; none of the stated requirements does. Read the duties before relying on it.")
    clearance = res["clearance"]
    if clearance["status"] == "beneficial only":
        add("CLEARANCE BENEFICIAL", "A clearance is an advantage, not a requirement. The persona holds none.", clearance["quote"])
    elif clearance["status"] != "not mentioned":
        add("CLEARANCE: %s" % clearance["status"].upper(), "The persona holds no clearance, and eligibility is unverified.", clearance["quote"])
    return out
