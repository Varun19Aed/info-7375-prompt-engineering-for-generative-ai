"""batch-run / cli-import: Claude Code CLI provenance. A FAKE `claude` executable (synthetic) stands in for the real CLI."""
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from jobagent import config
from jobagent.errors import JobAgentError
from jobagent.manual import (
    ManualError,
    batch_run,
    export_item,
    import_cli_reply,
    plan_sampling,
    score_experiment,
    status,
)
from tests.test_manual import dev_plan, do_import, env, now, reply_for, sampling_plan, make_labels  # noqa: F401  (env is a fixture)

FAKE = '''#!{py}
import json, os, sys
log = os.environ.get("FAKE_CLAUDE_LOG")
if sys.argv[1:] == ["--version"]:
    print("9.9.9 (FAKE Claude Code)")
    sys.exit(0)
data = sys.stdin.buffer.read()
mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
if log:
    with open(log, "a") as f:
        f.write(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd(), "listing": os.listdir("."), "stdin_sha": __import__("hashlib").sha256(data).hexdigest(), "stdin": data.decode()}}) + "\\n")
if mode == "fail":
    sys.stderr.write("boom: simulated failure\\n"); sys.exit(3)
if mode == "empty":
    sys.exit(0)
if mode == "slow":
    __import__("time").sleep(30)
if mode == "garbage":
    sys.stdout.write("This is a good fit."); sys.exit(0)
posting = json.loads(data.decode().split("JOB POSTING (JSON):")[1])
verdict = "relevant" if "Frontend" in posting["title"] else "not_relevant"
sys.stdout.write(json.dumps({{
    "posting_id": posting["id"], "verdict": verdict,
    "resume_evidence": [{{"field": "skills", "value": "React"}}],
    "posting_evidence": [{{"field": "title", "value": posting["title"]}}],
    "justification": "SYNTHETIC: Resume skills lists React; posting title is " + posting["title"] + ".",
}}) + "\\n")
'''


@pytest.fixture
def fake(tmp_path, monkeypatch):
    exe = tmp_path / "bin" / "claude"
    exe.parent.mkdir()
    exe.write_text(FAKE.format(py=sys.executable))
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    log = tmp_path / "fake_claude.log"
    monkeypatch.setenv("FAKE_CLAUDE_LOG", str(log))
    monkeypatch.delenv("FAKE_CLAUDE_MODE", raising=False)
    class Exe(str):  # behaves as the path string, carries the log location
        pass

    handle = Exe(str(exe))
    handle.log = log
    return handle


def calls(fake):
    return [json.loads(l) for l in fake.log.read_text().splitlines()] if fake.log.exists() else []


def run(env, fake, plan, **kw):
    opts = dict(limit=1, run_all=False, dry_run=False, model="sonnet", claude_bin=str(fake), timeout=60)
    opts.update(kw)
    return batch_run(plan["plan_id"], env.resume, env.manual, now=now(), **opts)


def imports_dir(env):
    return env.manual / "imports"


def test_trial_runs_with_exact_argv_packet_on_stdin_and_fresh_empty_cwd(env, fake):
    plan = sampling_plan(env, ids=("4",))
    res = run(env, fake, plan)
    assert res["ran"] == 1
    (c,) = calls(fake)
    assert c["argv"] == ["-p", "--model", "sonnet", "--no-session-persistence", "--output-format", "text", "--tools", ""]
    first = plan["items"][0]["export_id"]
    packet = (env.manual / "packets" / f"{first}.prompt.txt").read_text()
    assert c["stdin"] == packet  # the packet, and only the packet, goes to stdin
    assert c["listing"] == [] and not Path(c["cwd"]).resolve().is_relative_to(env.root.resolve())  # empty temp dir outside the project


