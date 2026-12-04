"""Test support. Everything here is a TEST DOUBLE: no real endpoint is ever contacted by any test.

* ScriptedTransport answers allow-listed URLs with records derived from the preserved snapshot (plus clearly
  labelled extras). It is NOT a recording of live responses.
* golden_run() runs the whole pipeline once (steps S0 preflight skipped) in a temporary directory and caches it.
"""
import sys

sys.dont_write_bytecode = True

import atexit
import json
import os
import re
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import load_json, no_sleep, records_in, rid  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "synthetic"
FAILURE_PHASE = os.environ.get("JS4_FAILURE_PHASE") == "1"
failure_phase_only = unittest.skipUnless(
    FAILURE_PHASE, "failure-triggering test: runs only in the next phase, after the owner's approval (set JS4_FAILURE_PHASE=1)")

_tmp_dirs = []


def make_tmp(prefix="js4-"):
    d = tempfile.mkdtemp(prefix=prefix)
    _tmp_dirs.append(d)
    return Path(d)


atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp_dirs])


class FakeResponse:
    def __init__(self, status=200, body=b"", headers=None):
        self.status, self._body, self._pos = status, body, 0
        self.headers = {"content-type": "application/json"}
        self.headers.update({k.lower(): v for k, v in (headers or {}).items()})

    def read(self, n):
        chunk = self._body[self._pos:self._pos + n]
        self._pos += len(chunk)
        return chunk

    def close(self):
        pass


class RouteTransport:
    """Unit-test transport: routes maps url -> list of items consumed in order. An item is a FakeResponse or an Exception."""

    def __init__(self, routes):
        self.routes, self.calls = {u: list(v) for u, v in routes.items()}, []

    def get(self, url, timeout):
        self.calls.append(url)
        items = self.routes.get(url)
        if not items:
            raise AssertionError("unexpected request: " + url)
        item = items.pop(0) if len(items) > 1 else items[0]
        if isinstance(item, Exception):
            raise item
        return item


class ScriptedTransport:
    """Picklable transport double built from the preserved snapshot. All records are derived from data/raw/*.json."""

    def __init__(self, gitlab_extra=(), palantir_extra=(), gone_ids=(), status_for=None, gitlab_content=None, list_status=None,
                 gitlab_total_override=None, redirect_ids=()):
        self.gitlab_extra, self.palantir_extra = list(gitlab_extra), list(palantir_extra)
        self.gone_ids, self.status_for = set(gone_ids), dict(status_for or {})
        self.gitlab_content, self.list_status = gitlab_content, dict(list_status or {})
        self.gitlab_total_override, self.redirect_ids = gitlab_total_override, set(redirect_ids)
        self._cache = {}

    def _snap(self, w):
        if w not in self._cache:
            f = {"gitlab": "data/raw/00.json", "palantir": "data/raw/02.json"}[w]
            self._cache[w] = records_in(load_json(ROOT / f))
        return self._cache[w]

    def get(self, url, timeout):
        m = re.match(r"https://(boards-api\.greenhouse\.io/v1/boards/gitlab/jobs|api\.lever\.co/v0/postings/palantir)(?:/([^/?]+))?(\?.*)?$", url)
        if not m:
            raise AssertionError("unexpected URL in test double: " + url)
        w, ident = ("gitlab" if "greenhouse" in m.group(1) else "palantir"), m.group(2)
        if ident is None:
            if w in self.list_status:
                return FakeResponse(self.list_status[w], b"")
            recs = [r for r in self._snap(w) if rid(r) not in self.gone_ids] + (self.gitlab_extra if w == "gitlab" else self.palantir_extra)
            if w == "gitlab":
                total = self.gitlab_total_override if self.gitlab_total_override is not None else len(recs)
                return FakeResponse(200, json.dumps({"jobs": recs, "meta": {"total": total}}).encode())
            return FakeResponse(200, json.dumps(recs).encode())
        if ident in self.redirect_ids:
            return FakeResponse(302, b"", {"Location": "https://evil.example/account"})
        if ident in self.status_for:
            return FakeResponse(self.status_for[ident], b"")
        if ident in self.gone_ids:
            return FakeResponse(404, b"")
        pool = {rid(r): r for r in self._snap(w) + (self.gitlab_extra if w == "gitlab" else self.palantir_extra)}
        if ident not in pool:
            return FakeResponse(404, b"")
        rec = dict(pool[ident])
        if w == "gitlab" and self.gitlab_content:
            rec["content"] = self.gitlab_content
        return FakeResponse(200, json.dumps(rec).encode())


def scored_candidates():
    import orchestrator
    from common import load_budgets
    return orchestrator.select_candidates(orchestrator.score_snapshot(), load_budgets())


_golden = {}


