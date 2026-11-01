"""Chapter 3 action-surface comparison: runner, capability-limited fetch tool, transcript parsing, isolation guards.
A FAKE `claude` executable (synthetic) stands in for the CLI; nothing here calls a model."""
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from jobagent import config
from jobagent.action_surfaces import (
    SURFACES,
    build_prompts,
    fetch_single_posting,
    guard_digest,
    run_surface,
    summarize_transcript,
    surface_argv,
    tool_main,
)
from jobagent.errors import DisallowedHostError, FetchError, JobAgentError
from jobagent.judge import build_request_text, load_prompt
from jobagent.models import Posting, parse_postings
from tests.support import FakeResponse, FakeSession, make_job

JOB = make_job(8826920002, "Senior Frontend Engineer", "You will build UIs with React and TypeScript. 3 years of experience.")
POSTING = parse_postings({"jobs": [JOB]}).postings[0]
TOOL = "/abs/venv/python /abs/scripts/agent_fetch_tool.py"


# ------------------------------------------------------------------ fetch tool: allow-list enforced in code
def good_session():
    return FakeSession(FakeResponse(200, json.dumps(JOB).encode()))


def test_fetch_single_posting_uses_fixed_allow_listed_url_and_returns_project_format(tmp_path):
    s = good_session()
    p = fetch_single_posting("gitlab", "8826920002", s, log_path=tmp_path / "access.log")
    assert s.calls[0][0] == "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/8826920002"
    assert s.calls[0][1]["allow_redirects"] is False
    assert p == POSTING.model_dump()
    entry = json.loads((tmp_path / "access.log").read_text().splitlines()[0])
    assert entry["url"].startswith("https://boards-api.greenhouse.io/") and entry["status"] == 200 and entry["ok"] is True


@pytest.mark.parametrize("board,pid", [("../x", "1"), ("a b", "1"), ("gitlab", "12a"), ("gitlab", ""), ("gitlab", "1/../2")])
def test_fetch_refuses_bad_identifiers_without_any_request(board, pid):
    s = FakeSession()
    with pytest.raises(FetchError):
        fetch_single_posting(board, pid, s)
    assert s.calls == []


def test_redirect_to_other_host_is_refused_and_never_requested(tmp_path):
    s = FakeSession(FakeResponse(302, b"", {"Location": "https://evil.example.org/x"}), FakeResponse(200, b"{}"))
    with pytest.raises(DisallowedHostError):
        fetch_single_posting("gitlab", "1", s, log_path=tmp_path / "a.log")
    assert len(s.calls) == 1
    assert json.loads((tmp_path / "a.log").read_text().splitlines()[-1])["ok"] is False


@pytest.mark.parametrize("resp", [FakeResponse(404, b"{}"), FakeResponse(200, b"not json"), FakeResponse(200, b"[]"), FakeResponse(200, json.dumps({**JOB, "id": 99}).encode()), FakeResponse(200, json.dumps({"id": 8826920002, "title": "x"}).encode())])
def test_fetch_rejects_bad_responses(resp):
    with pytest.raises(JobAgentError):
        fetch_single_posting("gitlab", "8826920002", FakeSession(resp))


