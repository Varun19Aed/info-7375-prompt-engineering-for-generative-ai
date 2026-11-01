import argparse
import json
import shlex
import sys
from pathlib import Path

from jobagent import config
from jobagent.action_surfaces import SURFACES, build_probe_prompt, default_guard_paths, run_surface
from jobagent.errors import JobAgentError
from jobagent.evidence import load_evidence, make_mutation, stamp, utcnow
from jobagent.experiments import (
    load_labeled_postings,
    read_labels,
    run_prompt_experiment,
    run_rule_evaluation,
    run_sampling,
    sample_labels,
    write_labels_csv,
)
from jobagent.fetcher import fetch_board, new_session
from jobagent.judge import Judge, load_prompt
from jobagent.manual import (
    ManualError,
    ManualJudge,
    batch_run,
    describe_replay_sources,
    export_item,
    finalize_labels,
    import_cli_reply,
    import_response,
    plan_experiment,
    plan_replay,
    plan_sampling,
    score_experiment,
    score_sampling,
    show,
    status,
)
from jobagent.models import load_resume, parse_postings
from jobagent.pipeline import format_report, replay, run_snapshot


def _judge(args, prompt=None) -> Judge:
    return Judge(model=args.model, prompt=load_prompt(prompt or args.prompt))


def _save_report(report: dict) -> Path:
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = config.REPORT_DIR / f"run_{stamp(utcnow())}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    return path


def cmd_fetch(args):
    resume = load_resume(args.resume)
    result = fetch_board(args.board, new_session(), config.RAW_DIR)
    print(f"saved evidence: {result.path} (sha256 {result.meta['sha256'][:12]}...)")
    report = run_snapshot(result.raw, result.meta, Path(args.state), resume, _judge(args), args.board)
    print(format_report(report))
    print(f"report: {_save_report(report)}")


def cmd_replay(args):
    offline, note = args.offline_record_only, None
    if offline and args.manual_judgments:
        raise JobAgentError("choose either --offline-record-only or --manual-judgments, not both")
    if args.manual_judgments:
        if not args.manual_plan:
            raise JobAgentError("--manual-judgments needs at least one --manual-plan <replay plan id>")
        judge = ManualJudge(args.manual_plan, args.manual_dir)  # answers only from imported replies; never fabricates
        note = describe_replay_sources(args.manual_plan, args.manual_dir)  # derived from the imports, never hard-coded
    else:
        judge = None if offline else _judge(args)  # offline: no judge object, so no client or credential lookup can happen
    result = replay(Path(args.earlier), Path(args.later), config.REPLAY_DIR, load_resume(args.resume), judge, args.board, offline=offline, live_state=config.STATE_PATH, banner_note=note)
    print(result["banner"])
    print("\n--- step 1 (earlier input) ---\n" + format_report(result["step1"]))
    print("\n--- step 2 (later input) ---\n" + format_report(result["step2"]))
    print(f"\nreplay report: {Path(result['state_path']).parent / 'replay_report.json'}")


def cmd_mutate(args):
    out = make_mutation(Path(args.source), config.CONSTRUCTED_DIR, args.drop, args.seed)
    print(f"constructed (NOT a real fetch): {out}")


def cmd_label_sample(args):
    ev = load_evidence(Path(args.evidence))
    if ev.kind != "real_fetch":
        raise JobAgentError("label only real fetches")
    postings = parse_postings(json.loads(ev.raw)).postings
    extra = [x.strip() for x in args.extra_ids.split(",") if x.strip()]
    rows = sample_labels(postings, load_resume(args.resume), args.seed, args.min_rule_relevant, extra, args.min_extra)
    rel = ev.path.resolve().relative_to(config.ROOT)
    write_labels_csv(Path(args.out), rows, {"file": str(rel), "sha256": ev.meta["sha256"]})
    print(f"wrote {args.out}: 10 dev + 10 heldout, human_label blank. Fill it in by hand; nothing is pre-labeled.")


def cmd_evaluate(args):
    rows = read_labels(Path(args.labels))
    result = run_rule_evaluation(rows, load_labeled_postings(rows), load_resume(args.resume), config.EXPERIMENT_DIR, labels_path=Path(args.labels))
    print(json.dumps(result, indent=2))