def golden_run(seed=7375):
    """One full pipeline run against the test double, cached for the whole test process. NOT a real run."""
    if "r" in _golden:
        return _golden["r"]
    import orchestrator
    cands = scored_candidates()
    gone = cands["gitlab"][:1]
    new_uuid = str(uuid.UUID(int=12345, version=4))
    gitlab_extra = [{"id": 9000000001, "title": "Frontend Engineer (TEST DOUBLE)", "location": {"name": "Remote, Testland"},
                     "first_published": "2026-12-01T00:00:00-05:00", "company_name": "GitLab"}]
    palantir_extra = [{"id": new_uuid, "text": "Frontend Engineer (TEST DOUBLE)", "categories": {"location": "Testland"}, "workplaceType": "hybrid",
                       "createdAt": 1795000000000, "descriptionPlain": "A test double posting about React and TypeScript. We do not sponsor visas.",
                       "lists": [], "additionalPlain": ""}]
    transport = ScriptedTransport(gitlab_extra, palantir_extra, gone_ids=gone,
                                  gitlab_content="<p>This is a fully remote position.</p><p>We do not sponsor visas. The range is $100,000 - $120,000/year.</p>")
    base = make_tmp("js4-golden-")
    res = orchestrator.run_pipeline(ROOT, base / "evidence", base / "reports", "golden", transport, sleeper=no_sleep, skip_preflight=True, seed=seed)
    _golden["r"] = {"result": res, "base": base, "run_dir": Path(res["run_dir"]), "gone": gone, "candidates": cands, "reports": base / "reports"}
    return _golden["r"]


# ---------------------------------------------------------------- helpers shared by several test files
class HangTransport:
    """A transport that never answers in time (used to test the orchestrator's wall-clock stop)."""

    def get(self, url, timeout):
        import time
        time.sleep(120)


def snapshot_ids(worker):
    f = {"gitlab": "data/raw/00.json", "palantir": "data/raw/02.json"}[worker]
    return sorted(rid(r) for r in records_in(load_json(ROOT / f)))


def run_one_worker(worker, transport, candidates=None, budgets_path=None, run_dir=None):
    """Run ONE worker in this process against a transport double. Returns (run_dir, final_state_dict)."""
    import worker as worker_mod
    from common import FixedClock, RUN_REAL
    from memory import NotesStore
    run_dir = Path(run_dir) if run_dir else make_tmp("js4-worker-") / "run-x"
    run_dir.mkdir(parents=True, exist_ok=True)
    NotesStore(run_dir / "notes.json", RUN_REAL, "x").initialise()
    ids = snapshot_ids(worker)
    if candidates is None:
        candidates = scored_candidates()[worker]
    spec = {"worker": worker, "run_dir": str(run_dir), "run_id": "x", "transport": transport, "snapshot_ids": ids, "snapshot_count": len(ids),
            "candidates": candidates, "budgets_path": budgets_path, "sleeper": no_sleep, "clock": FixedClock("t"), "seed": 1}
    return run_dir, worker_mod.run_worker(spec)


def contend_worker(base_dir, rounds, who, start_barrier, q, kind, hook_barrier=None):
    """Child process for T25 / T26. Each round: read the SAME base version, wait at a barrier, then write."""
    from common import FixedClock
    from memory import NotesStore, StaleWrite
    for i in range(rounds):
        path = Path(base_dir) / ("round%03d" % i) / "notes.json"
        if kind == "broken":
            from broken_memory import BrokenNotesStore
            store = BrokenNotesStore(path, "real", "t", barrier=hook_barrier, clock=FixedClock(who))
        else:
            store = NotesStore(path, "real", "t", clock=FixedClock(who))
        version, _ = store.read()
        start_barrier.wait(30)
        entry = {"kind": "t", "worker": who, "posting_id": "%s-%d" % (who, i), "capture_index": []}
        try:
            nv, e = store.write(entry, version, who)
            q.put((i, who, "ACCEPTED", nv, e["seq"], e["submitted_sha256"]))
        except StaleWrite:
            q.put((i, who, "STALE", None, None, None))
            v2, _ = store.read()
            nv, e = store.write(entry, v2, who)
            q.put((i, who, "RETRY_ACCEPTED", nv, e["seq"], e["submitted_sha256"]))


def run_contention(kind, rounds, base_dir):
    """Drive two child processes through `rounds` forced-contention rounds. Returns the list of queue records."""
    import multiprocessing
    from common import RUN_REAL
    from memory import NotesStore
    ctx = multiprocessing.get_context("spawn")
    for i in range(rounds):
        NotesStore(Path(base_dir) / ("round%03d" % i) / "notes.json", RUN_REAL, "t").path.parent.mkdir(parents=True, exist_ok=True)
        NotesStore(Path(base_dir) / ("round%03d" % i) / "notes.json", RUN_REAL, "t").initialise()
    start, hook, q = ctx.Barrier(2), ctx.Barrier(2), ctx.Queue()
    procs = [ctx.Process(target=contend_worker, args=(str(base_dir), rounds, who, start, q, kind, hook)) for who in ("gitlab", "palantir")]
    for p in procs:
        p.start()
    out = []
    expected = rounds * 2 if kind == "broken" else None
    for p in procs:
        p.join(120)
        assert p.exitcode == 0, "contention child failed (exit %s)" % p.exitcode
    while not q.empty():
        out.append(q.get())
    return out