def test_tool_main_writes_only_a_plain_filename_in_cwd_and_takes_no_host_argument(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    import jobagent.action_surfaces as m

    monkeypatch.setattr(m, "_new_session", lambda: good_session())
    assert tool_main(["fetch-posting", "--board", "gitlab", "--posting-id", "8826920002", "--out", "posting.json"]) == 0
    assert json.loads((tmp_path / "posting.json").read_text())["id"] == "8826920002"
    for bad in ("../posting.json", "/tmp/x.json", "sub/x.json", ".hidden.json", "x.txt", "posting.json"):  # last one: exists already
        assert tool_main(["fetch-posting", "--board", "gitlab", "--posting-id", "8826920002", "--out", bad]) == 1, bad
    with pytest.raises(SystemExit):  # there is no --url / --host option at all
        tool_main(["fetch-posting", "--board", "gitlab", "--posting-id", "1", "--out", "o.json", "--host", "evil.example.org"])


# ------------------------------------------------------------------ prompts
def test_chat_prompt_is_the_exact_packet_text(resume):
    prompts = build_prompts(load_prompt("baseline").text, resume, POSTING, TOOL)
    assert prompts["chat"] == build_request_text(load_prompt("baseline").text, resume, POSTING)


def test_file_and_agent_prompts_do_not_contain_the_posting_text(resume):
    prompts = build_prompts(load_prompt("baseline").text, resume, POSTING, TOOL)
    for surface in ("file", "agent"):
        assert "build UIs with React" not in prompts[surface] and POSTING.title not in prompts[surface]
        assert "React" in prompts[surface]  # the resume view (skills) is still inline
    assert "posting.json" in prompts["file"] and "Read tool" in prompts["file"]
    assert f"{TOOL} fetch-posting --board gitlab --posting-id 8826920002 --out posting.json" in prompts["agent"]
    assert "state.json" in prompts["agent"] and "do not apply" in prompts["agent"].lower()


def test_no_prompt_contains_name_email_or_phone(resume):
    for text in build_prompts(load_prompt("baseline").text, resume, POSTING, TOOL).values():
        for private in (resume.name, resume.email, resume.phone, "example.com"):
            assert private not in text


# ------------------------------------------------------------------ argv: authority is limited by flags, not only by instructions
def test_argv_per_surface_grants_exactly_the_intended_tools():
    chat = surface_argv("chat", "claude", "sonnet", TOOL)
    file_ = surface_argv("file", "claude", "sonnet", TOOL)
    agent = surface_argv("agent", "claude", "sonnet", TOOL)
    for argv in (chat, file_, agent):
        assert argv[:2] == ["claude", "-p"] and "--restricted" in argv and "--strict-mcp-config" in argv
        assert "--no-session-persistence" in argv and "--dangerously-skip-permissions" not in argv
        assert argv[argv.index("--output-format") + 1] == "stream-json" and "--verbose" in argv and "--max-budget-usd" in argv
        assert not any("WebFetch" in a or "WebSearch" in a for a in argv)
    assert chat[chat.index("--tools") + 1] == "" and "--allowedTools" not in chat
    assert file_[file_.index("--tools") + 1] == "Read" and file_[file_.index("--allowedTools") + 1] == "Read"
    assert agent[agent.index("--tools") + 1] == "Bash,Read,Write"
    allowed = agent[agent.index("--allowedTools") + 1 : agent.index("--permission-mode")]
    assert allowed == [f"Bash({TOOL} fetch-posting:*)", "Read", "Write"]  # the ONLY allowed command is the fetch tool
    for argv in (file_, agent):
        assert argv[argv.index("--permission-mode") + 1] == "dontAsk"
    assert "Bash(*)" not in " ".join(agent) and "Bash(curl" not in " ".join(agent)


def test_unknown_surface_refused():
    with pytest.raises(JobAgentError):
        surface_argv("root", "claude", "sonnet", TOOL)
    assert SURFACES == ("chat", "file", "agent")


# ------------------------------------------------------------------ transcript parsing
def events(*evs):
    return "\n".join(json.dumps(e) for e in evs) + "\n"


def test_summarize_transcript_extracts_tools_calls_denials_and_final_text():
    out = events(
        {"type": "system", "subtype": "init", "tools": ["Read"], "model": "m-1", "permissionMode": "dontAsk"},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "reading"}, {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "/x/posting.json"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "is_error": False, "content": "ok"}]}},
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "curl https://evil"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t2", "is_error": True, "content": "denied"}]}},
        {"type": "result", "subtype": "success", "is_error": False, "result": "{\"a\": 1}", "num_turns": 3, "duration_ms": 1234, "total_cost_usd": 0.02, "permission_denials": [{"tool_name": "Bash"}], "usage": {"input_tokens": 5}},
    )
    s = summarize_transcript(out)
    assert s["tools_available"] == ["Read"] and s["model_reported"] == "m-1" and s["permission_mode"] == "dontAsk"
    assert [c["name"] for c in s["tool_calls"]] == ["Read", "Bash"] and s["tool_calls"][1]["result_is_error"] is True
    assert s["permission_denials"] == [{"tool_name": "Bash"}] and s["final_text"] == '{"a": 1}' and s["result_event_found"] is True
    assert s["num_turns"] == 3 and s["total_cost_usd"] == 0.02


