"""T01-T06, T40, T41, T42, T44: graph, gates, freeze, scoring, candidates, hygiene, premortem order, audit, final-report gating."""
import json
import os
import random
import re
import shutil
import stat
import subprocess
import unittest
from pathlib import Path

import support
from support import ROOT, make_tmp

import adapter
import engine
import orchestrator
from common import load_budgets, load_json, records_in, rid, write_json_new
from memory import looks_cloud_synced, lock_probe


def kahn(edges):
    """Return (order, levels) or raise ValueError on a cycle."""
    nodes = {n for e in edges for n in e}
    preds = {n: [a for a, b in edges if b == n] for n in nodes}
    level, remaining = {}, set(nodes)
    while remaining:
        ready = [n for n in remaining if all(p in level for p in preds[n])]
        if not ready:
            raise ValueError("cycle among %s" % sorted(remaining))
        for n in ready:
            level[n] = 0 if not preds[n] else 1 + max(level[p] for p in preds[n])
            remaining.discard(n)
    return sorted(level, key=lambda n: (level[n], n)), level


def plan_edges():
    text = (ROOT / "PLAN.md").read_text(encoding="utf-8")
    block = text.split("### 3.1 Edge list (source of truth for T01)")[1].split("```")[1]
    return [tuple(x.strip().split("→")) for x in block.replace("\n", " ").split(",") if "→" in x]


class T01Graph(unittest.TestCase):
    def test_T01_edge_list_is_acyclic_and_every_edge_goes_up(self):
        edges = plan_edges()
        self.assertGreaterEqual(len(edges), 25)
        order, level = kahn(edges)
        for a, b in edges:
            self.assertLess(level[a], level[b], "edge %s->%s does not go to a higher level" % (a, b))
        self.assertEqual(level["S0"], 0)
        self.assertEqual(level["S12"], max(level.values()))
        # the two workers share no edge with each other
        self.assertFalse([e for e in edges if e[0].endswith("g") and e[1].endswith("p")])

    def test_T01_a_cycle_is_detected(self):
        with self.assertRaises(ValueError):
            kahn([("A", "B"), ("B", "C"), ("C", "A")])

    def test_T01_seeded_steps_never_write_into_run1_evidence(self):
        g = support.golden_run()
        self.assertTrue(g["result"]["seeded"]["run1_unchanged"])


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], capture_output=True, text=True)


def make_repo(**over):
    """A throwaway git repo shaped like the project, for the S0 gate."""
    d = make_tmp("js4-repo-")
    (d / "reviews").mkdir()
    plan = over.get("plan", "**Status:** FINAL PLANNING VERSION 1.1\n")
    (d / "PLAN.md").write_text(plan)
    shutil.copyfile(ROOT / "budgets.json", d / "budgets.json")
    shutil.copyfile(ROOT / "reviews" / "endpoint-verification.md", d / "reviews" / "endpoint-verification.md")
    if over.get("endpoint_text") is not None:
        (d / "reviews" / "endpoint-verification.md").write_text(over["endpoint_text"])
    if not over.get("no_seed"):
        shutil.copyfile(ROOT / "reviews" / "audit-seed.md", d / "reviews" / "audit-seed.md")
    _git(d, "init", "-q")
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", "x")
    blob = lambda n: _git(d, "rev-parse", "HEAD:" + n).stdout.strip()
    if not over.get("no_approval"):
        (d / "reviews" / "approval.md").write_text("Plan version: %s\nPLAN.md blob: %s\nbudgets.json blob: %s\n" % (
            over.get("version", "1.1"), over.get("plan_blob", blob("PLAN.md")), over.get("budgets_blob", blob("budgets.json"))))
    os.chmod(d / "budgets.json", 0o444 if not over.get("writable") else 0o644)
    return d


