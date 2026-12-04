"""T13-T16: list shape and completeness, canary and endpoint-suspect guard, new-posting discovery, liveness/absence table."""
import json
import unittest

import support
from support import ROOT, FakeResponse, ScriptedTransport, make_tmp, run_one_worker, scored_candidates

import adapter
import summary
import verifier
from common import load_budgets, load_json, read_lines, rid
from fetch import FetchResult

B = load_budgets()


def res(body, status=200, ctype="application/json", reason="ok"):
    raw = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    return FetchResult(url="u", status=status, body=raw, headers={"content-type": ctype}, reason=reason)


def gl(n, total="same", extra=None):
    jobs = [{"id": 1000 + i, "title": "t%d" % i} for i in range(n)] + (extra or [])
    doc = {"jobs": jobs}
    if total != "absent":
        doc["meta"] = {"total": len(jobs) if total == "same" else total}
    return doc


def lv(n, extra=None):
    return [{"id": "%08x-0000-4000-8000-%012x" % (i, i), "text": "t"} for i in range(n)] + (extra or [])


class T13ListShapeAndCompleteness(unittest.TestCase):
    def check(self, worker, result, snap=252):
        from listcheck import check_list
        return check_list(worker, result, snap, B)

    def test_T13_greenhouse_total_equal_to_unique_ids_is_complete(self):
        out = self.check("gitlab", res(gl(252)))
        self.assertEqual((out["valid"], out["complete"], out["reasons"], out["n"]), (True, True, [], 252))

    def test_T13_total_mismatch_missing_total_or_shrink_make_it_incomplete(self):
        self.assertEqual(self.check("gitlab", res(gl(252, total=251)))["reasons"], ["total_mismatch"])
        self.assertIn("no_completeness_signal", self.check("gitlab", res(gl(252, total="absent")))["reasons"])
        shrink = self.check("gitlab", res(gl(100)))
        self.assertTrue(shrink["valid"] and not shrink["complete"])
        self.assertIn("suspicious_shrink", shrink["reasons"])  # 100 < 50% of 252
        self.assertTrue(self.check("gitlab", res(gl(126)))["complete"])  # 126 is exactly 50%: not below the threshold

    def test_T13_an_empty_list_is_valid_but_never_complete(self):
        out = self.check("gitlab", res(gl(0)), snap=0)
        self.assertEqual((out["valid"], out["complete"], out["n"]), (True, False, 0))

    def test_T13_the_palantir_list_is_always_incomplete_even_when_large_and_well_formed(self):
        out = self.check("palantir", res(lv(304)), snap=304)
        self.assertEqual((out["valid"], out["complete"], out["reasons"]), (True, False, ["no_completeness_signal"]))

    def test_T13_invalid_responses_make_the_endpoint_suspect_and_are_never_zero_jobs(self):
        cases = {
            "http-500": res(None, status=500, reason="http_5xx"),
            "wrong-content-type": res(gl(3), ctype="text/html"),
            "truncated-json": res(json.dumps(gl(3)).encode()[:-5]),
            "gitlab-got-a-list": res(lv(3)),
            "palantir-got-an-object": None,
            "duplicate-ids": res(gl(0, extra=[{"id": 5}, {"id": 5}])),
            "record-without-id": res(gl(0, extra=[{"title": "x"}])),
            "bad-gitlab-id": res(gl(0, extra=[{"id": "../1"}])),
            "synthetic-record": res(gl(0, extra=[{"id": 77, "synthetic": True}])),
            "synthetic-id": res(gl(0, extra=[{"id": "SYNTH-1"}])),
        }
        for name, r in cases.items():
            with self.subTest(name):
                if name == "palantir-got-an-object":
                    out = self.check("palantir", res({"jobs": []}))
                else:
                    out = self.check("gitlab", r)
                self.assertFalse(out["valid"])
                self.assertFalse(out["complete"])
                self.assertEqual(out["n"], 0)
                self.assertTrue(out["invalid_reason"])

    def test_T13_palantir_ids_must_be_lowercase_uuids(self):
        self.assertFalse(self.check("palantir", res(lv(0, extra=[{"id": "ABCDEF12-0000-4000-8000-000000000000"}])))["valid"])
        self.assertFalse(self.check("palantir", res(lv(0, extra=[{"id": "123"}])))["valid"])


