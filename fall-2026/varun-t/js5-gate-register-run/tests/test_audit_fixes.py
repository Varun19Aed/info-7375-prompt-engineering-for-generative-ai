"""Regression tests for the defects found by the fresh-session review (audit/REVIEW_OUTPUT.md).

Each must FAIL on the released code and PASS on the post-audit code:
  JS5_CODE=as_released python3 -B -m unittest discover -s tests -p test_audit_fixes.py
  python3 -B -m unittest discover -s tests -p test_audit_fixes.py
All postings, approvals and reviewers here are invented.
"""
import unittest
from datetime import timedelta

from fixtures import T0, World, agent, gate, rec
from test_refetch import Fake, Resp, UUID, raw, world

NOW = T0 + timedelta(hours=1)


class Audit(unittest.TestCase):
    def ready(self):
        w = World()
        self.addCleanup(w.tmp.cleanup)
        w.propose()
        w.decide()
        return w

    def codes(self, w, did="DEC-1", run="R1"):
        return [c for c, _ in gate.check(w.root, run, did, NOW, w.labels)]

    def refused(self, w, code, **kw):
        out, got = w.release(**kw)
        self.assertIn(code, got)
        self.assertEqual(w.released(), [])

    def test_f1_altered_page(self):
        w = self.ready()
        page = w.run / "proposal.md"
        page.write_text(page.read_text().replace("SPONSORSHIP UNVERIFIED", "SPONSORSHIP CONFIRMED"))
        self.refused(w, "PAGE_CHANGED")

    def test_f1_missing_page(self):
        w = self.ready()
        (w.run / "proposal.md").unlink()
        self.refused(w, "PAGE_CHANGED")

    def test_f2_wrong_run_does_not_destroy_the_approval(self):
        w = self.ready()
        agent.screen_run(w.root, "R2", w.recs)
        w.propose("PROP-2", run="R2")
        out, got = w.release(run="R2")
        self.assertIsNone(out)
        self.assertEqual(got, ["WRONG_PROPOSAL"])
        self.assertEqual(self.codes(w), [])  # still valid for its own proposal

    def test_f3_scope_change_seen_at_release_is_permanent(self):
        w = self.ready()
        keep = w.labels.read_bytes()
        w.labels.write_bytes(keep + b"\n")
        self.refused(w, "OUT_OF_SCOPE")
        w.labels.write_bytes(keep)
        self.refused(w, "VOID")

    def test_f3_voided_proposal_needs_a_new_id(self):
        w = self.ready()
        path = w.run / "postings/P01.json"
        keep = path.read_bytes()
        w.edit("runs/R1/postings/P01.json", lambda r: r.update(location="Austin, TX"))
        self.refused(w, "RECORD_CHANGED")
        path.write_bytes(keep)
        w.decide("DEC-9")
        self.refused(w, "VOID", did="DEC-9")

    def test_f3_refused_proposal_stays_closed(self):
        w = World()
        self.addCleanup(w.tmp.cleanup)
        w.propose()
        w.decide(decision="REFUSE")
        w.decide("DEC-9")
        self.refused(w, "CLOSED", did="DEC-9")

    def test_f4_any_revocation_file_stops_the_release(self):
        for name in ("DEC-1-revoked.json", "REVOKED.md", "revoke DEC-1.txt"):
            w = self.ready()
            (w.root / "decisions" / name).write_text("{}")
            self.assertIn("REVOKED", self.codes(w), name)

    def test_f5_false_facts(self):
        for key, value in [("company", "Invented Corp"), ("salary", "$999,000 - $999,999/year"), ("liveness", "Found at fetch time, 2031-05-05"),
                           ("sponsorship", "offered"), ("clearance", "existing required"), ("reasons", [])]:
            w = World()
            self.addCleanup(w.tmp.cleanup)
            w.propose()
            w.edit("runs/R1/proposal.json", lambda p: next(x for x in p["postings"] if x["decision"] == ("SKIP" if key == "reasons" else "KEEP")).update({key: value}))
            w.decide()  # approved as shown, so only a comparison with the records can catch it
            with self.subTest(key):
                self.refused(w, "RECORD_CHANGED")

    def test_f5_skip_relabelled_keep(self):
        w = World()
        self.addCleanup(w.tmp.cleanup)
        w.propose()

        def lie(p):
            x = next(x for x in p["postings"] if x["ref"] == "P02")
            x.update(decision="KEEP", requirements=["- 2+ years of frontend software engineering experience."])
        w.edit("runs/R1/proposal.json", lie)
        w.decide()
        self.refused(w, "RECORD_CHANGED")

    def test_f5_false_counts_and_dropped_limitation(self):
        for lie in (lambda p: p["counts"].update(skipped=9), lambda p: p["limitations"].pop()):
            w = World()
            self.addCleanup(w.tmp.cleanup)
            w.propose()
            w.edit("runs/R1/proposal.json", lie)
            w.decide()
            with self.subTest():
                self.refused(w, "RECORD_CHANGED")

    def test_f5_replaced_evidence(self):
        w = self.ready()
        (w.run / "decisions_frozen.json").write_text("{}")
        self.refused(w, "RECORD_CHANGED")

    def test_f9_five_requests_in_total(self):
        w, t = world(5), Fake(lambda u: Resp(503))
        self.addCleanup(w.tmp.cleanup)
        for new in ("A", "B", "C"):
            try:
                agent.refetch(w.root, "R1", new, t, sleeper=lambda s: None)
            except ValueError:
                pass
        self.assertEqual(len(t.urls), 5)

    def test_f9_chain_of_runs_shares_one_budget(self):
        w, t = world(3), Fake(lambda u: Resp(200, raw(u)))
        self.addCleanup(w.tmp.cleanup)
        agent.refetch(w.root, "R1", "A", t, sleeper=lambda s: None)  # 3 requests
        agent.refetch(w.root, "A", "B", t, sleeper=lambda s: None)  # only 2 are left
        self.assertEqual(len(t.urls), 5)

    def test_f14_failed_refetch_is_shown_as_unknown_everywhere(self):
        def timeout(url):
            raise TimeoutError
        w = World({"P01": rec(UUID % 1), "P02": rec("SYN-2", location="Paris, France")})
        self.addCleanup(w.tmp.cleanup)
        agent.refetch(w.root, "R1", "R2", Fake(timeout), sleeper=lambda s: None)
        self.assertEqual(w.propose(run="R2")[1], [])
        w.decide(run="R2")
        out, got = w.release(run="R2")
        self.assertEqual(got, [])
        for text in (out.read_text(), (w.root / "runs/R2/proposal.md").read_text()):
            self.assertIn("Liveness unknown: the re-fetch failed (timeout)", text)
            self.assertNotIn("page not checked", text)


