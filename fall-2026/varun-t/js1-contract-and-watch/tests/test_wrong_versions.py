"""CONTRACT.md section 5: required tests for wrong versions A and B."""
import pytest

from jobagent.judge import validate_judgment
from jobagent.models import Posting
from jobagent.pipeline import run_snapshot
from tests.support import FakeJudge, make_job, make_payload


def test_wrong_version_A_verdicts_titles_justifications_stay_with_their_posting_id(tmp_path, resume):
    """IDs ascend while titles DESCEND alphabetically, and relevant/not_relevant alternate, so any
    code that sorts titles independently of IDs/verdicts will visibly mismatch."""
    base = [make_job(1, "Zed Frontend Engineer", "React."), make_job(2, "Mid Account Manager", "Sales."), make_job(3, "Alpha Frontend Developer", "React.")]
    extra = [make_job(10, "Zulu Frontend Engineer", "React."), make_job(11, "Mike Sales Rep", "Cold calls."), make_job(12, "Alpha Web Developer React", "React."), make_job(13, "Delta Frontend Lead", "TypeScript.")]
    state, src = tmp_path / "s.json", {"kind": "real_fetch"}
    run_snapshot(make_payload(base), src, state, resume, FakeJudge(), "gitlab")
    report = run_snapshot(make_payload(extra), src, state, resume, FakeJudge(), "gitlab")

    source_title = {str(j["id"]): j["title"] for j in extra}
    assert len(report["new_postings"]) == 4
    for rec in report["new_postings"]:
        pid, title = rec["posting_id"], rec["title"]
        assert title == source_title[pid]
        assert rec["deterministic_record"]["posting_id"] == pid
        assert title in rec["deterministic_record"]["justification"]
        assert rec["model_judgment"]["posting_id"] == pid
        assert title in rec["model_judgment"]["justification"]  # FakeJudge embeds the title it was given
        expect = "relevant" if "frontend" in title.lower() else "not_relevant"
        assert rec["model_judgment"]["verdict"] == expect


POSTING = Posting(id="42", title="Frontend Engineer", description="You will build UIs with React and TypeScript.", url="https://x.test/42")


def judgment(**over):
    base = {
        "posting_id": "42",
        "verdict": "relevant",
        "resume_evidence": [{"field": "skills", "value": "React"}],
        "posting_evidence": [{"field": "description", "value": "build UIs with React"}],
        "justification": "Resume skills lists React and the posting description says 'build UIs with React'.",
    }
    base.update(over)
    import json
    return json.dumps(base)


def test_good_judgment_is_accepted(resume):
    assert validate_judgment(judgment(), POSTING, resume).ok


def test_wrong_version_B_generic_justification_rejected_even_with_valid_evidence_lists(resume):
    r = validate_judgment(judgment(justification="This is a good fit."), POSTING, resume)
    assert not r.ok
    assert any("justification_missing_resume" in e for e in r.errors)
    assert any("justification_missing_posting" in e for e in r.errors)


def test_justification_naming_only_resume_side_is_rejected(resume):
    r = validate_judgment(judgment(justification="Resume skills includes React, so it fits."), POSTING, resume)
    assert not r.ok and any("justification_missing_posting" in e for e in r.errors)


def test_justification_naming_only_posting_side_is_rejected(resume):
    r = validate_judgment(judgment(justification="The posting description says 'build UIs with React'."), POSTING, resume)
    assert not r.ok and any("justification_missing_resume" in e for e in r.errors)
