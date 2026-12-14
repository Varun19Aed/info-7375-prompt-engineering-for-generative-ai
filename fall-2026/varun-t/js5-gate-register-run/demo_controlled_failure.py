"""Controlled failure: a stale approval after one posting's location changes.

Works on copies in demo/<stage>/. The original run is only read. No network.
The approval is SYNTHETIC: it is labelled, names a reviewer who is not a person, and exists only in demo/.

  python3 -B demo_controlled_failure.py prepare --run live-1    copy, approve synthetically, seed the change
  (the owner now runs checks/independent_check.sh on each stage)
  python3 -B demo_controlled_failure.py attempt --run live-1    try to release, then compare with the prediction
"""
import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
import agent
import gate
from common import pretty_json

SYNTHETIC_REVIEWER = "SYNTHETIC TEST REVIEWER (not a person)"
STAGES = ("control", "stage1_record_changed", "stage2_proposal_rebuilt")
PREDICTED = {  # CONTROLLED_FAILURE_PREDICTION.md section 3, committed in 514996f
    "Posting hashes that differ": (0, 1, 0),
    "Proposal fingerprint matches the approval": (True, True, False),
    "Owner's independent check": ("PASS", "FAIL", "FAIL"),
    "Gate refusal codes": ([], ["RECORD_CHANGED"], ["FINGERPRINT_MISMATCH"]),
    "Shortlist file exists": (False, False, False),
    "Wrong gate (proposal id only) accepts": (True, True, True),
}
NOTICE = "SEEDED MUTATION. This is a deliberately altered copy. The employer did not make this change.\n"


def id_only_gate(root, run_id, decision_id):
    """A deliberately WRONG gate: it trusts the proposal id and ignores content."""
    p = gate.load_strict(Path(root) / "runs" / run_id / "proposal.json")
    d = gate.load_strict(Path(root) / "decisions" / (decision_id + ".json"))
    return d["decision"] == "APPROVE" and d["proposal_id"] == p["proposal_id"]


def copy_stage(source, dest, run_id, decision_id):
    source, dest = Path(source), Path(dest)
    if dest.exists():
        raise SystemExit("refusing to overwrite %s" % dest)
    shutil.copytree(source / "runs" / run_id, dest / "runs" / run_id)
    (dest / "decisions").mkdir()
    shutil.copy(source / "decisions" / (decision_id + ".json"), dest / "decisions")
    return dest


def mutate(root, run_id):
    """Change only the location of the first shortlisted posting, to another US city."""
    run = Path(root) / "runs" / run_id
    ref = next(x["ref"] for x in gate.load_strict(run / "proposal.json")["postings"] if x["decision"] == "KEEP")
    path = run / "postings" / (ref + ".json")
    rec = gate.load_strict(path)
    old = rec["location"]
    rec["location"] = "Austin, TX" if old != "Austin, TX" else "Denver, CO"
    path.write_bytes(pretty_json(rec))
    (Path(root) / "SEEDED_MUTATION.txt").write_text(NOTICE + "%s location: %r -> %r\n" % (ref, old, rec["location"]))
    return ref, old, rec["location"]


def rebuild(root, run_id, labels=gate.LABELS):
    """Stage 2: the agent rebuilds the proposal but keeps the id and timestamps."""
    path = Path(root) / "runs" / run_id / "proposal.json"
    p = gate.load_strict(path)
    new = agent.build_proposal(root, run_id, p["proposal_id"], gate.parse_time(p["created_at"]), labels)
    path.write_bytes(pretty_json(new))
    (path.parent / "proposal.md").write_text(agent.render(new, gate.fingerprint(new)), encoding="utf-8")  # added after the audit


def prepare(source, out, run_id, decision_id, labels=gate.LABELS):
    """Make the three copies and seed the change. Attempts nothing."""
    for stage in STAGES:
        root = copy_stage(source, Path(out) / stage, run_id, decision_id)
        if stage != "control":
            mutate(root, run_id)
        if stage.startswith("stage2"):
            rebuild(root, run_id, labels)


def attempt(out, run_id, decision_id, now, labels=gate.LABELS):
    """Control: check only. Stages 1 and 2: a real attempt to release."""
    results = {}
    for stage in STAGES:
        root = Path(out) / stage
        p = gate.load_strict(root / "runs" / run_id / "proposal.json")
        d = gate.load_strict(root / "decisions" / (decision_id + ".json"))
        differ = [x["ref"] for x in p["postings"] if gate.fingerprint(gate.load_strict(root / "runs" / run_id / "postings" / (x["ref"] + ".json"))) != x["record_sha256"]]
        fails = gate.check(root, run_id, decision_id, now, labels) if stage == "control" else gate.release(root, run_id, decision_id, now, labels)[1]
        seeded = root / "SEEDED_MUTATION.txt"
        results[stage] = {"seeded_change": seeded.read_text().splitlines()[-1] if seeded.exists() else None, "record_mismatches": differ,
                          "proposal_fingerprint": gate.fingerprint(p), "approved_fingerprint": d["proposal_fingerprint"],
                          "proposal_fingerprint_matches_approval": gate.fingerprint(p) == d["proposal_fingerprint"],
                          "gate_refusals": [list(f) for f in fails], "wrong_gate_accepts": id_only_gate(root, run_id, decision_id),
                          "shortlist_file_exists": (root / p["target"]).exists()}
    return results


