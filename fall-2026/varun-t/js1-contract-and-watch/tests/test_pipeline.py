import json

import pytest

from jobagent.errors import CredentialsError, JobAgentError, PostingValidationError
from jobagent.pipeline import run_snapshot
from jobagent.state import load_state
from tests.support import FakeJudge, make_job, make_payload

SRC = {"kind": "real_fetch", "file": "x.json"}
J1 = make_job(1, "Frontend Engineer", "React work.")
J2 = make_job(2, "Account Executive", "Sales.")
J3 = make_job(3, "Full Stack Engineer", "React and Node.js.")


def run(raw, state, resume, judge=None):
    return run_snapshot(raw, SRC, state, resume, judge or FakeJudge(), "gitlab")


def test_first_run_is_baseline_with_zero_new_and_no_model_calls(tmp_path, resume):
    judge, state = FakeJudge(), tmp_path / "state.json"
    report = run(make_payload([J1, J2]), state, resume, judge)
    assert report["mode"] == "baseline" and report["new_postings"] == []
    assert judge.calls == []
    assert load_state(state, "gitlab").seen_ids == {"1", "2"}


def test_new_id_detected_and_only_new_are_judged(tmp_path, resume):
    state, judge = tmp_path / "state.json", FakeJudge()
    run(make_payload([J1, J2]), state, resume)
    report = run(make_payload([J1, J2, J3]), state, resume, judge)
    assert [r["posting_id"] for r in report["new_postings"]] == ["3"]
    assert judge.calls == ["3"]
    assert load_state(state, "gitlab").seen_ids == {"1", "2", "3"}


def test_identity_is_id_not_title_or_position(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1, J2]), state, resume)
    renamed = make_job(1, "Totally Different Title", "React work.")
    report = run(make_payload([J2, renamed]), state, resume)  # reordered AND retitled
    assert report["new_postings"] == []


def test_removed_posting_that_reappears_is_not_new(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1, J2]), state, resume)
    run(make_payload([J1]), state, resume)  # J2 disappears
    assert run(make_payload([J1, J2]), state, resume)["new_postings"] == []


def test_duplicate_ids_collapse_and_are_reported(tmp_path, resume):
    state, judge = tmp_path / "state.json", FakeJudge()
    run(make_payload([J1]), state, resume)
    dup = make_job(3, "Frontend Engineer Copy", "React.")
    report = run(make_payload([J1, J3, dup]), state, resume, judge)
    assert judge.calls == ["3"] and report["duplicate_ids"] == ["3"]
    assert report["new_postings"][0]["title"] == "Full Stack Engineer"  # first wins


def test_baseline_refused_on_empty_board_so_state_not_poisoned(tmp_path, resume):
    state = tmp_path / "state.json"
    with pytest.raises(PostingValidationError):
        run(make_payload([]), state, resume)
    assert not state.exists()


def test_malformed_payload_does_not_touch_state(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1]), state, resume)
    before = state.read_text()
    for bad in (b"not json", b'{"nope": 1}', b"[]"):
        with pytest.raises(JobAgentError):
            run(bad, state, resume)
    assert state.read_text() == before


def test_missing_credentials_fail_explicitly_and_state_not_advanced(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1]), state, resume)
    before = state.read_text()
    with pytest.raises(CredentialsError):
        run(make_payload([J1, J3]), state, resume, FakeJudge(exc=CredentialsError("no key")))
    assert state.read_text() == before


def test_invalid_model_response_aborts_and_state_not_advanced(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1]), state, resume)
    before = state.read_text()
    with pytest.raises(JobAgentError, match="invalid"):
        run(make_payload([J1, J3]), state, resume, FakeJudge(ok=False))
    assert state.read_text() == before


def test_invalid_posting_is_reported_and_not_marked_seen(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1]), state, resume)
    broken = {"id": 9, "title": "Frontend Engineer", "absolute_url": "https://x.test/9", "content": ""}
    report = run(make_payload([J1, broken]), state, resume)
    assert report["invalid_postings"][0]["id"] == "9"
    assert "9" not in load_state(state, "gitlab").seen_ids


def test_state_for_other_board_is_refused(tmp_path, resume):
    state = tmp_path / "state.json"
    run(make_payload([J1]), state, resume)
    with pytest.raises(JobAgentError):
        run_snapshot(make_payload([J1]), SRC, state, resume, FakeJudge(), "otherboard")
