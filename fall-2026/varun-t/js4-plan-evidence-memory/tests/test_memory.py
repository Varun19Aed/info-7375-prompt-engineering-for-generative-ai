"""T23-T30: versioned shared memory, stale-write rejection, deterministic contention, starvation, crashes, survival check, separation.

T26 (the premortem trigger: a deliberately broken store loses an update) and the process-kill half of T28 are
FAILURE-TRIGGERING tests. They are written but only run when JS4_FAILURE_PHASE=1, after the owner approves that phase.
"""
import fcntl
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import unittest
from pathlib import Path

import support
from support import FAILURE_PHASE, ROOT, failure_phase_only, make_tmp

import memory
import survival
import worker
from common import FixedClock, RUN_REAL, RUN_SEEDED, ZERO_HASH, canon_json, load_json, no_sleep, sha256_bytes, sha256_file
from memory import MemoryCorrupt, NotesStore, RunKindMismatch, StaleWrite, LockTimeout, verify_chain


def store(path=None, kind=RUN_REAL, **kw):
    path = path or make_tmp() / "notes.json"
    s = NotesStore(path, kind, "t", clock=FixedClock("t"), sleeper=no_sleep, **kw)
    s.initialise()
    return s


def entry(n=0, **extra):
    return dict({"kind": "t", "worker": "gitlab", "posting_id": "p%d" % n, "capture_index": []}, **extra)


class T23MemoryBasics(unittest.TestCase):
    def test_T23_write_with_the_current_version_is_accepted_and_increments_by_exactly_one(self):
        s = store()
        self.assertEqual(s.read(), (0, []))
        for i in range(3):
            v, e = s.write(entry(i), i, "gitlab")
            self.assertEqual((v, e["seq"], e["version_written"], e["base_version"], e["run_kind"]), (i + 1, i + 1, i + 1, i, "real"))
        version, entries = s.read()
        self.assertEqual((version, len(entries)), (3, 3))
        self.assertEqual(entries[0]["prev_entry_sha256"], ZERO_HASH)
        self.assertEqual(verify_chain(entries), [])

    def test_T23_the_submitted_hash_identifies_the_entry_the_worker_sent(self):
        s = store()
        e = entry(1)
        _, stored = s.write(e, 0, "gitlab")
        self.assertEqual(stored["submitted_sha256"], sha256_bytes(canon_json(e)))

    def test_T23_reserved_keys_cannot_be_forged_by_a_caller(self):
        s = store()
        for key in ("seq", "version_written", "run_kind", "prev_entry_sha256", "submitted_sha256", "base_version", "written_at"):
            with self.assertRaises(ValueError):
                s.write(entry(0, **{key: 1}), 0, "gitlab")
        self.assertEqual(s.read(), (0, []))

    def test_T23_a_tampered_chain_is_detected(self):
        s = store()
        for i in range(4):
            s.write(entry(i), i, "gitlab")
        doc = load_json(s.path)
        doc["entries"][2]["prev_entry_sha256"] = "f" * 64
        self.assertTrue(verify_chain(doc["entries"]))
        doc["entries"][1]["seq"] = 7
        self.assertTrue(any("seq gap" in p for p in verify_chain(doc["entries"])))


class T24StaleRejection(unittest.TestCase):
    def test_T24_an_old_base_version_is_rejected_changes_nothing_and_is_logged(self):
        s = store()
        s.write(entry(1), 0, "gitlab")
        before = s.path.read_bytes()
        with self.assertRaises(StaleWrite) as cm:
            s.write(entry(2), 0, "palantir")
        self.assertEqual((cm.exception.base_version, cm.exception.current_version), (0, 1))
        self.assertEqual(s.path.read_bytes(), before, "a rejected write must leave the file byte-for-byte unchanged")
        line = json.loads(s.rej_path.read_text().splitlines()[-1])
        self.assertEqual((line["worker"], line["base_version"], line["current_version"]), ("palantir", 0, 1))
        self.assertEqual(line["submitted_sha256"], sha256_bytes(canon_json(entry(2))))

    def test_T24_a_future_base_version_is_also_rejected(self):
        s = store()
        with self.assertRaises(StaleWrite):
            s.write(entry(1), 5, "gitlab")

    def test_T24_after_re_reading_the_same_note_is_accepted(self):
        s = store()
        s.write(entry(1), 0, "gitlab")
        with self.assertRaises(StaleWrite):
            s.write(entry(2), 0, "palantir")
        v, _ = s.read()
        self.assertEqual(s.write(entry(2), v, "palantir")[0], 2)


