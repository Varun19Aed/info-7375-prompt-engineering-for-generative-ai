"""DELIBERATELY BROKEN notes store. Used ONLY by T26 (the premortem trigger test) and never imported by production code.

The bug being modelled (PLAN section 11, cause 1): the version check happens OUTSIDE the lock and the replace happens
later with no re-check. A barrier placed between the two steps forces both writers to pass the check before either
replaces the file, so the lost update happens every time instead of by chance.
"""
import sys

sys.dont_write_bytecode = True

from common import ZERO_HASH, atomic_write_bytes, canon_json, pretty_json, sha256_bytes
from memory import NotesStore, StaleWrite, entry_sha256


class BrokenNotesStore(NotesStore):
    def __init__(self, *args, barrier=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.barrier = barrier

    def write(self, submitted, base_version, worker="?"):
        doc = self._parse(self._read_file())  # check outside any lock
        if doc["version"] != base_version:
            raise StaleWrite(base_version, doc["version"])
        if self.barrier is not None:
            self.barrier.wait(timeout=30)  # forced interleaving: both writers have passed the check
        prev = entry_sha256(doc["entries"][-1]) if doc["entries"] else ZERO_HASH
        entry = dict(submitted)
        entry.update(seq=doc["version"] + 1, version_written=doc["version"] + 1, run_kind=self.run_kind, base_version=base_version,
                     written_at=self.clock.now(), prev_entry_sha256=prev, submitted_sha256=sha256_bytes(canon_json(submitted)))
        doc["entries"].append(entry)
        doc["version"] += 1
        atomic_write_bytes(self.path, pretty_json(doc))  # no lock, no re-check
        return doc["version"], entry