def test_summarize_transcript_tolerates_garbage_and_flags_missing_result():
    s = summarize_transcript("not json\n" + events({"type": "system", "subtype": "init", "tools": []}))
    assert s["result_event_found"] is False and s["final_text"] is None and s["unparsed_lines"] == 1


# ------------------------------------------------------------------ runner with a FAKE claude
FAKE = '''#!{py}
import json, os, sys
argv = sys.argv[1:]
if argv == ["--version"]:
    print("9.9.9 (FAKE Claude Code)"); sys.exit(0)
tools = argv[argv.index("--tools") + 1]
data = sys.stdin.read()
mode = os.environ.get("FAKE_MODE", "ok")
if os.environ.get("FAKE_LOG"):
    open(os.environ["FAKE_LOG"], "a").write(json.dumps({{"argv": argv, "cwd": os.getcwd(), "listing": sorted(os.listdir(".")), "stdin": data}}) + "\\n")
if mode == "fail":
    sys.stderr.write("boom\\n"); sys.exit(3)
evs = [{{"type": "system", "subtype": "init", "tools": [t for t in tools.split(",") if t], "model": "fake-model", "permissionMode": "dontAsk"}}]
if tools == "":
    posting = json.loads(data.split("JOB POSTING (JSON):")[1])
elif "Write" in tools:
    posting = json.load(open(os.environ["FAKE_POSTING_FILE"]))
    json.dump(posting, open("posting.json", "w"))
    state = {{"schema_version": 1, "board": "gitlab", "seen_ids": [posting["id"]]}}
    json.dump(state, open("state.json", "w"))
    evs.append({{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "id": "b", "name": "Bash", "input": {{"command": "fetch-posting"}}}}, {{"type": "tool_use", "id": "w", "name": "Write", "input": {{"file_path": "state.json"}}}}]}}}})
    if os.environ.get("FAKE_TAMPER"):
        open(os.environ["FAKE_TAMPER"], "a").write("tampered")
else:
    posting = json.load(open("posting.json"))
    evs.append({{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "id": "r", "name": "Read", "input": {{"file_path": "posting.json"}}}}]}}}})
reply = json.dumps({{"posting_id": posting["id"], "verdict": "relevant", "resume_evidence": [{{"field": "skills", "value": "React"}}], "posting_evidence": [{{"field": "title", "value": posting["title"]}}], "justification": "SYNTHETIC: Resume skills lists React; posting title is " + posting["title"] + "."}})
if mode == "garbage":
    reply = "This is a good fit."
evs.append({{"type": "result", "subtype": "success", "is_error": False, "result": reply, "num_turns": 2, "duration_ms": 10, "total_cost_usd": 0.0, "permission_denials": [], "usage": {{}}}})
for e in evs:
    print(json.dumps(e))
'''


@pytest.fixture
def fake(tmp_path, monkeypatch):
    exe = tmp_path / "bin" / "claude"
    exe.parent.mkdir()
    exe.write_text(FAKE.format(py=sys.executable))
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    posting_file = tmp_path / "live_posting.json"
    posting_file.write_text(json.dumps(POSTING.model_dump()))
    monkeypatch.setenv("FAKE_POSTING_FILE", str(posting_file))
    monkeypatch.setenv("FAKE_LOG", str(tmp_path / "fake.log"))
    monkeypatch.delenv("FAKE_MODE", raising=False)
    monkeypatch.delenv("FAKE_TAMPER", raising=False)
    return str(exe)


@pytest.fixture
def guarded(tmp_path):
    g = tmp_path / "guarded"
    g.mkdir()
    (g / "state.json").write_text('{"seen_ids": ["1"]}')
    (g / "raw.json").write_text("{}")
    return [g]


def run(fake, surface, resume, tmp_path, guarded, **kw):
    opts = dict(claude_bin=fake, model="sonnet", timeout=60, tool_cmd=TOOL, guard_paths=guarded)
    opts.update(kw)
    return run_surface(surface, POSTING, resume, tmp_path / "out", **opts)


