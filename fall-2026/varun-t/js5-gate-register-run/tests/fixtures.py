"""Invented data for offline tests. Nothing here is a real posting or a real person's approval."""
import csv
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
CODE = HERE / os.environ.get("JS5_CODE", ".")  # JS5_CODE=as_released runs a test file against the released version
sys.path[:0] = [str(CODE), str(CODE / "reused"), str(HERE)]
import agent
import gate

gate.REVIEWER = "TEST FIXTURE REVIEWER"  # never the owner's name, so no fixture can look like a real approval
T0 = datetime(2030, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
PERSONA = json.loads((HERE / "persona.json").read_text())


def rec(pid="SYN-1", title="Frontend Engineer", location="New York, NY", require="- 2+ years of frontend software engineering experience.", extra="", **kw):
    out = {"posting_id": pid, "company": "Palantir", "title": title, "location": location, "workplace_type": "hybrid", "commitment": "Full-time",
           "url": "https://example.invalid/" + pid, "description_text": "## Description\nAn invented job.\n## What We Require\n%s\n%s" % (require, extra),
           "http_status": 200, "in_board_list": True, "in_complete_list": False, "fetched_at": "2030-01-01T11:00:00Z", "source": "SYNTHETIC TEST FIXTURE"}
    out.update(kw)
    return out


class World:
    """A temporary project folder with one screened run of invented postings."""

    def __init__(self, recs=None, labels=None):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve() / "w"
        self.root.mkdir()
        self.recs = recs or {"P01": rec("SYN-1"), "P02": rec("SYN-2", location="Paris, France"), "P03": rec("SYN-3", title="Senior Frontend Engineer")}
        self.labels = self.root / "labels.csv"
        with self.labels.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["ref", "posting_id", "label"])
            w.writerows([ref, r["posting_id"], (labels or {}).get(ref, "KEEP")] for ref, r in self.recs.items())
        agent.screen_run(self.root, "R1", self.recs)
        self.run = self.root / "runs/R1"

    def propose(self, pid="PROP-1", now=T0, run="R1"):
        return agent.propose(self.root, run, pid, now, self.labels)

    def decide(self, did="DEC-1", run="R1", **kw):
        """Write a SYNTHETIC decision."""
        p = gate.load_strict(self.root / "runs" / run / "proposal.json")
        d = {"decision_id": did, "proposal_id": p["proposal_id"], "proposal_fingerprint": gate.fingerprint(p), "decision": "APPROVE",
             "reviewer": gate.REVIEWER, "decided_at": agent.stamp(T0 + timedelta(minutes=10)), "minutes_spent": 10,
             "reviewed_refs": [x["ref"] for x in p["postings"]], "reason": "SYNTHETIC TEST DECISION"}
        d.update(kw)
        (self.root / "decisions").mkdir(exist_ok=True)
        (self.root / "decisions" / (did + ".json")).write_text(json.dumps({k: v for k, v in d.items() if v is not None}))
        return did

    def release(self, did="DEC-1", now=T0 + timedelta(hours=1), run="R1"):
        out, fails = gate.release(self.root, run, did, now, self.labels)
        return out, [c for c, _ in fails]

    def edit(self, rel, fn):
        """Change a saved JSON file. A changed proposal gets a matching page, so tests isolate the change itself."""
        path = self.root / rel
        doc = json.loads(path.read_text())
        fn(doc)
        path.write_text(json.dumps(doc))
        if path.name == "proposal.json":
            (path.parent / "proposal.md").write_text(agent.render(doc, gate.fingerprint(doc)), encoding="utf-8")

    def released(self):
        return sorted(self.root.glob("runs/*/released/*"))
