"""One board worker: steps S4[w] .. S7[w] (PLAN sections 2, 5.4, 7.5, 8, 10).

Runs as its own process. It talks to the network only through fetch.fetch(), writes shared notes only
through memory.NotesStore, and records every submitted note in a local ledger so the survival check can
later prove nothing was lost. Workers capture; they do not judge (verifier.py does).
"""
import sys

sys.dont_write_bytecode = True

import json
import random
import time
from pathlib import Path

import adapter
from common import COMPANY, RUN_REAL, Clock, append_line, canon_json, load_budgets, load_json, pretty_json, rid, sha256_bytes, write_json_new, write_new
from fetch import Allowance, BudgetExhausted, Refused, build_url, fetch, rows_from_budgets, strip_query
from listcheck import check_list, parse_list
from memory import NotesStore, StaleWrite

CANARY_REQUIRED = {"gitlab": ("id", "title"), "palantir": ("id", "text")}
ENDPOINT_STOP, BUDGET_STOP, REFUSED_STOP, STALE_STOP, FAILS_STOP, DONE = ("ENDPOINT_STOP", "BUDGET_STOP", "REFUSED_STOP", "STALE_STOP", "FAILS_STOP", "DONE")


class StopStale(Exception):
    pass


def write_note(store, ledger_path, worker, key, build_entry, retries, sleeper, rng, backoff_ms, pending_path):
    """Version-checked write with bounded stale retries. build_entry(entries) re-judges on every attempt."""
    for attempt in range(retries + 1):
        version, entries = store.read()
        entry = build_entry(entries)
        sha = sha256_bytes(canon_json(entry))
        append_line(ledger_path, {"event": "intent", "key": key, "submitted_sha256": sha, "base_version": version})
        try:
            new_version, stored = store.write(entry, version, worker)
        except StaleWrite as exc:
            append_line(ledger_path, {"event": "outcome", "key": key, "submitted_sha256": sha, "result": "STALE",
                                      "base_version": exc.base_version, "current_version": exc.current_version})
            sleeper(rng.uniform(backoff_ms[0], backoff_ms[1]) / 1000.0)
            continue
        append_line(ledger_path, {"event": "outcome", "key": key, "submitted_sha256": sha, "result": "ACCEPTED",
                                  "version": new_version, "seq": stored["seq"]})
        return new_version, stored
    pending_path = Path(pending_path)
    pending_path.write_bytes(pretty_json({"key": key, "entry": entry}))
    append_line(ledger_path, {"event": "outcome", "key": key, "submitted_sha256": sha, "result": "FAILED", "reason": "stale_retries_exhausted"})
    raise StopStale(key)


def _save(run_dir, worker, ident, kind, result, transport_clock_now, id_match=None):
    """Persist one fetch outcome: raw capture (if any), immutable meta file, and a captures.jsonl line."""
    wdir = Path(run_dir) / "raw" / worker
    name = "list" if kind == "list" else ident
    cap_rel = meta_rel = None
    cap_sha = None
    if result.body is not None:
        cap_rel = "raw/%s/%s.capture" % (worker, name)
        write_new(Path(run_dir) / cap_rel, result.body)
        cap_sha = sha256_bytes(result.body)
    meta = {"worker": worker, "kind": kind, "id": name, "url": strip_query(result.url), "status": result.status, "reason": result.reason,
            "attempts": result.attempts, "bytes": result.bytes_read, "capture_sha256": cap_sha, "fetched_at": result.fetched_at,
            "id_match": id_match, "redirect_location": result.location}
    meta_rel = "raw/%s/%s.meta.json" % (worker, name)
    write_json_new(Path(run_dir) / meta_rel, meta)
    meta_sha = sha256_bytes((Path(run_dir) / meta_rel).read_bytes())
    line = {"kind": kind, "id": name, "capture_file": cap_rel, "capture_sha256": cap_sha, "meta_file": meta_rel, "meta_sha256": meta_sha,
            "status": result.status, "bytes": result.bytes_read, "url": strip_query(result.url)}
    append_line(wdir / "captures.jsonl", line)
    return line, meta


def _index(line):
    out = []
    if line.get("capture_file"):
        out.append({"capture_file": line["capture_file"], "capture_sha256": line["capture_sha256"], "bytes": line["bytes"]})
    out.append({"capture_file": line["meta_file"], "capture_sha256": line["meta_sha256"], "bytes": None})
    return out


