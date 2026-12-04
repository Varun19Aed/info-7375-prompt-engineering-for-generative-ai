"""Versioned shared notes with atomic stale-write rejection (PLAN section 8).

The version check and the file replacement happen inside ONE critical section under ONE
exclusive OS lock (fcntl.flock on a separate lock file). Readers take no lock: os.replace is atomic,
so they always see a complete file. The OS drops the lock if its process dies.

Everything else in the project must go through this module to touch notes.json (T09 scans for that).
"""
import sys

sys.dont_write_bytecode = True

import fcntl
import json
import os
import subprocess
import time
from pathlib import Path

from common import ZERO_HASH, Clock, atomic_write_bytes, canon_json, pretty_json, sha256_bytes

SCHEMA = 1
CLOUD_MARKERS = ("Mobile Documents", "CloudStorage", "iCloud", "Dropbox", "OneDrive", "Google Drive", "Box Sync")
RESERVED = {"seq", "version_written", "run_kind", "base_version", "written_at", "prev_entry_sha256", "submitted_sha256"}


class StaleWrite(Exception):
    def __init__(self, base_version, current_version):
        super().__init__("stale write: base %s, current %s" % (base_version, current_version))
        self.base_version, self.current_version = base_version, current_version


class MemoryCorrupt(Exception):
    pass


class RunKindMismatch(Exception):
    pass


class LockTimeout(Exception):
    pass


def entry_sha256(entry):
    return sha256_bytes(canon_json(entry))


def verify_chain(entries):
    """Return a list of problems with seq numbering and the prev_entry_sha256 hash chain."""
    problems, prev = [], ZERO_HASH
    for i, e in enumerate(entries, start=1):
        if e.get("seq") != i:
            problems.append("seq gap at position %d (seq=%r)" % (i, e.get("seq")))
        if e.get("version_written") != i:
            problems.append("version_written mismatch at position %d" % i)
        if e.get("prev_entry_sha256") != prev:
            problems.append("hash chain broken at seq %r" % e.get("seq"))
        prev = entry_sha256(e)
    return problems


def looks_cloud_synced(path):
    """Heuristic only: advisory locks are unreliable on cloud-synced or network folders (STOP-FS)."""
    text = str(Path(path).resolve())
    return any(m.lower() in text.lower() for m in CLOUD_MARKERS)


def lock_probe(directory, timeout=20):
    """Preflight probe: this process holds the lock; a separate process must be unable to take it."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / ".lock_probe"
    fd = os.open(str(lock), os.O_CREAT | os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        code = ("import fcntl,os,sys\nfd=os.open(sys.argv[1],os.O_RDWR)\n"
                "try:\n fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)\n sys.exit(1)\n"
                "except BlockingIOError:\n sys.exit(0)\n")
        r = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(lock)], timeout=timeout)
        return r.returncode == 0
    finally:
        os.close(fd)
        try:
            lock.unlink()
        except OSError:
            pass


class NotesStore:
    def __init__(self, path, run_kind, run_id, lock_timeout=30.0, clock=None, sleeper=time.sleep):
        self.path = Path(path)
        self.lock_path = self.path.with_name(self.path.name + ".lock")
        self.rej_path = self.path.parent / "rejections.log"
        self.run_kind, self.run_id = run_kind, run_id
        self.lock_timeout, self.clock, self.sleeper = lock_timeout, clock or Clock(), sleeper

    # ---- locking
    def _acquire(self):
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR)
        deadline = time.monotonic() + self.lock_timeout
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return fd
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    os.close(fd)
                    raise LockTimeout("could not take the notes lock within %ss" % self.lock_timeout)
                self.sleeper(0.005)

    # ---- reading
    def _parse(self, raw):
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise MemoryCorrupt("notes file is not valid JSON")
        if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not isinstance(doc.get("entries"), list) \
                or not isinstance(doc.get("version"), int) or doc["version"] != len(doc["entries"]):
            raise MemoryCorrupt("notes file failed the schema check")
        if doc.get("run_kind") != self.run_kind:
            raise RunKindMismatch("notes file is %r, caller declared %r" % (doc.get("run_kind"), self.run_kind))
        for e in doc["entries"]:
            if e.get("run_kind") != self.run_kind:
                raise RunKindMismatch("entry run_kind differs from the file header")
        return doc

    def _read_file(self):
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            raise MemoryCorrupt("notes file is missing")

    def read(self):
        """(version, entries). No lock needed: the file is always complete (atomic replace)."""
        doc = self._parse(self._read_file())
        return doc["version"], doc["entries"]

    def initialise(self):
        """Create the notes file if absent (under the lock). Safe to call from several processes."""
        fd = self._acquire()
        try:
            if not self.path.exists():
                doc = {"schema": SCHEMA, "run_kind": self.run_kind, "run_id": self.run_id, "version": 0, "entries": []}
                atomic_write_bytes(self.path, pretty_json(doc))
        finally:
            os.close(fd)

    # ---- writing
    def _log_rejection(self, worker, base, current, submitted_sha):
        with open(self.rej_path, "ab") as fh:
            fh.write(canon_json({"worker": worker, "base_version": base, "current_version": current,
                                 "submitted_sha256": submitted_sha, "at": self.clock.now()}) + b"\n")
            fh.flush()
            os.fsync(fh.fileno())

    def write(self, submitted, base_version, worker="?"):
        """Atomic check-and-write. Raises StaleWrite (and changes nothing) if the version moved on."""
        if RESERVED & set(submitted):
            raise ValueError("entry uses reserved keys: %s" % sorted(RESERVED & set(submitted)))
        submitted_sha = sha256_bytes(canon_json(submitted))
        fd = self._acquire()
        try:
            doc = self._parse(self._read_file())  # re-read WHILE holding the lock
            if doc["version"] != base_version:
                self._log_rejection(worker, base_version, doc["version"], submitted_sha)
                raise StaleWrite(base_version, doc["version"])
            prev = entry_sha256(doc["entries"][-1]) if doc["entries"] else ZERO_HASH
            entry = dict(submitted)
            entry.update(seq=doc["version"] + 1, version_written=doc["version"] + 1, run_kind=self.run_kind,
                         base_version=base_version, written_at=self.clock.now(), prev_entry_sha256=prev,
                         submitted_sha256=submitted_sha)
            doc["entries"].append(entry)
            doc["version"] += 1
            atomic_write_bytes(self.path, pretty_json(doc))
            return doc["version"], entry
        finally:
            os.close(fd)  # closing the descriptor releases the flock
