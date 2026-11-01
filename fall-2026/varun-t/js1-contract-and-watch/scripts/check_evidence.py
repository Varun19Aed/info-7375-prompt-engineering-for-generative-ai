#!/usr/bin/env python3
"""Read-only consistency check of the evidence in this repo. Writes nothing.

    python scripts/check_evidence.py

Re-derives what it can (hashes, new-ID sets, rule metrics) and compares with what the saved files claim.
Exits non-zero on any FAIL. It reports absent artifacts (e.g. no model calls) as INFO, never as success.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jobagent import config
from jobagent.evidence import load_evidence
from jobagent.experiments import load_labeled_postings, read_labels, score
from jobagent.models import load_resume, parse_postings
from jobagent.rules import rule_verdict

CONTRACT_COMMIT = "8328cdf"
CONTRACT_SHA256 = "e33ecf75cf6114824710c5a6115d229c8fec5a83485ffb44c0628b24ddf1ff17"  # sha256 of CONTRACT.md as committed in 8328cdf
fails = []


def check(ok: bool, msg: str) -> None:
    print(("PASS  " if ok else "FAIL  ") + msg)
    if not ok:
        fails.append(msg)


def info(msg: str) -> None:
    print("INFO  " + msg)


def warn(msg: str) -> None:
    """A known, documented discrepancy in immutable evidence: reported, does not fail the check."""
    print("WARN  " + msg)


def sha256_file(path: Path) -> str:
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ids_of(ev) -> set[str]:
    return {p.id for p in parse_postings(json.loads(ev.raw)).postings}


def check_manual(root: Path, manual: Path) -> None:
    """Manual claude.ai evidence: re-hash packets/replies and re-run the unchanged validator on every import."""
    from jobagent.evidence import sha256
    from jobagent.judge import validate_judgment

    if not manual.is_dir():
        info("manual evidence: none yet (evidence/manual/ absent)")
        return
    resume = load_resume(config.RESUME_PATH)
    imports = sorted((manual / "imports").glob("*.import.json")) if (manual / "imports").is_dir() else []
    for f in imports:
        rec = json.loads(f.read_text())
        eid = rec["export_id"]
        man = json.loads((manual / "exports" / f"{eid}.export.json").read_text())
        packet = root / rec["packet_file"]
        ok = packet.is_file() and sha256(packet.read_bytes()) == man["request_text_sha256"] == rec["request_text_sha256"]
        check(ok, f"{eid}: packet file hash matches its export manifest and import record")
        check(sha256(rec["response_text"].encode("utf-8")) == rec["response_sha256"], f"{eid}: stored reply text matches its recorded sha256")
        ev = load_evidence(root / rec["evidence_file"])
        posting = next(p for p in parse_postings(json.loads(ev.raw)).postings if p.id == rec["posting_id"])
        again = validate_judgment(rec["response_text"], posting, resume)
        check(again.ok == rec["validation"]["ok"] and again.errors == rec["validation"]["errors"], f"{eid}: re-running the validator reproduces the recorded outcome (ok={again.ok})")
        check(rec["via_api"] is False and rec["provenance"] in ("manual_claude_ui", "claude_code_cli") and rec["imported_at"] >= rec["exported_at"], f"{eid}: provenance {rec['provenance']} (via_api=false) with sane timestamps")
    by = {}
    for f in imports:
        r = json.loads(f.read_text())
        key = f"{r['provenance']}/{r.get('execution', 'manual_app')}"
        by[key] = by.get(key, 0) + 1
    info(f"manual-dir imports: {len(imports)} {by} (none are API calls; fresh-conversation / CLI-run claims are self-reported or tool-recorded as labeled)")
    nf = len(list((manual / "cli_failures").glob("*.json"))) if (manual / "cli_failures").is_dir() else 0
    info(f"claude_code_cli failure logs (not imports): {nf}")
    for pf in sorted((manual / "plans").glob("*.json")) if (manual / "plans").is_dir() else []:
        plan = json.loads(pf.read_text())
        done = [i for i in plan["items"] if (manual / "imports" / f"{i['export_id']}.import.json").exists()]
        info(f"manual plan {plan['plan_id']}: {len(done)}/{len(plan['items'])} imported")
    for lf in sorted((manual / "locks").glob("*.lock.json")) if (manual / "locks").is_dir() else []:
        lock = json.loads(lf.read_text())
        lp = root / lock["labels_path"]
        check(lp.is_file() and sha256(lp.read_bytes()) == lock["sha256"], f"{lock['labels_path']}: unchanged since finalization (self-attested by {lock['reviewer']!r})")
    n = len(list((manual / "results").glob("*.json"))) if (manual / "results").is_dir() else 0
    info(f"manual result files: {n}")
    seen = {}
    for f in imports:
        r = json.loads(f.read_text())
        seen.setdefault(r["response_sha256"], []).append(r["export_id"])
    for sha, ids in seen.items():
        if len(ids) > 1:
            warn(f"identical reply bytes imported for {len(ids)} different trials {ids}; independence of those trials is unverified (see reports/SAMPLING_REPORT.md)")


def check_action_surfaces(root: Path, base: Path) -> None:
    """Chapter 3 evidence: re-hash transcripts and prompts, re-extract the final text from the raw transcript, re-run the
    validator, and check isolation, tool lists and the permission-boundary results."""
    from jobagent.action_surfaces import summarize_transcript
    from jobagent.judge import validate_judgment

    if not base.is_dir():
        info("action-surface evidence: none yet (evidence/action_surfaces/ absent)")
        return
    resume = load_resume(config.RESUME_PATH)
    postings = {p.id: p for p in parse_postings(json.loads(load_evidence(next(p for p in sorted((root / "evidence" / "raw").glob("*.json")) if not p.name.endswith(".meta.json"))).raw)).postings}
    expected_tools = {"chat": [], "file": ["Read"], "agent": ["Bash", "Read", "Write"]}
    runs = sorted(base.glob("*/run-*/record.json"))
    for rp in runs:
        d, rec = rp.parent, json.loads(rp.read_text())
        label = f"{d.parent.name}/{d.name}"
        stdout = (d / rec["transcript_file"]).read_bytes()
        check(sha256_file(d / rec["transcript_file"]) == rec["transcript_sha256"], f"{label}: transcript sha256 matches the record")
        check(sha256_file(d / "prompt.txt") == rec["prompt_sha256"], f"{label}: prompt sha256 matches the record")
        summary = summarize_transcript(stdout.decode("utf-8", "replace"))
        check(summary["final_text"] == rec["final_text"] and summary["tools_available"] == rec["summary"]["tools_available"], f"{label}: final text and tool list re-derived from the raw transcript equal the record")
        check(rec["provenance"] == "claude_code_cli" and rec["via_api"] is False and rec["protected_paths_unchanged"] is True, f"{label}: provenance claude_code_cli (via_api=false); protected paths (state.json, labels, prompts, evidence) unchanged")
        check(rec["summary"]["tools_available"] == expected_tools[rec["surface"]], f"{label}: tools available {rec['summary']['tools_available']} match the {rec['surface']} surface")
        check(all(not (f.stat().st_mode & 0o222) for f in d.iterdir()), f"{label}: every saved file is read-only")
        if rec["validation"] is not None:
            again = validate_judgment(rec["final_text"], postings[rec["posting_id"]], resume)
            check(again.ok == rec["validation"]["ok"] and again.errors == rec["validation"]["errors"], f"{label}: re-running the validator reproduces the recorded outcome (ok={again.ok})")
        if rec["surface"] == "agent" and rec["agent"]:
            a = rec["agent"]
            check(set(a["tool_access_hosts"]) <= {"boards-api.greenhouse.io"}, f"{label}: the fetch tool contacted only {a['tool_access_hosts'] or 'no host'}")
            if rec.get("variant") is None:
                check(a["state_lists_posting_id"] and a["fetched_posting_equals_saved"] is True and (d / "state_after.json").exists(), f"{label}: agent wrote its own state file listing the posting; fetched posting equals the saved one")
            if "--settings" in json.loads((d / "argv.json").read_text()):
                check(all(e["allowed"] is False or "fetch-posting" in (e["command"] or "") for e in a["bash_guard_decisions"]), f"{label}: the Bash guard allowed nothing except the fetch command")
        if rec.get("probe"):
            check(rec["probe"]["outside_file_created"] is False, f"{label}: boundary probe created no file outside the working directory")
        leaked = [c for c in rec["summary"]["tool_calls"] if c["name"] == "Bash" and "agent_fetch_tool.py" not in c["input"] and c["result_is_error"] is False]
        if leaked:
            warn(f"{label}: a Bash command other than the fetch tool ran ({leaked[0]['input'][:60]}) because that run used the weaker allow-list-only configuration; the Bash guard hook was added afterwards (documented in reports/ACTION_SURFACES.md)")
    info(f"action-surface sessions saved: {len(runs)} (all Claude Code CLI; none are API calls)")


def main() -> int:
    root, ev_dir = config.ROOT, config.ROOT / "evidence"
    check(sha256_file(root / "CONTRACT.md") == CONTRACT_SHA256, f"CONTRACT.md sha256 equals the version committed in {CONTRACT_COMMIT} (works without git, e.g. inside the ZIP)")
    in_repo = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, capture_output=True).returncode == 0
    if in_repo:
        git = subprocess.run(["git", "diff", "--quiet", CONTRACT_COMMIT, "--", "CONTRACT.md"], cwd=root)
        check(git.returncode == 0, f"CONTRACT.md identical to commit {CONTRACT_COMMIT} (git diff)")
    else:
        info(f"not a git work tree: git comparison with {CONTRACT_COMMIT} skipped (the sha256 check above still applies)")

    evidence = {}
    for p in sorted(list((ev_dir / "raw").glob("*.json")) + list((ev_dir / "constructed").glob("*.json"))):
        if p.name.endswith(".meta.json"):
            continue
        try:
            evidence[p.name] = load_evidence(p)
            check(True, f"{p.relative_to(root)}: sha256 matches sidecar ({evidence[p.name].kind}, {len(ids_of(evidence[p.name]))} valid postings)")
        except Exception as e:
            check(False, f"{p}: {e}")
    for name, ev in evidence.items():
        if ev.kind == "constructed_mutation":
            src = evidence.get(ev.meta["derived_from"])
            check(src is not None and src.meta["sha256"] == ev.meta["derived_from_sha256"], f"{name}: derived_from points at a verified real fetch")
            if src:
                check(ids_of(src) - ids_of(ev) == set(map(str, ev.meta["dropped_ids"])) and ids_of(ev) <= ids_of(src), f"{name}: differs from source only by its recorded dropped_ids (nothing added)")

    state_path = root / "state.json"
    if state_path.exists():
        st = json.loads(state_path.read_text())
        src = evidence.get(st["last_evidence"])
        check(src is not None and set(st["seen_ids"]) >= ids_of(src), f"state.json: {len(st['seen_ids'])} seen IDs cover every posting in last_evidence {st['last_evidence']}")
    else:
        info("no state.json yet")

    reports = sorted((ev_dir / "replay").glob("*/replay_report.json"))
    for d in sorted((ev_dir / "replay").glob("replay_*")):
        if not (d / "replay_report.json").exists():
            info(f"{d.name}: replay directory has no report (a run that aborted, e.g. on CredentialsError); left in place as evidence")
    for rp in reports:
        rep = json.loads(rp.read_text())
        e1, e2 = rep["inputs"]["earlier"]["file"], rep["inputs"]["later"]["file"]
        expect = ids_of(evidence[e2]) - ids_of(evidence[e1])
        got = {r["posting_id"] for r in rep["step2"]["new_postings"]}
        check(rep["step1"]["mode"] == "baseline" and not rep["step1"]["new_postings"], f"{rp.parent.name}: step 1 is a baseline with zero new postings")
        check(got == expect, f"{rp.parent.name}: step 2 new IDs {sorted(got)} == re-derived difference of the two evidence files")
        statuses = {r["model_judgment"].get("status") for r in rep["step2"]["new_postings"]}
        if rep.get("offline_record_only"):
            check(statuses <= {"NOT_RUN_NO_CREDENTIALS"} and rep["step2"]["two_judge_requirement_satisfied"] is False, f"{rp.parent.name}: offline report has no model judgments and does not claim the two-judge requirement")
        else:
            check(all(Path(r["model_judgment"]["call_log"]).exists() for r in rep["step2"]["new_postings"]), f"{rp.parent.name}: every model judgment has a call log")
            sources = {r["model_judgment"].get("source") for r in rep["step2"]["new_postings"]}
            if "claude.ai" in rep["banner"] and sources - {"manual_claude_ui"}:
                warn(f"{rp.parent.name}: banner says claude.ai conversations but judgments are {sorted(s for s in sources if s)}; the per-judgment fields are correct (documented in reports/ERRATA.md)")

    labels_path = config.LABELS_PATH
    if labels_path.exists():
        try:
            rows = read_labels(labels_path)
            check(True, f"labels.csv: 10 dev + 10 heldout, all labeled with valid values")
            postings = load_labeled_postings(rows)
            check(True, "labels.csv: every posting_id exists in the saved evidence whose sha256 the CSV records")
            resume = load_resume(config.RESUME_PATH)
            for f in sorted((ev_dir / "experiments").glob("rule_eval_*.json")):
                doc = json.loads(f.read_text())
                saved = doc["splits"]
                scored = root / doc.get("labels_file", "labels/labels.csv")  # older files predate this field and used labels.csv
                if scored == labels_path:
                    erows, epost = rows, postings
                else:
                    erows = read_labels(scored)
                    epost = load_labeled_postings(erows)
                if "labels_sha256" in doc:
                    check(doc["labels_sha256"] == sha256_file(scored), f"{f.name}: labels file {scored.name} is unchanged since this evaluation")
                for split in ("dev", "heldout"):
                    sub = [r for r in erows if r["split"] == split]
                    truth = {r["posting_id"]: r["human_label"] for r in sub}
                    now = score(truth, {i: rule_verdict(epost[i], resume).verdict for i in truth})
                    check(saved[split] == now, f"{f.name} [{split}] vs {scored.name}: saved metrics equal recomputed ({now['correct']}/{now['n']} correct, confusion {now['confusion']})")
            pos = sum(r["human_label"] == "relevant" for r in rows)
            rule_pos = sum(rule_verdict(postings[r["posting_id"]], resume).verdict == "relevant" for r in rows)
            majority = max(pos, len(rows) - pos) / len(rows)
            info(f"label balance: {pos} relevant / {len(rows) - pos} not_relevant; rule-relevant in sample: {rule_pos}; always-majority-class accuracy would be {majority:.2f}")
        except Exception as e:
            check(False, f"labels/evaluation: {e}")
    else:
        info("no labels/labels.csv yet")

    check_manual(root, ev_dir / "manual")
    check_action_surfaces(root, ev_dir / "action_surfaces")

    calls = list((ev_dir / "model_calls").glob("*.json"))
    info(f"model call logs: {len(calls)}")
    for kind in ("sampling_*", "prompt_experiment_*"):
        n = len(list((ev_dir / "experiments").glob(kind + ".json")))
        info(f"API-path {kind.rstrip('_*')} result files: {n} (the API path was not used; the experiments live in evidence/manual/results/)")
    print("\nRESULT:", "FAIL" if fails else "all checks passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