def test_cli_import_record_has_truthful_cli_provenance_and_verbatim_reply(env, fake):
    plan = sampling_plan(env, ids=("4",))
    run(env, fake, plan)
    rec = json.loads((imports_dir(env) / f"{plan['items'][0]['export_id']}.import.json").read_text())
    assert rec["provenance"] == "claude_code_cli" and rec["via_api"] is False
    assert rec["execution"] == "run_by_batch_run" and rec["model_label"] == "sonnet" and rec["model_label_kind"] == "claude_code_cli_alias_requested"
    assert "fresh_conversation_attested_by_user" not in rec and "manual_claude_ui" not in json.dumps(rec)
    assert rec["argv"][-2:] == ["--tools", ""] and rec["claude_cli_version"].startswith("9.9.9")
    assert rec["returncode"] == 0 and rec["executed_started_at"] <= rec["executed_finished_at"] <= rec["imported_at"]
    assert rec["session_isolation"] == {"separate_process_per_trial": True, "no_session_persistence_flag": True, "tools_disabled": True, "stdin_only_packet": True, "cwd": "fresh empty temporary directory"}
    assert rec["validation"]["ok"] is True and rec["response_text"].endswith("\n")  # stdout kept byte-for-byte, trailing newline included
    assert len(rec["response_sha256"]) == 64 and rec["stderr_sha256"]


