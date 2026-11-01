"""Deterministic relevance rule: CONTRACT.md section 4. No model involved."""
import re
from typing import Literal

from pydantic import BaseModel

from jobagent.errors import PostingValidationError
from jobagent.models import Posting, Resume

TITLE_PHRASES = ("frontend", "front-end", "full stack", "full-stack", "software engineer", "web developer")

_YEARS = re.compile(r"(\d{1,2})(?:\s*(?:-|–|—|to)\s*\d{1,2})?\s*(?:\+|plus)?\s*(?:years?|yrs?)\b", re.IGNORECASE)
_YEARWORD = re.compile(r"\b(?:years?|yrs?)\b", re.IGNORECASE)
_EXPERIENCE = re.compile(r"\bexperience\b", re.IGNORECASE)
_SOFT = re.compile(r"\b(?:prefer(?:red)?|nice to have|bonus|a plus|ideally|desirable)\b", re.IGNORECASE)


class RuleResult(BaseModel):
    record_type: Literal["deterministic_rule"] = "deterministic_rule"
    posting_id: str
    verdict: Literal["relevant", "not_relevant"]
    title_match: str | None
    skill_match: dict | None
    experience: dict
    justification: str


def parse_experience(description: str) -> tuple[list[int], list[str]]:
    """Return (explicit minimum-year requirements, manual-review notes).
    Only a digit followed by years, in a sentence that also says 'experience', counts. A range such as
    '3-5 years' contributes its lower bound. Anything else that mentions years of experience is flagged, never guessed."""
    required, notes = [], []
    for sentence in re.split(r"\n|;|\.(?=\s|$)", description):
        if not (_EXPERIENCE.search(sentence) and _YEARWORD.search(sentence)):
            continue
        matches = list(_YEARS.finditer(sentence))
        snippet = sentence.strip()[:120]
        if not matches:
            notes.append(f'could not parse a year count from: "{snippet}"')
        elif _SOFT.search(sentence):
            notes.append(f'preferred/optional years not counted as a requirement: "{snippet}"')
        else:
            required.extend(int(m.group(1)) for m in matches)
    return required, notes


def _find_skill(resume: Resume, title: str, description: str):
    for skill in resume.skills:
        pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])", re.IGNORECASE)
        for where, text in (("title", title), ("description", description)):
            m = pattern.search(text)
            if m:
                return {"skill": skill, "where": where, "matched_text": m.group(0)}
    return None


def rule_verdict(posting: Posting, resume: Resume) -> RuleResult:
    if not posting.title.strip() or not posting.description.strip():
        raise PostingValidationError(f"posting {posting.id}: missing title or description")
    lowered = posting.title.casefold()
    title_match = next((p for p in TITLE_PHRASES if p in lowered), None)
    skill_match = _find_skill(resume, posting.title, posting.description)
    required, notes = parse_experience(posting.description)
    required_years = max(required) if required else None
    passes = required_years is None or required_years <= resume.years_experience
    experience = {
        "required_years": required_years,
        "all_requirements_found": required,
        "resume_years": resume.years_experience,
        "passes": passes,
        "manual_review": bool(notes),
        "review_notes": notes,
    }
    verdict = "relevant" if (title_match and skill_match and passes) else "not_relevant"

    parts = [
        f'title "{posting.title}" contains "{title_match}"' if title_match else f'title "{posting.title}" contains none of the required phrases',
        f'resume skill "{skill_match["skill"]}" found in posting {skill_match["where"]}'
        if skill_match
        else f"no resume skill ({', '.join(resume.skills)}) found as a whole word in title or description",
        (f"posting requires {required_years} years (largest of {required}) vs resume years_experience {resume.years_experience}: {'passes' if passes else 'fails'}")
        if required_years is not None
        else f"no explicit minimum-years requirement parsed; resume years_experience {resume.years_experience}: passes",
    ]
    if notes:
        parts.append("MANUAL REVIEW: " + " | ".join(notes))
    return RuleResult(
        posting_id=posting.id,
        verdict=verdict,
        title_match=title_match,
        skill_match=skill_match,
        experience=experience,
        justification="; ".join(parts),
    )
