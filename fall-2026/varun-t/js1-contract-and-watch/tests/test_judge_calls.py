import json
import types

import pytest

from jobagent.errors import CredentialsError, JudgeError
from jobagent.judge import Judge, load_prompt
from jobagent.models import Posting

POSTING = Posting(id="42", title="Frontend Engineer", description="You will build UIs with React.", url="https://x.test/42")
API_KEY = "sk-ant-TESTSECRET-do-not-log"

GOOD = {
    "posting_id": "42",
    "verdict": "relevant",
    "resume_evidence": [{"field": "skills", "value": "React"}],
    "posting_evidence": [{"field": "title", "value": "Frontend Engineer"}],
    "justification": "Resume skills has React; posting title is Frontend Engineer.",
}


class FakeMessage:
    def __init__(self, text, model="claude-test-1", stop_reason="end_turn"):
        self.content = [types.SimpleNamespace(type="thinking", thinking=""), types.SimpleNamespace(type="text", text=text)]
        self.model, self.stop_reason, self.id = model, stop_reason, "msg_fake"

    def model_dump_json(self):
        return json.dumps({"id": self.id, "model": self.model, "stop_reason": self.stop_reason, "content": [{"type": "text", "text": self.content[1].text}]})


class FakeClient:
    def __init__(self, replies=None, exc=None):
        self.replies, self.exc, self.requests = list(replies or []), exc, []
        self.messages = self

    def create(self, **kwargs):
        self.requests.append(kwargs)
        if self.exc:
            raise self.exc
        return self.replies.pop(0)


def judge(tmp_path, client, prompt="baseline"):
    return Judge(client=client, model="claude-test-1", call_dir=tmp_path, prompt=load_prompt(prompt))


def only_log(tmp_path):
    files = list(tmp_path.glob("*.json"))
    assert len(files) == 1
    return json.loads(files[0].read_text())


def test_missing_credentials_fail_explicitly_and_fabricate_nothing(tmp_path, resume):
    client = FakeClient(exc=TypeError('"Could not resolve authentication method. Expected one of api_key..."'))
    with pytest.raises(CredentialsError):
        judge(tmp_path, client)(POSTING, resume)
    assert list(tmp_path.glob("*.json")) == []  # no call happened, so no call record


def test_every_call_is_logged_with_full_evidence(tmp_path, resume):
    client = FakeClient([FakeMessage(json.dumps(GOOD))])
    out = judge(tmp_path, client)(POSTING, resume, purpose="evaluate")
    assert out.ok
    log = only_log(tmp_path)
    assert log["posting_id"] == "42" and log["purpose"] == "evaluate"
    assert log["prompt_name"] == "baseline" and len(log["prompt_sha256"]) == 64
    assert "Frontend Engineer" in log["request_text"] and "React" in log["request_text"]
    assert log["requested_model"] == "claude-test-1" and log["response_model"] == "claude-test-1"
    assert log["requested_at"] < log["responded_at"] or log["requested_at"] == log["responded_at"]
    assert json.loads(log["response_raw"])["id"] == "msg_fake"
    assert log["validation"] == {"ok": True, "errors": []}
    assert log["call_id"] == out.call_id


def test_invalid_model_output_is_logged_not_accepted(tmp_path, resume):
    out = judge(tmp_path, FakeClient([FakeMessage("This is a good fit!")]))(POSTING, resume)
    assert not out.ok and out.judgment is None
    log = only_log(tmp_path)
    assert log["validation"]["ok"] is False and "invalid_json" in log["validation"]["errors"][0]


def test_truncated_response_is_flagged(tmp_path, resume):
    out = judge(tmp_path, FakeClient([FakeMessage(json.dumps(GOOD), stop_reason="max_tokens")]))(POSTING, resume)
    assert not out.ok and any("stop_reason" in e for e in out.errors)


def test_api_failure_is_logged_and_raised(tmp_path, resume):
    import anthropic

    exc = anthropic.APIConnectionError(request=types.SimpleNamespace(method="POST", url="https://api.anthropic.com/v1/messages"))
    with pytest.raises(JudgeError):
        judge(tmp_path, FakeClient(exc=exc))(POSTING, resume)
    assert "error" in only_log(tmp_path)


def test_requests_are_independent_and_stateless(tmp_path, resume):
    client = FakeClient([FakeMessage(json.dumps(GOOD)) for _ in range(3)])
    j = judge(tmp_path, client)
    ids = {j(POSTING, resume, purpose="sampling").call_id for _ in range(3)}
    assert len(ids) == 3 and len(list(tmp_path.glob("*.json"))) == 3
    for req in client.requests:
        assert len(req["messages"]) == 1 and req["messages"][0]["role"] == "user"
        assert req == client.requests[0]  # identical request every time, no accumulated history
        assert "temperature" not in req  # unsupported on current models; never silently set


def test_api_key_never_written_to_logs(tmp_path, resume, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", API_KEY)
    judge(tmp_path, FakeClient([FakeMessage(json.dumps(GOOD))]))(POSTING, resume)
    assert API_KEY not in next(tmp_path.glob("*.json")).read_text()
