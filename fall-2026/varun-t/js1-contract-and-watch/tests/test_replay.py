import json
import stat
from datetime import datetime, timezone
from pathlib import Path

import pytest

from jobagent.errors import JobAgentError
from jobagent.evidence import load_evidence, make_mutation, write_immutable, sidecar_path
from jobagent.fetcher import fetch_board
from jobagent.pipeline import replay
from tests.support import FakeJudge, FakeResponse, FakeSession, make_job, make_payload

JOBS = [make_job(i, f"Frontend Engineer {i}", "React.") for i in range(1, 11)]
NOW = datetime(2026, 10, 31, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def real(tmp_path):
    return fetch_board("gitlab", FakeSession(FakeResponse(200, make_payload(JOBS))), tmp_path / "raw", now=NOW).path


def test_mutation_is_clearly_labeled_and_leaves_source_untouched(real, tmp_path):
    before = real.read_bytes()
    out = make_mutation(real, tmp_path / "c", drop=3, seed=1, now=NOW)
    assert "CONSTRUCTED-MUTATION" in out.name
    meta = json.loads(sidecar_path(out).read_text())
    assert meta["kind"] == "constructed_mutation" and len(meta["dropped_ids"]) == 3
    assert meta["derived_from_sha256"] == json.loads(sidecar_path(real).read_text())["sha256"]
    assert len(json.loads(out.read_bytes())["jobs"]) == 7
    assert real.read_bytes() == before


def test_mutation_only_removes_real_postings_never_adds(real, tmp_path):
    out = make_mutation(real, tmp_path / "c", drop=4, seed=2, now=NOW)
    src_ids = {j["id"] for j in json.loads(real.read_bytes())["jobs"]}
    assert {j["id"] for j in json.loads(out.read_bytes())["jobs"]} < src_ids


def test_load_evidence_refuses_file_without_sidecar(tmp_path):
    p = tmp_path / "orphan.json"
    p.write_bytes(make_payload(JOBS))
    with pytest.raises(JobAgentError, match="sidecar"):
        load_evidence(p)


def test_load_evidence_refuses_tampered_file(real):
    real.chmod(0o644)
    real.write_bytes(real.read_bytes() + b" ")
    with pytest.raises(JobAgentError, match="sha256"):
        load_evidence(real)


def test_seeded_replay_baseline_then_exactly_the_dropped_ids_are_new(real, tmp_path, resume):
    mutated = make_mutation(real, tmp_path / "c", drop=3, seed=5, now=NOW)
    dropped = set(json.loads(sidecar_path(mutated).read_text())["dropped_ids"])
    judge = FakeJudge()
    result = replay(mutated, real, tmp_path / "replay", resume, judge, "gitlab", now=NOW)
    assert result["step1"]["mode"] == "baseline" and result["step1"]["new_postings"] == []
    assert {r["posting_id"] for r in result["step2"]["new_postings"]} == {str(d) for d in dropped}
    assert set(judge.calls) == {str(d) for d in dropped}
    assert result["inputs"]["earlier"]["kind"] == "constructed_mutation"
    assert result["inputs"]["later"]["kind"] == "real_fetch"
    assert "CONSTRUCTED" in result["banner"]


def test_replay_uses_its_own_state_not_the_production_state(real, tmp_path, resume):
    mutated = make_mutation(real, tmp_path / "c", drop=2, seed=5, now=NOW)
    out = tmp_path / "replay"
    result = replay(mutated, real, out, resume, FakeJudge(), "gitlab", now=NOW)
    assert Path(result["state_path"]).is_relative_to(out)


# ---- --offline-record-only ------------------------------------------------------------------------------

class ExplodingJudge:
    def __call__(self, *a, **k):
        raise AssertionError("the judge must not be called in offline mode")


def _offline(real, tmp_path, resume, drop=3, live_state=None):
    mutated = make_mutation(real, tmp_path / "c", drop=drop, seed=5, now=NOW)
    dropped = {str(d) for d in json.loads(sidecar_path(mutated).read_text())["dropped_ids"]}
    res = replay(mutated, real, tmp_path / "replay", resume, ExplodingJudge(), "gitlab", now=NOW, offline=True, live_state=live_state)
    return res, dropped


def test_offline_detects_exactly_the_three_dropped_ids_with_rule_verdicts(real, tmp_path, resume):
    res, dropped = _offline(real, tmp_path, resume)
    assert res["step1"]["new_postings"] == []
    new = res["step2"]["new_postings"]
    assert len(new) == 3 and {r["posting_id"] for r in new} == dropped
    titles = {str(j["id"]): j["title"] for j in JOBS}
    for r in new:
        assert r["title"] == titles[r["posting_id"]]
        assert r["deterministic_record"]["verdict"] == "relevant"  # synthetic fixtures are all 'Frontend Engineer ... React'
        assert r["deterministic_record"]["posting_id"] == r["posting_id"]


def test_offline_never_fabricates_a_model_judgment(real, tmp_path, resume):
    res, _ = _offline(real, tmp_path, resume)
    for r in res["step2"]["new_postings"]:
        assert r["model_judgment"] == {"record_type": "model_judgment", "status": "NOT_RUN_NO_CREDENTIALS"}
        assert r["verdicts_agree"] is None


def test_offline_never_claims_two_judge_requirement_satisfied(real, tmp_path, resume):
    res, _ = _offline(real, tmp_path, resume)
    for step in ("step1", "step2"):
        assert res[step]["offline_record_only"] is True and res[step]["two_judge_requirement_satisfied"] is False
    assert res["offline_record_only"] is True
    assert "NOT satisfied" in res["banner"] and "CONSTRUCTED" in res["banner"]
    from jobagent.pipeline import format_report
    text = format_report(res["step2"])
    assert "NOT_RUN_NO_CREDENTIALS" in text and "NOT satisfied" in text


def test_default_mode_stays_strict_and_still_calls_the_judge(real, tmp_path, resume):
    from jobagent.errors import CredentialsError
    mutated = make_mutation(real, tmp_path / "c", drop=3, seed=5, now=NOW)
    with pytest.raises(CredentialsError):
        replay(mutated, real, tmp_path / "replay", resume, FakeJudge(exc=CredentialsError("no key")), "gitlab", now=NOW)


def test_cli_offline_flag_makes_no_judge_and_leaves_live_state_alone(real, tmp_path, resume, monkeypatch, capsys):
    from jobagent import cli, config
    live = tmp_path / "state.json"
    live.write_text('{"sentinel": "do not touch"}')
    monkeypatch.setattr(config, "STATE_PATH", live)
    monkeypatch.setattr(config, "REPLAY_DIR", tmp_path / "replay")
    monkeypatch.setattr(cli, "_judge", lambda *a, **k: (_ for _ in ()).throw(AssertionError("judge built in offline mode")))
    mutated = make_mutation(real, tmp_path / "c", drop=3, seed=5, now=NOW)
    assert cli.main(["replay", "--offline-record-only", "--earlier", str(mutated), "--later", str(real)]) == 0
    out = capsys.readouterr().out
    assert "NOT_RUN_NO_CREDENTIALS" in out and "new postings: 3" in out
    assert live.read_text() == '{"sentinel": "do not touch"}'


def test_cli_without_offline_flag_is_still_strict(real, tmp_path, monkeypatch, capsys):
    from jobagent import cli, config
    from jobagent.errors import CredentialsError
    monkeypatch.setattr(config, "REPLAY_DIR", tmp_path / "replay")
    monkeypatch.setattr(cli, "_judge", lambda *a, **k: FakeJudge(exc=CredentialsError("no key")))
    mutated = make_mutation(real, tmp_path / "c", drop=3, seed=5, now=NOW)
    assert cli.main(["replay", "--earlier", str(mutated), "--later", str(real)]) == 1
    assert "CredentialsError" in capsys.readouterr().err


def test_replay_refuses_to_use_live_state_path_and_detects_live_state_modification(real, tmp_path, resume):
    mutated = make_mutation(real, tmp_path / "c", drop=2, seed=5, now=NOW)
    # a live state file located exactly where the replay would put its own state
    clash = tmp_path / "replay" / "replay_20261031T120000000000Z" / "state.json"
    clash.parent.mkdir(parents=True)
    with pytest.raises(FileExistsError):  # run dir is exclusive-create, so a clash cannot be silently reused
        replay(mutated, real, tmp_path / "replay", resume, FakeJudge(), "gitlab", now=NOW, live_state=clash)

    live = tmp_path / "live_state.json"
    live.write_text("{}")

    class Tamper(FakeJudge):
        def __call__(self, *a, **k):
            live.write_text('{"tampered": true}')
            return super().__call__(*a, **k)

    with pytest.raises(JobAgentError, match="live state file"):
        replay(mutated, real, tmp_path / "replay2", resume, Tamper(), "gitlab", now=NOW, live_state=live)