def test_api_key_value_is_never_recorded_only_whether_it_was_set(env, fake, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-TESTSECRET-never-write-me")
    plan = sampling_plan(env, ids=("4",))
    run(env, fake, plan)
    blob = "".join(f.read_text() for f in env.manual.rglob("*.json"))
    assert "TESTSECRET" not in blob
    rec = json.loads(next(imports_dir(env).glob("*.json")).read_text())
    assert rec["anthropic_api_key_env_set"] is True


def test_dry_run_executes_nothing_and_writes_nothing(env, fake):
    plan = sampling_plan(env, ids=("4",))
    before = sorted(p.name for p in env.manual.rglob("*"))
    res = run(env, fake, plan, dry_run=True, limit=None)
    assert res["dry_run"] is True and len(res["pending"]) == 4 and res["argv"][:2] == [str(fake), "-p"]
    assert calls(fake) == [] and sorted(p.name for p in env.manual.rglob("*")) == before


def test_limit_runs_only_that_many_and_skips_existing_imports_untouched(env, fake):
    plan = sampling_plan(env, ids=("4", "8"))
    first = plan["items"][0]["export_id"]
    export_item(first, env.resume, env.manual, now())
    do_import(env, first, reply_for(env.postings[plan["items"][0]["posting_id"]]))
    keep = (imports_dir(env) / f"{first}.import.json").read_bytes()
    res = run(env, fake, plan, limit=2)
    assert res["ran"] == 2 and len(calls(fake)) == 2
    assert first not in [r["export_id"] for r in res["results"]]
    assert (imports_dir(env) / f"{first}.import.json").read_bytes() == keep  # earlier result preserved byte-for-byte
    assert status(plan["plan_id"], env.manual)["imported"] == 3


def test_refuses_to_run_everything_without_explicit_flag(env, fake):
    plan = sampling_plan(env, ids=("4",))
    with pytest.raises(ManualError, match="--yes-run-all"):
        run(env, fake, plan, limit=None)
    assert calls(fake) == [] and not list(imports_dir(env).glob("*")) if imports_dir(env).exists() else True
    assert run(env, fake, plan, limit=None, run_all=True)["ran"] == 4


def test_nonzero_exit_is_a_logged_failure_not_an_import_and_stops_the_batch(env, fake, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "fail")
    plan = sampling_plan(env, ids=("4",))
    res = run(env, fake, plan, limit=3)
    assert res["ran"] == 0 and res["failed"]["export_id"] == plan["items"][0]["export_id"] and len(calls(fake)) == 1  # stopped after first failure
    assert not imports_dir(env).exists() or not list(imports_dir(env).glob("*.json"))
    fail = json.loads(next((env.manual / "cli_failures").glob("*.json")).read_text())
    assert fail["returncode"] == 3 and "simulated failure" in fail["stderr"] and fail["provenance"] == "claude_code_cli"
    assert status(plan["plan_id"], env.manual)["imported"] == 0  # can simply be retried


def test_empty_output_is_a_failure(env, fake, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "empty")
    plan = sampling_plan(env, ids=("4",))
    assert run(env, fake, plan)["failed"]["reason"].startswith("empty")


def test_timeout_is_a_failure(env, fake, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    plan = sampling_plan(env, ids=("4",))
    res = run(env, fake, plan, timeout=1)
    assert "timed out" in res["failed"]["reason"] and not list(imports_dir(env).glob("*")) if imports_dir(env).exists() else True


def test_malformed_reply_with_exit_zero_is_recorded_invalid_not_repaired(env, fake, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "garbage")
    plan = sampling_plan(env, ids=("4",))
    res = run(env, fake, plan)
    rec = json.loads((imports_dir(env) / f"{plan['items'][0]['export_id']}.import.json").read_text())
    assert res["results"][0]["valid"] is False and rec["response_text"] == "This is a good fit." and "invalid_json" in rec["validation"]["errors"][0]


def test_bad_inputs_refused(env, fake, tmp_path):
    plan = sampling_plan(env, ids=("4",))
    with pytest.raises(ManualError, match="not found"):
        run(env, fake, plan, claude_bin=str(tmp_path / "nope"))
    with pytest.raises(ManualError, match="model"):
        run(env, fake, plan, model="sonnet; rm -rf /")
    with pytest.raises(ManualError, match="limit"):
        run(env, fake, plan, limit=0)


def test_cli_evidence_stays_under_manual_dir(env, fake, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CALL_DIR", tmp_path / "model_calls")
    plan = sampling_plan(env, ids=("4",))
    run(env, fake, plan)
    assert not (tmp_path / "model_calls").exists() and not (env.root / "evidence" / "model_calls").exists()


# ---------------------------------------------------------------- importing an already-generated CLI reply
CMD = 'claude -p --model sonnet --no-session-persistence --output-format text --tools ""'


def external(env, fake, plan, idx=0, reply=None, **kw):
    it = plan["items"][idx]
    export_item(it["export_id"], env.resume, env.manual, now())
    f = env.root / "reply.txt"
    f.write_bytes(reply or reply_for(env.postings[it["posting_id"]]))
    opts = dict(model_label="sonnet", command=CMD, attested=True, resume=env.resume, manual_dir=env.manual, claude_bin=str(fake), response_file=f, now=now())
    opts.update(kw)
    return import_cli_reply(it["export_id"], f.read_bytes(), **opts)


def test_cli_import_of_externally_generated_reply_is_labeled_self_reported(env, fake):
    plan = sampling_plan(env, ids=("4",))
    rec = external(env, fake, plan)
    assert rec["provenance"] == "claude_code_cli" and rec["via_api"] is False and rec["execution"] == "external_run_self_reported"
    assert rec["command_self_reported"] == CMD and rec["model_label_self_reported"] is True
    assert rec["command_flags_as_claimed"] == {"print": True, "no_session_persistence": True, "tools_disabled": True, "output_format": "text"}
    assert rec["session_isolation_verified"] is False and rec["executed_at"] is None and "response_file_mtime" in rec
    assert rec["claude_cli_version_at_import_time"].startswith("9.9.9") and "not necessarily" in rec["version_note"]
    assert rec["validation"]["ok"] is True and "fresh_conversation_attested_by_user" not in rec


def test_cli_import_refusals_and_flag_derivation(env, fake):
    plan = sampling_plan(env, ids=("4",))
    with pytest.raises(ManualError, match="attest"):
        external(env, fake, plan, attested=False)
    with pytest.raises(ManualError, match="command"):
        external(env, fake, plan, command="  ")
    with pytest.raises(ManualError, match="model label"):
        external(env, fake, plan, model_label="")
    with pytest.raises(ManualError, match="empty"):
        external(env, fake, plan, reply=b"\n")
    rec = external(env, fake, plan, command="claude -p --model sonnet")  # a weaker claimed command is recorded as such
    assert rec["command_flags_as_claimed"]["no_session_persistence"] is False and rec["command_flags_as_claimed"]["tools_disabled"] is False
    with pytest.raises(ManualError, match="already imported"):
        external(env, fake, plan)


def test_cli_import_without_cli_binary_records_null_version(env, fake, tmp_path):
    plan = sampling_plan(env, ids=("4",))
    rec = external(env, fake, plan, claude_bin=str(tmp_path / "missing"))
    assert rec["claude_cli_version_at_import_time"] is None


# ---------------------------------------------------------------- mixed provenance scoring
def test_scoring_refuses_mixed_provenance_unless_explicitly_allowed_and_then_says_so(env, fake):
    path, plan = dev_plan(env)
    for it in plan["items"][:2]:  # two earlier conversations in the Claude app
        export_item(it["export_id"], env.resume, env.manual, now())
        do_import(env, it["export_id"], reply_for(env.postings[it["posting_id"]], "relevant" if "Frontend" in env.postings[it["posting_id"]].title else "not_relevant"), model="Claude Sonnet")
    run(env, fake, plan, limit=None, run_all=True)  # the remaining 18 through the CLI
    assert status(plan["plan_id"], env.manual)["imported"] == 20
    with pytest.raises(ManualError, match="model label|provenance"):
        score_experiment(plan["plan_id"], False, env.manual)
    res = score_experiment(plan["plan_id"], False, env.manual, allow_mixed_sources=True)
    assert res["mixed_sources"] is True and res["provenance"] == "mixed"
    assert {(s["provenance"], s["model_label"]): s["count"] for s in res["sources"]} == {("manual_claude_ui", "Claude Sonnet"): 2, ("claude_code_cli", "sonnet"): 18}
    assert "NOT API" in res["note"] or "not API" in res["note"]


def test_single_source_cli_scoring_is_labeled_cli(env, fake):
    path, plan = dev_plan(env)
    run(env, fake, plan, limit=None, run_all=True)
    res = score_experiment(plan["plan_id"], False, env.manual)
    assert res["provenance"] == "claude_code_cli" and res["mixed_sources"] is False and res["via_api"] is False
    assert res["arms"]["baseline"]["scores"]["accuracy_all"] == 1.0  # fake claude answers the synthetic truth


# ---------------------------------------------------------------- CLI commands
def resume_args(env):
    from tests.support import RESUME

    path = env.root / "resume_fixture.json"
    path.write_text(json.dumps(RESUME))
    return ["--resume", str(path), "--manual-dir", str(env.manual)]


def test_cli_dry_run_prints_plan_and_changes_nothing(env, fake, capsys):
    from jobagent import cli

    plan = sampling_plan(env, ids=("4",))
    before = sorted(p.name for p in env.manual.rglob("*"))
    assert cli.main(resume_args(env) + ["batch-run", "--plan", plan["plan_id"], "--dry-run", "--limit", "1", "--claude-bin", str(fake)]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "would run 1" in out and "--no-session-persistence" in out and "nothing was executed" in out
    assert calls(fake) == [] and sorted(p.name for p in env.manual.rglob("*")) == before


def test_cli_batch_run_requires_limit_or_yes_run_all_then_limit_one_runs_one(env, fake, capsys):
    from jobagent import cli

    plan = sampling_plan(env, ids=("4",))
    base = resume_args(env) + ["batch-run", "--plan", plan["plan_id"], "--claude-bin", str(fake)]
    assert cli.main(base) == 1 and "--yes-run-all" in capsys.readouterr().err and calls(fake) == []
    assert cli.main(base + ["--limit", "1"]) == 0
    assert "validation PASSED" in capsys.readouterr().out and len(calls(fake)) == 1


def test_cli_batch_run_failure_exits_nonzero(env, fake, monkeypatch, capsys):
    from jobagent import cli

    monkeypatch.setenv("FAKE_CLAUDE_MODE", "fail")
    plan = sampling_plan(env, ids=("4",))
    assert cli.main(resume_args(env) + ["batch-run", "--plan", plan["plan_id"], "--limit", "1", "--claude-bin", str(fake)]) == 1
    assert "exit status 3" in capsys.readouterr().err


def test_cli_import_command_round_trip_and_attestation(env, fake, capsys):
    from jobagent import cli

    plan = sampling_plan(env, ids=("4",))
    it = plan["items"][0]
    export_item(it["export_id"], env.resume, env.manual, now())
    reply = env.root / "r.txt"
    reply.write_bytes(reply_for(env.postings[it["posting_id"]]))
    args = resume_args(env) + ["cli-import", "--export-id", it["export_id"], "--response-file", str(reply), "--model-label", "sonnet", "--command", CMD, "--claude-bin", str(fake)]
    assert cli.main(args) == 1 and "attest" in capsys.readouterr().err
    assert cli.main(args + ["--attest-cli-run"]) == 0
    out = capsys.readouterr().out
    assert "claude_code_cli" in out and "validation PASSED" in out and "self-reported" in out
    rec = json.loads((imports_dir(env) / f"{it['export_id']}.import.json").read_text())
    assert rec["provenance"] == "claude_code_cli" and rec["execution"] == "external_run_self_reported"


def test_replay_banner_is_derived_from_actual_provenance_not_hard_coded(env, fake, tmp_path, monkeypatch):
    """Regression: the banner once said 'fresh claude.ai conversations' for Claude Code CLI judgments."""
    from jobagent import cli
    from jobagent.evidence import make_mutation
    from jobagent.manual import describe_replay_sources, plan_replay

    mutated = make_mutation(env.evidence, tmp_path / "c", drop=2, seed=5, now=now())
    plan = plan_replay(mutated, env.evidence, env.resume, "baseline", env.manual, now())
    run(env, fake, plan, limit=None, run_all=True)
    text = describe_replay_sources([plan["plan_id"]], env.manual)
    assert "Claude Code CLI" in text and "sonnet" in text and "not claude.ai" in text and "Not direct Anthropic API" in text
    monkeypatch.setattr(config, "REPLAY_DIR", tmp_path / "replays")
    monkeypatch.setattr(config, "STATE_PATH", tmp_path / "live_state.json")
    assert cli.main(resume_args(env) + ["replay", "--earlier", str(mutated), "--later", str(env.evidence), "--manual-judgments", "--manual-plan", plan["plan_id"]]) == 0
    report = json.loads(next((tmp_path / "replays").glob("*/replay_report.json")).read_text())
    assert "Claude Code CLI" in report["banner"] and "fresh claude.ai conversations" not in report["banner"]
    assert {r["model_judgment"]["source"] for r in report["step2"]["new_postings"]} == {"claude_code_cli"}


def test_describe_replay_sources_names_manual_app_imports_as_such(env, tmp_path):
    from jobagent.evidence import make_mutation
    from jobagent.manual import describe_replay_sources, plan_replay

    mutated = make_mutation(env.evidence, tmp_path / "c", drop=1, seed=5, now=now())
    plan = plan_replay(mutated, env.evidence, env.resume, "baseline", env.manual, now())
    it = plan["items"][0]
    export_item(it["export_id"], env.resume, env.manual, now())
    do_import(env, it["export_id"], reply_for(env.postings[it["posting_id"]]), model="Claude Sonnet")
    text = describe_replay_sources([plan["plan_id"]], env.manual)
    assert "Claude app conversations" in text and "Claude Code CLI" not in text