class Overlapping(unittest.TestCase):
    """Added when break_the_gate.py showed that a second safeguard hid the loss of the first (results/break_the_gate_run12.txt)."""

    setUp = lambda self: setattr(self, "w", Audit.ready(self))

    def test_changed_record_is_named(self):
        self.w.edit("runs/R1/postings/P01.json", lambda r: r.update(location="Austin, TX"))
        self.assertEqual(dict(gate.check(self.w.root, "R1", "DEC-1", NOW, self.w.labels))["RECORD_CHANGED"], "P01 hash differs")

    def test_wrong_run_with_its_own_problem_still_voids_nothing(self):
        agent.screen_run(self.w.root, "R2", self.w.recs)
        self.w.propose("PROP-2", run="R2")
        self.w.edit("runs/R2/postings/P01.json", lambda r: r.update(location="Austin, TX"))
        self.assertEqual(self.w.release(run="R2")[1], ["WRONG_PROPOSAL", "RECORD_CHANGED"])
        self.assertEqual(Audit.codes(self, self.w), [])

    def test_void_marker_from_the_released_version_still_counts(self):
        (self.w.root / "voids").mkdir()
        (self.w.root / "voids/DEC-1.json").write_text('{"at":"2030-01-01T12:30:00Z","codes":["RECORD_CHANGED"],"decision_id":"DEC-1"}')
        self.assertEqual(Audit.codes(self, self.w), ["VOID"])


if __name__ == "__main__":
    unittest.main()
