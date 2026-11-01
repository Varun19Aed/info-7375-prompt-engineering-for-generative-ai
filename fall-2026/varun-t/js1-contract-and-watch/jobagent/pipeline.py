"""Compare a snapshot against state by posting ID, judge only new postings, advance state only on full success."""
import json
from datetime import datetime
from pathlib import Path

from jobagent.errors import JobAgentError, PostingValidationError
from jobagent.evidence import load_evidence, sha256, stamp, utcnow
from jobagent.models import Posting, Resume, parse_postings
from jobagent.rules import rule_verdict
from jobagent.state import State, load_state, save_state

NOT_RUN = "NOT_RUN_NO_CREDENTIALS"
OFFLINE_NOTE = "OFFLINE RECORD-ONLY: no Claude call was made. Only the deterministic rule ran. The two-judge requirement is NOT satisfied."
DISCLAIMER = "deterministic_record is a rule-based fact about the text; model_judgment is Claude's opinion, not an objective fact or a hiring decision."


def detect_new(seen: set[str], postings: list[Posting]) -> list[Posting]:
    """Identity is the posting ID only (never title or list position); response order is preserved."""
    return [p for p in postings if p.id not in seen]


def build_record(posting: Posting, rule, outcome) -> dict:
    """Everything about one posting is built from that posting object, so ID, title and verdicts cannot drift apart."""
    return {
        "posting_id": posting.id,
        "title": posting.title,
        "url": posting.url,
        "deterministic_record": rule.model_dump(),
        "model_judgment": {
            "record_type": "model_judgment",
            "call_id": outcome.call_id,
            "call_log": outcome.call_log,
            **outcome.judgment,
            **outcome.extra,
        },
        "verdicts_agree": rule.verdict == outcome.judgment["verdict"],
    }


def build_offline_record(posting: Posting, rule) -> dict:
    """Deterministic record only. model_judgment carries no verdict, no justification and no call id."""
    return {
        "posting_id": posting.id,
        "title": posting.title,
        "url": posting.url,
        "deterministic_record": rule.model_dump(),
        "model_judgment": {"record_type": "model_judgment", "status": NOT_RUN},
        "verdicts_agree": None,
    }


def run_snapshot(raw: bytes, source: dict, state_path: Path, resume: Resume, judge, board: str, now: datetime | None = None, offline: bool = False) -> dict:
    """offline=True never calls `judge` (which may be None) and marks every model_judgment NOT_RUN_NO_CREDENTIALS."""
    now = now or utcnow()
    try:
        payload = json.loads(raw)
    except ValueError as e:
        raise PostingValidationError(f"snapshot is not valid JSON: {e}") from e
    parsed = parse_postings(payload)
    state = load_state(state_path, board)
    report = {
        "board": board,
        "generated_at": now.isoformat(),
        "source": source,
        "valid_postings_in_response": len(parsed.postings),
        "duplicate_ids": parsed.duplicates,
        "invalid_postings": parsed.invalid,
        "new_postings": [],
        "disclaimer": DISCLAIMER,
    }
    if offline:
        report.update(offline_record_only=True, two_judge_requirement_satisfied=False, offline_note=OFFLINE_NOTE)
    ids = {p.id for p in parsed.postings}
    if state is None:
        if not parsed.postings:
            raise PostingValidationError("refusing to establish a baseline from a response with zero valid postings")
        save_state(state_path, State(board=board, seen_ids=ids, baseline_established_at=now.isoformat(), updated_at=now.isoformat(), last_evidence=source.get("file", "")))
        return {**report, "mode": "baseline", "state_advanced": True}

    records = []
    for posting in detect_new(state.seen_ids, parsed.postings):
        rule = rule_verdict(posting, resume)
        if offline:
            records.append(build_offline_record(posting, rule))
            continue
        outcome = judge(posting, resume)  # raises on missing credentials / API failure
        if not outcome.ok:
            raise JobAgentError(f"invalid model response for posting {posting.id}: {'; '.join(outcome.errors)}; state not advanced (see {outcome.call_log})")
        records.append(build_record(posting, rule, outcome))
    state.seen_ids |= ids
    state.updated_at, state.last_evidence = now.isoformat(), source.get("file", "")
    save_state(state_path, state)  # only reached when every new posting was judged and validated
    return {**report, "mode": "update", "new_postings": records, "state_advanced": True}