class T02ApprovalGate(unittest.TestCase):
    def codes(self, repo):
        return [m for _, m in orchestrator.preflight(repo, make_tmp(), probe=False)]

    def test_T02_a_correct_approval_opens_the_gate(self):
        self.assertEqual(self.codes(make_repo()), [])

    def test_T02_real_repository_passes_preflight_without_the_lock_probe(self):
        self.assertEqual(orchestrator.preflight(ROOT, make_tmp(), probe=False), [])

    def test_T02_missing_approval(self):
        self.assertTrue(any("approval.md does not exist" in m for m in self.codes(make_repo(no_approval=True))))

    def test_T02_wrong_plan_version(self):
        self.assertTrue(any("plan version" in m for m in self.codes(make_repo(version="1.0"))))

    def test_T02_wrong_blob_hash(self):
        self.assertTrue(any("PLAN.md differs" in m for m in self.codes(make_repo(plan_blob="0" * 40))))
        self.assertTrue(any("budgets.json differs" in m for m in self.codes(make_repo(budgets_blob="1" * 40))))

    def test_T02_budgets_edited_after_approval_is_refused(self):
        repo = make_repo()
        os.chmod(repo / "budgets.json", 0o644)
        b = json.loads((repo / "budgets.json").read_text())
        b["request_allowance_total"] = 600  # an agent (or anyone) raising its own budget
        (repo / "budgets.json").write_text(json.dumps(b))
        os.chmod(repo / "budgets.json", 0o444)
        self.assertTrue(any("budgets.json differs" in m for m in self.codes(repo)))

    def test_T02_writable_budgets_file_is_refused(self):
        self.assertTrue(any("writable" in m for m in self.codes(make_repo(writable=True))))

    def test_T02_draft_plan_status_is_refused(self):
        self.assertTrue(any("DRAFT" in m for m in self.codes(make_repo(plan="**Status:** DRAFT - NOT REVIEWED\n"))))

    def test_T02_missing_audit_seed_and_missing_endpoint_row(self):
        self.assertTrue(any("audit-seed" in m for m in self.codes(make_repo(no_seed=True))))
        self.assertTrue(any("no entry for row" in m for m in self.codes(make_repo(endpoint_text="nothing here"))))


class T03Filesystem(unittest.TestCase):
    def test_T03_lock_probe_passes_on_a_local_directory(self):
        self.assertTrue(lock_probe(make_tmp()))

    def test_T03_cloud_synced_paths_are_refused(self):
        for p in ("/Users/x/Library/Mobile Documents/com~apple~CloudDocs/p", "/Users/x/Library/CloudStorage/Dropbox/p", "/Users/x/Dropbox/p"):
            self.assertTrue(looks_cloud_synced(p), p)
        self.assertFalse(looks_cloud_synced(make_tmp()))

    def test_T03_preflight_reports_stop_fs_for_a_cloud_path(self):
        parent = make_tmp() / "Mobile Documents" / "evidence"
        parent.mkdir(parents=True)
        fails = orchestrator.preflight(make_repo(), parent, probe=False)
        self.assertIn("STOP-FS", [c for c, _ in fails])


class T04Freeze(unittest.TestCase):
    def test_T04_manifest_lists_six_files_and_rehash_matches(self):
        run = make_tmp() / "run"
        run.mkdir()
        b = load_budgets()
        orchestrator.freeze(ROOT, run, b)
        man = load_json(run / "manifest.json")
        self.assertEqual(sorted(man["files"]), sorted(orchestrator.MANIFEST_FILES))
        self.assertEqual(len(man["files"]), 6)
        self.assertEqual(orchestrator.verify_freeze(ROOT, run), [])
        self.assertEqual(man["t0"]["basis"], "inferred_from_run_id")
        self.assertEqual(man["t0"]["iso"], "2026-11-10T18:42:50.624583Z")

    def test_T04_a_changed_source_file_is_detected(self):
        run, proj = make_tmp() / "run", make_tmp() / "proj"
        run.mkdir()
        for rel in orchestrator.MANIFEST_FILES:
            (proj / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, proj / rel)
        orchestrator.freeze(proj, run, load_budgets())
        with open(proj / "data/raw/00.json", "ab") as fh:
            fh.write(b" ")
        self.assertEqual(orchestrator.verify_freeze(proj, run), ["data/raw/00.json"])

    def test_T04_boilerplate_registry_is_reproducible_and_finds_the_in_person_sentence(self):
        b = load_budgets()
        one, two = orchestrator.compute_boilerplate(ROOT, b), orchestrator.compute_boilerplate(ROOT, b)
        self.assertEqual(one, two)
        self.assertTrue(any("in-person work affords" in s for s in one["palantir"]))
        self.assertEqual(one["gitlab"], [])  # the GitLab snapshot has no descriptions
        self.assertEqual(one["palantir_records"], 304)


