import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BOARD = "gitlab"  # public Greenhouse board; endpoint verified 2026-10-31 (HTTP 200, no redirects)
ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io"})
MAX_REDIRECTS = 3
MAX_BODY_BYTES = 50_000_000
FETCH_TIMEOUT_S = 30

DEFAULT_MODEL = os.environ.get("JOB_AGENT_MODEL", "claude-opus-5-5")
MAX_TOKENS = 4096  # leaves room for adaptive thinking; thinking tokens count against this
MAX_DESCRIPTION_CHARS = 20_000

RESUME_PATH = ROOT / "data" / "resume.json"
STATE_PATH = ROOT / "state.json"
RAW_DIR = ROOT / "evidence" / "raw"
CALL_DIR = ROOT / "evidence" / "model_calls"  # API calls only
MANUAL_DIR = ROOT / "evidence" / "manual"  # manual claude.ai conversations; never mixed with CALL_DIR
REPORT_DIR = ROOT / "evidence" / "reports"
EXPERIMENT_DIR = ROOT / "evidence" / "experiments"
CONSTRUCTED_DIR = ROOT / "evidence" / "constructed"
REPLAY_DIR = ROOT / "evidence" / "replay"
PROMPT_DIR = ROOT / "prompts"
LABELS_PATH = ROOT / "labels" / "labels.csv"