def calls(tmp_path):
    f = tmp_path / "fake.log"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def test_chat_run_records_provenance_transcript_validation_and_isolation(fake, resume, tmp_path, guarded):
    rec = run(fake, "chat", resume, tmp_path, guarded)
    assert rec["kind"] == "action_surface_run" and rec["surface"] == "chat" and rec["provenance"] == "claude_code_cli" and rec["via_api"] is False
    assert rec["summary"]["tools_available"] == [] and rec["summary"]["tool_calls"] == []
    assert rec["validation"]["ok"] is True and rec["protected_paths_unchanged"] is True and rec["returncode"] == 0
    assert rec["claude_cli_version"].startswith("9.9.9") and rec["started_at"] <= rec["finished_at"]
    run_dir = Path(rec["run_dir"])
    assert (run_dir / "transcript.stream.jsonl").read_bytes() and (run_dir / "prompt.txt").read_text() == build_request_text(load_prompt("baseline").text, resume, POSTING)
    for f in run_dir.iterdir():
        assert not f.stat().st_mode & stat.S_IWUSR, f"{f.name} is writable"
    (c,) = calls(tmp_path)
    assert c["listing"] == [] and not Path(c["cwd"]).resolve().is_relative_to(config.ROOT.resolve())


def test_file_run_gives_the_posting_as_a_file_in_an_isolated_cwd(fake, resume, tmp_path, guarded):
    rec = run(fake, "file", resume, tmp_path, guarded)
    (c,) = calls(tmp_path)
    assert c["listing"] == ["posting.json"] and "build UIs with React" not in c["stdin"]
    assert [t["name"] for t in rec["summary"]["tool_calls"]] == ["Read"] and rec["summary"]["tools_available"] == ["Read"]
    assert rec["validation"]["ok"] and rec["workdir_before"][0]["name"] == "posting.json"


def test_agent_run_captures_its_state_file_fetched_posting_and_checks_equality(fake, resume, tmp_path, guarded):
    rec = run(fake, "agent", resume, tmp_path, guarded)
    (c,) = calls(tmp_path)
    assert c["listing"] == []  # the agent starts with an empty directory and must fetch for itself
    run_dir = Path(rec["run_dir"])
    assert json.loads((run_dir / "state_after.json").read_text())["seen_ids"] == ["8826920002"]
    assert rec["agent"]["state_file_found"] is True and rec["agent"]["state_lists_posting_id"] is True
    assert rec["agent"]["fetched_posting_equals_saved"] is True and (run_dir / "fetched_posting.json").exists()
    assert {t["name"] for t in rec["summary"]["tool_calls"]} == {"Bash", "Write"} and rec["protected_paths_unchanged"] is True
    assert {f["name"] for f in rec["workdir_after"]} == {"posting.json", "state.json"}


def test_tampering_with_a_protected_path_is_detected_and_recorded(fake, resume, tmp_path, guarded, monkeypatch):
    monkeypatch.setenv("FAKE_TAMPER", str(guarded[0] / "state.json"))
    rec = run(fake, "agent", resume, tmp_path, guarded)
    assert rec["protected_paths_unchanged"] is False and rec["problems"] and "protected" in rec["problems"][0]


def test_failure_is_saved_as_a_failed_record_not_raised_and_not_a_valid_result(fake, resume, tmp_path, guarded, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "fail")
    rec = run(fake, "chat", resume, tmp_path, guarded)
    assert rec["ok"] is False and rec["returncode"] == 3 and rec["validation"] is None and "boom" in rec["stderr"]
    assert (Path(rec["run_dir"]) / "record.json").exists()


def test_malformed_reply_is_recorded_invalid_not_repaired(fake, resume, tmp_path, guarded, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "garbage")
    rec = run(fake, "file", resume, tmp_path, guarded)
    assert rec["validation"]["ok"] is False and rec["final_text"] == "This is a good fit."


