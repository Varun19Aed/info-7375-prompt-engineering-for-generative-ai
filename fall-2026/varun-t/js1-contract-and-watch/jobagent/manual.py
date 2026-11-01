"""Manual Claude judgments: fresh claude.ai conversations instead of API calls.

Flow: plan (commitments only) -> export one packet (the exact prompt text the API path would send) -> you paste it
into a NEW Claude conversation -> import the reply verbatim -> strict validation (jobagent.judge.validate_judgment,
unchanged). Everything lives under evidence/manual/, never in evidence/model_calls/, and every record says
`via_api: false`. Fresh-conversation status and the model label are self-reported by the user and unverifiable.
"""
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from jobagent import config
from jobagent.errors import JobAgentError
from jobagent.evidence import load_evidence, sha256, stamp, utcnow, write_immutable
from jobagent.experiments import load_labeled_postings, read_labels, score
from jobagent.judge import JudgeOutcome, build_request_text, load_prompt, validate_judgment
from jobagent.models import Posting, Resume, parse_postings
from jobagent.rules import rule_verdict

PROVENANCE = "manual_claude_ui"
PROV_CLI = "claude_code_cli"
CLI_MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:\-\[\]]*$")
MIN_SAMPLING_N = 4
ARMS = ("baseline", "revision")
ATTESTATION = "I personally reviewed and assigned every human_label in this file."
TIMESTAMPS_NOTE = "exported_at/imported_at are when the packet was exported and the reply imported here, not when Claude generated the reply."
EXPORT_RE = re.compile(r"^([a-z]+(?:-[a-z]+)?-\d{8}T\d{12}Z)-(\d{2,3})$")


class ManualError(JobAgentError):
    pass


class ManualJudgmentMissing(ManualError):
    pass


# ---------------------------------------------------------------- small helpers
def _md(manual_dir) -> Path:
    return Path(manual_dir or config.MANUAL_DIR)


