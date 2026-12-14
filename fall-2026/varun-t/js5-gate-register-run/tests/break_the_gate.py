"""Do the tests notice a broken gate? Removes one safeguard at a time in a temporary copy and reruns the tests.

  python3 -B tests/break_the_gate.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BREAKS = [  # (safeguard removed, file, exact text, replacement)
    ("A1 strict fields", "gate.py", "if problem or d[\"decision_id\"] != decision_id:", "if False:"),
    ("A2 exact APPROVE", "gate.py", 'if d["decision"] != "APPROVE":', 'if d["decision"] == "REFUSE":'),
    ("A3 reviewer", "gate.py", 'if d["reviewer"] != REVIEWER:', "if False:"),
    ("A4 fingerprint (id only)", "gate.py", 'elif d["proposal_fingerprint"] != fresh:', "elif False:"),
    ("A4 wrong proposal", "gate.py", 'if d["proposal_id"] != p["proposal_id"] or p["run_id"] != run_id:', "if False:"),
    ("A4 second check at write time", "gate.py", 'if fingerprint(p) != d["proposal_fingerprint"]:', "if False:"),
    ("A5 record hashes", "gate.py", 'if x["ref"] in recs and fingerprint(recs[x["ref"]]) != x["record_sha256"]]', "if False]"),
    ("A5 set of records", "gate.py", "if sorted(refs) != sorted(", "if False and (refs) != sorted("),
    ("A5 facts worked out again", "gate.py", 'if p["postings"] != want:', "if False:"),
    ("A5 counts", "gate.py", 'if p["counts"] != facts.counts(want):', "if False:"),
    ("A5 evidence files", "gate.py", 'if p["evidence"] != facts.evidence(run):', "if False:"),
    ("A5 limitations", "gate.py", 'if p.get("limitations") != json', "if False and json"),
    ("A5 page the owner reads", "gate.py", "if page_problem:", "if False:"),
    ("wrong run must not void", "gate.py", 'not {"VOID", "WRONG_PROPOSAL"} & set(codes)', 'not {"VOID"} & set(codes)'),
    ("scope change must void", "gate.py", '"PAGE_CHANGED", "OUT_OF_SCOPE"}', '"PAGE_CHANGED"}'),
    ("void covers the proposal id", "gate.py", ' or v.get("proposal_id") == proposal_id:', ":"),
    ("refusal closes the proposal", "gate.py", '(proposal_id, "REFUSE", REVIEWER):', '(proposal_id, "NEVER", REVIEWER):'),
    ("unclear revocation stops", "gate.py", "if not about or decision_id in about:", "if decision_id in about:"),
    ("failed re-fetch shown", "facts.py", 'if note and note["reason"] != "ok":', "if False:"),
    ("warnings in released file", "gate.py", 'for c in x["cautions"]:', "for c in []:"),
    ("limitations in released file", "gate.py", '["- " + t for t in p["limitations"]]', "[]"),
    ("A6 expiry", "gate.py", "if now >= expires:", "if False:"),
    ("A6 expiry off by one", "gate.py", "if now >= expires:", "if now > expires:"),
    ("A6 time order", "gate.py", "if not (created <= decided <= now) or", "if"),
    ("A6 24 hour limit", "gate.py", "expires - created > LIFETIME or ", ""),
    ("A7 destination", "gate.py", "if action != ACTION or target != want or root", "if root"),
    ("A7 symlink", "gate.py", " or root not in (root / want).resolve().parents:", ":"),
    ("A7 changed sources", "gate.py", "if changed:", "if False:"),
    ("A8 every item read", "gate.py", "if unread or not 1 <=", "if not 1 <="),
    ("A8 list size", "gate.py", "if unread or not 1 <= len(shortlist) <= BUDGET:", "if unread:"),
    ("A9 pause", "gate.py", 'if (root / "PAUSED").exists() or (HERE / "PAUSED").exists():', "if False:"),
    ("A9 revoked", "gate.py", 'if "revok" in f.name.lower():', "if False:"),
    ("A9 void", "gate.py", 'if v.get("decision_id") == decision_id or', "if False or"),
    ("A10 label conflict", "gate.py", "if conflict:", "if False:"),
    ("A11 already used", "gate.py", 'if (root / "consumed" / (decision_id + ".json")).exists() or (root / want).exists():', "if False:"),
    ("request limit of 5", "agent.py", 'Allowance("refetch", left,', 'Allowance("refetch", 50,'),
    ("requests counted in total", "agent.py", "left = gate.BUDGET - requests_used(root, run_id)", "left = gate.BUDGET"),
    ("skip rate floor", "agent.py", 'if 2 * c["skipped"] < c["evaluated"]:', "if False:"),
]
missed = 0
for name, file, old, new in BREAKS:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "p"
        shutil.copytree(HERE, work, ignore=shutil.ignore_patterns(".git", "decisions", "demo", "results", "as_released", "demo_code"))
        src = (work / file).read_text(encoding="utf-8")
        assert src.count(old) == 1, (name, src.count(old))
        (work / file).write_text(src.replace(old, new), encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=work, capture_output=True, text=True, timeout=120)
        hits = re.findall(r"^(?:FAIL|ERROR): (\w+)", r.stderr, re.M)
        missed += not hits
        print("%-32s %s" % (name, "noticed by " + ", ".join(hits[:3]) if hits else "NOT NOTICED"))
print("%d of %d broken versions noticed" % (len(BREAKS) - missed, len(BREAKS)))
sys.exit(1 if missed else 0)
