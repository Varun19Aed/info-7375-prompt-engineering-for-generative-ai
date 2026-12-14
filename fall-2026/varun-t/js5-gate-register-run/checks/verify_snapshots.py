"""Are the saved code snapshots the exact versions the approvals and the demonstration were bound to?

  python3 -B checks/verify_snapshots.py
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
ok = True


def compare(title, proposal, folder, only=None):
    global ok
    want = json.loads((ROOT / proposal).read_text())["scope"]["hashes"]
    for name in sorted(only or want):
        path = ROOT / folder / ("evaluation/human_labels.csv" if name == "owner_labels" else name)
        same = path.exists() and sha(path) == want[name]
        ok &= same
        print("%-9s %-24s %s" % ("same" if same else "DIFFERENT", name, title))


compare("as_released/ against the hashes in PROP-2, approved in DEC-2", "runs/live-2/proposal.json", "as_released")
compare("demo_code/ against the hashes in the demonstration's PROP-1 copy", "demo/control/runs/live-1/proposal.json", "demo_code", ["gate.py", "agent.py"])
print("PASS" if ok else "FAIL")
sys.exit(not ok)