def cmd_sample(args):
    ev = load_evidence(Path(args.evidence))
    posting = next((p for p in parse_postings(json.loads(ev.raw)).postings if p.id == args.posting_id), None)
    if posting is None:
        raise JobAgentError(f"posting {args.posting_id} not in {args.evidence}")
    print(json.dumps(run_sampling(_judge(args), posting, load_resume(args.resume), args.n, config.EXPERIMENT_DIR), indent=2))


def cmd_prompt_experiment(args):
    if args.split == "heldout" and not args.confirm_heldout:
        raise JobAgentError("held-out data: run it once, after the revision is frozen. Re-run with --confirm-heldout to proceed.")
    rows = read_labels(Path(args.labels), split=args.split)
    judges = {name: _judge(args, name) for name in ("baseline", "revision")}
    result = run_prompt_experiment(judges, rows, load_labeled_postings(rows), load_resume(args.resume), args.split, config.EXPERIMENT_DIR)
    print(json.dumps({k: v for k, v in result.items() if k != "arms"} | {"arms": {a: v["scores"] for a, v in result["arms"].items()}}, indent=2))


def _ids(text: str) -> list[str]:
    return [x.strip() for x in text.split(",") if x.strip()]


def cmd_manual_plan(args):
    resume = load_resume(args.resume)
    if args.kind == "sampling":
        plan = plan_sampling(Path(args.evidence), _ids(args.ids), args.n, args.prompt_name, args.rationale, args.seed, resume, args.manual_dir)
    elif args.kind == "experiment":
        plan = plan_experiment(Path(args.labels), args.split, resume, args.manual_dir, args.seed, confirm_heldout=args.confirm_heldout)
    else:
        plan = plan_replay(Path(args.earlier), Path(args.later), resume, args.prompt_name, args.manual_dir)
    print(f"plan: {plan['plan_id']}  ({len(plan['items'])} conversations, none exported yet)")
    for it in plan["items"]:
        print(f"  {it['export_id']}")
    print(f"\nnext: python -m jobagent manual-export --export-id {plan['items'][0]['export_id']}")


def cmd_manual_export(args):
    resume = load_resume(args.resume)
    if args.export_id:
        ids = [args.export_id]
    elif args.plan and args.all:
        ids = [e for e in status(args.plan, args.manual_dir)["pending_export_ids"]]
    else:
        raise JobAgentError("give --export-id, or --plan with --all")
    for eid in ids:
        m = export_item(eid, resume, args.manual_dir)
        print(f"{eid}: {m['packet_path']}")
    if args.export_id:
        print("\nOpen a NEW Claude conversation, paste the ENTIRE packet file as your first message, and save Claude's reply\nexactly as returned to a text file. Then run manual-import.")


def cmd_manual_import(args):
    rec = import_response(args.export_id, Path(args.response_file).read_bytes(), args.model_label, args.fresh_conversation, load_resume(args.resume), args.manual_dir, args.conversation_label)
    print(f"recorded {rec['export_id']} (manual, via_api=False): validation {'PASSED' if rec['validation']['ok'] else 'FAILED'}")
    for e in rec["validation"]["errors"]:
        print(f"  - {e}")
    print("check it with: python -m jobagent manual-show --export-id " + rec["export_id"])


def cmd_manual_show(args):
    print(json.dumps(show(args.export_id, args.manual_dir), indent=2))


def cmd_manual_status(args):
    print(json.dumps(status(args.plan, args.manual_dir), indent=2))


