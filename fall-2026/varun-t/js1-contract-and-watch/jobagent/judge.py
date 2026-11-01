"""Claude judgment: one independent, stateless request per call; strict validation against the supplied inputs;
every actual call is written to an immutable log. Never fabricates output when credentials are missing."""
import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal, Union

import anthropic
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, ValidationError

from jobagent import config
from jobagent.errors import CredentialsError, JudgeError, JobAgentError
from jobagent.evidence import sha256, stamp, utcnow, write_immutable
from jobagent.models import RESUME_FIELDS, Posting, Resume

POSTING_FIELDS = ("title", "description")


@dataclass
class PromptSpec:
    name: str
    text: str
    sha256: str


def load_prompt(name: str) -> PromptSpec:
    if not re.fullmatch(r"[a-z0-9_-]+", name):
        raise JobAgentError(f"invalid prompt name {name!r}")
    path = config.PROMPT_DIR / f"{name}.txt"
    if not path.is_file():
        raise JobAgentError(f"no such prompt: {path}")
    text = path.read_text()
    return PromptSpec(name, text, sha256(text.encode()))


def capped_description(posting: Posting) -> str:
    return posting.description[: config.MAX_DESCRIPTION_CHARS]


def build_request_text(prompt_text: str, resume: Resume, posting: Posting) -> str:
    """Only skills, target_roles and years_experience leave the machine: never name, email or phone."""
    resume_json = json.dumps(resume.model_view(), ensure_ascii=False, indent=2)
    posting_json = json.dumps({"id": posting.id, "title": posting.title, "description": capped_description(posting)}, ensure_ascii=False, indent=2)
    return prompt_text.replace("{{RESUME_JSON}}", resume_json).replace("{{POSTING_JSON}}", posting_json)


class EvidenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: StrictStr
    value: Union[StrictStr, StrictInt]


class ModelJudgment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    posting_id: Union[StrictStr, StrictInt]
    verdict: Literal["relevant", "not_relevant"]
    resume_evidence: list[EvidenceItem] = Field(min_length=1)
    posting_evidence: list[EvidenceItem] = Field(min_length=1)
    justification: StrictStr = Field(min_length=1)


@dataclass
class ValidationResult:
    ok: bool
    judgment: dict | None
    errors: list[str]


def _norm(value) -> str:
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def _resume_value_supported(resume: Resume, field: str, value) -> bool:
    if field == "years_experience":
        return str(value).strip() == str(resume.years_experience)
    return _norm(value) in {_norm(v) for v in getattr(resume, field)}