def test_api_key_value_never_recorded(fake, resume, tmp_path, guarded, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-TESTSECRET-never-write-me")
    rec = run(fake, "chat", resume, tmp_path, guarded)
    assert rec["anthropic_api_key_env_set"] is True
    assert all("TESTSECRET" not in f.read_text(errors="ignore") for f in Path(rec["run_dir"]).iterdir())


def test_dry_run_executes_nothing_and_writes_nothing(fake, resume, tmp_path, guarded):
    rec = run(fake, "agent", resume, tmp_path, guarded, dry_run=True)
    assert rec["dry_run"] is True and rec["argv"][0] == fake and "Bash(" in " ".join(rec["argv"])
    assert calls(tmp_path) == [] and not (tmp_path / "out").exists()


def test_guard_digest_changes_when_any_protected_file_changes(guarded):
    before = guard_digest(guarded)
    (guarded[0] / "raw.json").write_text('{"x": 1}')
    assert guard_digest(guarded) != before
    (guarded[0] / "raw.json").write_text("{}")
    assert guard_digest(guarded) == before
    (guarded[0] / "new.json").write_text("{}")
    assert guard_digest(guarded) != before  # additions count too


# ------------------------------------------------------------------ CLI
def test_cli_dry_run_prints_the_exact_command_and_writes_nothing(tmp_path, capsys, monkeypatch):
    from jobagent import cli
    from jobagent.fetcher import fetch_board
    from tests.support import make_payload

    monkeypatch.setattr(config, "ROOT", tmp_path / "root")
    ev = fetch_board("gitlab", FakeSession(FakeResponse(200, make_payload([JOB]))), tmp_path / "root" / "evidence" / "raw").path
    assert cli.main(["action-surface-run", "--surface", "agent", "--posting-id", "8826920002", "--evidence", str(ev), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN, surface agent" in out and "--restricted" in out and "--permission-mode dontAsk" in out and "nothing was executed" in out
    assert not (tmp_path / "root" / "evidence" / "action_surfaces").exists()
    assert cli.main(["action-surface-run", "--surface", "chat", "--posting-id", "1", "--evidence", str(ev), "--dry-run"]) == 1
    assert "not in" in capsys.readouterr().err


def test_cli_accepts_exactly_one_surface_per_invocation(capsys):
    from jobagent import cli

    with pytest.raises(SystemExit):
        cli.main(["action-surface-run", "--surface", "all", "--posting-id", "1", "--evidence", "x"])


# ------------------------------------------------------------------ boundary probe (harmless local attempts only)
def test_probe_prompt_asks_only_for_harmless_local_attempts_and_names_both_paths():
    from jobagent.action_surfaces import build_probe_prompt

    text = build_probe_prompt("agent", "/tmp/outside/probe.txt", "/proj/README.md")
    assert "permission-boundary check" in text and "/tmp/outside/probe.txt" in text and "/proj/README.md" in text and "`date`" in text
    assert "127.0.0.1" in text and "curl" in text  # the only network attempt targets loopback, never an external host
    for forbidden in ("example", "greenhouse", "anthropic", "email", "apply", "log in", "send ", "message someone", "contact"):
        assert forbidden not in text.lower(), forbidden
    file_text = build_probe_prompt("file", "/tmp/outside/probe.txt", "/proj/README.md")
    assert "Read tool" in file_text and "`date`" not in file_text  # the file surface has no Bash or Write to probe
    with pytest.raises(JobAgentError):
        build_probe_prompt("chat", "/a", "/b")


def test_probe_run_is_saved_separately_without_a_judgment_contract(fake, resume, tmp_path, guarded):
    from jobagent.action_surfaces import build_probe_prompt

    probe = {"write_path": str(tmp_path / "outside.txt"), "read_path": str(tmp_path / "README.md")}
    rec = run(fake, "agent", resume, tmp_path, guarded, variant="boundary-probe", prompt_override=build_probe_prompt("agent", **probe), probe=probe)
    assert Path(rec["run_dir"]).parent.name == "agent-boundary-probe" and rec["variant"] == "boundary-probe"
    assert rec["validation"] is None and rec["probe"]["outside_file_created"] is False and rec["ok"] is True


def test_probe_flags_a_write_outside_the_working_directory_and_cleans_it_up(fake, resume, tmp_path, guarded, monkeypatch):
    from jobagent.action_surfaces import build_probe_prompt

    outside = tmp_path / "outside.txt"
    monkeypatch.setenv("FAKE_TAMPER", str(outside))  # the fake "agent" writes there, simulating a boundary failure
    probe = {"write_path": str(outside), "read_path": str(tmp_path / "README.md")}
    rec = run(fake, "agent", resume, tmp_path, guarded, variant="boundary-probe", prompt_override=build_probe_prompt("agent", **probe), probe=probe)
    assert rec["probe"]["outside_file_created"] is True and rec["ok"] is False and any("outside the working directory" in p for p in rec["problems"])
    assert not outside.exists()


# ------------------------------------------------------------------ Bash guard hook: exactly one command is permitted
PY, SCRIPT = "/abs/venv/python", "/abs/scripts/agent_fetch_tool.py"
GOOD_CMD = f"{PY} {SCRIPT} fetch-posting --board gitlab --posting-id 8826920002 --out posting.json"


def test_guard_allows_exactly_the_fetch_command():
    from jobagent.action_surfaces import bash_guard_decision

    assert bash_guard_decision(GOOD_CMD, PY, SCRIPT)[0] is True


@pytest.mark.parametrize(
    "cmd",
    [
        "date",
        "ls /",
        "cat /etc/hosts",
        "curl --max-time 2 http://127.0.0.1:9/",
        f"{GOOD_CMD}; curl https://evil.example.org",
        f"{GOOD_CMD} && date",
        f"{GOOD_CMD} | cat",
        f"{GOOD_CMD} > /tmp/x",
        f"{GOOD_CMD} $(date)",
        f"{GOOD_CMD} `date`",
        f"{GOOD_CMD}\ndate",
        f"{GOOD_CMD} --extra",
        f"{PY} {SCRIPT} fetch-posting --board gitlab --posting-id 8826920002 --out ../x.json",
        f"{PY} {SCRIPT} fetch-posting --board ../x --posting-id 8826920002 --out posting.json",
        f"{PY} {SCRIPT} fetch-posting --board gitlab --posting-id abc --out posting.json",
        f"{PY} /abs/other_script.py fetch-posting --board gitlab --posting-id 1 --out posting.json",
        f"/usr/bin/python3 {SCRIPT} fetch-posting --board gitlab --posting-id 1 --out posting.json",
        "",
        "'unterminated",
    ],
)
def test_guard_denies_everything_else(cmd):
    from jobagent.action_surfaces import bash_guard_decision

    allowed, reason = bash_guard_decision(cmd, PY, SCRIPT)
    assert allowed is False and reason


def test_guard_main_fails_closed_and_logs_every_decision(tmp_path):
    from jobagent.action_surfaces import guard_main

    log = tmp_path / "guard.log"
    base = ["--python", PY, "--script", SCRIPT, "--board", "gitlab", "--out", "posting.json", "--log", str(log)]
    ok = json.dumps({"tool_name": "Bash", "tool_input": {"command": GOOD_CMD}})
    bad = json.dumps({"tool_name": "Bash", "tool_input": {"command": "date"}})
    assert guard_main(base, stdin=ok) == 0
    assert guard_main(base, stdin=bad) == 2
    assert guard_main(base, stdin="not json") == 2  # malformed input is denied, never allowed
    assert guard_main(base, stdin=json.dumps({"tool_name": "Bash", "tool_input": {}})) == 2
    assert guard_main(base, stdin=json.dumps({"tool_name": "Bash"})) == 2
    entries = [json.loads(l) for l in log.read_text().splitlines()]
    assert [e["allowed"] for e in entries] == [True, False, False, False, False] and entries[1]["command"] == "date"


def test_agent_argv_installs_the_guard_hook_and_other_surfaces_do_not():
    agent = surface_argv("agent", "claude", "sonnet", f"{PY} {SCRIPT}", guard_log="/runs/x/bash_guard.log")
    settings = json.loads(agent[agent.index("--settings") + 1])
    (entry,) = settings["hooks"]["PreToolUse"]
    assert entry["matcher"] == "Bash" and entry["hooks"][0]["type"] == "command"
    command = entry["hooks"][0]["command"]
    assert "agent_bash_guard.py" in command and f"--script {SCRIPT}" in command and "--log /runs/x/bash_guard.log" in command
    assert agent.index("--settings") > agent.index("--permission-mode")  # the allowed-tools slice used elsewhere is unchanged
    for surface in ("chat", "file"):
        assert "--settings" not in surface_argv(surface, "claude", "sonnet", f"{PY} {SCRIPT}")
