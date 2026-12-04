"""Check that every test ID T01-T44 of PLAN.md section 16 has at least one test, and report which are gated.

Usage: python3 -B tests/check_inventory.py
This only reads source files; it runs no test.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
plan = (ROOT / "PLAN.md").read_text(encoding="utf-8")
inventory = plan.split("## 16. Planned test inventory")[1].split("## 17.")[0]
wanted = sorted(set(re.findall(r"\| (T\d\d) \|", inventory)))
found, gated = {}, {}
for path in sorted((ROOT / "tests").glob("test_*.py")):
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"\s+def (test_(T\d\d)_\w+)\(", line)
        if m:
            found.setdefault(m.group(2), []).append("%s::%s" % (path.name, m.group(1)))
            if any("failure_phase_only" in lines[j] for j in range(max(0, i - 2), i)):
                gated.setdefault(m.group(2), []).append(m.group(1))
missing = [t for t in wanted if t not in found]
extra = [t for t in found if t not in wanted]
print("inventory IDs in PLAN.md: %d (%s .. %s)" % (len(wanted), wanted[0], wanted[-1]))
print("test methods found: %d" % sum(len(v) for v in found.values()))
print("IDs without any test:", missing or "none")
print("test IDs not in the inventory:", extra or "none")
print("gated (failure-triggering) methods:")
for t in sorted(gated):
    for name in gated[t]:
        print("  %s  %s" % (t, name))
sys.exit(1 if missing or extra else 0)
