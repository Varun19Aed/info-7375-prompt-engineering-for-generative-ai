"""Immutable evidence files. Every evidence JSON has a sidecar `<stem>.meta.json` holding its kind and sha256."""
import hashlib
import json
import os
import random
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from jobagent.errors import JobAgentError
from jobagent.models import _id_of, parse_postings

KINDS = ("real_fetch", "constructed_mutation")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def stamp(now: datetime) -> str:
    return now.strftime("%Y%m%dT%H%M%S%fZ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_immutable(path: Path, data: bytes) -> None:
    """Exclusive-create (raises FileExistsError rather than overwrite), then make read-only."""
    with open(path, "xb") as f:
        f.write(data)
    os.chmod(path, 0o444)


def sidecar_path(path: Path) -> Path:
    return path.with_name(path.stem + ".meta.json")


def save_evidence(path: Path, raw: bytes, meta: dict) -> dict:
    meta = {**meta, "file": path.name, "sha256": sha256(raw), "bytes": len(raw)}
    write_immutable(path, raw)
    write_immutable(sidecar_path(path), json.dumps(meta, indent=2, sort_keys=True).encode())
    return meta


@dataclass
class Evidence:
    path: Path
    raw: bytes
    meta: dict

    @property
    def kind(self) -> str:
        return self.meta["kind"]


def load_evidence(path: Path) -> Evidence:
    """Refuse any input whose provenance cannot be checked (no sidecar, bad hash, unknown kind)."""
    path = Path(path)
    side = sidecar_path(path)
    if not path.is_file() or not side.is_file():
        raise JobAgentError(f"{path}: evidence file or its .meta.json sidecar is missing; refusing unlabeled input")
    meta = json.loads(side.read_text())
    raw = path.read_bytes()
    if meta.get("kind") not in KINDS:
        raise JobAgentError(f"{side}: unknown evidence kind {meta.get('kind')!r}")
    if sha256(raw) != meta.get("sha256"):
        raise JobAgentError(f"{path}: sha256 does not match sidecar; file was modified after capture")
    return Evidence(path, raw, meta)


def make_mutation(source: Path, out_dir: Path, drop: int, seed: int, now: datetime | None = None) -> Path:
    """Derive a CONSTRUCTED snapshot by removing `drop` real postings from a saved real fetch.
    It only ever deletes postings; nothing is added or edited, so no posting is invented."""
    now = now or utcnow()
    src = load_evidence(source)
    if src.kind != "real_fetch":
        raise JobAgentError("mutations may only be derived from a real fetch")
    payload = json.loads(src.raw)
    ids = sorted((p.id for p in parse_postings(payload).postings), key=int)
    if not 0 < drop < len(ids):
        raise JobAgentError(f"--drop must be between 1 and {len(ids) - 1}")
    dropped = sorted(random.Random(seed).sample(ids, drop), key=int)
    payload["jobs"] = [j for j in payload["jobs"] if _id_of(j.get("id")) not in set(dropped)]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{Path(source).stem}__drop{drop}_seed{seed}_{stamp(now)}.CONSTRUCTED-MUTATION.json"
    save_evidence(
        out,
        json.dumps(payload).encode(),
        {
            "kind": "constructed_mutation",
            "label": "CONSTRUCTED MUTATION - NOT A REAL FETCH",
            "operation": "drop_postings",
            "dropped_ids": dropped,
            "seed": seed,
            "derived_from": src.path.name,
            "derived_from_sha256": src.meta["sha256"],
            "created_at": now.isoformat(),
        },
    )
    return out