def validate_judgment(raw_text: str, posting: Posting, resume: Resume) -> ValidationResult:
    """Reject invalid JSON, missing/extra fields, bad verdicts, wrong ids, empty or unsupported evidence,
    and justifications that do not name both a resume field and a posting field with their real values."""
    try:
        obj = json.loads(raw_text)
    except ValueError as e:
        return ValidationResult(False, None, [f"invalid_json: {e}"])
    if not isinstance(obj, dict):
        return ValidationResult(False, None, ["invalid_json: top-level value must be one JSON object"])
    try:
        j = ModelJudgment.model_validate(obj)
    except ValidationError as e:
        return ValidationResult(False, None, ["schema: " + "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())])

    errors = []
    if str(j.posting_id) != posting.id:
        errors.append(f"posting_id_mismatch: got {j.posting_id!r}, expected {posting.id!r}")

    good_resume = []
    for item in j.resume_evidence:
        if item.field in RESUME_FIELDS and _resume_value_supported(resume, item.field, item.value):
            good_resume.append(item)
        else:
            errors.append(f"resume_evidence_unsupported: {item.field}={item.value!r} is not in the supplied candidate profile")

    sources = {"title": _norm(posting.title), "description": _norm(capped_description(posting))}
    good_posting = []
    for item in j.posting_evidence:
        quote = _norm(item.value)
        if item.field in POSTING_FIELDS and len(quote) >= 3 and quote in sources[item.field]:
            good_posting.append(item)
        else:
            errors.append(f"posting_evidence_unsupported: {item.field}={item.value!r} is not in the supplied posting")

    text = _norm(j.justification)
    names = lambda items: any(_norm(i.field) in text and _norm(i.value) in text for i in items)
    if not names(good_resume):
        errors.append("justification_missing_resume_field_value: must name a supported resume field and its value")
    if not names(good_posting):
        errors.append("justification_missing_posting_field_value: must name a supported posting field and its quoted value")
    return ValidationResult(not errors, None if errors else j.model_dump(), errors)


@dataclass
class JudgeOutcome:
    ok: bool
    judgment: dict | None
    errors: list[str]
    call_id: str
    call_log: str | None
    raw_text: str
    extra: dict = field(default_factory=dict)  # merged into model_judgment; manual judgments put their provenance here


class Judge:
    def __init__(self, client=None, model: str = config.DEFAULT_MODEL, call_dir: Path = config.CALL_DIR, prompt: PromptSpec | None = None, max_tokens: int = config.MAX_TOKENS):
        self._client = client
        self.model, self.call_dir, self.max_tokens = model, Path(call_dir), max_tokens
        self.prompt = prompt or load_prompt("baseline")

    def _get_client(self):
        if self._client is None:
            self._client = anthropic.Anthropic()  # resolves ANTHROPIC_API_KEY / profile itself
        return self._client

    def __call__(self, posting: Posting, resume: Resume, purpose: str = "evaluate") -> JudgeOutcome:
        text = build_request_text(self.prompt.text, resume, posting)
        request = {"model": self.model, "max_tokens": self.max_tokens, "messages": [{"role": "user", "content": text}]}
        call_id, requested_at = uuid.uuid4().hex, utcnow()
        record = {
            "call_id": call_id,
            "purpose": purpose,
            "posting_id": posting.id,
            "prompt_name": self.prompt.name,
            "prompt_sha256": self.prompt.sha256,
            "request_text": text,
            "description_truncated": len(posting.description) > config.MAX_DESCRIPTION_CHARS,
            "requested_model": self.model,
            "max_tokens": self.max_tokens,
            "sampling_parameters": "none set (SDK/model defaults)",
            "requested_at": requested_at.isoformat(),
        }
        try:
            message = self._get_client().messages.create(**request)  # a fresh single-message request: no shared history
        except TypeError as e:
            if "authentication" in str(e).lower():
                raise CredentialsError("no Anthropic credentials found: set ANTHROPIC_API_KEY (or `ant auth login`); nothing was fabricated") from e
            raise
        except anthropic.AuthenticationError as e:
            self._write(record, requested_at, error=f"AuthenticationError: {e}")
            raise CredentialsError("Anthropic rejected the credentials") from e
        except anthropic.APIError as e:
            self._write(record, requested_at, error=f"{type(e).__name__}: {e}")
            raise JudgeError(f"model call failed ({type(e).__name__}); state not advanced") from e

        responded_at = utcnow()
        raw_text = "".join(b.text for b in message.content if getattr(b, "type", None) == "text")
        stop_reason = getattr(message, "stop_reason", None)
        result = validate_judgment(raw_text, posting, resume)
        errors = list(result.errors)
        if stop_reason != "end_turn":
            errors.append(f"stop_reason: {stop_reason!r} (response incomplete or declined)")
        ok = result.ok and stop_reason == "end_turn"
        usage = getattr(message, "usage", None)
        record.update(
            responded_at=responded_at.isoformat(),
            response_model=getattr(message, "model", None),
            response_id=getattr(message, "id", None),
            stop_reason=stop_reason,
            usage=usage.model_dump() if hasattr(usage, "model_dump") else None,
            response_raw=message.model_dump_json(),
            response_text=raw_text,
            validation={"ok": ok, "errors": errors},
        )
        path = self._write(record, requested_at)
        return JudgeOutcome(ok, result.judgment if ok else None, errors, call_id, str(path), raw_text)

    def _write(self, record: dict, requested_at: datetime, error: str | None = None) -> Path:
        if error:
            record["error"] = error
            record["responded_at"] = utcnow().isoformat()
        self.call_dir.mkdir(parents=True, exist_ok=True)
        path = self.call_dir / f"{stamp(requested_at)}__{record['posting_id']}__{record['call_id'][:8]}.json"
        write_immutable(path, json.dumps(record, indent=2, ensure_ascii=False).encode())
        return path
