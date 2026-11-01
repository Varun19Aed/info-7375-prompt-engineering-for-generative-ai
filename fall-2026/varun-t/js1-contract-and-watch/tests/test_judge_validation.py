import json

import pytest

from jobagent.judge import validate_judgment
from jobagent.models import Posting

POSTING = Posting(id="42", title="Frontend Engineer", description="You will build UIs with React and TypeScript.", url="https://x.test/42")


def good(**over):
    d = {
        "posting_id": "42",
        "verdict": "relevant",
        "resume_evidence": [{"field": "skills", "value": "React"}],
        "posting_evidence": [{"field": "title", "value": "Frontend Engineer"}],
        "justification": "Resume skills has React; posting title is Frontend Engineer.",
    }
    d.update(over)
    return json.dumps(d)


def errors(raw, resume):
    r = validate_judgment(raw, POSTING, resume)
    assert not r.ok and r.judgment is None
    return " | ".join(r.errors)


def test_accepts_valid(resume):
    r = validate_judgment(good(), POSTING, resume)
    assert r.ok and r.judgment["verdict"] == "relevant"


def test_rejects_invalid_json_and_fences_and_non_objects(resume):
    assert "invalid_json" in errors("not json", resume)
    assert "invalid_json" in errors("```json\n" + good() + "\n```", resume)
    assert "invalid_json" in errors("[1, 2]", resume)
    assert "invalid_json" in errors("", resume)


@pytest.mark.parametrize("field", ["posting_id", "verdict", "resume_evidence", "posting_evidence", "justification"])
def test_rejects_missing_fields(resume, field):
    d = json.loads(good())
    del d[field]
    assert "schema" in errors(json.dumps(d), resume)


def test_rejects_unsupported_verdict(resume):
    assert "schema" in errors(good(verdict="maybe"), resume)
    assert "schema" in errors(good(verdict="Relevant"), resume)


def test_rejects_extra_fields(resume):
    assert "schema" in errors(good(confidence=0.9), resume)


def test_rejects_mismatched_posting_id(resume):
    assert "posting_id_mismatch" in errors(good(posting_id="43"), resume)


def test_rejects_empty_evidence(resume):
    assert "schema" in errors(good(resume_evidence=[]), resume)
    assert "schema" in errors(good(posting_evidence=[]), resume)


def test_rejects_resume_evidence_not_in_resume(resume):
    assert "resume_evidence_unsupported" in errors(good(resume_evidence=[{"field": "skills", "value": "Haskell"}]), resume)
    assert "resume_evidence_unsupported" in errors(good(resume_evidence=[{"field": "years_experience", "value": "9"}]), resume)
    assert "resume_evidence_unsupported" in errors(good(resume_evidence=[{"field": "email", "value": "test.persona@example.com"}]), resume)


def test_accepts_years_experience_as_int_or_string(resume):
    for v in (4, "4"):
        d = good(resume_evidence=[{"field": "years_experience", "value": v}], justification="years_experience is 4 and title is Frontend Engineer")
        assert validate_judgment(d, POSTING, resume).ok


def test_rejects_posting_evidence_not_in_posting(resume):
    assert "posting_evidence_unsupported" in errors(good(posting_evidence=[{"field": "title", "value": "Staff Rust Wizard"}]), resume)
    assert "posting_evidence_unsupported" in errors(good(posting_evidence=[{"field": "description", "value": "Requires 10 years of Rust"}]), resume)
    assert "posting_evidence_unsupported" in errors(good(posting_evidence=[{"field": "salary", "value": "Frontend"}]), resume)


def test_evidence_in_the_wrong_posting_field_is_rejected(resume):
    assert "posting_evidence_unsupported" in errors(good(posting_evidence=[{"field": "title", "value": "build UIs with React"}]), resume)


def test_posting_evidence_matching_is_case_and_whitespace_insensitive(resume):
    d = good(posting_evidence=[{"field": "description", "value": "BUILD  UIs   with react"}], justification="Resume skills has React; posting description has BUILD  UIs   with react.")
    assert validate_judgment(d, POSTING, resume).ok