class T05Scoring(unittest.TestCase):
    def test_T05_scoring_is_reproducible_and_counts_match_the_snapshot(self):
        a, b = orchestrator.score_snapshot(), orchestrator.score_snapshot()
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        counts = {c: sum(1 for s in a if s["company"] == c) for c in ("GitLab", "Stripe", "Palantir")}
        self.assertEqual(counts, {"GitLab": 252, "Stripe": 776, "Palantir": 304})
        self.assertTrue(all(s["keep"] == (s["score"] >= 5) for s in a))

    def test_T05_the_nine_existing_engine_tests_pass(self):
        res = orchestrator.run_engine_tests()
        self.assertTrue(res["ok"], res["output"])
        self.assertEqual(res["run"], 9)

    def test_T05_adapter_reproduces_engine_load_on_every_snapshot_record(self):
        loaded = {p["id"]: p for p in engine.load()}
        n = 0
        for worker, f in (("gitlab", "data/raw/00.json"), ("stripe", "data/raw/01.json"), ("palantir", "data/raw/02.json")):
            for raw in records_in(load_json(ROOT / f)):
                mine = adapter.to_engine_record(worker, raw)
                ref = dict(loaded[mine["id"]])
                mine.pop("source"), ref.pop("source")
                self.assertEqual(mine, ref)
                self.assertEqual(adapter.score_record(mine), engine.score(ref))
                n += 1
        self.assertEqual(n, 1332)

    def test_T05_protected_js3_files_are_unmodified_in_git(self):
        r = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "data", "engine.py", "FILTER.md", "test_engine.py"], capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "")


class T06Candidates(unittest.TestCase):
    def test_T06_real_selection_obeys_the_rules(self):
        b = load_budgets()
        scores = orchestrator.score_snapshot()
        cands = orchestrator.select_candidates(scores, b)
        by_id = {s["id"]: s for s in scores}
        for w, company in (("gitlab", "GitLab"), ("palantir", "Palantir")):
            ids = cands[w]
            self.assertLessEqual(len(ids), 12)
            self.assertEqual(len(ids), len(set(ids)))
            recs = [by_id["%s:%s" % (company, i)] for i in ids]
            self.assertTrue(all(r["keep"] and r["company"] == company for r in recs))
            self.assertEqual([r["score"] for r in recs], sorted((r["score"] for r in recs), reverse=True))
        # GitLab has no descriptions, so every GitLab keep must come from an R1 title (PLAN 1.2)
        self.assertTrue(all("R1" in by_id["GitLab:%s" % i]["reasons"] for i in cands["gitlab"]))

    def test_T06_cap_order_and_zero_candidates(self):
        b = load_budgets()
        fake = [{"id": "GitLab:%d" % i, "company": "GitLab", "score": 5 + (i % 3), "keep": True, "reasons": {}, "technologies": []} for i in range(20)]
        out = orchestrator.select_candidates(fake, b)
        self.assertEqual(len(out["gitlab"]), 12)
        self.assertEqual(out["palantir"], [])
        self.assertEqual(orchestrator.select_candidates([], b), {"gitlab": [], "palantir": []})


class T40RunHygiene(unittest.TestCase):
    def test_T40_reusing_a_run_directory_is_refused(self):
        ev = make_tmp() / "evidence"
        (ev / "run-dup").mkdir(parents=True)
        with self.assertRaises(orchestrator.Stop):
            orchestrator.run_pipeline(ROOT, ev, make_tmp(), "dup", support.RouteTransport({}), skip_preflight=True)

    def test_T40_evidence_files_are_create_only(self):
        p = make_tmp() / "a.json"
        write_json_new(p, {"a": 1})
        with self.assertRaises(FileExistsError):
            write_json_new(p, {"a": 2})
        self.assertEqual(load_json(p), {"a": 1})

    def test_T40_the_golden_run_has_exactly_one_terminal_marker(self):
        run = support.golden_run()["run_dir"]
        self.assertEqual(sum((run / n).exists() for n in ("COMPLETE", "STOPPED")), 1)