def _sub(d: Path, name: str) -> Path:
    p = d / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def _jwrite(path: Path, data: dict) -> None:
    write_immutable(path, (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def _jread(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _rel(path) -> str:
    p = Path(path).resolve()
    try:
        return str(p.relative_to(Path(config.ROOT).resolve()))
    except ValueError:
        return str(p)


def _abs(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else Path(config.ROOT) / p


def _resume_sha(resume: Resume) -> str:
    return sha256(json.dumps(resume.model_view(), sort_keys=True, ensure_ascii=False).encode("utf-8"))


def _load_plan(plan_id: str, d: Path) -> dict:
    path = d / "plans" / f"{plan_id}.json"
    if not path.is_file():
        raise ManualError(f"no such plan: {plan_id}")
    return _jread(path)


def _plans(d: Path) -> list[dict]:
    return [_jread(p) for p in sorted((d / "plans").glob("*.json"))] if (d / "plans").is_dir() else []


def _split_export_id(export_id: str) -> str:
    m = EXPORT_RE.match(export_id)
    if not m:
        raise ManualError(f"malformed export id {export_id!r}")
    return m.group(1)


def _load_import(export_id: str, d: Path) -> dict | None:
    path = d / "imports" / f"{export_id}.import.json"
    return _jread(path) if path.is_file() else None


def _evidence_ref(path, require_real: bool):
    ev = load_evidence(Path(path))
    if require_real and ev.kind != "real_fetch":
        raise ManualError("this plan must use a real fetch, not a constructed mutation")
    return ev, {"evidence_file": _rel(path), "evidence_sha256": ev.meta["sha256"]}


def _posting(item: dict, posting_id: str | None = None) -> Posting:
    ev = load_evidence(_abs(item["evidence_file"]))
    if ev.meta["sha256"] != item["evidence_sha256"]:
        raise ManualError("evidence file changed since the plan was created")
    wanted = posting_id or item["posting_id"]
    for p in parse_postings(json.loads(ev.raw)).postings:
        if p.id == wanted:
            return p
    raise ManualError(f"posting {wanted} not in {item['evidence_file']}")


def _new_plan(kind: str, items: list[dict], params: dict, prompts: dict, resume: Resume, d: Path, now: datetime) -> dict:
    plan_id = f"{kind}-{stamp(now)}"
    for idx, item in enumerate(items, 1):
        item["index"], item["export_id"] = idx, f"{plan_id}-{idx:02d}"
    plan = {
        "plan_id": plan_id,
        "kind": kind.split("-")[0],
        "created_at": now.isoformat(),
        "provenance": PROVENANCE,
        "params": {**params, "prompt_sha256": {n: s.sha256 for n, s in prompts.items()}, "resume_view_sha256": _resume_sha(resume)},
        "items": items,
    }
    _jwrite(_sub(d, "plans") / f"{plan_id}.json", plan)
    return plan


# ---------------------------------------------------------------- plans
def plan_sampling(evidence_path, ids, n, prompt_name, rationale, seed, resume, manual_dir=None, now=None) -> dict:
    d, now = _md(manual_dir), now or utcnow()
    if n < MIN_SAMPLING_N:
        raise ManualError(f"the assignment asks for at least {MIN_SAMPLING_N} fresh conversations per posting; got n={n}")
    if not (rationale or "").strip():
        raise ManualError("a selection rationale is required")
    ids = list(ids)
    if not ids or len(set(ids)) != len(ids):
        raise ManualError("posting ids must be non-empty with no duplicates (duplicate ids refused)")
    ev, ref = _evidence_ref(evidence_path, require_real=True)
    postings = {p.id: p for p in parse_postings(json.loads(ev.raw)).postings}
    missing = [i for i in ids if i not in postings]
    if missing:
        raise ManualError(f"posting(s) {missing} not in {evidence_path}")
    prompt = load_prompt(prompt_name)
    items = [{"posting_id": pid, "prompt": prompt_name, "trial": t, **ref} for pid in ids for t in range(1, n + 1)]
    random.Random(seed).shuffle(items)
    params = {
        "n_per_posting": n,
        "posting_ids": ids,
        "prompt": prompt_name,
        "rationale": rationale.strip(),
        "seed": seed,
        "rule_verdicts": {i: rule_verdict(postings[i], resume).verdict for i in ids},  # for the report; never in a packet
        **ref,
    }
    return _new_plan("sampling", items, params, {prompt_name: prompt}, resume, d, now)


def _lock_path(d: Path, sha: str) -> Path:
    return d / "locks" / f"labels-{sha[:16]}.lock.json"


def finalize_labels(labels_path, reviewer, attested, manual_dir=None, now=None) -> dict:
    """Record that the person named in `reviewer` says they labeled every row themselves. Self-attested, unverifiable."""
    d, now = _md(manual_dir), now or utcnow()
    if not (reviewer or "").strip():
        raise ManualError("a reviewer name is required")
    if not attested:
        raise ManualError(f"you must attest: '{ATTESTATION}'")
    read_labels(Path(labels_path))  # all 20 rows labeled with valid values, 10 dev + 10 heldout
    sha = sha256(Path(labels_path).read_bytes())
    path = _lock_path(d, sha)
    if path.exists():
        raise ManualError("these labels are already finalized")
    lock = {
        "kind": "labels_lock",
        "labels_path": _rel(labels_path),
        "sha256": sha,
        "finalized_at": now.isoformat(),
        "reviewer": reviewer.strip(),
        "attestation": ATTESTATION,
        "provenance": "self-attested by the person named in `reviewer`; not independently verifiable",
    }
    _jwrite(_sub(d, "locks") / path.name, lock)
    return lock


def _require_lock(labels_path, d: Path) -> str:
    sha = sha256(Path(labels_path).read_bytes())
    if not _lock_path(d, sha).is_file():
        raise ManualError(f"labels not finalized, or changed since finalization (sha256 {sha[:12]}...); run labels-finalize first")
    return sha


def _find_dev_result(d: Path, labels_sha: str, prompt_shas: dict) -> dict | None:
    for f in sorted((d / "results").glob("experiment_dev_*.json")) if (d / "results").is_dir() else []:
        r = _jread(f)
        if r["labels_sha256"] == labels_sha and r["prompt_sha256"] == prompt_shas:
            return r
    return None


def plan_experiment(labels_path, split, resume, manual_dir=None, seed=20261101, now=None, confirm_heldout=False) -> dict:
    d, now = _md(manual_dir), now or utcnow()
    if split not in ("dev", "heldout"):
        raise ManualError("split must be dev or heldout")
    if split == "heldout" and not confirm_heldout:
        raise ManualError("held-out data: run it once, after development is complete. Re-run with --confirm-heldout.")
    labels_sha = _require_lock(labels_path, d)
    rows = read_labels(Path(labels_path), split=split)
    postings = load_labeled_postings(rows)
    prompts = {a: load_prompt(a) for a in ARMS}
    if len({p.sha256 for p in prompts.values()}) != len(ARMS):
        raise ManualError("baseline and revision prompts are identical")
    shas = {a: p.sha256 for a, p in prompts.items()}
    if split == "heldout" and _find_dev_result(d, labels_sha, shas) is None:
        raise ManualError("development scoring must be completed first (same labels, same prompt files) before held-out can be planned")
    if any(p["kind"] == "experiment" and p["params"]["split"] == split and p["params"]["labels_sha256"] == labels_sha for p in _plans(d)):
        raise ManualError(f"a {split} plan for these labels already exists; use it")
    refs = {r["source_evidence"]: _evidence_ref(_abs(r["source_evidence"]), True)[1] for r in rows}
    items = [{"posting_id": r["posting_id"], "prompt": arm, "arm": arm, "split": split, "trial": 1, **refs[r["source_evidence"]]} for r in rows for arm in ARMS]
    random.Random(seed).shuffle(items)
    params = {"split": split, "labels_path": _rel(labels_path), "labels_sha256": labels_sha, "seed": seed, "calls_per_posting_per_arm": 1}
    return _new_plan(f"experiment-{split}", items, params, prompts, resume, d, now)


def plan_replay(earlier, later, resume, prompt_name="baseline", manual_dir=None, now=None) -> dict:
    d, now = _md(manual_dir), now or utcnow()
    ev1, _ = _evidence_ref(earlier, require_real=False)
    ev2, ref2 = _evidence_ref(later, require_real=False)
    seen = {p.id for p in parse_postings(json.loads(ev1.raw)).postings}
    new = [p for p in parse_postings(json.loads(ev2.raw)).postings if p.id not in seen]
    if not new:
        raise ManualError("no new postings between the two evidence files")
    prompt = load_prompt(prompt_name)
    items = [{"posting_id": p.id, "prompt": prompt_name, "trial": 1, **ref2} for p in new]
    params = {"earlier": _rel(earlier), "earlier_kind": ev1.kind, "later": _rel(later), "later_kind": ev2.kind, "prompt": prompt_name}
    return _new_plan("replay", items, params, {prompt_name: prompt}, resume, d, now)


# ---------------------------------------------------------------- export / import
def export_item(export_id: str, resume: Resume, manual_dir=None, now=None) -> dict:
    d, now = _md(manual_dir), now or utcnow()
    plan = _load_plan(_split_export_id(export_id), d)
    item = next((i for i in plan["items"] if i["export_id"] == export_id), None)
    if item is None:
        raise ManualError(f"unknown export id {export_id}")
    packet, manifest_path = _sub(d, "packets") / f"{export_id}.prompt.txt", _sub(d, "exports") / f"{export_id}.export.json"
    if manifest_path.exists():
        m = _verified_manifest(export_id, d)
        return {**m, "packet_path": str(packet)}
    if _resume_sha(resume) != plan["params"]["resume_view_sha256"]:
        raise ManualError("resume changed since the plan was created")
    prompt = load_prompt(item["prompt"])
    if prompt.sha256 != plan["params"]["prompt_sha256"][item["prompt"]]:
        raise ManualError(f"prompt file changed since the plan was created ({item['prompt']}); refusing to export")
    data = build_request_text(prompt.text, resume, _posting(item)).encode("utf-8")
    if packet.exists():
        if packet.read_bytes() != data:
            raise ManualError("an existing packet differs from what would be exported")
    else:
        write_immutable(packet, data)
    manifest = {
        "export_id": export_id,
        "plan_id": plan["plan_id"],
        "kind": plan["kind"],
        "posting_id": item["posting_id"],
        "prompt_name": item["prompt"],
        "prompt_sha256": prompt.sha256,
        "trial": item["trial"],
        "arm": item.get("arm"),
        "split": item.get("split"),
        "request_text_sha256": sha256(data),
        "packet_file": _rel(packet),
        "evidence_file": item["evidence_file"],
        "evidence_sha256": item["evidence_sha256"],
        "resume_view_sha256": plan["params"]["resume_view_sha256"],
        "exported_at": now.isoformat(),
        "provenance": PROVENANCE,
    }
    _jwrite(manifest_path, manifest)
    return {**manifest, "packet_path": str(packet)}


def _verified_manifest(export_id: str, d: Path) -> dict:
    path = d / "exports" / f"{export_id}.export.json"
    if not path.is_file():
        raise ManualError(f"{export_id} is not exported yet (unknown export id or run manual-export first)")
    m = _jread(path)
    packet = d / "packets" / f"{export_id}.prompt.txt"
    if not packet.is_file() or sha256(packet.read_bytes()) != m["request_text_sha256"]:
        raise ManualError(f"packet file changed after export (sha256 mismatch): {packet}")
    return m


def _prepare_import(export_id: str, reply: bytes, resume: Resume, d: Path):
    """Checks shared by every import path. Returns (manifest, reply_text, validation_result)."""
    m = _verified_manifest(export_id, d)
    if (d / "imports" / f"{export_id}.import.json").exists():
        raise ManualError(f"{export_id} was already imported; imports are never overwritten")
    if not reply.strip():
        raise ManualError("reply is empty; nothing to record")
    try:
        text = reply.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ManualError("reply is not valid UTF-8 text") from e
    if _resume_sha(resume) != m["resume_view_sha256"]:
        raise ManualError("resume changed since export")
    posting = _posting({"evidence_file": m["evidence_file"], "evidence_sha256": m["evidence_sha256"], "posting_id": m["posting_id"]})
    return m, text, validate_judgment(text, posting, resume)


def _base_record(m: dict, text: str, reply: bytes, result, imported_at: datetime, provenance: str, model_label: str) -> dict:
    return {
        "export_id": m["export_id"],
        "plan_id": m["plan_id"],
        "kind": m["kind"],
        "posting_id": m["posting_id"],
        "prompt_name": m["prompt_name"],
        "prompt_sha256": m["prompt_sha256"],
        "trial": m["trial"],
        "arm": m["arm"],
        "split": m["split"],
        "request_text_sha256": m["request_text_sha256"],
        "packet_file": m["packet_file"],
        "evidence_file": m["evidence_file"],
        "evidence_sha256": m["evidence_sha256"],
        "provenance": provenance,
        "via_api": False,  # this project never calls the Anthropic API on these paths
        "model_label": model_label.strip(),
        "exported_at": m["exported_at"],
        "imported_at": imported_at.isoformat(),
        "response_sha256": sha256(reply),
        "response_text": text,
        "validation": {"ok": result.ok, "errors": result.errors},
        "judgment": result.judgment,
    }


def _write_import(export_id: str, record: dict, d: Path) -> dict:
    try:
        _jwrite(_sub(d, "imports") / f"{export_id}.import.json", record)
    except FileExistsError as e:
        raise ManualError(f"{export_id} was already imported") from e
    return record


def import_response(export_id, reply: bytes, model_label, fresh_attested, resume: Resume, manual_dir=None, conversation_label=None, now=None) -> dict:
    """Import a reply pasted from a fresh Claude app conversation (provenance manual_claude_ui)."""
    d = _md(manual_dir)
    if not (model_label or "").strip():
        raise ManualError("a model label is required (what you selected in the Claude app; self-reported)")
    if not fresh_attested:
        raise ManualError("you must attest this reply came from a fresh conversation (--fresh-conversation)")
    m, text, result = _prepare_import(export_id, reply, resume, d)
    record = _base_record(m, text, reply, result, now or utcnow(), PROVENANCE, model_label)
    record.update(
        model_label_self_reported=True,
        fresh_conversation_attested_by_user=True,
        conversation_label=conversation_label,
        timestamps_note=TIMESTAMPS_NOTE,
    )
    return _write_import(export_id, record, d)


# ---------------------------------------------------------------- Claude Code CLI path (provenance claude_code_cli)
def _claimed_flags(command: str) -> dict:
    try:
        toks = shlex.split(command)
    except ValueError:
        toks = command.split()
    value_after = lambda flag: next((toks[i + 1] for i, t in enumerate(toks[:-1]) if t == flag), None)
    return {
        "print": "-p" in toks or "--print" in toks,
        "no_session_persistence": "--no-session-persistence" in toks,
        "tools_disabled": value_after("--tools") == "",
        "output_format": value_after("--output-format"),
    }


def _cli_version(claude_bin: str) -> str | None:
    exe = shutil.which(claude_bin)
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, timeout=30, text=True)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout.strip() or None


def cli_argv(claude_bin: str, model: str) -> list[str]:
    """Same flags as the reply that was generated by hand: print mode, no saved session, no tools."""
    return [claude_bin, "-p", "--model", model, "--no-session-persistence", "--output-format", "text", "--tools", ""]


def import_cli_reply(export_id, reply: bytes, model_label, command, attested, resume: Resume, manual_dir=None, claude_bin="claude", response_file=None, now=None) -> dict:
    """Import a reply generated OUTSIDE this tool with the Claude Code CLI. Everything about how it was produced is
    self-reported; the record says so and never claims the session isolation was verified."""
    d = _md(manual_dir)
    if not (model_label or "").strip():
        raise ManualError("a model label is required (the alias you passed to --model; self-reported)")
    if not (command or "").strip():
        raise ManualError("the exact claude command line you ran is required (--command)")
    if not attested:
        raise ManualError("you must attest that this reply was produced by the Claude Code CLI run with that command (--attest-cli-run)")
    m, text, result = _prepare_import(export_id, reply, resume, d)
    mtime = None
    if response_file is not None and Path(response_file).exists():
        mtime = datetime.fromtimestamp(Path(response_file).stat().st_mtime, tz=timezone.utc).isoformat()
    record = _base_record(m, text, reply, result, now or utcnow(), PROV_CLI, model_label)
    record.update(
        execution="external_run_self_reported",
        model_label_self_reported=True,
        model_label_kind="claude_code_cli_alias_self_reported",
        command_self_reported=command.strip(),
        command_flags_as_claimed=_claimed_flags(command),
        cli_run_attested_by_user=True,
        session_isolation_verified=False,
        executed_at=None,
        response_file_mtime=mtime,
        claude_cli_version_at_import_time=_cli_version(claude_bin),
        version_note="version of the claude binary found when importing, not necessarily the one that generated the reply",
        timestamps_note="exported_at/imported_at are when the packet was exported and the reply imported; executed_at is unknown because the CLI ran outside this tool; response_file_mtime is the reply file's filesystem time.",
        note="Generated by the Claude Code CLI outside this tool: not the Claude app and not a direct Anthropic API call from this project. How it was run is self-reported.",
    )
    return _write_import(export_id, record, d)


def batch_run(plan_id: str, resume: Resume, manual_dir=None, *, limit=None, run_all=False, dry_run=False, model="sonnet", claude_bin="claude", timeout=600, runner=subprocess.run, now=None) -> dict:
    """Run pending trials of a plan through the Claude Code CLI, one separate process per trial, packet on stdin.
    Never touches existing imports. A non-zero exit, timeout or empty output is logged to cli_failures/ and stops the
    batch; it is not an import. A reply that is malformed but produced with exit 0 is imported as INVALID, unrepaired."""
    d = _md(manual_dir)
    if not CLI_MODEL_RE.match(model or ""):
        raise ManualError(f"invalid model alias {model!r}")
    if limit is not None and limit < 1:
        raise ManualError("--limit must be at least 1")
    if limit is None and not run_all and not dry_run:
        raise ManualError("refusing to run every pending trial: pass --limit N (e.g. --limit 1), or --yes-run-all once you have approved the full batch")
    plan = _load_plan(plan_id, d)
    pending = [i for i in plan["items"] if not (d / "imports" / f"{i['export_id']}.import.json").exists()]
    selected = pending if limit is None else pending[:limit]
    argv = cli_argv(claude_bin, model)
    if dry_run:
        return {
            "dry_run": True,
            "plan_id": plan_id,
            "pending": [{"export_id": i["export_id"], "posting_id": i["posting_id"], "arm": i.get("arm"), "trial": i["trial"], "exported": (d / "exports" / f"{i['export_id']}.export.json").exists()} for i in pending],
            "would_run": [i["export_id"] for i in selected],
            "argv": argv,
            "stdin": "the exported packet text, and nothing else",
            "cwd": "a fresh empty temporary directory per trial",
            "claude_found": shutil.which(claude_bin) is not None,
            "note": "dry run: nothing was executed and nothing was written",
        }
    if shutil.which(claude_bin) is None:
        raise ManualError(f"claude executable not found: {claude_bin}")
    version = _cli_version(claude_bin)
    env = dict(os.environ)
    out = {"plan_id": plan_id, "ran": 0, "results": [], "failed": None, "pending_remaining": len(pending)}
    for item in selected:
        eid = item["export_id"]
        export_item(eid, resume, d, now)
        packet = (d / "packets" / f"{eid}.prompt.txt").read_bytes()
        started, reason, proc = utcnow(), None, None
        with tempfile.TemporaryDirectory(prefix="jobagent_cli_") as tmp:
            try:
                proc = runner(argv, input=packet, capture_output=True, timeout=timeout, cwd=tmp, env=env)
            except subprocess.TimeoutExpired:
                reason = f"timed out after {timeout}s"
            except OSError as e:
                reason = f"could not execute: {e}"
        finished = utcnow()
        if proc is not None and proc.returncode != 0:
            reason = f"exit status {proc.returncode}"
        elif proc is not None and not proc.stdout.strip():
            reason = "empty output (exit status 0)"
        stderr = proc.stderr if proc is not None else b""
        if reason:
            failure = {
                "export_id": eid, "plan_id": plan_id, "provenance": PROV_CLI, "reason": reason, "argv": argv,
                "returncode": proc.returncode if proc is not None else None,
                "stderr": stderr.decode("utf-8", "replace"), "stdout_sha256": sha256(proc.stdout) if proc is not None else None,
                "executed_started_at": started.isoformat(), "executed_finished_at": finished.isoformat(), "claude_cli_version": version,
            }
            path = _sub(d, "cli_failures") / f"{eid}__{stamp(finished)}.failure.json"
            _jwrite(path, failure)
            out["failed"] = {"export_id": eid, "reason": reason, "failure_file": str(path)}
            break
        m, text, result = _prepare_import(eid, proc.stdout, resume, d)
        record = _base_record(m, text, proc.stdout, result, now or utcnow(), PROV_CLI, model)
        record.update(
            execution="run_by_batch_run",
            model_label_self_reported=False,
            model_label_kind="claude_code_cli_alias_requested",
            argv=argv,
            claude_cli_version=version,
            returncode=proc.returncode,
            executed_started_at=started.isoformat(),
            executed_finished_at=finished.isoformat(),
            anthropic_api_key_env_set=bool(env.get("ANTHROPIC_API_KEY")),
            stderr_text=stderr.decode("utf-8", "replace"),
            stderr_sha256=sha256(stderr),
            session_isolation={"separate_process_per_trial": True, "no_session_persistence_flag": True, "tools_disabled": True, "stdin_only_packet": True, "cwd": "fresh empty temporary directory"},
            timestamps_note="executed_started_at/executed_finished_at are when this tool ran the CLI process; imported_at is when the record was written.",
            note="Run by the Claude Code CLI (`claude -p`): not the Claude app and not a direct Anthropic API call from this project. The CLI session still carries Claude Code's own system prompt and the user's Claude Code configuration, and the model label is the alias requested, not a resolved model ID.",
        )
        _write_import(eid, record, d)
        out["ran"] += 1
        out["pending_remaining"] -= 1
        out["results"].append({"export_id": eid, "valid": result.ok, "errors": result.errors})
    return out


# ---------------------------------------------------------------- status / show
def status(plan_id: str, manual_dir=None) -> dict:
    d = _md(manual_dir)
    plan = _load_plan(plan_id, d)
    imports = {i["export_id"]: _load_import(i["export_id"], d) for i in plan["items"]}
    done = [r for r in imports.values() if r]
    return {
        "plan_id": plan_id,
        "kind": plan["kind"],
        "total": len(plan["items"]),
        "exported": sum((d / "exports" / f"{i['export_id']}.export.json").exists() for i in plan["items"]),
        "imported": len(done),
        "valid": sum(r["validation"]["ok"] for r in done),
        "invalid": sum(not r["validation"]["ok"] for r in done),
        "pending_export_ids": [e for e, r in imports.items() if r is None],
    }


def show(export_id: str, manual_dir=None) -> dict:
    d = _md(manual_dir)
    rec = _load_import(export_id, d)
    if rec is None:
        exported = (d / "exports" / f"{export_id}.export.json").exists()
        return {"export_id": export_id, "status": "exported, not imported" if exported else "not exported"}
    out = {k: rec[k] for k in ("export_id", "posting_id", "prompt_name", "trial", "provenance", "via_api", "model_label", "imported_at", "validation")}
    if rec["kind"] == "experiment":
        out.update(verdict=None, verdict_note="hidden for experiment items until scoring")
    else:
        out["verdict"] = rec["judgment"]["verdict"] if rec["validation"]["ok"] else None
    return out


def _complete_imports(plan: dict, d: Path, allow_mixed_sources: bool = False) -> dict:
    imports = {i["export_id"]: _load_import(i["export_id"], d) for i in plan["items"]}
    pending = [e for e, r in imports.items() if r is None]
    if pending:
        raise ManualError(f"{len(pending)} pending import(s), e.g. {pending[:3]}; scoring refused until every conversation is imported")
    sources = sorted({(r["provenance"], r["model_label"]) for r in imports.values()})
    if len(sources) != 1 and not allow_mixed_sources:
        raise ManualError(f"imports use different model labels or provenance {sources}; all conversations should share one source. Pass --allow-mixed-sources to score anyway (the result is marked mixed).")
    return imports


def _provenance_block(imports: dict) -> dict:
    counts = Counter((r["provenance"], r["model_label"]) for r in imports.values())
    provs = {p for p, _ in counts}
    mixed = len(counts) > 1
    provenance = next(iter(provs)) if len(provs) == 1 else "mixed"
    if provenance == PROVENANCE:
        note = "Manual Claude conversations (claude.ai), not API calls. Fresh-conversation status and model label are self-reported; sampling parameters were not controlled."
    elif provenance == PROV_CLI:
        note = "Claude Code CLI executions (`claude -p`): not the Claude app and not direct Anthropic API calls from this project. Model labels are CLI aliases, not resolved model IDs; replies imported from outside this tool are self-reported."
    else:
        note = "MIXED SOURCES: Claude app conversations and Claude Code CLI runs are not directly comparable (different system prompts and configuration). These are not API calls made by this project."
    if mixed and provenance != "mixed":
        note += " Several model labels were mixed."
    return {
        "provenance": provenance,
        "via_api": False,
        "model_labels": sorted({m for _, m in counts}),
        "model_label_self_reported": any(r.get("model_label_self_reported", True) for r in imports.values()),
        "mixed_sources": mixed,
        "sources": [{"provenance": p, "model_label": m, "count": c} for (p, m), c in sorted(counts.items())],
        "note": note,
    }


def _save_result(path: Path, data: dict) -> dict:
    _jwrite(path, data)
    return data


def score_sampling(plan_id: str, manual_dir=None, now=None, allow_mixed_sources: bool = False) -> dict:
    d, now = _md(manual_dir), now or utcnow()
    plan = _load_plan(plan_id, d)
    if plan["kind"] != "sampling":
        raise ManualError("not a sampling plan")
    out = _sub(d, "results") / f"sampling_{plan_id}.json"
    if out.exists():
        return _jread(out)
    imports = _complete_imports(plan, d, allow_mixed_sources)
    by_posting = {}
    for it in plan["items"]:
        by_posting.setdefault(it["posting_id"], []).append(imports[it["export_id"]])
    postings = {}
    for pid, recs in by_posting.items():
        rule = plan["params"]["rule_verdicts"][pid]
        verdicts = [r["judgment"]["verdict"] if r["validation"]["ok"] else "invalid" for r in recs]
        postings[pid] = {
            "title": _posting(plan["items"][0] | {"posting_id": pid, **{k: next(i for i in plan["items"] if i["posting_id"] == pid)[k] for k in ("evidence_file", "evidence_sha256")}}).title,
            "rule_verdict": rule,
            "n_conversations": len(recs),
            "valid": sum(r["validation"]["ok"] for r in recs),
            "verdict_counts": {v: verdicts.count(v) for v in sorted(set(verdicts))},
            "agree_with_rule": sum(v == rule for v in verdicts),
            "export_ids": sorted(r["export_id"] for r in recs),
        }
    data = {
        "kind": "manual_sampling",
        "plan_id": plan_id,
        "created_at": now.isoformat(),
        "prompt": plan["params"]["prompt"],
        "prompt_sha256": plan["params"]["prompt_sha256"],
        "rationale": plan["params"]["rationale"],
        "n_per_posting": plan["params"]["n_per_posting"],
        "postings": postings,
        **_provenance_block(imports),
    }
    return _save_result(out, data)


def score_experiment(plan_id: str, confirm_heldout=False, manual_dir=None, now=None, allow_mixed_sources: bool = False) -> dict:
    d, now = _md(manual_dir), now or utcnow()
    plan = _load_plan(plan_id, d)
    if plan["kind"] != "experiment":
        raise ManualError("not an experiment plan")
    p = plan["params"]
    split = p["split"]
    if split == "heldout" and not confirm_heldout:
        raise ManualError("held-out scoring needs --confirm-heldout")
    out = _sub(d, "results") / f"experiment_{split}_{plan_id}.json"
    if out.exists():
        return _jread(out)
    imports = _complete_imports(plan, d, allow_mixed_sources)
    labels_path = _abs(p["labels_path"])
    if _require_lock(labels_path, d) != p["labels_sha256"]:
        raise ManualError("labels changed since the plan was created")
    if split == "heldout" and _find_dev_result(d, p["labels_sha256"], p["prompt_sha256"]) is None:
        raise ManualError("development scoring is missing; held-out results are not available")
    truth = {r["posting_id"]: r["human_label"].strip() for r in read_labels(labels_path, split=split)}
    preds = {a: {} for a in ARMS}
    per = {a: [] for a in ARMS}
    for it in plan["items"]:
        rec = imports[it["export_id"]]
        if rec["prompt_sha256"] != p["prompt_sha256"][it["arm"]]:
            raise ManualError(f"{it['export_id']}: prompt hash differs from the plan")
        pred = rec["judgment"]["verdict"] if rec["validation"]["ok"] else None
        preds[it["arm"]][it["posting_id"]] = pred
        per[it["arm"]].append({"posting_id": it["posting_id"], "human_label": truth[it["posting_id"]], "prediction": pred, "export_id": it["export_id"], "errors": rec["validation"]["errors"]})
    right = lambda arm, i: preds[arm][i] == truth[i]
    a, b = ARMS
    data = {
        "kind": "manual_prompt_experiment",
        "plan_id": plan_id,
        "split": split,
        "created_at": now.isoformat(),
        "labels_sha256": p["labels_sha256"],
        "prompt_sha256": p["prompt_sha256"],
        "arms": {arm: {"scores": score(truth, preds[arm]), "per_posting": sorted(per[arm], key=lambda r: int(r["posting_id"]))} for arm in ARMS},
        "paired": {
            "both_correct": sum(right(a, i) and right(b, i) for i in truth),
            f"{a}_only_correct": sum(right(a, i) and not right(b, i) for i in truth),
            f"{b}_only_correct": sum(right(b, i) and not right(a, i) for i in truth),
            "neither_correct": sum(not right(a, i) and not right(b, i) for i in truth),
        },
        **_provenance_block(imports),
    }
    return _save_result(out, data)


def describe_replay_sources(plan_ids, manual_dir=None) -> str:
    """Replay banner text derived from the imports actually used. (An earlier version hard-coded "fresh claude.ai
    conversations", which mislabeled Claude Code CLI judgments; see reports/ERRATA.md.)"""
    d = _md(manual_dir)
    counts = Counter()
    for plan_id in plan_ids:
        for item in _load_plan(plan_id, d)["items"]:
            rec = _load_import(item["export_id"], d)
            if rec:
                counts[(rec["provenance"], rec["model_label"])] += 1
    names = {PROV_CLI: "Claude Code CLI runs (`claude -p`, not claude.ai web conversations)", PROVENANCE: "Claude app conversations (self-attested fresh)"}
    parts = [f"{n} x {names.get(p, p)}, model label '{m}'" for (p, m), n in sorted(counts.items())]
    return "MANUAL CLAUDE JUDGMENTS FROM: " + ("; ".join(parts) or "no imports found") + ". Not direct Anthropic API calls from this project."


# ---------------------------------------------------------------- manual judge for replay
class ManualJudge:
    """Same call interface as Judge, but answers only from imported manual replies; never fabricates."""

    def __init__(self, plan_ids, manual_dir=None):
        self.plan_ids, self.d = list(plan_ids), _md(manual_dir)

    def __call__(self, posting: Posting, resume: Resume, purpose: str = "evaluate") -> JudgeOutcome:
        invalid, pending = None, []
        for plan_id in self.plan_ids:
            plan = _load_plan(plan_id, self.d)
            if plan["kind"] != "replay":
                raise ManualError(f"{plan_id} is not a replay plan")
            for item in plan["items"]:
                if item["posting_id"] != posting.id:
                    continue
                rec = _load_import(item["export_id"], self.d)
                if rec is None:
                    pending.append(item["export_id"])
                    continue
                expected = build_request_text(load_prompt(rec["prompt_name"]).text, resume, posting)
                if sha256(expected.encode("utf-8")) != rec["request_text_sha256"]:
                    raise ManualError(f"{rec['export_id']}: posting text or prompt changed since export")
                if rec["validation"]["ok"]:
                    return self._outcome(rec)
                invalid = invalid or rec
        if invalid:
            return self._outcome(invalid)
        raise ManualJudgmentMissing(f"no imported manual judgment for posting {posting.id}; pending packets: {pending or 'none planned'}")

    def _outcome(self, rec: dict) -> JudgeOutcome:
        return JudgeOutcome(
            rec["validation"]["ok"],
            rec["judgment"],
            rec["validation"]["errors"],
            rec["export_id"],
            str(self.d / "imports" / f"{rec['export_id']}.import.json"),
            rec["response_text"],
            extra={
                "source": rec["provenance"],
                "via_api": False,
                "model_label": rec["model_label"],
                "model_label_self_reported": rec.get("model_label_self_reported", True),
                **({"fresh_conversation_attested_by_user": True} if rec.get("fresh_conversation_attested_by_user") else {}),
                "response_sha256": rec["response_sha256"],
            },
        )
