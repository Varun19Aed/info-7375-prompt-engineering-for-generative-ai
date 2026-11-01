import html
import json
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator

from jobagent.errors import PostingValidationError

RESUME_FIELDS = ("skills", "target_roles", "years_experience")


class Resume(BaseModel):
    """Fictional persona only: the validators refuse anything that looks like a real person's contact data."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1)
    email: str
    phone: str
    skills: list[str] = Field(min_length=1)
    target_roles: list[str] = Field(min_length=1)
    years_experience: int = Field(ge=0, le=60)

    @field_validator("email")
    @classmethod
    def _example_email(cls, v):
        if not re.fullmatch(r"[^@\s]+@example\.com", v, flags=re.IGNORECASE):
            raise ValueError("email must be @example.com (fictional personas only)")
        return v

    @field_validator("phone")
    @classmethod
    def _555_phone(cls, v):
        if not re.fullmatch(r"[\d\s()+.\-]{7,20}", v) or not re.search(r"(?<!\d)555(?!\d)", v):
            raise ValueError("phone must be a fictional 555 number")
        return v

    def model_view(self) -> dict:
        """The only resume fields ever sent to the model: no name, email or phone."""
        return {f: getattr(self, f) for f in RESUME_FIELDS}


def load_resume(path: Path) -> Resume:
    return Resume.model_validate(json.loads(Path(path).read_text()))


class Posting(BaseModel):
    id: str
    title: str
    description: str
    url: str


class ParsedBoard(BaseModel):
    postings: list[Posting]
    invalid: list[dict]
    duplicates: list[str]


_BLOCK_TAG = re.compile(r"<\s*(?:br|/p|/li|/div|/h\d|/ul|/ol|/tr)[^>]*>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")


def clean_description(content: str) -> str:
    text = html.unescape(content)  # Greenhouse returns escaped HTML
    text = _TAG.sub("", _BLOCK_TAG.sub("\n", text))
    text = html.unescape(text)
    lines = (re.sub(r"[ \t\r\f\v ]+", " ", ln).strip() for ln in text.split("\n"))
    return "\n".join(ln for ln in lines if ln)


def _id_of(raw) -> str | None:
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int) and raw >= 0:
        return str(raw)
    if isinstance(raw, str) and raw.isdigit():
        return raw
    return None


def parse_postings(payload) -> ParsedBoard:
    """Validate a Greenhouse board response. Per-posting problems are reported, never defaulted into a verdict."""
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise PostingValidationError("malformed board response: expected an object with a 'jobs' list")
    postings, invalid, duplicates, seen = [], [], [], set()
    for job in payload["jobs"]:
        if not isinstance(job, dict):
            invalid.append({"id": None, "reason": "posting is not an object"})
            continue
        pid = _id_of(job.get("id"))
        if pid is None:
            invalid.append({"id": None, "reason": "missing or invalid id"})
            continue
        if pid in seen:
            duplicates.append(pid)
            continue
        seen.add(pid)
        title = job.get("title")
        content = job.get("content")
        url = job.get("absolute_url")
        description = clean_description(content) if isinstance(content, str) else ""
        problems = []
        if not isinstance(title, str) or not title.strip():
            problems.append("missing title")
        if not description:
            problems.append("missing description")
        if not isinstance(url, str) or not url.startswith("https://"):
            problems.append("missing https url")
        if problems:
            invalid.append({"id": pid, "reason": "; ".join(problems)})
            continue
        postings.append(Posting(id=pid, title=title.strip(), description=description, url=url))
    return ParsedBoard(postings=postings, invalid=invalid, duplicates=duplicates)