class T41PremortemOrder(unittest.TestCase):
    MSG = "Finalize reviewed JS4 plan and premortem before implementation"

    def commit(self):
        r = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--grep", "^" + self.MSG, "--", "PLAN.md"], capture_output=True, text=True)
        hashes = r.stdout.split()
        self.assertTrue(hashes, "premortem commit not found by message")
        return hashes[-1]

    def test_T41_premortem_commit_is_an_ancestor_of_head_and_results_were_blank_then(self):
        c = self.commit()
        anc = subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", c, "HEAD"])
        self.assertEqual(anc.returncode, 0)
        plan = subprocess.run(["git", "-C", str(ROOT), "show", "%s:PLAN.md" % c], capture_output=True, text=True).stdout
        results = plan.split("**Results (empty on purpose until the tests are run):**")[1].split("---")[0]
        for label in ("Premortem commit hash", "P1 outcome", "P2 outcome", "P3 outcome", "P4 outcome", "P5 outcome"):
            self.assertRegex(results, label + r": `____`")

    def test_T41_the_premortem_commit_precedes_the_t26_test_code(self):
        c = self.commit()
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "tests/broken_memory.py"], capture_output=True, text=True).stdout.strip()
        if not tracked:  # not committed yet: the ordering holds by construction, and we assert that fact rather than skip
            history = subprocess.run(["git", "-C", str(ROOT), "log", "--all", "--format=%H", "--", "tests/broken_memory.py"], capture_output=True, text=True).stdout.strip()
            self.assertEqual(history, "")
            return
        first = subprocess.run(["git", "-C", str(ROOT), "log", "--diff-filter=A", "--format=%H", "--", "tests/broken_memory.py"], capture_output=True, text=True).stdout.split()[-1]
        self.assertEqual(subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", c, first]).returncode, 0)


class T42Audit(unittest.TestCase):
    def test_T42_five_or_fewer_candidates_are_all_audited(self):
        for n in (0, 1, 4, 5):
            ids = ["id%02d" % i for i in range(n)]
            self.assertEqual(orchestrator.audit_sample({"gitlab": ids}, 7375)["gitlab"], sorted(ids))

    def test_T42_more_than_five_uses_the_seeded_reproducible_draw(self):
        ids = ["%04d" % i for i in range(12)]
        a = orchestrator.audit_sample({"gitlab": ids, "palantir": ids[::-1]}, 7375)
        b = orchestrator.audit_sample({"gitlab": ids[::-1], "palantir": ids}, 7375)
        self.assertEqual(a, b)
        self.assertEqual(len(a["gitlab"]), 5)
        self.assertEqual(a["gitlab"], sorted(random.Random(7375).sample(sorted(ids), 5)))
        self.assertNotEqual(a["gitlab"], orchestrator.audit_sample({"gitlab": ids}, 7376)["gitlab"])

    def test_T42_synthetic_ids_are_never_audited_and_the_seed_is_the_owners(self):
        out = orchestrator.audit_sample({"gitlab": ["SYNTH-1", "SYNTH-2", "123"]}, 7375)
        self.assertEqual(out["gitlab"], ["123"])
        self.assertEqual(load_budgets()["audit"]["seed"], 7375)
        self.assertIn("7375", (ROOT / "reviews" / "audit-seed.md").read_text())

    def test_T42_the_golden_run_wrote_the_sample_before_any_verdict(self):
        run = support.golden_run()["run_dir"]
        sample = load_json(run / "audit_sample.json")
        self.assertEqual(sample["seed"], 7375)
        for w in ("gitlab", "palantir"):
            self.assertLessEqual(len(sample["ids"][w]), 5)
        self.assertLess((run / "audit_sample.json").stat().st_mtime_ns, (run / "verdicts.json").stat().st_mtime_ns)


class T44FinalReportGating(unittest.TestCase):
    def test_T44_no_marker_means_no_final_report(self):
        run = make_tmp() / "run"
        run.mkdir()
        with self.assertRaises(orchestrator.Stop):
            orchestrator.final_report(run, make_tmp(), "x", {})

    def test_T44_an_invalid_run_prints_no_posting_summary(self):
        run = make_tmp() / "run"
        run.mkdir()
        orchestrator.write_marker(run, "INVALID", "test")
        out = orchestrator.final_report(run, make_tmp(), "x", {"survival": {"failures": ["lost update"]}, "requests": {"failures": []}})
        text = out.read_text()
        self.assertIn("MEMORY OR BUDGET INTEGRITY FAILURE", text)
        self.assertIn("lost update", text)
        self.assertNotIn("## Examined postings", text)

    def test_T44_the_golden_report_states_its_limits_and_makes_no_human_claims(self):
        g = support.golden_run()
        text = (g["reports"] / "final-golden.md").read_text()
        for needle in ("limited sample", "INCOMPLETE", "inferred", "owner-approved heuristics", "No human audit verdicts"):
            self.assertIn(needle, text)
        self.assertNotRegex(text.lower(), r"verified by the owner|personally verified|day 2|next day")
        self.assertNotIn("SEEDED REPLAY", (g["reports"] / "summary-golden.md").read_text())


if __name__ == "__main__":
    unittest.main()