class T14Canary(unittest.TestCase):
    def test_T14_a_failed_canary_stops_the_worker_with_no_further_detail_requests(self):
        cands = scored_candidates()["gitlab"]
        canary = sorted(cands)[0]
        run, state = run_one_worker("gitlab", ScriptedTransport(status_for={canary: 404}))
        self.assertEqual(state["state"], "ENDPOINT_STOP")
        self.assertTrue(state["reason"].startswith("canary_failed"))
        self.assertEqual(len(read_lines(run / "requests.gitlab.jsonl")), 2)  # the list request and the canary, nothing else
        self.assertFalse(load_json(run / "canary.gitlab.json")["passed"])
        self.assertEqual(load_json(run / "canary.gitlab.json")["canary_id"], canary)

    def test_T14_the_canary_is_the_first_sorted_candidate_present_in_the_list(self):
        cands = scored_candidates()["gitlab"]
        run, state = run_one_worker("gitlab", ScriptedTransport(gone_ids=[sorted(cands)[0]]))
        self.assertEqual(load_json(run / "canary.gitlab.json")["canary_id"], sorted(cands)[1])
        self.assertEqual(state["state"], "DONE")

    def test_T14_if_the_canary_is_a_candidate_it_is_not_fetched_twice(self):
        cands = scored_candidates()["gitlab"]
        run, state = run_one_worker("gitlab", ScriptedTransport())
        urls = [l["url"] for l in read_lines(run / "requests.gitlab.jsonl")]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(len(urls), 1 + len(cands))

    def test_T14_every_detail_404_after_a_passing_canary_is_endpoint_suspect_not_closure(self):
        cands = scored_candidates()["gitlab"]
        canary = sorted(cands)[0]
        others = [c for c in cands if c != canary]
        self.assertGreaterEqual(len(others), 3)
        run, state = run_one_worker("gitlab", ScriptedTransport(status_for={c: 404 for c in others}))
        self.assertEqual(state["state"], "ENDPOINT_STOP")
        self.assertIn("404", state["reason"])
        notes = load_json(run / "notes.json")["entries"]
        self.assertTrue(any(e["kind"] == "board_status_end" and e["payload"]["endpoint_suspect"] is True for e in notes))

    def test_T14_no_usable_canary_id_stops_the_worker(self):
        ids = support.snapshot_ids("gitlab")
        run, state = run_one_worker("gitlab", ScriptedTransport(gone_ids=ids))
        self.assertEqual(state["state"], "ENDPOINT_STOP")
        self.assertEqual(state["reason"], "no_canary_id")

    def test_T14_an_invalid_list_stops_before_any_detail_request(self):
        run, state = run_one_worker("gitlab", ScriptedTransport(list_status={"gitlab": 500}))
        self.assertEqual(state["state"], "ENDPOINT_STOP")
        self.assertEqual(state["reason"], "list_invalid")
        urls = [l["url"] for l in read_lines(run / "requests.gitlab.jsonl")]
        self.assertTrue(all(u.endswith("/jobs") for u in urls), urls)  # the list URL only (500s are retried, nothing else is requested)
        self.assertEqual(len(urls), 3)

    def test_T14_a_redirect_on_the_list_is_a_failed_attempt(self):
        class Redirecting:
            def get(self, url, timeout):
                return FakeResponse(302, b"", {"Location": "https://evil.example/"})

        run, state = run_one_worker("gitlab", Redirecting())
        self.assertEqual(state["state"], "ENDPOINT_STOP")
        self.assertEqual(len(read_lines(run / "requests.gitlab.jsonl")), 1)


