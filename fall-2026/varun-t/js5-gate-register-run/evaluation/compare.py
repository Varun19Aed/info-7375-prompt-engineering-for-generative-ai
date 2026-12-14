"""Compare FROZEN agent decisions with the owner's labels. Run only after the freeze.

  python3 -B evaluation/compare.py runs/<run_id>

Refuses to run if the frozen file no longer matches its saved hash. Changes neither side.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
run = Path(sys.argv[1])
frozen = run / "decisions_frozen.json"
saved = (run / "decisions_frozen.sha256").read_text().split()[0]
if hashlib.sha256(frozen.read_bytes()).hexdigest() != saved:
    sys.exit("refused: decisions_frozen.json differs from its saved hash")
agent = json.loads(frozen.read_text(encoding="utf-8"))
with (HERE / "human_labels.csv").open(encoding="utf-8", newline="") as fh:
    human = {r["ref"]: r["label"] for r in csv.DictReader(fh)}
if set(agent) != set(human):
    sys.exit("refused: the two sides cover different postings")

n = len(agent)
count = lambda a, h: sum(agent[r]["decision"] == a and human[r] == h for r in agent)
total = lambda a: sum(x["decision"] == a for x in agent.values())
out = ["# Frozen agent decisions against the owner's labels", "", "Frozen file SHA-256: `%s`" % saved, "",
       "| Agent | Owner KEEP | Owner SKIP | Total |", "|---|---|---|---|"]
out += ["| %s | %d | %d | %d |" % (a, count(a, "KEEP"), count(a, "SKIP"), total(a)) for a in ("KEEP", "DEFER", "SKIP")]
skip, same = total("SKIP"), count("KEEP", "KEEP") + count("SKIP", "SKIP")
danger = [r for r in agent if agent[r]["decision"] == "KEEP" and human[r] == "SKIP"]
out += ["", "- Agent skip rate: %d of %d = %.2f%% (needs at least 50%%: %s). Deferrals are not counted as skips." % (skip, n, 100 * skip / n, "met" if 2 * skip >= n else "NOT met"),
        "- Same decision on both sides: %d of %d = %.2f%%. Every deferral counts as not the same." % (same, n, 100 * same / n),
        "- Owner SKIP on the shortlist (blocks release): %s" % (", ".join(danger) or "none"), "",
        "| Ref | Agent | Agent reasons | Owner | Same |", "|---|---|---|---|---|"]
for r in sorted(agent):
    a = agent[r]
    out.append("| %s | %s | %s | %s | %s |" % (r, a["decision"], ", ".join(x["code"] for x in a["reasons"]) or "none", human[r], "yes" if a["decision"] == human[r] else "**no**"))
print("\n".join(out))
