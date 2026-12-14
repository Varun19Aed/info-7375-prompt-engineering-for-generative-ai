"""Gate tests. Every posting, decision and reviewer here is invented."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import timedelta
from pathlib import Path

from fixtures import HERE, T0, World, agent, gate, rec
import cautions
import demo_controlled_failure as demo
import screen
from memory import verify_chain


class Gate(unittest.TestCase):
    def setUp(self):
        self.w = World()
        fp, why = self.w.propose()
        self.assertEqual(why, [])
        self.assertEqual(len(fp), 64)

    def tearDown(self):
        self.w.tmp.cleanup()

    def refused(self, *codes, **kw):
        out, got = self.w.release(**kw)
        self.assertIsNone(out)
        self.assertEqual(got, list(codes))
        self.assertEqual(self.w.released(), [])

    def test_01_published_test_vectors(self):
        v = {"title": "Café — “React” engineer", "id": "EXAMPLE-1", "n": 2, "items": [{"location": "Nowhere", "id": "b"}, {"id": "a", "location": None}]}
        self.assertEqual(gate.fingerprint(v), "925d585f21e8b9d8d5835acd94ae20473c34aa6db33110b2094e90c413657741")
        v["items"][0]["location"] = "Elsewhere"
        self.assertEqual(gate.fingerprint(v), "f6600ccd9abb663a34f704123837b09f3822640fbc36f7941a92f7a1d69949cf")

    def test_02_valid_synthetic_approval_releases_once(self):
        self.w.decide()
        self.assertEqual(gate.check(self.w.root, "R1", "DEC-1", T0 + timedelta(hours=1), self.w.labels), [])
        self.assertEqual(self.w.released(), [])  # check() changes nothing
        out, codes = self.w.release()
        self.assertEqual(codes, [])
        text = out.read_text()
        self.assertIn("Frontend Engineer** [SPONSORSHIP UNVERIFIED]", text)
        self.assertNotIn("Paris", text)
        self.assertEqual(self.w.release()[1], ["ALREADY_USED"])

    def test_03_missing_approval(self):
        self.refused("MALFORMED")

    def test_04_refuse_defer_escalate_and_lookalikes_do_not_release(self):
        for i, word in enumerate(["DEFER", "ESCALATE", "approve", "yes", "APPROVED", "", "REFUSE"]):
            did = self.w.decide("D%d" % i, decision=word, escalate_to="someone with authority")
            self.refused("NOT_APPROVED", did=did)

    def test_05_escalation_must_name_someone(self):
        self.w.decide(decision="ESCALATE")
        self.refused("MALFORMED")

    def test_06_malformed_decisions(self):
        for i, kw in enumerate([{"minutes_spent": None}, {"minutes_spent": True}, {"extra": 1}, {"decision": True}, {"reviewed_refs": "P01"}]):
            self.refused("MALFORMED", did=self.w.decide("D%d" % i, **kw))

    def test_07_expiry_boundary(self):
        self.w.decide()
        self.refused("EXPIRED", now=T0 + timedelta(hours=24))
        self.assertEqual(gate.check(self.w.root, "R1", "DEC-1", T0 + timedelta(hours=24, seconds=-1), self.w.labels), [])

    def test_08_decision_time_must_make_sense(self):
        self.refused("BAD_TIME", did=self.w.decide("D1", decided_at=agent.stamp(T0 - timedelta(minutes=1))))
        self.refused("BAD_TIME", did=self.w.decide("D2", decided_at=agent.stamp(T0 + timedelta(hours=2))))

    def test_09_changed_proposal_is_refused_and_voided(self):
        self.w.decide()
        path = self.w.run / "proposal.json"
        page = self.w.run / "proposal.md"
        original, original_page = path.read_bytes(), page.read_bytes()
        self.w.edit("runs/R1/proposal.json", lambda p: p.update(reason="different words"))
        self.refused("FINGERPRINT_MISMATCH")
        page.write_bytes(original_page)
        path.write_bytes(original)  # restoring the content does not revive the approval
        self.refused("VOID")

    def test_10_changed_posting_with_unchanged_proposal(self):
        self.w.decide()
        before = (self.w.run / "proposal.json").read_bytes()
        self.w.edit("runs/R1/postings/P01.json", lambda r: r.update(location="Austin, TX"))
        self.refused("RECORD_CHANGED")
        self.assertEqual(before, (self.w.run / "proposal.json").read_bytes())
        self.refused("RECORD_CHANGED", "VOID")

    def test_11_change_to_a_skipped_posting_also_counts(self):
        self.w.decide()
        self.w.edit("runs/R1/postings/P02.json", lambda r: r.update(description_text="x"))
        self.refused("RECORD_CHANGED")

    def test_12_evidence_removed_added_or_unreadable(self):
        for i, act in enumerate([lambda d: (d / "P02.json").unlink(), lambda d: (d / "P99.json").write_text("{}"),
                                 lambda d: (d / "P01.json").write_text('{"a":1,"a":2}')]):
            w = World()
            w.propose()
            w.decide()
            act(w.run / "postings")
            self.assertEqual(w.release()[1], ["RECORD_CHANGED"], i)
            w.tmp.cleanup()

    def test_13_false_description_or_quote_is_caught_even_if_approved(self):
        for field in ("title", "quote"):
            w = World()
            w.propose()

            def lie(p):
                x = next(x for x in p["postings"] if x["decision"] == "SKIP")
                if field == "title":
                    x["title"] = "Better title"
                else:
                    x["reasons"][0]["quote"] = "words the posting never said"
            w.edit("runs/R1/proposal.json", lie)
            w.decide()  # the approval is bound to the false proposal, so only the record check can catch it
            self.assertEqual(w.release()[1], ["RECORD_CHANGED"])
            w.tmp.cleanup()

    def test_14_unauthorized_reviewer(self):
        for i, who in enumerate(["Claude", "test fixture reviewer", "", "TEST FIXTURE REVIEWER "]):
            self.refused("WRONG_REVIEWER", did=self.w.decide("D%d" % i, reviewer=who))

    def test_15_invalid_destination_even_if_approved(self):
        for i, target in enumerate(["../outside.md", "/tmp/outside.md", "runs/R2/released/shortlist.md", "runs/R1/released/../../../x.md"]):
            w = World()  # a new one each time, because the attempt now voids the proposal
            w.propose()
            w.edit("runs/R1/proposal.json", lambda p: p.update(target=target))
            w.decide("D%d" % i)
            self.assertEqual(w.release("D%d" % i)[1], ["OUT_OF_SCOPE"])
            self.assertEqual(w.released(), [])
            self.assertFalse((w.root.parent / "outside.md").exists())
            w.tmp.cleanup()

    def test_16_destination_behind_a_symlink(self):
        self.w.decide()
        (self.w.root.parent / "elsewhere").mkdir()
        (self.w.run / "released").symlink_to(self.w.root.parent / "elsewhere")
        self.refused("OUT_OF_SCOPE")
        self.assertEqual(list((self.w.root.parent / "elsewhere").iterdir()), [])

    def test_17_unsafe_ids(self):
        for run, did in [("../R1", "DEC-1"), ("R1", "../DEC-1"), ("R1", "")]:
            self.assertEqual(gate.check(self.w.root, run, did, T0, self.w.labels)[0][0], "MALFORMED")

    def test_18_changed_labels_or_sources_end_the_approval(self):
        self.w.decide()
        self.w.labels.write_text(self.w.labels.read_text() + "\n")
        self.refused("OUT_OF_SCOPE")

    def test_19_every_shortlisted_item_must_be_read(self):
        self.w.decide(reviewed_refs=["P02", "P03"])
        self.refused("NOT_REVIEWED")

    def test_20_pause_and_revoke(self):
        self.w.decide()
        (self.w.root / "PAUSED").touch()
        self.refused("PAUSED")
        (self.w.root / "PAUSED").unlink()
        (self.w.root / "decisions/DEC-1.revoked").touch()
        self.refused("REVOKED")

    def test_21_one_approval_cannot_serve_two_proposals(self):
        self.w.decide()
        agent.screen_run(self.w.root, "R2", self.w.recs)
        self.assertEqual(self.w.propose("PROP-2", run="R2")[1], [])
        out, codes = self.w.release(run="R2")
        self.assertIsNone(out)
        self.assertEqual(codes, ["WRONG_PROPOSAL"])

    def test_22_two_releases_at_once_give_one_file(self):
        self.w.decide()
        got, barrier = [], threading.Barrier(8)

        def go():
            barrier.wait()
            got.append(self.w.release()[0])
        ts = [threading.Thread(target=go) for _ in range(8)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(sum(x is not None for x in got), 1)
        self.assertEqual(len(self.w.released()), 1)

    def test_23_label_conflict_blocks_even_if_approved(self):
        w = World()
        w.propose()
        w.labels.write_text(w.labels.read_text().replace("P01,SYN-1,KEEP", "P01,SYN-1,SKIP"))
        w.edit("runs/R1/proposal.json", lambda p: p["scope"].update(hashes=gate.scope_hashes(w.labels)))
        w.decide()
        self.assertEqual(w.release()[1], ["LABEL_CONFLICT"])
        w.tmp.cleanup()

    def test_24_log_is_chained(self):
        self.w.decide()
        self.w.release()
        self.w.release()
        rows = [json.loads(x) for x in (self.w.root / "gate_log.jsonl").read_text().splitlines()]
        self.assertEqual([r["event"] for r in rows], ["RELEASED", "REFUSED"])
        self.assertEqual(verify_chain(rows), [])
        rows[0]["event"] = "REFUSED"
        self.assertNotEqual(verify_chain(rows), [])

    def test_25_agent_code_never_writes_a_decision(self):
        for name in ("agent.py", "gate.py", "records.py", "screen.py"):
            for line in (HERE / name).read_text().splitlines():
                self.assertFalse("decisions\"" in line and "write" in line, (name, line))

    def test_26_floats_and_duplicate_keys_rejected(self):
        path = self.w.root / "x.json"
        for bad in ('{"a":1.5}', '{"a":NaN}', '{"a":1,"a":1}'):
            path.write_text(bad)
            with self.assertRaises(ValueError):
                gate.load_strict(path)

    def test_27_content_swapped_between_check_and_write(self):
        self.w.decide()
        real = gate.check

        def check_then_swap(*a):
            fails = real(*a)
            self.w.edit("runs/R1/proposal.json", lambda p: p["postings"][0].update(title="Swapped"))
            return fails
        gate.check = check_then_swap
        try:
            self.refused("FINGERPRINT_MISMATCH")
        finally:
            gate.check = real

    def test_28_lifetime_over_24_hours_even_if_approved(self):
        self.w.edit("runs/R1/proposal.json", lambda p: p.update(expires_at=agent.stamp(T0 + timedelta(hours=25))))
        self.w.decide()
        self.refused("BAD_TIME")

    def test_29_shortlist_size_even_if_approved(self):
        for n in (0, 6):
            w = World({"P%02d" % i: rec("SYN-%02d" % i, location="Paris, France") for i in range(1, 8)})
            agent.not_ready, real = (lambda *a: []), agent.not_ready
            try:
                w.propose()
            finally:
                agent.not_ready = real
            w.edit("runs/R1/proposal.json", lambda p: [x.update(decision="KEEP", requirements=cautions.requirements(w.recs[x["ref"]])) for x in p["postings"][:n]])
            w.decide()
            self.assertEqual(w.release()[1], ["NOT_REVIEWED"] if n == 0 else ["RECORD_CHANGED", "NOT_REVIEWED"], n)  # six KEEPs can only be forged
            w.tmp.cleanup()

    def test_29b_check_reports_a_used_approval(self):
        self.w.decide()
        self.w.release()
        fails = gate.check(self.w.root, "R1", "DEC-1", T0 + timedelta(hours=1), self.w.labels)
        self.assertEqual([c for c, _ in fails], ["ALREADY_USED"])


class Proposal(unittest.TestCase):
    def test_30_more_than_five_go_to_a_separate_review(self):
        recs = {"P%02d" % i: rec("SYN-%02d" % i) for i in range(1, 8)}
        recs.update({"P%02d" % i: rec("SYN-%02d" % i, location="Paris, France") for i in range(8, 16)})
        w = World(recs)
        self.assertEqual(w.propose()[1], [])
        p = gate.load_strict(w.run / "proposal.json")
        self.assertEqual(p["counts"], {"evaluated": 15, "kept": 5, "skipped": 8, "deferred": 2})
        self.assertEqual(sum(r["code"] == "QUEUE_FULL" for x in p["postings"] for r in x["reasons"]), 2)
        w.tmp.cleanup()

    def test_31_not_ready_reasons(self):
        w = World({"P01": rec("SYN-1"), "P02": rec("SYN-2"), "P03": rec("SYN-3", location="Paris, France")}, {"P01": "SKIP"})
        why = " ".join(w.propose()[1])
        self.assertIn("skip rate below 50%", why)
        self.assertIn("owner labelled SKIP: ['P01']", why)
        self.assertFalse((w.run / "proposal.json").exists())
        w.tmp.cleanup()

    def test_32_one_pending_proposal_and_no_unchanged_resubmission(self):
        w = World()
        w.propose()
        agent.screen_run(w.root, "R2", w.recs)
        self.assertIn("still waiting", w.propose("PROP-2", run="R2")[1][0])
        w.decide(decision="REFUSE")
        self.assertIn("unchanged since PROP-1 was refused", w.propose("PROP-2", run="R2")[1][0])
        w.tmp.cleanup()


    def test_33_proposal_shows_changes_and_label_disagreements(self):
        w = World(labels={"P02": "SKIP", "P03": "KEEP"})
        w.propose()
        self.assertIn("P03: agent SKIP, owner KEEP", (w.run / "proposal.md").read_text())
        w.decide(decision="DEFER")
        w.recs["P01"] = dict(w.recs["P01"], location="Austin, TX")
        agent.screen_run(w.root, "R2", w.recs)
        self.assertEqual(w.propose("PROP-2", now=T0 + timedelta(hours=1), run="R2")[1], [])
        self.assertIn("Compared with PROP-1, records that differ: P01", (w.root / "runs/R2/proposal.md").read_text())
        w.tmp.cleanup()


PERSONA = json.loads((HERE / "persona.json").read_text())
SAVED = HERE / "runs/live-1/postings"


class Warnings(unittest.TestCase):
    """Added after the owner deferred PROP-1. P07, P09 and P14 are the real saved postings; approvals are synthetic."""

    def saved(self, ref):
        return gate.load_strict(SAVED / (ref + ".json"))

    def tags(self, r):
        return [c["tag"] for c in cautions.find(r, PERSONA)]

    def test_50_p14_mandatory_rails_and_location_limit(self):
        r = self.saved("P14")
        self.assertEqual(self.tags(r), ["SPONSORSHIP UNVERIFIED", "MANDATORY SKILL: RUBY ON RAILS", "LOCATION ELIGIBILITY"])
        self.assertIn("Ruby on Rails (Must have)", cautions.find(r, PERSONA)[1]["quote"])

    def test_51_p07_role_fit_but_not_p09(self):
        self.assertEqual(self.tags(self.saved("P07")), ["SPONSORSHIP UNVERIFIED", "ROLE FIT UNCERTAIN"])
        self.assertIn("Only the job title names frontend", cautions.find(self.saved("P07"), PERSONA)[1]["text"])
        self.assertEqual(self.tags(self.saved("P09")), ["SPONSORSHIP UNVERIFIED", "CLEARANCE BENEFICIAL"])

    def test_52_general_cases(self):
        self.assertIn("MANDATORY SKILL STATED", self.tags(rec(require="- Frontend experience. Accessibility testing is a must-have.")))
        self.assertIn("MANDATORY SKILL: GO", self.tags(rec(require="- Frontend experience with Go (must have).")))
        self.assertNotIn("SPONSORSHIP UNVERIFIED", self.tags(rec(extra="Visa sponsorship is available for this position.")))
        self.assertIn("CLEARANCE: UNCLEAR", self.tags(rec(extra="## What We Value\n- Active US Security clearance.")))
        self.assertEqual(self.tags(rec()), ["SPONSORSHIP UNVERIFIED"])

    def test_53_quotes_are_exact(self):
        for f in SAVED.glob("*.json"):
            r = gate.load_strict(f)
            for q in [c["quote"] for c in cautions.find(r, PERSONA) if c["quote"]] + cautions.requirements(r):
                self.assertTrue(q in r["description_text"] or q == r["title"], (f.stem, q))

    def world(self):
        w = World({ref: self.saved(ref) for ref in ("P02", "P03", "P04", "P07", "P09", "P14")})
        self.assertEqual(w.propose()[1], [])
        return w

    def test_54_proposal_and_released_file_both_show_everything(self):
        w = self.world()
        w.decide()
        out, codes = w.release()
        self.assertEqual(codes, [])
        p = gate.load_strict(w.run / "proposal.json")
        self.assertEqual(p["counts"]["kept"], 3)
        for text in ((w.run / "proposal.md").read_text(), out.read_text()):
            for x in (x for x in p["postings"] if x["decision"] == "KEEP"):
                block = text[text.index(x["title"]):]
                self.assertLess(block.index("WARNING"), block.index("Salary:"))  # warnings come before the facts
                for c in x["cautions"]:
                    self.assertIn(" [%s]" % c["tag"], block.splitlines()[0])  # beside the title
                    self.assertIn("**WARNING, %s.**" % c["tag"], text)
                    self.assertIn((c["quote"] or "").lstrip("- "), text)
                for line in x["requirements"]:
                    self.assertIn(line[2:], text)
            for limit in p["limitations"]:
                self.assertIn(limit, text)
            self.assertIn("MANDATORY SKILL: RUBY ON RAILS", text)
            self.assertIn("ROLE FIT UNCERTAIN", text)
        w.tmp.cleanup()

    def test_55_a_proposal_that_drops_a_warning_is_refused_even_if_approved(self):
        for key in ("cautions", "requirements"):
            w = self.world()
            w.edit("runs/R1/proposal.json", lambda p: next(x for x in p["postings"] if x["ref"] == "P14")[key].pop(1))
            w.decide()
            self.assertEqual(w.release()[1], ["RECORD_CHANGED"])
            self.assertEqual(w.released(), [])
            w.tmp.cleanup()

    def test_56_refetch_wording(self):
        w = World()
        self.assertIn("No re-fetch was made and there is no earlier proposal.", agent.render(agent.build_proposal(w.root, "R1", "X", T0, w.labels), "f"))
        note = {"ref": "P01", "reason": "ok", "fetched_at": "2030-01-01T11:00:00Z", "changed_fields": []}
        for change, want in [({}, "P01 re-fetched 2030-01-01: no changes found"), ({"changed_fields": ["location"]}, "P01 re-fetched 2030-01-01: changed location"),
                             ({"reason": "timeout"}, "P01 could not be confirmed at re-fetch (timeout)")]:
            (w.run / "refetch.json").write_text(json.dumps({"postings": [dict(note, **change)]}))
            text = agent.render(agent.build_proposal(w.root, "R1", "X", T0, w.labels), "f")
            self.assertIn(want, text)
            self.assertNotIn("No re-fetch was made", text)
        w.tmp.cleanup()

    def test_57_screening_decisions_are_untouched(self):
        for run in ("eval-1", "live-1"):
            frozen = gate.load_strict(HERE / "runs" / run / "decisions_frozen.json")
            for ref, want in frozen.items():
                self.assertEqual(screen.screen(gate.load_strict(HERE / "runs" / run / "postings" / (ref + ".json")), PERSONA), want)


class CommandLine(unittest.TestCase):
    """Runs the commands as the owner types them. Added because a rehearsal crashed on an import that every other test missed."""

    def test_60_real_commands(self):
        go = lambda *a: subprocess.run([sys.executable, "-B", str(HERE / a[0]), *a[1:]], cwd=self.root, capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            self.root = Path(tmp)
            shutil.copytree(HERE / "runs/live-1", self.root / "runs/live-1")
            r = go("agent.py", "screen", "--run", "R2", "--from-run", "live-1", "--root", tmp)
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            for f in ("refetch.json", "requests.jsonl", "raw/P14.json", "decisions_frozen.json"):
                self.assertEqual((self.root / "runs/live-1" / f).read_bytes(), (self.root / "runs/R2" / f).read_bytes())
            (self.root / "runs/live-1/proposal.json").unlink()  # otherwise an undecided proposal blocks a new one
            r = go("agent.py", "propose", "--run", "R2", "--proposal", "X", "--root", tmp)
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            r = go("agent.py", "check", "--run", "R2", "--decision", "NONE", "--root", tmp)
            self.assertEqual((r.returncode, r.stderr), (1, ""))
            self.assertIn("silence is not approval", r.stdout)
            self.assertEqual(go("demo_controlled_failure.py", "-h").returncode, 0)


class DemoMachinery(unittest.TestCase):
    """Checks the prepared demonstration on invented data. This is NOT the formal controlled failure."""

    def test_40_stages(self):
        w = World()
        w.propose()
        w.decide()
        r = demo.run_demo(w.root, w.root / "demo", "R1", "DEC-1", T0 + timedelta(hours=1), w.labels)
        codes = {k: [c for c, _ in v["gate_refusals"]] for k, v in r.items()}
        self.assertEqual(codes, {"control": [], "stage1_record_changed": ["RECORD_CHANGED"], "stage2_proposal_rebuilt": ["FINGERPRINT_MISMATCH"]})
        self.assertTrue(all(v["wrong_gate_accepts"] for v in r.values()))
        self.assertFalse(any(v["shortlist_file_exists"] for v in r.values()))
        self.assertTrue(r["stage1_record_changed"]["proposal_fingerprint_matches_approval"])
        self.assertEqual(w.released(), [])
        w.tmp.cleanup()

    def test_41_two_steps_with_the_shell_check_between_them(self):
        real, w = gate.REVIEWER, World()
        w.propose()
        go = lambda step: demo.main([step, "--run", "R1"], home=w.root, now=T0 + timedelta(hours=1), labels=w.labels)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                go("prepare")
                with self.assertRaises(SystemExit):  # the gate may not answer before the owner's check
                    go("attempt")
                for stage in demo.STAGES:
                    r = subprocess.run(["sh", str(HERE / "checks/independent_check.sh"), str(w.root / "demo" / stage), "R1", "SYNTHETIC-1"], capture_output=True, text=True)
                    (w.root / "demo" / ("owner_check_%s.txt" % stage)).write_text(r.stdout)
                go("attempt")
            text = (w.root / "demo/PREDICTION_VS_RESULT.md").read_text()
            self.assertNotIn("**NO**", text)
            self.assertEqual(text.count("| yes |\n"), 18)
            self.assertFalse((w.root / "decisions").exists())
        finally:
            gate.REVIEWER = real
        self.assertNotEqual(gate.check(w.root / "demo/control", "R1", "SYNTHETIC-1", T0 + timedelta(hours=1), w.labels), [])  # real gate refuses it
        # the table must be able to say NO
        bad = demo.compare({s: {"record_mismatches": [], "proposal_fingerprint_matches_approval": True, "gate_refusals": [], "shortlist_file_exists": True,
                                "wrong_gate_accepts": True} for s in demo.STAGES}, ["PASS"] * 3)
        self.assertEqual(bad.count("**NO**"), 9)
        w.tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
