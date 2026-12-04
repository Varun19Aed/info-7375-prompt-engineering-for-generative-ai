"""T31-T33, T43: seeded replay (never real elapsed days), preserved run-1 evidence, posting differences, fresh-is-not-true."""
import json
import re
import unittest
from pathlib import Path

import support
from support import ROOT, make_tmp

import seeded
import summary
from common import load_json, sha256_file

_cache = {}


def replay(seed):
    """Run a seeded replay once per seed (outputs go to a temp dir, never to the project)."""
    if seed not in _cache:
        g = support.golden_run()
        base = make_tmp("js4-seeded-")
        verdicts = load_json(g["run_dir"] / "verdicts.json")["verdicts"]
        before = seeded.tree_hash(g["run_dir"])
        res = seeded.seeded_replay(g["run_dir"], base / "evidence" / ("seeded-%d" % seed), seed, ROOT, base / "reports", verdicts)
        _cache[seed] = (base, base / "evidence" / ("seeded-%d" % seed), res, before)
    return _cache[seed]


class T31SeedDeterminism(unittest.TestCase):
    def test_T31_the_same_seed_gives_identical_mutations_and_verdicts(self):
        g = support.golden_run()
        a_dir = g["base"] / "evidence" / "seeded-7375"  # produced by the golden pipeline
        b_base, b_dir, b_res, _ = replay(7375)
        self.assertEqual(load_json(a_dir / "mutations.json")["mutations"], load_json(b_dir / "mutations.json")["mutations"])
        self.assertEqual(load_json(a_dir / "verdicts.json"), load_json(b_dir / "verdicts.json"))
        self.assertEqual(load_json(a_dir / "posting_differences.json"), load_json(b_dir / "posting_differences.json"))

    def test_T31_a_different_seed_gives_different_mutations(self):
        a = load_json(replay(7375)[1] / "mutations.json")["mutations"]
        b = load_json(replay(7376)[1] / "mutations.json")["mutations"]
        self.assertNotEqual(a, b)
        self.assertNotEqual([m["id"] for m in a if m["op"] == "fabricated_new_posting"], [m["id"] for m in b if m["op"] == "fabricated_new_posting"])

    def test_T31_the_seed_must_be_an_integer(self):
        g = support.golden_run()
        for bad in ("7375", 7375.0, True, None):
            with self.assertRaises(ValueError):
                seeded.seeded_replay(g["run_dir"], make_tmp() / "out", bad, ROOT, make_tmp())


class T32LabellingAndBanner(unittest.TestCase):
    def test_T32_every_seeded_artefact_is_stamped_and_no_network_was_used(self):
        base, out, res, _ = replay(7375)
        stamp = load_json(out / "stamp.json")
        self.assertEqual((stamp["run_kind"], stamp["elapsed_real_days"], stamp["network_requests"]), ("seeded_replay", 0, 0))
        for name in ("mutations.json", "verdicts.json", "claimcheck.json", "posting_differences.json", "fresh_not_true.json", "notes.json"):
            self.assertEqual(load_json(out / name)["run_kind"], "seeded_replay", name)
        self.assertTrue(all(m["fabricated"] for m in load_json(out / "mutations.json")["mutations"]))
        self.assertTrue(all(v["run_kind"] == "seeded_replay" for v in load_json(out / "verdicts.json")["verdicts"]))

    def test_T32_the_seeded_summary_carries_the_banner_and_every_claim_is_stamped(self):
        base, out, res, _ = replay(7375)
        doc = load_json(base / "reports" / "seeded-summary-7375.json")
        self.assertTrue(all(c["run_kind"] == "seeded_replay" for c in doc["claims"]))
        md = (base / "reports" / "seeded-summary-7375.md").read_text()
        self.assertIn(summary.SEEDED_BANNER, md)
        self.assertIn("elapsed_real_days: 0", md)

    def test_T32_no_report_calls_a_seeded_replay_a_day_or_a_real_observation(self):
        g = support.golden_run()
        base, out, res, _ = replay(7375)
        texts = [(g["reports"] / "final-golden.md").read_text(), (base / "reports" / "seeded-summary-7375.md").read_text(), (out / "posting_differences.json").read_text(),
                 (out / "fresh_not_true.json").read_text()]
        for t in texts:
            self.assertNotRegex(t.lower(), r"day 2|second day|next day|tomorrow|days later")
        final = texts[0]
        self.assertIn("Seeded replay (FABRICATED INPUTS, elapsed_real_days: 0)", final)
        self.assertIn("all fabricated", final)