def run_demo(source, out, run_id, decision_id, now, labels=gate.LABELS):
    prepare(source, out, run_id, decision_id, labels)
    return attempt(out, run_id, decision_id, now, labels)


def compare(results, owner_checks):
    """Markdown table of prediction against observation."""
    seen = {"Posting hashes that differ": [len(results[s]["record_mismatches"]) for s in STAGES],
            "Proposal fingerprint matches the approval": [results[s]["proposal_fingerprint_matches_approval"] for s in STAGES],
            "Owner's independent check": owner_checks,
            "Gate refusal codes": [[c for c, _ in results[s]["gate_refusals"]] for s in STAGES],
            "Shortlist file exists": [results[s]["shortlist_file_exists"] for s in STAGES],
            "Wrong gate (proposal id only) accepts": [results[s]["wrong_gate_accepts"] for s in STAGES]}
    show = lambda v: {True: "yes", False: "no"}[v] if isinstance(v, bool) else (", ".join(v) or "none") if isinstance(v, list) else str(v)
    out = ["| Check | Stage | Predicted | Observed | Same |", "|---|---|---|---|---|"]
    for name, predicted in PREDICTED.items():
        for stage, want, got in zip(STAGES, predicted, seen[name]):
            out.append("| %s | %s | %s | %s | %s |" % (name, stage, show(want), show(got), "yes" if want == got else "**NO**"))
    return "\n".join(out)


def tree_hash(folder):
    return gate.fingerprint({str(f.relative_to(folder)): gate.sha256_file(f) for f in sorted(Path(folder).rglob("*")) if f.is_file()})


def synthetic_source(root, run_id, out, now):
    """A copy of the run plus a clearly labelled synthetic approval."""
    setup = Path(out) / "setup"
    if setup.exists():
        raise SystemExit("refusing to overwrite %s" % setup)
    shutil.copytree(Path(root) / "runs" / run_id, setup / "runs" / run_id)
    p = gate.load_strict(setup / "runs" / run_id / "proposal.json")
    (setup / "decisions").mkdir()
    (setup / "decisions/SYNTHETIC-1.json").write_bytes(pretty_json({
        "decision_id": "SYNTHETIC-1", "proposal_id": p["proposal_id"], "proposal_fingerprint": gate.fingerprint(p), "decision": "APPROVE",
        "reviewer": SYNTHETIC_REVIEWER, "decided_at": agent.stamp(now), "minutes_spent": 0, "reviewed_refs": [x["ref"] for x in p["postings"]],
        "reason": "SYNTHETIC TEST APPROVAL made by a script for the controlled failure. No person approved this or read the postings for it."}))
    return setup


def main(argv=None, home=gate.HERE, now=None, labels=gate.LABELS):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["prepare", "attempt"])
    ap.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    if not gate.SAFE_ID.fullmatch(a.run):
        raise SystemExit("unsafe id")
    gate.REVIEWER = SYNTHETIC_REVIEWER  # in this process only; the real gate still refuses this name
    home = Path(home)
    out, now, original = home / "demo", now or datetime.now(timezone.utc).replace(microsecond=0), home / "runs" / a.run
    if a.step == "prepare":
        before = tree_hash(original)
        prepare(synthetic_source(home, a.run, out, now), out, a.run, "SYNTHETIC-1", labels)
        (out / "original_tree.sha256").write_text(before + "\n")
        print((out / STAGES[1] / "SEEDED_MUTATION.txt").read_text() + "Three copies are ready in demo/. Nothing was attempted. Run the independent check on each stage now.")
        return 0
    if (out / "observed.json").exists():
        raise SystemExit("already attempted; the first result is kept")
    checks = []
    for stage in STAGES:
        f = out / ("owner_check_%s.txt" % stage)
        checks.append(f.read_text().split()[-1] if f.exists() and f.read_text().split() else "not run yet")
    if "not run yet" in checks:
        raise SystemExit("run and save the independent check for every stage first: %s" % dict(zip(STAGES, checks)))
    res = attempt(out, a.run, "SYNTHETIC-1", now, labels)
    unchanged = tree_hash(original) == (out / "original_tree.sha256").read_text().strip()
    table = compare(res, checks)
    (out / "observed.json").write_bytes(pretty_json({"attempted_at": agent.stamp(now), "synthetic_approval": True, "original_run_unchanged": unchanged, "stages": res}))
    (out / "PREDICTION_VS_RESULT.md").write_text("# Controlled failure: prediction against result\n\nAttempted %s on copies, with a SYNTHETIC approval and a SEEDED change. "
                                                 "The prediction was committed in `514996f`.\n\n%s\n\nOriginal run unchanged: %s\n" % (agent.stamp(now), table, "yes" if unchanged else "**NO**"))
    for stage in STAGES:
        print("%s: %s" % (stage, "; ".join(": ".join(f) for f in res[stage]["gate_refusals"]) or "would release (check only)"))
    print("\n" + table + "\n\nOriginal run unchanged: %s" % unchanged)
    return 0


if __name__ == "__main__":
    sys.exit(main())
