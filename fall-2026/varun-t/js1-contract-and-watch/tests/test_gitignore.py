import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def ignored(path: str) -> bool:
    """True only if the winning rule is an ignore rule. Some git versions exit 0 for a matching negated rule
    ("!pattern"), which means the path is NOT ignored, so read the matched pattern instead of the exit code."""
    r = subprocess.run(["git", "check-ignore", "-v", "--no-index", path], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode in (0, 1), "git check-ignore failed"
    if r.returncode == 1 or not r.stdout.strip():
        return False
    pattern = r.stdout.split("\t")[0].split(":", 2)[2]
    return not pattern.startswith("!")


@pytest.fixture(autouse=True)
def _need_git_repo():
    r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=ROOT, capture_output=True)
    if r.returncode:
        pytest.skip("not a git work tree (e.g. extracted ZIP)")


@pytest.mark.parametrize("path", [".env", ".env.local", "api.key", "data/resume.real.json", "data/resume.real-2.json", ".venv/bin/python", "venv/x", "jobagent/__pycache__/a.pyc", ".pytest_cache/v", "state.json.tmp", "run.log", ".DS_Store", "x.zip"])
def test_secrets_envs_caches_and_temp_files_are_ignored(path):
    assert ignored(path), path


@pytest.mark.parametrize(
    "path",
    [
        "evidence/raw/gitlab_20261101T001413274591Z.json",
        "evidence/raw/gitlab_20261101T001413274591Z.meta.json",
        "evidence/constructed/x.CONSTRUCTED-MUTATION.json",
        "evidence/replay/replay_x/replay_report.json",
        "evidence/replay/replay_x/state.json",
        "evidence/model_calls/call.json",
        "evidence/experiments/sampling_1_x.json",
        "evidence/reports/run_x.json",
        "evidence/action_surfaces/agent/run-x/tool_access.log",
        "evidence/action_surfaces/agent/run-x/bash_guard.log",
        "evidence/action_surfaces/agent/run-x/transcript.stream.jsonl",
        "state.json",
        "labels/labels.csv",
        "data/resume.json",
        "prompts/baseline.txt",
        "CONTRACT.md",
    ],
)
def test_required_evidence_is_not_ignored(path):
    assert not ignored(path), path