def run_worker(spec):
    """spec keys: worker, run_dir, run_id, transport, snapshot_ids (list), snapshot_count, candidates (list of raw ids),
    budgets_path (optional), sleeper (optional), clock (optional), seed (optional rng seed for stale back-off)."""
    worker, run_dir = spec["worker"], Path(spec["run_dir"])
    budgets = load_budgets(spec.get("budgets_path"))
    rows = rows_from_budgets(budgets)
    sleeper = spec.get("sleeper") or time.sleep
    clock = spec.get("clock") or Clock()
    rng = random.Random(spec.get("seed"))
    allowance = Allowance.for_worker(budgets, worker, run_dir / ("requests.%s.jsonl" % worker))
    store = NotesStore(run_dir / "notes.json", RUN_REAL, spec["run_id"], budgets["memory"]["lock_timeout_seconds"], clock, sleeper)
    ledger = run_dir / ("ledger.%s.jsonl" % worker)
    pending = run_dir / ("pending.%s.json" % worker)
    retries, backoff = budgets["retry"]["stale_write_retries_per_note"], budgets["retry"]["stale_write_backoff_ms"]
    caps = budgets["response_caps_bytes"]
    list_cap = caps["%s_list" % worker]
    snap = set(spec["snapshot_ids"])
    state, detail_log = DONE, []
    stats = {"detail_attempted": 0, "detail_404": 0, "consecutive_failures": 0, "notes_written": 0}
    posting_pid = lambda i: "%s:%s" % (COMPANY[worker], i)

    def note(key, builder):
        stats["notes_written"] += 1
        if stats["notes_written"] > budgets["memory"]["notes_per_worker_cap"]:
            raise BudgetExhausted("notes")
        return write_note(store, ledger, worker, key, builder, retries, sleeper, rng, backoff, pending)

    def finish(final_state, extra=None):
        out = {"worker": worker, "state": final_state, "requests_made": allowance.requests_made, "retries_made": allowance.retries_made,
               "bytes_read": allowance.bytes_read, **stats, **(extra or {})}
        (run_dir / ("worker_state.%s.json" % worker)).write_bytes(pretty_json(out))
        return out

    def board_status(kind, extra_captures, payload):
        def build(entries):
            # notes read back are untrusted: only a literal boolean True counts, never a truthy string
            other = [e for e in entries if isinstance(e.get("kind"), str) and e["kind"].startswith("board_status") and e.get("worker") != worker]
            shared = payload.get("endpoint_suspect") is True and any(isinstance(e.get("payload"), dict) and e["payload"].get("endpoint_suspect") is True for e in other)
            return {"kind": kind, "worker": worker, "posting_id": None, "capture_index": extra_captures,
                    "payload": dict(payload, shared_cause_suspected=shared), "verdict_inputs": []}
        return build

    try:
        # ---- S4: list request + endpoint validation
        list_url = build_url(rows, "%s-list" % worker)
        lres = fetch(list_url, rows, allowance, list_cap, spec["transport"], budgets, sleeper, clock)
        lline, _ = _save(run_dir, worker, "list", "list", lres, clock.now())
        lc = check_list(worker, lres, spec["snapshot_count"], budgets)
        write_json_new(run_dir / ("listcheck.%s.json" % worker), lc)
        if not lc["valid"]:
            note("board_status_start", board_status("board_status_start", _index(lline), {"state": ENDPOINT_STOP, "endpoint_suspect": True, "list": lc["invalid_reason"]}))
            write_json_new(run_dir / ("new_candidates.%s.json" % worker), {"candidates": [], "reason": "list_invalid"})
            write_json_new(run_dir / ("canary.%s.json" % worker), {"passed": False, "reason": "list_invalid"})
            return finish(ENDPOINT_STOP, {"reason": "list_invalid"})
        records, _, _ = parse_list(worker, lres.body)
        by_id = {rid(r): r for r in records}

        # ---- S5: discover and score new postings with the unchanged scorer
        new = []
        for ident in sorted(set(by_id) - snap):
            sc = adapter.score_record(adapter.to_engine_record(worker, by_id[ident]))
            if sc["keep"]:
                new.append({"id": ident, "score": sc["score"], "reasons": sc["reasons"]})
        new.sort(key=lambda c: (-c["score"], c["id"]))
        new = new[:budgets["candidates"]["new_per_worker"]]
        write_json_new(run_dir / ("new_candidates.%s.json" % worker), {"candidates": new, "new_ids_in_list": len(set(by_id) - snap)})
        candidates = list(spec["candidates"]) + [c["id"] for c in new if c["id"] not in set(spec["candidates"])]

        # ---- S6: detail canary on a live id (candidate present in the list, else snapshot id present in the list)
        pool = sorted(set(spec["candidates"]) & set(by_id)) or sorted(snap & set(by_id))
        if not pool:
            write_json_new(run_dir / ("canary.%s.json" % worker), {"passed": False, "reason": "no_canary_id"})
            note("board_status_start", board_status("board_status_start", _index(lline), {"state": ENDPOINT_STOP, "endpoint_suspect": True, "list_complete": lc["complete"], "canary": "no_canary_id"}))
            return finish(ENDPOINT_STOP, {"reason": "no_canary_id"})
        canary_id = pool[0]
        extra_idx = _index(lline)
        cres = fetch(build_url(rows, "%s-detail" % worker, canary_id), rows, allowance, caps["detail"], spec["transport"], budgets, sleeper, clock)
        passed, why, crec = False, cres.reason, None
        if cres.ok and "json" in (cres.headers.get("content-type") or "").lower():
            try:
                crec = json.loads(cres.body.decode("utf-8"))
                need = CANARY_REQUIRED[worker]
                if isinstance(crec, dict) and rid(crec) == canary_id and all(k in crec for k in need):
                    passed, why = True, "ok"
                else:
                    why = "id_or_required_fields_missing"
            except ValueError:
                why = "json"
        elif cres.ok:
            why = "content_type"
        cline, _ = _save(run_dir, worker, canary_id, "detail", cres, clock.now(), id_match=bool(passed))
        write_json_new(run_dir / ("canary.%s.json" % worker), {"passed": passed, "canary_id": canary_id, "reason": why, "http_status": cres.status})
        canary_is_candidate = canary_id in candidates
        if not canary_is_candidate:
            extra_idx = extra_idx + _index(cline)
        note("board_status_start", board_status("board_status_start", extra_idx, {
            "state": "RUNNING" if passed else ENDPOINT_STOP, "endpoint_suspect": not passed, "list_complete": lc["complete"],
            "list_reasons": lc["reasons"], "canary": why, "requests_made": allowance.requests_made}))
        if not passed:
            return finish(ENDPOINT_STOP, {"reason": "canary_failed:" + str(why)})

        # ---- S7: detail verification, one batched note per posting
        for ident in candidates:
            if ident == canary_id:
                line, meta = cline, None
            else:
                res = fetch(build_url(rows, "%s-detail" % worker, ident), rows, allowance, caps["detail"], spec["transport"], budgets, sleeper, clock)
                stats["detail_attempted"] += 1
                match, parsed = None, None
                if res.ok:
                    try:
                        parsed = json.loads(res.body.decode("utf-8"))
                        match = isinstance(parsed, dict) and rid(parsed) == ident
                    except ValueError:
                        match = False
                if isinstance(parsed, dict) and parsed.get("synthetic"):  # STOP-SYNTHETIC
                    return finish(ENDPOINT_STOP, {"reason": "STOP-SYNTHETIC: a detail record is flagged synthetic"})
                line, _ = _save(run_dir, worker, ident, "detail", res, clock.now(), id_match=match)
                if res.status == 404:
                    stats["detail_404"] += 1
                failed = not (res.ok or res.status in (404, 410))
                stats["consecutive_failures"] = stats["consecutive_failures"] + 1 if failed else 0
                if stats["consecutive_failures"] >= budgets["retry"]["consecutive_failure_stop"]:
                    return finish(FAILS_STOP, {"reason": "three consecutive fetch failures"})
                if res.reason in ("budget", "budget_bytes", "retry_pool_exhausted"):
                    note("posting", lambda entries, ident=ident, line=line: {"kind": "posting", "worker": worker, "posting_id": posting_pid(ident),
                         "capture_index": _index(line), "verdict_inputs": [{"observation": "fetch_stopped", "value": res.reason}]})
                    return finish(BUDGET_STOP, {"reason": res.reason})
            obs = [{"observation": "detail_http_status", "value": line["status"]},
                   {"observation": "in_list", "value": ident in by_id}, {"observation": "list_complete", "value": lc["complete"]}]
            idx = _index(line)
            note("posting", lambda entries, ident=ident, obs=obs, idx=idx: {"kind": "posting", "worker": worker, "posting_id": posting_pid(ident),
                 "capture_index": idx, "verdict_inputs": obs})
        if stats["detail_attempted"] >= 3 and stats["detail_404"] == stats["detail_attempted"]:
            note("board_status_end", board_status("board_status_end", [], {"state": ENDPOINT_STOP, "endpoint_suspect": True, "many_404_after_canary": True}))
            return finish(ENDPOINT_STOP, {"reason": "every detail request after the canary returned 404"})
        note("board_status_end", board_status("board_status_end", [], {"state": DONE, "requests_made": allowance.requests_made, "endpoint_suspect": False}))
        return finish(DONE)
    except Refused as exc:
        return finish(REFUSED_STOP, {"reason": "REF-ENDPOINT: %s" % exc})
    except BudgetExhausted as exc:
        return finish(BUDGET_STOP, {"reason": "budget:%s" % exc.what})
    except StopStale as exc:
        return finish(STALE_STOP, {"reason": "stale retries exhausted for %s" % exc})