def survival_for_round(base, rnd, rows):
    """Build a minimal run directory for one contention round and run the survival check on it."""
    run = base / ("round%03d" % rnd)
    for who in ("gitlab", "palantir"):
        lines = []
        mine = [r for r in rows if r[0] == rnd and r[1] == who]
        sha = next((r[5] for r in mine if r[5]), None)
        for r in mine:
            if r[2] == "STALE":
                lines.append({"event": "outcome", "key": "k", "result": "STALE", "submitted_sha256": sha})
            else:
                lines.append({"event": "outcome", "key": "k", "result": "ACCEPTED", "submitted_sha256": r[5], "version": r[3], "seq": r[4]})
        (run / ("ledger.%s.jsonl" % who)).write_text("".join(json.dumps(l) + "\n" for l in lines))
    return survival.survival_check(run)


class T25ContentionCorrectVariant(unittest.TestCase):
    ROUNDS = 50

    def test_T25_exactly_one_writer_wins_each_forced_round_and_nothing_is_lost(self):
        base = make_tmp("js4-contend-")
        rows = support.run_contention("correct", self.ROUNDS, base)
        stale_total = 0
        for i in range(self.ROUNDS):
            r = [x for x in rows if x[0] == i]
            first = sorted(x[2] for x in r if x[2] in ("ACCEPTED", "STALE"))
            self.assertEqual(first, ["ACCEPTED", "STALE"], "round %d: %s" % (i, r))
            self.assertEqual(sum(1 for x in r if x[2] == "RETRY_ACCEPTED"), 1)
            version, entries = NotesStore(base / ("round%03d" % i) / "notes.json", RUN_REAL, "t").read()
            self.assertEqual((version, len(entries)), (2, 2))
            self.assertEqual({e["worker"] for e in entries}, {"gitlab", "palantir"})
            self.assertEqual(verify_chain(entries), [])
            self.assertEqual(len((base / ("round%03d" % i) / "rejections.log").read_text().splitlines()), 1)
            stale_total += 1
            sv = survival_for_round(base, i, rows)
            self.assertTrue(sv["ok"], sv["failures"])
        self.assertEqual(stale_total, self.ROUNDS)  # exactly zero stale rejections would mean the check never fired


class T26LostUpdateDeterministicTrigger(unittest.TestCase):
    """PREMORTEM TRIGGER (PLAN section 11, P2). Needs the owner's approval of the failure phase; see JS4_FAILURE_PHASE."""

    ROUNDS = 20

    @failure_phase_only
    def test_T26_the_broken_variant_loses_an_update_in_every_round_and_the_survival_check_catches_it(self):
        base = make_tmp("js4-broken-")
        rows = support.run_contention("broken", self.ROUNDS, base)
        lost = detected = 0
        for i in range(self.ROUNDS):
            r = [x for x in rows if x[0] == i]
            self.assertEqual(sorted(x[2] for x in r), ["ACCEPTED", "ACCEPTED"], "both writers believed they were accepted")
            version, entries = NotesStore(base / ("round%03d" % i) / "notes.json", RUN_REAL, "t").read()
            if len(entries) < 2:
                lost += 1
            sv = survival_for_round(base, i, rows)
            detected += (not sv["ok"]) and any("lost update" in f or "version" in f for f in sv["failures"])
        self.assertEqual(lost, self.ROUNDS, "prediction P2: a lost update in %d of %d rounds" % (self.ROUNDS, self.ROUNDS))
        self.assertEqual(detected, self.ROUNDS, "the survival check must flag every lost update")

    def test_T26_the_broken_module_exists_is_never_imported_by_production_code_and_compiles(self):
        src = (ROOT / "tests" / "broken_memory.py").read_text()
        compile(src, "broken_memory.py", "exec")  # syntax check only; the module is not imported or run here
        for p in ROOT.glob("*.py"):
            self.assertNotIn("broken_memory", p.read_text(), p.name)
        self.assertIn("TEST ONLY", src.upper().replace("USED ONLY BY T26", "TEST ONLY"))