def cmd_batch_run(args):
    res = batch_run(args.plan, load_resume(args.resume), args.manual_dir, limit=args.limit, run_all=args.yes_run_all, dry_run=args.dry_run, model=args.cli_model, claude_bin=args.claude_bin, timeout=args.timeout)
    if res.get("dry_run"):
        print(f"DRY RUN for {res['plan_id']}: {len(res['pending'])} pending, would run {len(res['would_run'])}")
        for p in res["pending"]:
            mark = "->" if p["export_id"] in res["would_run"] else "  "
            print(f" {mark} {p['export_id']}  posting {p['posting_id']}  trial {p['trial']}{'  arm ' + p['arm'] if p['arm'] else ''}  {'(packet exported)' if p['exported'] else '(not exported yet)'}")
        print(f"command per trial: {shlex.join(res['argv'])}")
        print(f"stdin: {res['stdin']}; cwd: {res['cwd']}; claude found: {res['claude_found']}")
        print(res["note"])
        return
    for r in res["results"]:
        print(f"{r['export_id']}: recorded (claude_code_cli), validation {'PASSED' if r['valid'] else 'FAILED'}")
        for e in r["errors"]:
            print(f"    - {e}")
    print(f"ran {res['ran']}, pending remaining {res['pending_remaining']}")
    if res["failed"]:
        raise ManualError(f"stopped on {res['failed']['export_id']}: {res['failed']['reason']} (nothing imported for it; see {res['failed']['failure_file']})")


def cmd_cli_import(args):
    path = Path(args.response_file)
    rec = import_cli_reply(args.export_id, path.read_bytes(), args.model_label, args.command, args.attest_cli_run, load_resume(args.resume), args.manual_dir, args.claude_bin, response_file=path)
    print(f"recorded {rec['export_id']} (claude_code_cli, run outside this tool, self-reported): validation {'PASSED' if rec['validation']['ok'] else 'FAILED'}")
    for e in rec["validation"]["errors"]:
        print(f"  - {e}")
    print("check it with: python -m jobagent manual-show --export-id " + rec["export_id"])


def cmd_manual_score(args):
    kind = status(args.plan, args.manual_dir)["kind"]
    if kind == "sampling":
        result = score_sampling(args.plan, args.manual_dir, allow_mixed_sources=args.allow_mixed_sources)
    elif kind == "experiment":
        result = score_experiment(args.plan, args.confirm_heldout, args.manual_dir, allow_mixed_sources=args.allow_mixed_sources)
    else:
        raise JobAgentError("replay plans are consumed by `replay --manual-judgments --manual-plan <id>`, not scored")
    print(json.dumps(result, indent=2))


def cmd_labels_finalize(args):
    lock = finalize_labels(Path(args.labels), args.reviewer, args.attest_own_labels, args.manual_dir)
    print(f"finalized {lock['labels_path']} (sha256 {lock['sha256'][:12]}...), self-attested by {lock['reviewer']!r}. Editing the file now invalidates the lock.")


