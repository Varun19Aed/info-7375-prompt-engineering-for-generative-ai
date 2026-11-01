import pytest

from jobagent.errors import PostingValidationError
from jobagent.models import Posting, parse_postings
from jobagent.rules import rule_verdict
from tests.support import make_job, make_payload
import json


def posting(title="Frontend Engineer", desc="We use React daily.", pid="1"):
    return Posting(id=pid, title=title, description=desc, url="https://example.test/1")


@pytest.mark.parametrize("title", ["Frontend Engineer", "FRONT-END Dev", "Senior Full Stack Dev", "full-stack engineer", "Software Engineer II", "Web Developer"])
def test_title_phrases_match_case_insensitively(resume, title):
    r = rule_verdict(posting(title=title), resume)
    assert r.verdict == "relevant" and r.title_match


def test_non_matching_title_not_relevant(resume):
    r = rule_verdict(posting(title="Account Executive"), resume)
    assert r.verdict == "not_relevant" and r.title_match is None


def test_skill_must_be_whole_word(resume):
    resume = resume.model_copy(update={"skills": ["Java"]})
    assert rule_verdict(posting(desc="We write JavaScript."), resume).verdict == "not_relevant"
    assert rule_verdict(posting(desc="We write Java."), resume).verdict == "relevant"


def test_multiword_skill_exact_phrase(resume):
    resume = resume.model_copy(update={"skills": ["machine learning"]})
    assert rule_verdict(posting(desc="Machine Learning experience"), resume).verdict == "relevant"
    assert rule_verdict(posting(desc="machine and learning"), resume).verdict == "not_relevant"


def test_skill_can_match_in_title(resume):
    r = rule_verdict(posting(title="React Frontend Engineer", desc="Nothing relevant here."), resume)
    assert r.verdict == "relevant" and r.skill_match["where"] == "title"


@pytest.mark.parametrize(
    "desc,required,verdict",
    [
        ("React. Requires 5+ years of experience.", 5, "not_relevant"),
        ("React. 4 years of experience required.", 4, "relevant"),  # equal passes
        ("React. 3 years of experience; 6 years of experience in a lead role.", 6, "not_relevant"),  # largest wins
        ("React. At least 2 years of professional experience.", 2, "relevant"),
        ("React. No explicit requirement.", None, "relevant"),
    ],
)
def test_experience_comparison(resume, desc, required, verdict):
    r = rule_verdict(posting(desc=desc), resume)
    assert r.experience["required_years"] == required and r.verdict == verdict


@pytest.mark.parametrize(
    "desc",
    ["React. Several years of experience needed.", "React. Five years of experience required.", "React. 8+ years of experience preferred."],
)
def test_unparseable_or_ambiguous_experience_flagged_not_invented(resume, desc):
    r = rule_verdict(posting(desc=desc), resume)
    assert r.experience["manual_review"] is True
    assert r.experience["required_years"] is None  # no number was invented


def test_justification_names_title_skill_and_experience(resume):
    r = rule_verdict(posting(desc="React. Requires 2 years of experience."), resume)
    j = r.justification
    assert "Frontend Engineer" in j and "React" in j and "2" in j and "4" in j


def test_missing_title_or_description_is_validation_failure_not_positive(resume):
    with pytest.raises(PostingValidationError):
        rule_verdict(posting(title=" "), resume)
    payload = json.loads(make_payload([{"id": 5, "title": "Frontend Engineer", "absolute_url": "https://x.test/5"}]))
    parsed = parse_postings(payload)
    assert parsed.postings == [] and parsed.invalid[0]["id"] == "5"


def test_html_is_stripped_and_unescaped():
    parsed = parse_postings(json.loads(make_payload([make_job(7, "Web Developer", "Use <b>React</b> &amp; CSS")])))
    assert parsed.postings[0].description == "Use React & CSS"