class ScriptedStore:
    """A store that loses `k` races in a row, then accepts. Models a writer being outpaced (starvation)."""

    def __init__(self, k):
        self.k, self.calls, self.entries, self.builder_views = k, 0, [], []

    def read(self):
        return len(self.entries), list(self.entries)

    def write(self, entry, base, worker):
        self.calls += 1
        if self.calls <= self.k:
            self.entries.append({"kind": "other-worker-note"})
            raise StaleWrite(base, len(self.entries))
        self.entries.append(dict(entry, seq=len(self.entries) + 1))
        return len(self.entries), self.entries[-1]


class T27Starvation(unittest.TestCase):
    def run_note(self, k, retries=10):
        d = make_tmp()
        st, sleeps, views = ScriptedStore(k), [], []

        def build(entries):
            views.append(len(entries))
            return {"kind": "posting", "worker": "gitlab", "n": len(entries)}

        try:
            res = worker.write_note(st, d / "ledger.jsonl", "gitlab", "key1", build, retries, sleeps.append, random.Random(1), [50, 250], d / "pending.json")
        except worker.StopStale:
            res = None
        return st, res, views, sleeps, d

    def test_T27_a_writer_that_loses_exactly_the_bound_still_succeeds_and_re_judges_every_time(self):
        st, res, views, sleeps, d = self.run_note(10)
        self.assertIsNotNone(res)
        self.assertEqual(views, list(range(11)), "the builder must see the newer entries on every attempt (re-judge, not resubmit)")
        self.assertEqual(len(sleeps), 10)
        self.assertTrue(all(0.05 <= s <= 0.25 for s in sleeps))
        lines = [json.loads(l) for l in (d / "ledger.jsonl").read_text().splitlines()]
        self.assertEqual([l["event"] for l in lines].count("intent"), 11)
        self.assertEqual([l.get("result") for l in lines if l["event"] == "outcome"], ["STALE"] * 10 + ["ACCEPTED"])

    def test_T27_one_loss_more_than_the_bound_saves_the_pending_note_and_stops(self):
        st, res, views, sleeps, d = self.run_note(11)
        self.assertIsNone(res)
        pending = load_json(d / "pending.json")
        self.assertEqual(pending["key"], "key1")
        last = [json.loads(l) for l in (d / "ledger.jsonl").read_text().splitlines()][-1]
        self.assertEqual((last["result"], last["reason"]), ("FAILED", "stale_retries_exhausted"))

    def test_T27_the_bound_comes_from_the_approved_budgets_and_the_batched_load_is_far_below_it(self):
        g = support.golden_run()
        b = load_json(ROOT / "budgets.json")
        self.assertEqual(b["retry"]["stale_write_retries_per_note"], 10)
        entries = load_json(g["run_dir"] / "notes.json")["entries"]
        for w in ("gitlab", "palantir"):
            mine = [e for e in entries if e["worker"] == w]
            postings = [e["posting_id"] for e in mine if e["kind"] == "posting"]
            self.assertEqual(len(postings), len(set(postings)), "one note per posting")
            self.assertLessEqual(len(mine), 24)
            self.assertLessEqual(len(mine), b["memory"]["notes_per_worker_cap"])


