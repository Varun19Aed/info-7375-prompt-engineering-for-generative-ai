import json
import stat
from datetime import datetime, timezone

import pytest

from jobagent.errors import DisallowedHostError, FetchError
from jobagent.fetcher import board_url, check_url, fetch_board
from tests.support import FakeResponse, FakeSession, make_job, make_payload

GOOD = make_payload([make_job(1, "Frontend Engineer", "React")])
NOW = datetime(2026, 10, 31, 12, 0, 0, tzinfo=timezone.utc)


def test_board_url_is_https_greenhouse_host():
    assert board_url("gitlab").startswith("https://boards-api.greenhouse.io/v1/boards/gitlab/jobs")
    check_url(board_url("gitlab"))


@pytest.mark.parametrize("bad", ["../etc", "a b", "", "x/y", "gitlab?x=1"])
def test_bad_board_id_rejected(bad):
    with pytest.raises(FetchError):
        board_url(bad)


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example.org/v1/boards/x/jobs",
        "http://boards-api.greenhouse.io/v1/boards/x/jobs",
        "https://boards-api.greenhouse.io.evil.com/v1/boards/x/jobs",
        "https://boards-api.greenhouse.io@evil.com/v1/boards/x/jobs",
        "https://boards-api.greenhouse.io:8443/v1/boards/x/jobs",
        "file:///etc/passwd",
    ],
)
def test_allow_list_refuses_unapproved_urls(url):
    with pytest.raises(DisallowedHostError):
        check_url(url)


def test_refused_url_makes_no_network_call(tmp_path):
    session = FakeSession()
    with pytest.raises(DisallowedHostError):
        fetch_board("gitlab", session, tmp_path, now=NOW, url="https://evil.example.org/x")
    assert session.calls == []


def test_redirect_to_unapproved_host_refused(tmp_path):
    session = FakeSession(
        FakeResponse(302, b"", {"Location": "https://evil.example.org/steal"}),
        FakeResponse(200, GOOD),
    )
    with pytest.raises(DisallowedHostError):
        fetch_board("gitlab", session, tmp_path, now=NOW)
    assert len(session.calls) == 1  # the evil host was never requested
    assert list(tmp_path.iterdir()) == []
    assert session.calls[0][1]["allow_redirects"] is False


def test_redirect_to_approved_host_followed(tmp_path):
    session = FakeSession(
        FakeResponse(301, b"", {"Location": "/v1/boards/gitlab/jobs?content=true&x=1"}),
        FakeResponse(200, GOOD),
    )
    result = fetch_board("gitlab", session, tmp_path, now=NOW)
    assert len(session.calls) == 2 and result.raw == GOOD


def test_redirect_loop_gives_up(tmp_path):
    loop = lambda: FakeResponse(302, b"", {"Location": board_url("gitlab")})
    with pytest.raises(FetchError):
        fetch_board("gitlab", FakeSession(*[loop() for _ in range(10)]), tmp_path, now=NOW)


@pytest.mark.parametrize("resp", [FakeResponse(500, b"oops"), FakeResponse(200, b"<html>"), FakeResponse(200, b'{"nope": []}'), FakeResponse(200, b"[]")])
def test_failed_or_malformed_fetch_writes_no_evidence(tmp_path, resp):
    with pytest.raises(FetchError):
        fetch_board("gitlab", FakeSession(resp), tmp_path, now=NOW)
    assert list(tmp_path.iterdir()) == []


def test_saves_immutable_timestamped_evidence_with_hash(tmp_path):
    result = fetch_board("gitlab", FakeSession(FakeResponse(200, GOOD)), tmp_path, now=NOW)
    assert result.path.read_bytes() == GOOD  # byte-identical raw JSON
    assert "20261031T120000" in result.path.name
    meta = json.loads(result.path.with_name(result.path.stem + ".meta.json").read_text())
    assert meta["kind"] == "real_fetch" and meta["sha256"] and meta["fetched_at"].startswith("2026-10-31")
    assert not result.path.stat().st_mode & stat.S_IWUSR  # read-only
    with pytest.raises(FileExistsError):  # never overwritten
        fetch_board("gitlab", FakeSession(FakeResponse(200, GOOD)), tmp_path, now=NOW)
