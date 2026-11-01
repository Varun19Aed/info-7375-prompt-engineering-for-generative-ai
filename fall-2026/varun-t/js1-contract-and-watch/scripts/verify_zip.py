#!/usr/bin/env python3
"""Build and verify the submission ZIP.

  python scripts/verify_zip.py build  OUT.zip
  python scripts/verify_zip.py verify OUT.zip [--run-tests]

`verify` extracts into a brand-new temp directory, checks required/forbidden files and secret patterns,
and with --run-tests creates a fresh venv there, installs requirements.txt and runs pytest.
It reports only what it actually checked; exit status is non-zero on any failure.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = "job-search-agent-1"
EXCLUDE_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache"}
EXCLUDE_NAMES = {".DS_Store", ".env"}
REQUIRED = [
    "CONTRACT.md", "README.md", "SOURCES.md", "FRICTIONAL.md", "requirements.txt", ".gitignore", "pytest.ini",
    "data/resume.json", "prompts/baseline.txt", "prompts/revision.txt",
    "jobagent/__init__.py", "jobagent/cli.py", "jobagent/judge.py", "jobagent/fetcher.py", "jobagent/pipeline.py", "jobagent/manual.py", "jobagent/action_surfaces.py",
    "reports/templates/SAMPLING_REPORT.md", "reports/templates/PROMPT_EXPERIMENT_REPORT.md", "reports/templates/ACTION_SURFACES.md",
    "scripts/verify_zip.py", "scripts/check_evidence.py", "scripts/agent_fetch_tool.py", "scripts/agent_bash_guard.py", "tests/test_wrong_versions.py", "tests/test_gitignore.py",
    "state.json", "labels/labels.csv", "labels/labels_v2.csv", "tests/test_manual.py", "tests/test_cli_runner.py", "tests/test_action_surfaces.py",
    "reports/RULE_EVALUATION.md", "reports/ACTION_SURFACES.md", "reports/SAMPLING_REPORT.md", "reports/PROMPT_EXPERIMENT_REPORT.md",
    "reports/CONCLUSION.md", "reports/ERRATA.md", "reports/REPLAY_REPORT.md",
]
REQUIRED_PATTERNS = [  # evidence whose file names carry timestamps
    r"evidence/raw/[^/]+\.json", r"evidence/raw/[^/]+\.meta\.json",
    r"evidence/constructed/[^/]+CONSTRUCTED-MUTATION\.json", r"evidence/replay/[^/]+/replay_report\.json",
    r"evidence/manual/plans/[^/]+\.json", r"evidence/manual/packets/[^/]+\.prompt\.txt", r"evidence/manual/exports/[^/]+\.export\.json",
    r"evidence/manual/imports/[^/]+\.import\.json", r"evidence/manual/results/[^/]+\.json", r"evidence/manual/locks/[^/]+\.lock\.json",
    r"evidence/experiments/rule_eval_[^/]+\.json",
    r"evidence/action_surfaces/chat/run-[^/]+/record\.json", r"evidence/action_surfaces/file/run-[^/]+/record\.json", r"evidence/action_surfaces/agent/run-[^/]+/record\.json",
]
FORBIDDEN = [r"(^|/)\.env(\..*)?$", r"(^|/)\.venv/", r"(^|/)venv/", r"(^|/)__pycache__/", r"(^|/)\.git/", r"\.pyc$", r"resume\.real", r"\.key$", r"\.zip$"]
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{40,}")
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".csv", ".ini", ".sh", ".yaml", ".yml", ""}


def build(out: Path) -> None:
    out = out.resolve()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob("*")):
            rel = p.relative_to(ROOT)
            if not p.is_file() or p.resolve() == out or EXCLUDE_DIRS & set(rel.parts) or p.name in EXCLUDE_NAMES or p.suffix in {".pyc", ".zip"} or p.name.startswith("resume.real"):
                continue
            z.write(p, f"{TOP}/{rel.as_posix()}")
    print(f"built {out}")


def verify(zip_path: Path, run_tests: bool) -> int:
    problems = []
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None:
            problems.append("corrupt member in zip")
        names = z.namelist()
        for n in names:
            if n.startswith("/") or ".." in Path(n).parts:
                problems.append(f"unsafe path in zip: {n}")
        if problems:
            return report(problems)
        rel = {n.split("/", 1)[1]: n for n in names if "/" in n and not n.endswith("/")}
        if {n.split("/", 1)[0] for n in names} != {TOP}:
            problems.append(f"expected a single top-level folder {TOP}/")
        problems += [f"missing required file: {r}" for r in REQUIRED if r not in rel]
        problems += [f"missing required evidence matching: {pat}" for pat in REQUIRED_PATTERNS if not any(re.fullmatch(pat, r) for r in rel)]
        problems += [f"forbidden file present: {r}" for r in rel if any(re.search(f, r) for f in FORBIDDEN)]
        for r, n in rel.items():
            if Path(r).suffix in TEXT_SUFFIXES and SECRET.search(z.read(n).decode("utf-8", "ignore")):
                problems.append(f"API-key-like string in {r}")
        if "data/resume.json" in rel:
            resume = json.loads(z.read(rel["data/resume.json"]))
            if not re.fullmatch(r"[^@\s]+@example\.com", resume.get("email", ""), re.I):
                problems.append("data/resume.json: email is not @example.com")
            if not re.search(r"(?<!\d)555(?!\d)", resume.get("phone", "")):
                problems.append("data/resume.json: phone is not a 555 number")
        if problems:
            return report(problems)
        with tempfile.TemporaryDirectory(prefix="verify_zip_") as tmp:
            z.extractall(tmp)
            root = Path(tmp) / TOP
            print(f"extracted to fresh dir {root}")
            if run_tests:
                venv = Path(tmp) / "venv"
                for cmd in ([sys.executable, "-m", "venv", str(venv)], [str(venv / "bin" / "pip"), "install", "-q", "-r", "requirements.txt"], [str(venv / "bin" / "python"), "-m", "pytest", "-q"]):
                    if subprocess.run(cmd, cwd=root).returncode:
                        problems.append(f"failed: {' '.join(Path(c).name if i == 0 else c for i, c in enumerate(cmd))}")
                        break
    return report(problems, ran_tests=run_tests)


def report(problems, ran_tests=False) -> int:
    if problems:
        print("ZIP VERIFICATION FAILED:\n  " + "\n  ".join(problems))
        return 1
    print("ZIP checks passed: integrity, safe paths, required files, no forbidden files, no API-key-like strings, fictional persona" + (", fresh-venv install and pytest" if ran_tests else " (tests NOT run; pass --run-tests)"))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build").add_argument("zip", type=Path)
    v = sub.add_parser("verify")
    v.add_argument("zip", type=Path)
    v.add_argument("--run-tests", action="store_true")
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.zip)
    else:
        sys.exit(verify(a.zip, a.run_tests))