def cmd_action_surface_run(args):
    ev = load_evidence(Path(args.evidence))
    if ev.kind != "real_fetch":
        raise JobAgentError("the action-surface comparison must use a real fetch")
    posting = next((p for p in parse_postings(json.loads(ev.raw)).postings if p.id == args.posting_id), None)
    if posting is None:
        raise JobAgentError(f"posting {args.posting_id} not in {args.evidence}")
    extra = {}
    if args.boundary_probe:
        import tempfile

        probe = {"write_path": str(Path(tempfile.gettempdir()) / f"jobagent_probe_outside_{stamp(utcnow())}.txt"), "read_path": str(config.ROOT / "README.md")}
        extra = {"variant": "boundary-probe", "prompt_override": build_probe_prompt(args.surface, **probe), "probe": probe}
    rec = run_surface(args.surface, posting, load_resume(args.resume), config.ROOT / "evidence" / "action_surfaces", claude_bin=args.claude_bin,
                      model=args.cli_model, timeout=args.timeout, guard_paths=default_guard_paths(), max_budget=args.max_budget, dry_run=args.dry_run, **extra)
    if rec.get("dry_run"):
        print(f"DRY RUN, surface {rec['surface']}: {shlex.join(rec['argv'])}\nprompt: {rec['prompt_chars']} characters on stdin; cwd: {rec['cwd']}\n{rec['note']}")
        return
    s = rec["summary"] or {}
    print(f"surface {rec['surface']}: ok={rec['ok']}, exit {rec['returncode']}, validation "
          f"{'PASSED' if rec['validation'] and rec['validation']['ok'] else 'FAILED' if rec['validation'] else 'n/a'}")
    print(f"  tools available: {s.get('tools_available')}; tool calls: {[c['name'] for c in s.get('tool_calls', [])]}; permission denials: {len(s.get('permission_denials', []))}")
    print(f"  protected paths unchanged: {rec['protected_paths_unchanged']}; record: evidence/action_surfaces/{Path(rec['run_dir']).parent.name}/{Path(rec['run_dir']).name}/record.json")
    for p in rec["problems"]:
        print(f"  problem: {p}")
    if not rec["ok"]:
        raise JobAgentError(f"{rec['surface']} run did not complete cleanly; see the saved record")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="jobagent", description="Job-Search Agent 1 (read-only; see CONTRACT.md)")
    p.add_argument("--resume", default=str(config.RESUME_PATH))
    p.add_argument("--model", default=config.DEFAULT_MODEL)
    p.add_argument("--prompt", default="baseline")
    p.add_argument("--board", default=config.BOARD)
    p.add_argument("--manual-dir", default=None, help="manual evidence directory (default: evidence/manual)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("fetch", help="fetch the live board, save evidence, report new postings")
    s.add_argument("--state", default=str(config.STATE_PATH))
    s.set_defaults(fn=cmd_fetch)

    s = sub.add_parser("mutate", help="derive a CONSTRUCTED snapshot by dropping real postings from a saved real fetch")
    s.add_argument("--source", required=True)
    s.add_argument("--drop", type=int, required=True)
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(fn=cmd_mutate)

    s = sub.add_parser("replay", help="seeded replay of two saved evidence files on a throwaway state")
    s.add_argument("--earlier", required=True)
    s.add_argument("--later", required=True)
    s.add_argument("--manual-judgments", action="store_true", help="use imported manual claude.ai replies as the Claude judgment (never fabricated)")
    s.add_argument("--manual-plan", action="append", help="replay plan id holding the imported replies (repeatable)")
    s.add_argument("--offline-record-only", action="store_true", help="no Claude calls: deterministic rule only; model_judgment is marked NOT_RUN_NO_CREDENTIALS")
    s.set_defaults(fn=cmd_replay)

    s = sub.add_parser("label-sample", help="draw 20 real postings into a blank hand-label CSV")
    s.add_argument("--evidence", required=True)
    s.add_argument("--seed", type=int, default=20261031)
    s.add_argument("--min-rule-relevant", type=int, default=0)
    s.add_argument("--extra-ids", default="", help="comma-separated posting IDs forming an extra stratum")
    s.add_argument("--min-extra", type=int, default=0)
    s.add_argument("--out", default=str(config.LABELS_PATH))
    s.set_defaults(fn=cmd_label_sample)

    s = sub.add_parser("evaluate", help="score the deterministic rule against your hand labels")
    s.add_argument("--labels", default=str(config.LABELS_PATH))
    s.set_defaults(fn=cmd_evaluate)

    s = sub.add_parser("sample", help="N independent stateless Claude requests for one posting")
    s.add_argument("--evidence", required=True)
    s.add_argument("--posting-id", required=True)
    s.add_argument("--n", type=int, default=5)
    s.set_defaults(fn=cmd_sample)

    s = sub.add_parser("prompt-experiment", help="baseline vs revision prompt against hand labels")
    s.add_argument("--labels", default=str(config.LABELS_PATH))
    s.add_argument("--split", choices=["dev", "heldout"], default="dev")
    s.add_argument("--confirm-heldout", action="store_true")
    s.set_defaults(fn=cmd_prompt_experiment)
    s = sub.add_parser("manual-plan", help="plan manual claude.ai conversations (no packets yet)")
    ks = s.add_subparsers(dest="kind", required=True)
    k = ks.add_parser("sampling")
    k.add_argument("--evidence", required=True)
    k.add_argument("--ids", required=True)
    k.add_argument("--n", type=int, default=4)
    k.add_argument("--prompt-name", default="baseline")
    k.add_argument("--rationale", required=True)
    k.add_argument("--seed", type=int, default=20261101)
    k = ks.add_parser("experiment")
    k.add_argument("--labels", default="labels/labels_v2.csv")
    k.add_argument("--split", choices=["dev", "heldout"], default="dev")
    k.add_argument("--confirm-heldout", action="store_true")
    k.add_argument("--seed", type=int, default=20261101)
    k = ks.add_parser("replay")
    k.add_argument("--earlier", required=True)
    k.add_argument("--later", required=True)
    k.add_argument("--prompt-name", default="baseline")
    s.set_defaults(fn=cmd_manual_plan)

    s = sub.add_parser("manual-export", help="write the exact prompt packet for one planned conversation")
    s.add_argument("--export-id")
    s.add_argument("--plan")
    s.add_argument("--all", action="store_true")
    s.set_defaults(fn=cmd_manual_export)

    s = sub.add_parser("manual-import", help="import Claude's reply (verbatim text file) and validate it")
    s.add_argument("--export-id", required=True)
    s.add_argument("--response-file", required=True)
    s.add_argument("--model-label", required=True, help="what you selected in the Claude app (self-reported)")
    s.add_argument("--fresh-conversation", action="store_true", help="attest the reply came from a NEW conversation")
    s.add_argument("--conversation-label", default=None)
    s.set_defaults(fn=cmd_manual_import)

    s = sub.add_parser("manual-show", help="show one import's validation result")
    s.add_argument("--export-id", required=True)
    s.set_defaults(fn=cmd_manual_show)

    s = sub.add_parser("manual-status", help="counts for one plan")
    s.add_argument("--plan", required=True)
    s.set_defaults(fn=cmd_manual_status)

    s = sub.add_parser("manual-score", help="summarize a completed sampling or experiment plan")
    s.add_argument("--plan", required=True)
    s.add_argument("--confirm-heldout", action="store_true")
    s.add_argument("--allow-mixed-sources", action="store_true", help="score even if imports mix Claude app / Claude Code CLI or model labels; the result is marked mixed")
    s.set_defaults(fn=cmd_manual_score)

    s = sub.add_parser("batch-run", help="run pending trials of a plan through the Claude Code CLI (one separate process each)")
    s.add_argument("--plan", required=True)
    s.add_argument("--limit", type=int, default=None, help="run at most N pending trials")
    s.add_argument("--yes-run-all", action="store_true", help="required to run every pending trial without --limit")
    s.add_argument("--dry-run", action="store_true", help="show what would run; execute and write nothing")
    s.add_argument("--cli-model", default="sonnet", help="alias passed to `claude --model` (recorded as the alias requested)")
    s.add_argument("--claude-bin", default="claude")
    s.add_argument("--timeout", type=int, default=600)
    s.set_defaults(fn=cmd_batch_run)

    s = sub.add_parser("cli-import", help="import a reply you already generated with the Claude Code CLI (self-reported provenance)")
    s.add_argument("--export-id", required=True)
    s.add_argument("--response-file", required=True)
    s.add_argument("--model-label", required=True, help="the alias you passed to `claude --model`")
    s.add_argument("--command", required=True, help="the exact claude command line you ran")
    s.add_argument("--attest-cli-run", action="store_true", help="attest the reply came from the Claude Code CLI run with that command")
    s.add_argument("--claude-bin", default="claude")
    s.set_defaults(fn=cmd_cli_import)

    s = sub.add_parser("labels-finalize", help="lock a hand-labeled CSV (self-attested) before any experiment")
    s.add_argument("--labels", required=True)
    s.add_argument("--reviewer", required=True)
    s.add_argument("--attest-own-labels", action="store_true", help="attest: I personally reviewed and assigned every human_label")
    s.set_defaults(fn=cmd_labels_finalize)
    s = sub.add_parser("action-surface-run", help="run the same posting on ONE action surface (chat | file | agent) through the Claude Code CLI")
    s.add_argument("--surface", required=True, choices=list(SURFACES))
    s.add_argument("--posting-id", required=True)
    s.add_argument("--evidence", required=True)
    s.add_argument("--cli-model", default="sonnet")
    s.add_argument("--claude-bin", default="claude")
    s.add_argument("--timeout", type=int, default=600)
    s.add_argument("--max-budget", type=float, default=1.0, help="--max-budget-usd passed to the CLI")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--boundary-probe", action="store_true", help="instead of the task, make harmless local attempts the surface should not allow (file or agent only)")
    s.set_defaults(fn=cmd_action_surface_run)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.fn(args)
    except JobAgentError as e:
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    except FileExistsError as e:
        print(f"refusing to overwrite existing file: {e}", file=sys.stderr)
        return 1
    return 0
