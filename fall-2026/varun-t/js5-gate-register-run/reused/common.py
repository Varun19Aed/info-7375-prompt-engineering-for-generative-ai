"""Shared helpers for the JS4 agent (PLAN.md v1.1).

Standard library only. Nothing in this module touches the network.
"""
import sys

sys.dont_write_bytecode = True  # never write __pycache__ into the project

import hashlib
import html
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN_REAL = "real"
RUN_SEEDED = "seeded_replay"
WORKERS = ("gitlab", "palantir")
COMPANY = {"gitlab": "GitLab", "palantir": "Palantir"}
SNAPSHOT_FILE = {"gitlab": "data/raw/00.json", "stripe": "data/raw/01.json", "palantir": "data/raw/02.json"}
LABELS = ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT")
ZERO_HASH = "0" * 64


# ---------------------------------------------------------------- hashing / json
def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon_json(obj):
    """Canonical JSON bytes: sorted keys, no spaces, UTF-8, no ASCII escaping."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def pretty_json(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_budgets(path=None):
    return load_json(path or ROOT / "budgets.json")


def _fsync_dir(directory):
    fd = os.open(str(directory), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write_bytes(path, data):
    """Write to a temp file in the same directory, fsync, atomically replace, fsync the directory."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp.%d" % os.getpid())
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    _fsync_dir(path.parent)


def write_new(path, data):
    """Create a file that must not exist yet (append-only evidence). Raises FileExistsError."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())


def write_json_new(path, obj):
    write_new(path, pretty_json(obj))


def append_line(path, obj):
    """Append one JSON line (append-only logs, ledgers)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "ab") as fh:
        fh.write(canon_json(obj) + b"\n")
        fh.flush()
        os.fsync(fh.fileno())


def read_lines(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


# ---------------------------------------------------------------- clock
def no_sleep(_seconds):
    """Injectable sleeper that does not sleep (tests; picklable for spawned workers)."""
    return None


class Clock:
    """Real UTC clock. Tests inject FixedClock instead."""

    def now(self):
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class FixedClock:
    """Deterministic logical clock: tick 1, 2, 3 ... (used by tests and seeded replay)."""

    def __init__(self, prefix="tick"):
        self.n = 0
        self.prefix = prefix

    def now(self):
        self.n += 1
        return "%s-%06d" % (self.prefix, self.n)


# ---------------------------------------------------------------- normalisation N1
_TAG = re.compile(r"<[^>]+>")
_HTML_NAMES = {"additional", "description", "descriptionBody", "opening", "content"}


def is_html_pointer(pointer):
    """HTML fields: additional, description, descriptionBody, opening, content (and lists[].content)."""
    last = pointer.rstrip("/").split("/")[-1] if pointer else ""
    return last in _HTML_NAMES


def n1(text, html_field=False):
    """Normalisation N1 (PLAN section 7.3). Case and punctuation are preserved."""
    s = text if isinstance(text, str) else str(text)
    if html_field:
        s = html.unescape(_TAG.sub(" ", html.unescape(s)))
    s = unicodedata.normalize("NFC", s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def sentences(normalised_text):
    """Split already-normalised text into sentences. Every piece is a substring of the input."""
    return [p for p in re.split(r"(?<=[.!?])\s+", normalised_text) if p]


# ---------------------------------------------------------------- JSON pointers
def resolve_pointer(doc, pointer):
    """RFC 6901 style pointer. '' means the whole document. Raises KeyError if absent."""
    if pointer in ("", None):
        return doc
    if not pointer.startswith("/"):
        raise KeyError(pointer)
    cur = doc
    for raw in pointer[1:].split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            try:
                cur = cur[int(key)]
            except (ValueError, IndexError):
                raise KeyError(pointer)
        elif isinstance(cur, dict):
            if key not in cur:
                raise KeyError(pointer)
            cur = cur[key]
        else:
            raise KeyError(pointer)
    return cur


def field_value_text(value, pointer):
    """Text used for quote matching: N1 for strings, str() for scalars."""
    if isinstance(value, str):
        return n1(value, is_html_pointer(pointer))
    if isinstance(value, bool) or value is None or isinstance(value, (int, float)):
        return str(value)
    raise TypeError("field is not a scalar or string")


def records_in(doc):
    """Records inside a parsed capture or snapshot file: list, {'jobs': [...]}, {'records': [...]} or one object."""
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        if isinstance(doc.get("jobs"), list):
            return doc["jobs"]
        if isinstance(doc.get("records"), list):
            return doc["records"]
        if "id" in doc:
            return [doc]
    return []


def rid(record):
    """A record's own id as a string."""
    return str(record.get("id")) if isinstance(record, dict) else ""


# ---------------------------------------------------------------- text fields of a posting
def text_fields(record, worker):
    """(pointer, normalised_text) for every free-text field of a posting, in a fixed order."""
    out = []
    if not isinstance(record, dict):
        return out
    if worker == "palantir":
        if isinstance(record.get("descriptionPlain"), str):
            out.append(("/descriptionPlain", n1(record["descriptionPlain"])))
        for i, item in enumerate(record.get("lists") or []):
            if isinstance(item, dict):
                if isinstance(item.get("text"), str):
                    out.append(("/lists/%d/text" % i, n1(item["text"])))
                if isinstance(item.get("content"), str):
                    out.append(("/lists/%d/content" % i, n1(item["content"], True)))
        if isinstance(record.get("additionalPlain"), str):
            out.append(("/additionalPlain", n1(record["additionalPlain"])))
    else:
        if isinstance(record.get("content"), str):
            out.append(("/content", n1(record["content"], True)))
    return [(p, t) for p, t in out if t]


def paths_for(run_dir):
    """Layout of one run directory (real run or seeded replay inputs)."""
    run_dir = Path(run_dir)
    return {
        "root": run_dir,
        "manifest": run_dir / "manifest.json",
        "snapshot_ids": run_dir / "snapshot_ids.json",
        "boilerplate": run_dir / "boilerplate.json",
        "scores": run_dir / "scores.json",
        "candidates": run_dir / "candidates.json",
        "notes": run_dir / "notes.json",
        "raw": run_dir / "raw",
    }