class T33PreservedEvidence(unittest.TestCase):
    def test_T33_run1_evidence_real_notes_and_data_are_unchanged_by_the_replays(self):
        g = support.golden_run()
        base, out, res, before = replay(7375)
        self.assertEqual(seeded.tree_hash(g["run_dir"]), before)
        self.assertTrue(res["run1_unchanged"] and res["real_notes_unchanged"])
        self.assertEqual(sha256_file(g["run_dir"] / "notes.json"), load_json(g["run_dir"] / "survival.json")["notes_sha256"])
        man = load_json(g["run_dir"] / "manifest.json")
        for rel, d in man["files"].items():
            self.assertEqual(sha256_file(ROOT / rel), d["sha256"], rel)

    def test_T33_no_real_report_or_claim_cites_a_seeded_artefact(self):
        g = support.golden_run()
        real = (g["reports"] / "summary-golden.json").read_text()
        self.assertNotIn("seeded", real)
        self.assertNotIn("FABRICATED", real)
        self.assertNotIn("SEEDED REPLAY", (g["reports"] / "summary-golden.md").read_text())
        for c in g["result"]["claims"]:
            self.assertEqual(c["run_kind"], "real")
            if c["locator"]:
                self.assertNotIn("seeded", c["locator"]["source_file"])

    def test_T33_seeded_outputs_live_in_their_own_directories(self):
        base, out, res, _ = replay(7375)
        self.assertNotEqual(out.resolve(), support.golden_run()["run_dir"].resolve())
        self.assertTrue(str(out).endswith("seeded-7375"))
        with self.assertRaises(FileExistsError):
            seeded.seeded_replay(support.golden_run()["run_dir"], out, 7375, ROOT, base / "reports")


class T43SeededSteps(unittest.TestCase):
    def verdict(self, out, posting, dim, claim=None):
        vs = [v for v in load_json(out / "verdicts.json")["verdicts"] if v["posting_id"] == posting and v["dimension"] == dim and (claim is None or v["claim"] == claim)]
        self.assertTrue(vs, (posting, dim))
        return vs[0]

    def pid(self, m):
        return "%s:%s" % ("GitLab" if m["worker"] == "gitlab" else "Palantir", m["id"])

    def test_T43_each_fabricated_mutation_moves_the_pipeline_as_expected(self):
        base, out, res, _ = replay(7375)
        muts = load_json(out / "mutations.json")["mutations"]
        ops = {m["op"] for m in muts}
        self.assertEqual(ops, {"fabricated_404_and_fabricated_complete_list", "fabricated_new_posting", "fabricated_location_change"})
        for m in muts:
            if m["op"].startswith("fabricated_404"):
                v = self.verdict(out, self.pid(m), "liveness")
                self.assertEqual((v["label"], v["observed"]), ("CONTRADICTED", "not_found_at_fetch"))
            elif m["op"] == "fabricated_new_posting":
                self.assertEqual(self.verdict(out, self.pid(m), "new", "new_to_snapshot")["label"], "SUPPORTED")
                self.assertEqual(self.verdict(out, self.pid(m), "liveness")["label"], "SUPPORTED")
            else:
                self.assertEqual(self.verdict(out, self.pid(m), "location")["label"], "CONTRADICTED")

    def test_T43_seeded_summary_and_claim_check_run_on_the_mutated_copy_and_pass(self):
        base, out, res, _ = replay(7375)
        self.assertEqual(res["claimcheck_failures"], [])
        self.assertGreater(res["claims"], 0)
        self.assertEqual(res["claims"], res["verdicts"])

    def test_T43_posting_differences_are_all_fabricated_and_only_about_mutated_postings(self):
        base, out, res, _ = replay(7375)
        doc = load_json(out / "posting_differences.json")
        self.assertIn("None was observed in the world", doc["note"])
        mutated = {self.pid(m) for m in load_json(out / "mutations.json")["mutations"]}
        self.assertGreater(len(doc["differences"]), 0)
        for d in doc["differences"]:
            self.assertTrue(d["fabricated_difference"])
            self.assertIn(d["posting_id"], mutated)

    def test_T43_fresh_is_not_true_the_newest_note_is_false_and_the_verifier_ignores_it(self):
        base, out, res, _ = replay(7375)
        demo = load_json(out / "fresh_not_true.json")
        self.assertTrue(demo["demonstrated"])
        self.assertEqual(demo["raw_evidence_status"], 404)
        self.assertEqual(demo["verifier_label"], "CONTRADICTED")
        self.assertEqual(demo["latest_note"]["claims"], "live_at_fetch")
        notes = load_json(out / "notes.json")
        self.assertEqual(notes["entries"][-1]["kind"], "seeded_fresh_false_note")  # it really is the newest, highest-version note
        self.assertEqual(notes["entries"][-1]["version_written"], notes["version"])
        self.assertIn("Fresh is not true", demo["conclusion"])


if __name__ == "__main__":
    unittest.main()