def describe_input(ev) -> str:
    m = ev.meta
    if ev.kind == "real_fetch":
        return f"REAL fetch of board '{m.get('board')}' at {m.get('fetched_at')} ({m['file']})"
    return f"CONSTRUCTED MUTATION derived from {m.get('derived_from')}, dropped {len(m.get('dropped_ids', []))} real postings (NOT a real fetch) ({m['file']})"


def _live_fingerprint(live_state: Path | None):
    if live_state is None:
        return None
    live_state = Path(live_state)
    return sha256(live_state.read_bytes()) if live_state.exists() else "ABSENT"


def replay(earlier: Path, later: Path, out_dir: Path, resume: Resume, judge, board: str, now: datetime | None = None, offline: bool = False, live_state: Path | None = None, banner_note: str | None = None) -> dict:
    """Seeded replay on a throwaway state: run 1 baselines `earlier`, run 2 diffs `later`.
    The live state file (`live_state`) is never used as the replay state, and its content is hashed before and
    after: any change aborts loudly instead of passing silently."""
    now = now or utcnow()
    ev1, ev2 = load_evidence(earlier), load_evidence(later)
    run_dir = Path(out_dir) / f"replay_{stamp(now)}"
    run_dir.mkdir(parents=True, exist_ok=False)
    state_path = run_dir / "state.json"
    if live_state is not None and state_path.resolve() == Path(live_state).resolve():
        raise JobAgentError("replay state path is the live state file; refusing")
    before = _live_fingerprint(live_state)
    step1 = run_snapshot(ev1.raw, ev1.meta, state_path, resume, judge, board, now, offline=offline)
    step2 = run_snapshot(ev2.raw, ev2.meta, state_path, resume, judge, board, now, offline=offline)
    if _live_fingerprint(live_state) != before:
        raise JobAgentError(f"live state file {live_state} changed during replay; this must never happen")
    banner = f"SEEDED REPLAY | earlier: {describe_input(ev1)} | later: {describe_input(ev2)}"
    if offline:
        banner = f"{OFFLINE_NOTE}\n{banner}"
    if banner_note:
        banner = f"{banner_note}\n{banner}"
    result = {
        "offline_record_only": offline,
        "banner": banner,
        "inputs": {"earlier": ev1.meta, "later": ev2.meta},
        "state_path": str(state_path),
        "step1": step1,
        "step2": step2,
    }
    (run_dir / "replay_report.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def format_report(report: dict) -> str:
    lines = [f"mode: {report['mode']}  board: {report['board']}  valid postings: {report['valid_postings_in_response']}"]
    if report["duplicate_ids"]:
        lines.append(f"duplicate IDs collapsed: {report['duplicate_ids']}")
    for bad in report["invalid_postings"]:
        lines.append(f"INVALID posting {bad['id']}: {bad['reason']} (not marked seen)")
    lines.append(f"new postings: {len(report['new_postings'])}")
    for r in report["new_postings"]:
        d, m = r["deterministic_record"], r["model_judgment"]
        if m.get("status") == NOT_RUN:
            lines += [
                f"\n[{r['posting_id']}] {r['title']}\n  {r['url']}",
                f"  DETERMINISTIC RULE (fact about the text): {d['verdict']}\n    {d['justification']}",
                f"  CLAUDE JUDGMENT: {NOT_RUN}",
            ]
            continue
        lines += [
            f"\n[{r['posting_id']}] {r['title']}\n  {r['url']}",
            f"  DETERMINISTIC RULE (fact about the text): {d['verdict']}\n    {d['justification']}",
            f"  CLAUDE JUDGMENT (opinion, not fact): {m['verdict']}\n    {m['justification']}\n    call log: {m['call_log']}",
            *([f"    source: {m['source']} (via_api={m['via_api']}; model label '{m['model_label']}' and fresh-conversation status are self-reported)"] if m.get("source") else []),
            f"  agree: {r['verdicts_agree']}",
        ]
    if report.get("offline_record_only"):
        lines.append("\n" + report["offline_note"])
    lines.append("\n" + report["disclaimer"])
    return "\n".join(lines)
