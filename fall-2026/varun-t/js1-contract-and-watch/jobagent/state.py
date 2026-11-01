import json
import os
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from jobagent.errors import JobAgentError


class State(BaseModel):
    schema_version: int = 1
    board: str
    seen_ids: set[str]
    baseline_established_at: str
    updated_at: str
    last_evidence: str


def load_state(path: Path, board: str) -> State | None:
    path = Path(path)
    if not path.exists():
        return None
    try:
        state = State.model_validate(json.loads(path.read_text()))
    except ValueError as e:
        raise JobAgentError(f"{path} is corrupt; refusing to guess: {e}") from e
    if state.board != board:
        raise JobAgentError(f"{path} belongs to board {state.board!r}, not {board!r}")
    return state


def save_state(path: Path, state: State) -> None:
    """Atomic write so a crash cannot leave a half-written state file."""
    path = Path(path)
    data = state.model_dump()
    data["seen_ids"] = sorted(data["seen_ids"], key=int)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    os.replace(tmp, path)