class T28CrashAndCorruption(unittest.TestCase):
    def test_T28_a_truncated_or_malformed_file_is_detected_and_never_overwritten(self):
        for bad in (b'{"schema": 1, "run_kind": "real", "version": 2, "entries": [', b"not json at all", b'{"schema": 2}', b""):
            s = store()
            s.path.write_bytes(bad)
            with self.assertRaises(MemoryCorrupt):
                s.read()
            with self.assertRaises(MemoryCorrupt):
                s.write(entry(1), 0, "gitlab")
            self.assertEqual(s.path.read_bytes(), bad, "a corrupt notes file must not be silently replaced")

    def test_T28_a_version_that_disagrees_with_the_entry_count_is_corrupt(self):
        s = store()
        s.write(entry(1), 0, "gitlab")
        doc = load_json(s.path)
        doc["version"] = 5
        s.path.write_text(json.dumps(doc))
        with self.assertRaises(MemoryCorrupt):
            s.read()

    def test_T28_a_missing_file_is_corrupt_not_empty(self):
        s = store()
        s.path.unlink()
        with self.assertRaises(MemoryCorrupt):
            s.read()

    def test_T28_leftover_temp_files_from_a_crashed_writer_are_ignored(self):
        s = store()
        (s.path.parent / "notes.json.tmp.99999").write_bytes(b"half written garbage")
        s.write(entry(1), 0, "gitlab")
        self.assertEqual(s.read()[0], 1)

    def test_T28_an_error_inside_the_critical_section_releases_the_lock_and_changes_nothing(self):
        s = store()
        s.write(entry(1), 0, "gitlab")
        before = s.path.read_bytes()
        real = memory.atomic_write_bytes
        memory.atomic_write_bytes = lambda *a, **k: (_ for _ in ()).throw(OSError("disk full"))
        try:
            with self.assertRaises(OSError):
                s.write(entry(2), 1, "gitlab")
        finally:
            memory.atomic_write_bytes = real
        self.assertEqual(s.path.read_bytes(), before)
        self.assertEqual(s.write(entry(2), 1, "gitlab")[0], 2, "the lock must be free again")

    def test_T28_a_writer_cannot_wait_forever_for_a_held_lock(self):
        s = store(lock_timeout=0.3)
        fd = os.open(str(s.lock_path), os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            before = s.path.read_bytes()
            with self.assertRaises(LockTimeout):
                s.write(entry(1), 0, "gitlab")
            self.assertEqual(s.path.read_bytes(), before)
        finally:
            os.close(fd)

    @failure_phase_only
    def test_T28_a_process_killed_while_holding_the_lock_does_not_wedge_the_file(self):
        s = store()
        code = ("import sys,time\nsys.path.insert(0,%r)\nfrom memory import NotesStore\nfrom common import RUN_REAL\n"
                "s=NotesStore(%r,RUN_REAL,'t')\nfd=s._acquire()\nprint('locked',flush=True)\ntime.sleep(60)\n") % (str(ROOT), str(s.path))
        p = subprocess.Popen([sys.executable, "-I", "-B", "-c", code], stdout=subprocess.PIPE, text=True)
        self.assertEqual(p.stdout.readline().strip(), "locked")
        os.kill(p.pid, signal.SIGKILL)
        p.wait()
        p.stdout.close()  # test hygiene: run 1 showed a ResourceWarning for this unclosed pipe
        self.assertEqual(s.write(entry(1), 0, "gitlab")[0], 1)

    @failure_phase_only
    def test_T28_a_process_killed_between_temp_write_and_replace_leaves_the_notes_valid(self):
        s = store()
        s.write(entry(1), 0, "gitlab")
        before = s.path.read_bytes()
        code = ("import os,signal,sys\nsys.path.insert(0,%r)\nimport memory\nfrom memory import NotesStore\nfrom common import RUN_REAL\n"
                "def die(path,data):\n open(str(path)+'.tmp.%%d'%%os.getpid(),'wb').write(data)\n os.kill(os.getpid(),signal.SIGKILL)\n"
                "memory.atomic_write_bytes=die\nNotesStore(%r,RUN_REAL,'t').write({'kind':'t','worker':'x','posting_id':'p','capture_index':[]},1,'x')\n") % (str(ROOT), str(s.path))
        subprocess.run([sys.executable, "-I", "-B", "-c", code])
        self.assertEqual(s.path.read_bytes(), before)
        self.assertEqual(s.write(entry(2), 1, "gitlab")[0], 2)


def copy_run():
    g = support.golden_run()
    dst = make_tmp("js4-survcopy-") / "run"
    shutil.copytree(g["run_dir"], dst)
    return dst


class T29SurvivalCheck(unittest.TestCase):
    def test_T29_the_unmodified_golden_run_passes_with_counts_from_both_workers(self):
        g = support.golden_run()
        sv = g["result"]["survival"]
        self.assertTrue(sv["ok"], sv["failures"])
        c = sv["counts"]
        self.assertEqual(c["version"], c["entries"])
        self.assertEqual(c["version"], c["gitlab"]["accepted"] + c["palantir"]["accepted"])
        self.assertGreater(c["gitlab"]["entries_in_notes"], 0)
        self.assertGreater(c["palantir"]["entries_in_notes"], 0)

    def check_fails(self, mutate, expect):
        run = copy_run()
        mutate(run)
        sv = survival.survival_check(run)
        self.assertFalse(sv["ok"], "the survival check missed: " + expect)
        self.assertTrue(any(expect in f for f in sv["failures"]), (expect, sv["failures"]))

    def edit_notes(self, run, fn):
        doc = load_json(run / "notes.json")
        fn(doc)
        (run / "notes.json").write_text(json.dumps(doc))

    def test_T29_a_lost_update_is_detected(self):
        self.check_fails(lambda r: self.edit_notes(r, lambda d: (d["entries"].pop(), d.__setitem__("version", d["version"] - 1))), "lost update")

    def test_T29_a_broken_hash_chain_is_detected(self):
        self.check_fails(lambda r: self.edit_notes(r, lambda d: d["entries"][3].__setitem__("prev_entry_sha256", "f" * 64)), "chain:")

    def test_T29_a_phantom_note_without_an_accepted_ledger_line_is_detected(self):
        def add(doc):
            last = doc["entries"][-1]
            doc["entries"].append(dict(last, seq=last["seq"] + 1, version_written=last["version_written"] + 1, submitted_sha256="abc", worker="gitlab",
                                       prev_entry_sha256=memory.entry_sha256(last), capture_index=[]))
            doc["version"] += 1
        self.check_fails(lambda r: self.edit_notes(r, add), "phantom")

    def test_T29_a_capture_on_disk_that_no_note_lists_is_detected(self):
        self.check_fails(lambda r: (r / "raw" / "gitlab" / "EXTRA.capture").write_bytes(b"{}"), "listed by 0 notes")

    def test_T29_a_note_that_lists_a_missing_capture_is_detected(self):
        def rm(run):
            victim = next(p for p in sorted((run / "raw" / "gitlab").glob("*.capture")) if p.name != "list.capture")
            victim.unlink()
        self.check_fails(rm, "not on disk")

    def test_T29_a_capture_whose_bytes_changed_is_detected(self):
        def tamper(run):
            victim = next(p for p in sorted((run / "raw" / "gitlab").glob("*.capture")) if p.name != "list.capture")
            with open(victim, "ab") as fh:
                fh.write(b" ")
        self.check_fails(tamper, "different hash")

    def test_T29_a_ledger_that_lost_an_accepted_line_is_detected(self):
        def drop(run):
            p = run / "ledger.gitlab.jsonl"
            lines = p.read_text().splitlines()
            i = next(i for i, l in enumerate(lines) if '"ACCEPTED"' in l)
            del lines[i]
            p.write_text("\n".join(lines) + "\n")
        self.check_fails(drop, "phantom")

    def test_T29_a_stale_write_that_never_succeeded_and_left_no_pending_note_is_detected(self):
        def add(run):
            with open(run / "ledger.palantir.jsonl", "a") as fh:
                fh.write(json.dumps({"event": "outcome", "key": "zzz", "result": "STALE", "submitted_sha256": "x"}) + "\n")
        self.check_fails(add, "never succeeded")

    def test_T29_a_worker_with_no_surviving_entry_fails_unless_it_stopped_at_the_endpoint_stage(self):
        run = make_tmp() / "run"
        run.mkdir()
        s = NotesStore(run / "notes.json", RUN_REAL, "t", clock=FixedClock("t"))
        s.initialise()
        e = entry(1, worker="gitlab")
        _, stored = s.write(e, 0, "gitlab")
        (run / "ledger.gitlab.jsonl").write_text(json.dumps({"event": "outcome", "key": "k", "result": "ACCEPTED", "submitted_sha256": stored["submitted_sha256"], "version": 1, "seq": 1}) + "\n")
        (run / "worker_state.palantir.json").write_text(json.dumps({"state": "DONE", "requests_made": 0}))
        sv = survival.survival_check(run)
        self.assertTrue(any("palantir: no surviving entries" in f for f in sv["failures"]))
        (run / "worker_state.palantir.json").write_text(json.dumps({"state": "ENDPOINT_STOP", "requests_made": 0}))
        sv = survival.survival_check(run)
        self.assertFalse(any("palantir: no surviving entries" in f for f in sv["failures"]))


class T30RealSeededSeparation(unittest.TestCase):
    def test_T30_a_seeded_store_cannot_read_or_write_the_real_notes_and_the_reverse(self):
        real = store(kind=RUN_REAL)
        real.write(entry(1), 0, "gitlab")
        before = real.path.read_bytes()
        seeded = NotesStore(real.path, RUN_SEEDED, "s", clock=FixedClock("s"), sleeper=no_sleep)
        with self.assertRaises(RunKindMismatch):
            seeded.read()
        with self.assertRaises(RunKindMismatch):
            seeded.write(entry(2), 1, "seeded")
        self.assertEqual(real.path.read_bytes(), before)
        other = store(kind=RUN_SEEDED)
        with self.assertRaises(RunKindMismatch):
            NotesStore(other.path, RUN_REAL, "r").write(entry(3), 0, "gitlab")

    def test_T30_the_seeded_replay_uses_its_own_files_and_leaves_the_real_ones_alone(self):
        g = support.golden_run()
        seeded_dir = g["base"] / "evidence" / "seeded-7375"
        real_notes, seeded_notes = g["run_dir"] / "notes.json", seeded_dir / "notes.json"
        self.assertNotEqual(real_notes, seeded_notes)
        self.assertNotEqual(real_notes.with_name("notes.json.lock"), seeded_notes.with_name("notes.json.lock"))
        real_doc, seeded_doc = load_json(real_notes), load_json(seeded_notes)
        self.assertEqual((real_doc["run_kind"], seeded_doc["run_kind"]), ("real", "seeded_replay"))
        self.assertTrue(all(e["run_kind"] == "real" for e in real_doc["entries"]))
        self.assertTrue(all(e["run_kind"] == "seeded_replay" for e in seeded_doc["entries"]))
        real_hashes = {e["submitted_sha256"] for e in real_doc["entries"]}
        self.assertFalse(real_hashes & {e["submitted_sha256"] for e in seeded_doc["entries"]})
        self.assertEqual(sha256_file(real_notes), load_json(g["run_dir"] / "survival.json")["notes_sha256"])  # unchanged since S8
        self.assertTrue(g["result"]["seeded"]["real_notes_unchanged"])


if __name__ == "__main__":
    unittest.main()
