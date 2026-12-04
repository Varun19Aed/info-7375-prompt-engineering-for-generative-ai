"""Memory survival check and request-log reconciliation (PLAN 8.5, 6.3; steps S8 and S12).

Did both workers' accepted updates survive? Uses three independent records:
the notes file, each worker's local ledger, and the capture files actually on disk.
A failure marks the run INVALID. Nothing here trusts the notes file's own counters.
"""
import sys

sys.dont_write_bytecode = True

from pathlib import Path

from common import WORKERS, load_json, read_lines, sha256_file
from memory import verify_chain


def survival_check(run_dir, notes_path=None):
    run_dir = Path(run_dir)
    notes_path = Path(notes_path or run_dir / "notes.json")
    failures, counts = [], {}
    try:
        doc = load_json(notes_path)
        entries, version = doc["entries"], doc["version"]
    except (OSError, ValueError, KeyError) as exc:
        return {"ok": False, "failures": ["notes file unreadable: %s" % exc], "counts": {}}
    by_sha = {e.get("submitted_sha256"): e for e in entries}
    accepted_total = 0
    stop_states = {}
    for w in WORKERS:
        sp = run_dir / ("worker_state.%s.json" % w)
        stop_states[w] = load_json(sp).get("state") if sp.exists() else None
        lines = read_lines(run_dir / ("ledger.%s.jsonl" % w))
        accepted = [l for l in lines if l.get("event") == "outcome" and l.get("result") == "ACCEPTED"]
        accepted_total += len(accepted)
        counts[w] = {"accepted": len(accepted), "stale": sum(1 for l in lines if l.get("result") == "STALE"),
                     "entries_in_notes": sum(1 for e in entries if e.get("worker") == w)}
        for l in accepted:  # check 1: every accepted entry is in the notes with matching seq and version
            e = by_sha.get(l["submitted_sha256"])
            if e is None:
                failures.append("%s: accepted entry %s... is missing from notes.json (lost update)" % (w, l["submitted_sha256"][:12]))
            elif e["seq"] != l["seq"] or e["version_written"] != l["version"]:
                failures.append("%s: accepted entry %s... has seq/version different from the ledger" % (w, l["submitted_sha256"][:12]))
        accepted_shas = {l["submitted_sha256"] for l in accepted}
        for e in entries:  # check 3: no phantom notes
            if e.get("worker") == w and e.get("submitted_sha256") not in accepted_shas:
                failures.append("%s: note seq %s has no ACCEPTED ledger line (phantom note)" % (w, e.get("seq")))
        # check 6: every STALE was followed by an ACCEPTED for the same key, or a saved pending note
        accepted_keys = {l["key"] for l in accepted}
        for l in lines:
            if l.get("result") == "STALE" and l["key"] not in accepted_keys and not (run_dir / ("pending.%s.json" % w)).exists():
                failures.append("%s: stale write for %s never succeeded and no pending note was saved" % (w, l["key"]))
        # check 5: a worker with no surviving entry is only allowed if it stopped at the endpoint stage before writing
        if counts[w]["entries_in_notes"] == 0 and not (stop_states[w] == "ENDPOINT_STOP" and counts[w]["accepted"] == 0):
            failures.append("%s: no surviving entries in notes.json" % w)
    # check 2: version arithmetic and hash chain
    if version != accepted_total:
        failures.append("notes version %d != accepted writes across both ledgers %d" % (version, accepted_total))
    if len(entries) != accepted_total:
        failures.append("entries %d != accepted writes %d" % (len(entries), accepted_total))
    failures.extend("chain: " + p for p in verify_chain(entries))
    # check 4: capture index <-> files on disk, in both directions
    listed = {}
    for e in entries:
        for item in e.get("capture_index") or []:
            listed[item["capture_file"]] = listed.get(item["capture_file"], 0) + 1
    on_disk = {}
    for w in WORKERS:
        d = run_dir / "raw" / w
        if d.is_dir():
            for f in sorted(d.iterdir()):
                if f.name.endswith((".capture", ".meta.json")):
                    on_disk["raw/%s/%s" % (w, f.name)] = sha256_file(f)
    for f in on_disk:
        if listed.get(f, 0) != 1:
            failures.append("capture file %s is listed by %d notes (must be exactly 1)" % (f, listed.get(f, 0)))
    for e in entries:
        for item in e.get("capture_index") or []:
            f = item["capture_file"]
            if f not in on_disk:
                failures.append("note seq %s lists %s which is not on disk" % (e["seq"], f))
            elif on_disk[f] != item["capture_sha256"]:
                failures.append("note seq %s lists %s with a different hash than the file on disk" % (e["seq"], f))
    counts.update(version=version, entries=len(entries), accepted_total=accepted_total, captures_on_disk=len(on_disk), worker_states=stop_states)
    return {"ok": not failures, "failures": failures, "counts": counts}


def reconcile_requests(run_dir, budgets):
    """Compare each worker's request log with its allowance; the total must not exceed the approved total."""
    run_dir = Path(run_dir)
    per, total, failures = {}, 0, []
    for w in WORKERS:
        log = run_dir / ("requests.%s.jsonl" % w)
        n = len(read_lines(log))
        per[w], total = n, total + n
        if n > budgets["request_allowance_per_worker"]["total"]:
            failures.append("%s made %d logged requests, allowance is %d" % (w, n, budgets["request_allowance_per_worker"]["total"]))
        sp = run_dir / ("worker_state.%s.json" % w)
        if sp.exists() and load_json(sp).get("requests_made") != n:
            failures.append("%s reports %s requests but the request log has %d" % (w, load_json(sp).get("requests_made"), n))
    if total > budgets["request_allowance_total"]:
        failures.append("total logged requests %d exceed %d" % (total, budgets["request_allowance_total"]))
    return {"ok": not failures, "failures": failures, "per_worker": per, "total": total}
