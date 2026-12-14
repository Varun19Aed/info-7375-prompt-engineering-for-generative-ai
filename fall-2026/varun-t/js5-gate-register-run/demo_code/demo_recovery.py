"""Recovery after the controlled failure, on copies only. The approval is SYNTHETIC; nothing real is approved or released.

  python3 -B demo_recovery.py old <demo folder>    run from the PROP-1 copy of the project: is the old approval dead?
  python3 -B demo_recovery.py new <demo folder>    run from the main project: can the old approval be used on PROP-2?
"""
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
import gate
from common import pretty_json, write_new

gate.REVIEWER = "SYNTHETIC TEST REVIEWER (not a person)"  # in this process only
mode, demo = sys.argv[1], Path(sys.argv[2]).resolve()
now, results = datetime.now(timezone.utc).replace(microsecond=0), {}


def attempt(name, root, run):
    out, fails = gate.release(root, run, "SYNTHETIC-1", now)
    results[name] = {"refusals": [list(f) for f in fails], "shortlist_files": len(list(Path(root).rglob("shortlist.md")))}
    print("%s: %s" % (name, "; ".join(c for c, _ in fails) or "RELEASED"))


if mode == "old":
    a = shutil.copytree(demo / "stage1_record_changed", demo / "recovery_1_retry_unchanged")
    attempt("same approval tried again on the changed copy", a, "live-1")
    b = shutil.copytree(demo / "stage1_record_changed", demo / "recovery_2_original_restored")
    shutil.copy(gate.HERE / "runs/live-1/postings/P09.json", b / "runs/live-1/postings/P09.json")
    (b / "RESTORED.txt").write_text("The seeded change was undone here: P09 is the original record again. The voided approval must still be refused.\n")
    attempt("same approval after the original P09 is restored", b, "live-1")
else:
    c = demo / "recovery_3_old_approval_on_PROP-2"
    shutil.copytree(gate.HERE / "runs/live-2", c / "runs/live-2")
    (c / "decisions").mkdir()
    shutil.copy(demo / "setup/decisions/SYNTHETIC-1.json", c / "decisions")
    attempt("old approval tried on PROP-2", c, "live-2")
write_new(demo / ("recovery_%s.json" % mode), pretty_json({"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "synthetic_approval": True, "results": results}))
