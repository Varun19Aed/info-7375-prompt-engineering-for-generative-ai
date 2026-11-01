"""Shared test helpers. Every posting here is a SYNTHETIC test fixture, never real evidence."""
import html
import json

from jobagent.judge import JudgeOutcome

RESUME = dict(
    name="Test Persona",
    email="test.persona@example.com",
    phone="555-0100",
    skills=["React", "TypeScript", "JavaScript", "Node.js"],
    target_roles=["Frontend Engineer", "Full Stack Engineer"],
    years_experience=4,
)


def make_job(job_id, title, text, url=None):
    """Mimic Greenhouse: `content` is HTML-escaped HTML."""
    return {
        "id": job_id,
        "title": title,
        "absolute_url": url or f"https://example.test/jobs/{job_id}",
        "content": html.escape(f"<p>{text}</p>"),
    }


def make_payload(jobs):
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode()


class FakeResponse:
    def __init__(self, status=200, body=b"", headers=None):
        self.status_code = status
        self.content = body
        self.headers = headers or {}


class FakeSession:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.responses.pop(0)


class FakeJudge:
    """Stands in for the Claude judge. Output is derived from the posting it is given."""

    def __init__(self, ok=True, exc=None):
        self.ok, self.exc, self.calls = ok, exc, []

    def __call__(self, posting, resume, purpose="evaluate"):
        self.calls.append(posting.id)
        if self.exc:
            raise self.exc
        if not self.ok:
            return JudgeOutcome(False, None, ["schema: fake"], f"fake-{posting.id}", None, "")
        verdict = "relevant" if "frontend" in posting.title.lower() else "not_relevant"
        judgment = {
            "posting_id": posting.id,
            "verdict": verdict,
            "resume_evidence": [{"field": "skills", "value": "React"}],
            "posting_evidence": [{"field": "title", "value": posting.title}],
            "justification": f"fake judgment for title: {posting.title}",
        }
        return JudgeOutcome(True, judgment, [], f"fake-{posting.id}", None, "")
