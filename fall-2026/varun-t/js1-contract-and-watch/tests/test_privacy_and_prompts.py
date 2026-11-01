import difflib
import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from jobagent.judge import build_request_text, load_prompt
from jobagent.models import Posting, Resume, load_resume
from tests.support import RESUME

ROOT = Path(__file__).resolve().parent.parent
POSTING = Posting(id="1", title="Frontend Engineer", description="React.", url="https://x.test/1")


def test_shipped_persona_is_fictional():
    r = load_resume(ROOT / "data" / "resume.json")
    assert r.email.endswith("@example.com") and re.search(r"(?<!\d)555(?!\d)", r.phone)


@pytest.mark.parametrize("email", ["jane@gmail.com", "jane@example.com.evil.org", "jane@northeastern.edu", "jane@Example.org"])
def test_real_looking_email_rejected(email):
    with pytest.raises(ValidationError):
        Resume(**{**RESUME, "email": email})


@pytest.mark.parametrize("phone", ["617-253-1000", "+1 212 555 1234 99x", "not a phone", "415-123-4567"])
def test_non_555_phone_rejected(phone):
    with pytest.raises(ValidationError):
        Resume(**{**RESUME, "phone": phone})


def test_example_email_is_case_insensitive_but_exact_domain():
    assert Resume(**{**RESUME, "email": "A.B@EXAMPLE.COM"})


def test_resume_with_unknown_fields_rejected():
    with pytest.raises(ValidationError):
        Resume(**{**RESUME, "home_address": "1 Main St"})


@pytest.mark.parametrize("prompt", ["baseline", "revision"])
def test_prompt_sent_to_model_has_no_name_email_or_phone(resume, prompt):
    text = build_request_text(load_prompt(prompt).text, resume, POSTING)
    for private in (resume.name, resume.email, resume.phone, "example.com"):
        assert private not in text
    assert "years_experience" in text and "React" in text


def test_real_resume_filenames_are_gitignored():
    gi = (ROOT / ".gitignore").read_text()
    assert "data/resume.real*.json" in gi and ".env" in gi


def test_no_api_key_material_in_repo():
    for p in ROOT.rglob("*"):
        if p.is_file() and not any(x in p.parts for x in (".git", ".venv", "venv", "__pycache__", ".pytest_cache", "raw")) and p.suffix in {".py", ".md", ".json", ".txt", ".csv", ".sh", ".ini"}:
            assert not re.search(r"sk-ant-[A-Za-z0-9_-]{40,}", p.read_text(errors="ignore")), p  # same pattern as scripts/verify_zip.py


def test_revision_prompt_changes_exactly_one_instruction_line():
    a = load_prompt("baseline").text.splitlines()
    b = load_prompt("revision").text.splitlines()
    assert len(a) == len(b)
    changed = [(x, y) for x, y in zip(a, b) if x != y]
    assert len(changed) == 1
    assert changed[0][0].startswith("4.") and changed[0][1].startswith("4.")