class T15NewPostings(unittest.TestCase):
    def gl_new(self, n, base=9100000000):
        return [{"id": base + i, "title": "Frontend Engineer (TEST DOUBLE %d)" % i, "location": {"name": "Remote"}, "first_published": "2026-12-01T00:00:00-05:00"} for i in range(n)]

    def test_T15_new_ids_are_scored_by_the_unchanged_scorer_and_capped_at_six(self):
        extra = self.gl_new(8) + [{"id": 9200000000, "title": "Accountant", "location": {"name": "Remote"}}]
        run, _ = run_one_worker("gitlab", ScriptedTransport(gitlab_extra=extra))
        nc = load_json(run / "new_candidates.gitlab.json")
        self.assertEqual(nc["new_ids_in_list"], 9)
        self.assertEqual(len(nc["candidates"]), 6)
        self.assertEqual([c["id"] for c in nc["candidates"]], sorted(str(e["id"]) for e in extra[:8])[:6])
        by_id = {str(e["id"]): e for e in extra}
        for c in nc["candidates"]:
            sc = adapter.score_record(adapter.to_engine_record("gitlab", by_id[c["id"]]))
            self.assertEqual((c["score"], c["reasons"]), (sc["score"], sc["reasons"]))
            self.assertTrue(sc["keep"])
        self.assertNotIn("9200000000", [c["id"] for c in nc["candidates"]])  # Accountant scores below the threshold

    def test_T15_a_new_posting_is_found_even_when_the_list_is_incomplete(self):
        rec = {"id": "3b4ae28e-c4f2-4654-83b4-64366bfe0001", "text": "Frontend Engineer (TEST DOUBLE)", "categories": {"location": "X"},
               "workplaceType": "hybrid", "createdAt": 1795000000000, "descriptionPlain": "React", "lists": [], "additionalPlain": ""}
        run, _ = run_one_worker("palantir", ScriptedTransport(palantir_extra=[rec]), candidates=[])
        self.assertFalse(load_json(run / "listcheck.palantir.json")["complete"])
        self.assertEqual([c["id"] for c in load_json(run / "new_candidates.palantir.json")["candidates"]], [rec["id"]])
        notes = load_json(run / "notes.json")["entries"]
        self.assertTrue(any(e.get("posting_id") == "Palantir:" + rec["id"] for e in notes))

    def test_T15_new_postings_get_their_own_detail_request_and_capture(self):
        extra = self.gl_new(2)
        run, _ = run_one_worker("gitlab", ScriptedTransport(gitlab_extra=extra))
        for e in extra:
            self.assertTrue((run / "raw" / "gitlab" / ("%d.capture" % e["id"])).exists())

    def test_T15_nothing_new_means_an_empty_list_of_new_candidates_not_an_error(self):
        run, state = run_one_worker("gitlab", ScriptedTransport())
        self.assertEqual(load_json(run / "new_candidates.gitlab.json")["candidates"], [])
        self.assertEqual(state["state"], "DONE")


class T16LivenessAndNoExtrapolation(unittest.TestCase):
    def matrix_cases(self):
        doc = load_json(support.FIXTURES / "matrix.json")
        return [c for c in doc["cases"] if c["dimension"] == "liveness"]

    def test_T16_the_liveness_truth_table_from_the_synthetic_matrix(self):
        import test_evidence
        cases = self.matrix_cases()
        self.assertGreaterEqual(len(cases), 8)
        for case in cases:
            with self.subTest(case["case"]):
                v = test_evidence.run_case(case)
                self.assertEqual(v["label"], case["expected"])

    def test_T16_a_network_failure_or_incomplete_list_is_never_contradicted(self):
        base = {"id": "X1", "worker": "gitlab", "company": "GitLab", "posting_id": "GitLab:X1", "sources": {}, "boilerplate": set()}
        for reason in ("timeout", "http_5xx", "oversize", "redirect", "budget", "retry_pool_exhausted", "http_429"):
            for lc in (None, {"complete": False, "ids": []}, {"complete": True, "ids": []}):
                ev = dict(base, detail_meta={"status": None, "reason": reason}, canary_ok=True, list_check=lc)
                v = verifier.judge_liveness(ev)[0]
                self.assertEqual(v["label"], "INSUFFICIENT", (reason, lc))

    def test_T16_the_golden_run_contradicts_only_the_gitlab_posting_with_two_signals(self):
        g = support.golden_run()
        verdicts = load_json(g["run_dir"] / "verdicts.json")["verdicts"]
        live = [v for v in verdicts if v["dimension"] == "liveness"]
        contradicted = [v for v in live if v["label"] == "CONTRADICTED"]
        self.assertEqual([v["posting_id"] for v in contradicted], ["GitLab:%s" % g["gone"][0]])
        self.assertEqual(contradicted[0]["extra"]["corroboration"], {"list_complete": True, "id_absent_from_list": True})
        self.assertEqual(contradicted[0]["observed"], "not_found_at_fetch")  # wording: never 'gone' or 'closed'
        self.assertFalse([v for v in contradicted if v["company"] == "Palantir"], "the Palantir list is INCOMPLETE, so Palantir liveness cannot be CONTRADICTED")

    def test_T16_aggregate_extrapolation_from_a_sample_is_refused(self):
        for kind in ("percent_of_board_gone", "board_has_n_postings_closed", "count_of_unexamined"):
            with self.assertRaises(summary.ExtrapolationRefused):
                summary.count_sentence(kind, 18, 3, "x")
        with self.assertRaises(summary.ExtrapolationRefused):
            summary.aggregate_claim("percent_of_board_gone", percent=40)
        sentence = summary.count_sentence("count_of_examined", 18, 3, "liveness / SUPPORTED")
        self.assertIn("3 of the 18 examined postings", sentence)
        self.assertNotIn("%", sentence)


if __name__ == "__main__":
    unittest.main()
