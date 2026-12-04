"""T17-T22: evidence locators, normalisation, remote precedence, synthetic matrix, synthetic isolation, real-data abstention."""
import json
import re
import unittest
from pathlib import Path

import support
from support import FIXTURES, ROOT, make_tmp

import claimcheck
import summary
import verifier
from common import SNAPSHOT_FILE, load_budgets, load_json, n1, records_in, rid, sha256_file, text_fields
import orchestrator

B = load_budgets()
FIX_REL = "tests/fixtures/synthetic/matrix.json"
ROOTS = {"project": ROOT, "run": ROOT}


# ---------------------------------------------------------------- synthetic matrix helpers (also used by T16)
def build_ev(case):
    doc = load_json(FIXTURES / "matrix.json")
    recs = {r["id"]: r for r in doc["records"]}
    sha = sha256_file(ROOT / FIX_REL)
    given = case["ev"]
    first = next(iter(case["records"].values()), None)
    ev = {"id": given.get("id", first), "worker": case["worker"], "company": "SYNTHETIC", "boilerplate": {n1(s) for s in given.get("boilerplate", [])},
          "t0": given.get("t0"), "canary_ok": given.get("canary_ok"), "list_check": given.get("list_check"),
          "in_list": given.get("in_list", False), "in_snapshot": given.get("in_snapshot", False), "sources": {}, "synthetic": True}
    ev["posting_id"] = "SYNTHETIC:%s" % ev["id"]
    for role, recid in case["records"].items():
        ev[role + "_record" if role != "detail_meta" else "detail_meta"] = recs[recid]
        ev["sources"][role] = {"kind": "synthetic", "file": FIX_REL, "sha256": sha, "record_id": recid}
    return ev


def run_case(case):
    ev = build_ev(case)
    dim, claim = case["dimension"], case["claim"]
    out = verifier.judge_new(ev) if dim == "new" else verifier.JUDGES[dim](ev, claim)
    return out[case["index"]]


class T20SyntheticMatrix(unittest.TestCase):
    def test_T20_every_case_returns_the_expected_label(self):
        doc = load_json(FIXTURES / "matrix.json")
        self.assertTrue(doc["synthetic"] and "SYNTHETIC" in doc["provenance"])
        self.assertTrue(all(r["synthetic"] is True and r["id"].startswith("SYNTH-") for r in doc["records"]))
        seen = set()
        for case in doc["cases"]:
            with self.subTest(case["case"]):
                v = run_case(case)
                self.assertEqual(v["label"], case["expected"], v)
                seen.add((case["dimension"], v["label"]))
                if v["label"] != "INSUFFICIENT":
                    ok, problems, _ = verifier.validate_locator(v["locator"], ROOTS)
                    self.assertTrue(ok, problems)
                    claim = summary.claims_from_verdicts([v], "real")[0]
                    self.assertEqual(claimcheck.check_claim(claim, ROOTS)["result"], "PASS", claimcheck.check_claim(claim, ROOTS))
                else:
                    self.assertTrue(v["reason"])
        for dim in verifier.DIMENSIONS:
            for label in ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT"):
                self.assertIn((dim, label), seen, "matrix has no %s case for %s" % (label, dim))

    def test_T20_a_posting_with_two_pay_ranges_reports_both_with_their_own_sentences(self):
        case = next(c for c in load_json(FIXTURES / "matrix.json")["cases"] if c["case"] == "pay-two-ranges-both-reported")
        out = verifier.judge_pay(build_ev(case))
        self.assertEqual([(v["numbers"]["low"], v["numbers"]["high"]) for v in out], [(100000, 150000), (120000, 180000)])
        self.assertNotEqual(out[0]["quote"], out[1]["quote"])
        self.assertTrue(all(v["extra"]["posting_has_multiple_ranges"] for v in out))

    def test_T20_silence_is_never_offered_and_none_stated_is_never_supported(self):
        doc = load_json(FIXTURES / "matrix.json")
        silent = next(c for c in doc["cases"] if c["case"] == "sponsor-silence-insufficient")
        v = verifier.judge_sponsorship(build_ev(silent), None)[0]
        self.assertEqual((v["label"], v["observed"]), ("INSUFFICIENT", None))
        self.assertTrue(v["extra"]["cannot_tell"])
        claim = summary.claims_from_verdicts([v], "real")[0]
        self.assertEqual(claim["assertion"], "cannot_tell")
        self.assertIsNone(claim["quote"])

    def test_T20_the_remote_claim_is_decided_by_the_structured_field_not_the_boilerplate(self):
        case = next(c for c in load_json(FIXTURES / "matrix.json")["cases"] if c["case"] == "remote-structured-hybrid-supported-boilerplate-ignored")
        ev = build_ev(case)
        ev["boilerplate"] = set()  # even without the registry the structured value is authoritative
        v = verifier.judge_remote(ev, "hybrid")[0]
        self.assertEqual((v["label"], v["locator"]["field_path"], v["quote"]), ("SUPPORTED", "/workplaceType", "hybrid"))


class T21SyntheticIsolation(unittest.TestCase):
    def test_T21_synthetic_ids_cannot_pass_the_real_id_rules(self):
        from fetch import Refused, build_url, rows_from_budgets
        with self.assertRaises(Refused):
            build_url(rows_from_budgets(B), "gitlab-detail", "SYNTH-001")
        with self.assertRaises(Refused):
            build_url(rows_from_budgets(B), "palantir-detail", "SYNTH-001")

    def test_T21_a_list_with_a_synthetic_record_is_invalid_for_a_real_run(self):
        import listcheck
        from fetch import FetchResult
        body = json.dumps({"jobs": [{"id": 5, "synthetic": True}], "meta": {"total": 1}}).encode()
        out = listcheck.check_list("gitlab", FetchResult("u", 200, body, {"content-type": "application/json"}), 1, B)
        self.assertEqual((out["valid"], out["invalid_reason"]), (False, "synthetic_record"))

    def test_T21_a_synthetic_detail_record_stops_the_worker(self):
        cands = support.scored_candidates()["gitlab"]

        class SyntheticDetail(support.ScriptedTransport):
            def get(self, url, timeout):
                r = super().get(url, timeout)
                if "/jobs/" in url and r.status == 200:
                    doc = json.loads(r._body)
                    if str(doc["id"]) != sorted(cands)[0]:  # leave the canary alone, poison the next one
                        doc["synthetic"] = True
                        return support.FakeResponse(200, json.dumps(doc).encode())
                return r

        run, state = support.run_one_worker("gitlab", SyntheticDetail())
        self.assertEqual(state["state"], "ENDPOINT_STOP")
        self.assertIn("STOP-SYNTHETIC", state["reason"])

    def test_T21_synthetic_claims_are_rejected_before_any_real_summary_is_written(self):
        case = next(c for c in load_json(FIXTURES / "matrix.json")["cases"] if c["case"] == "sponsor-offered-supported")
        claims = summary.claims_from_verdicts([run_case(case)], "real")
        self.assertTrue(claims[0]["synthetic"])
        with self.assertRaises(orchestrator.Stop) as cm:
            orchestrator.reject_synthetic(claims)
        self.assertEqual(cm.exception.code, "STOP-SYNTHETIC")

    def test_T21_no_synthetic_evidence_appears_in_the_golden_run_or_its_reports(self):
        g = support.golden_run()
        blob = (g["reports"] / "summary-golden.json").read_text() + (g["reports"] / "final-golden.md").read_text()
        self.assertNotIn("SYNTH-", blob)
        self.assertNotIn("tests/fixtures", blob)
        self.assertFalse([c for c in g["result"]["claims"] if c["synthetic"]])


def snap_ev(worker, rec, boilerplate=frozenset(), snapshot_sha=None):
    return {"id": rid(rec), "worker": worker, "company": {"gitlab": "GitLab", "palantir": "Palantir"}[worker], "posting_id": "x:" + rid(rec),
            "boilerplate": set(boilerplate), "t0": None, "canary_ok": None, "list_check": None, "in_list": False, "in_snapshot": True,
            "snapshot_record": rec, "sources": {"snapshot": {"kind": "snapshot", "file": SNAPSHOT_FILE[worker], "sha256": snapshot_sha or sha256_file(ROOT / SNAPSHOT_FILE[worker]), "record_id": rid(rec)}}}


PALANTIR = records_in(load_json(ROOT / "data/raw/02.json"))
GITLAB = records_in(load_json(ROOT / "data/raw/00.json"))


def loc_for(rec, pointer, quote, file="data/raw/02.json", kind="snapshot"):
    return {"source_kind": kind, "source_file": file, "source_sha256": sha256_file(ROOT / file), "record_id": rid(rec), "field_path": pointer, "quote": quote, "normalisation": "N1"}


def claim_for(loc, **kw):
    c = {"claim_id": "t1", "posting_id": "P:%s" % loc["record_id"], "dimension": "location", "assertion": "x", "locator": loc, "quote": loc["quote"], "run_kind": "real"}
    c.update(kw)
    return c


def both(loc, roots=ROOTS):
    """Run BOTH implementations (verifier and the separate claim checker) on one locator and return (ok, ok)."""
    return verifier.validate_locator(loc, roots)[0], claimcheck.check_claim(claim_for(loc), roots)["result"] == "PASS"


class T17LocatorBinding(unittest.TestCase):
    PAY = "$135,000 - $200,000/year"

    def find(self):
        has, hasnt = None, None
        for rec in PALANTIR:
            for ptr, text in text_fields(rec, "palantir"):
                if self.PAY in text and has is None:
                    has = (rec, ptr)
            if has and not any(self.PAY in t for _, t in text_fields(rec, "palantir")) and hasnt is None:
                hasnt = rec
        return has, hasnt

    def test_T17_a_quote_copied_from_another_posting_fails_in_both_implementations(self):
        (a, ptr), b = self.find()
        self.assertEqual(both(loc_for(a, ptr, self.PAY)), (True, True))
        self.assertEqual(both(loc_for(b, ptr, self.PAY)), (False, False), "the quote exists elsewhere in the file but not in this posting")

    def test_T17_the_quote_exists_in_how_many_postings(self):
        n = sum(1 for r in PALANTIR if any(self.PAY in t for _, t in text_fields(r, "palantir")))
        self.assertEqual(n, 65)  # observed by the reviewer; the whole-file check of plan v1.0 would have passed all 304

    def test_T17_a_quote_from_a_different_field_of_the_same_record_fails(self):
        (a, ptr), _ = self.find()
        other = next(p for p, t in text_fields(a, "palantir") if p != ptr and self.PAY not in t)
        self.assertEqual(both(loc_for(a, other, self.PAY)), (False, False))

    def test_T17_a_changed_file_hash_or_unknown_record_fails(self):
        (a, ptr), _ = self.find()
        bad = loc_for(a, ptr, self.PAY)
        bad["source_sha256"] = "0" * 64
        self.assertEqual(both(bad), (False, False))
        bad = loc_for(a, ptr, self.PAY)
        bad["record_id"] = "no-such-id"
        self.assertEqual(both(bad), (False, False))

    def test_T17_duplicate_record_ids_in_one_file_fail(self):
        proj = make_tmp()
        (proj / "dup.json").write_text(json.dumps({"records": [{"id": "1", "text": "A sentence long enough to quote."}, {"id": "1", "text": "A sentence long enough to quote."}]}))
        loc = {"source_kind": "synthetic", "source_file": "dup.json", "source_sha256": sha256_file(proj / "dup.json"), "record_id": "1", "field_path": "/text",
               "quote": "A sentence long enough", "normalisation": "N1"}
        self.assertEqual(both(loc, {"project": proj, "run": proj}), (False, False))
        (proj / "ok.json").write_text(json.dumps({"records": [{"id": "1", "text": "A sentence long enough to quote."}]}))
        loc.update(source_file="ok.json", source_sha256=sha256_file(proj / "ok.json"))
        self.assertEqual(both(loc, {"project": proj, "run": proj}), (True, True))

    def test_T17_scalar_and_structured_fields_need_the_whole_value_not_a_fragment(self):
        rec = next(r for r in PALANTIR if r.get("workplaceType") == "hybrid")
        self.assertEqual(both(loc_for(rec, "/workplaceType", "hybrid")), (True, True))
        self.assertEqual(both(loc_for(rec, "/workplaceType", "hyb")), (False, False))
        self.assertEqual(both(loc_for(rec, "/workplaceType", "onsite")), (False, False))

    def test_T17_short_fragments_of_text_fields_are_refused(self):
        (a, ptr), _ = self.find()
        self.assertEqual(both(loc_for(a, ptr, "$135")), (False, False))

    def test_T17_a_path_outside_the_root_is_refused(self):
        loc = loc_for(PALANTIR[0], "/id", "x")
        loc["source_file"] = "../../../etc/hosts"
        self.assertEqual(both(loc), (False, False))


class T18Normalisation(unittest.TestCase):
    SAMPLES = [("It’s  “great”\xa0fun \n times", False), ("<p>Foo<b>bar</b> baz&nbsp;qux</p>", True), ("A &amp; B &lt;c&gt;", True),
               ("  \t lots   of\n\nspace ", False), ("café and café", False), ("Mixed CASE stays", False)]

    def test_T18_both_implementations_agree_on_every_sample(self):
        for text, is_html in self.SAMPLES:
            self.assertEqual(n1(text, is_html), claimcheck._n1(text, is_html), repr(text))

    def test_T18_rules_of_n1(self):
        self.assertEqual(n1("It’s  “great”\xa0fun \n times"), "It’s “great” fun times")  # curly quotes preserved, nbsp folded
        self.assertEqual(n1("<p>Foo<b>bar</b> baz&nbsp;qux</p>", True), "Foo bar baz qux")  # tags become spaces
        self.assertEqual(n1("Mixed CASE stays"), "Mixed CASE stays")  # case preserved
        self.assertEqual(n1("a&nbsp;b"), "a&nbsp;b")  # plain fields are not HTML-decoded
        self.assertEqual(n1(n1("  x   y ")), n1("  x   y "))  # idempotent

    def locator_for(self, record, pointer, quote):
        proj = make_tmp()
        (proj / "r.json").write_text(json.dumps({"records": [record]}))
        return {"source_kind": "synthetic", "source_file": "r.json", "source_sha256": sha256_file(proj / "r.json"), "record_id": record["id"], "field_path": pointer,
                "quote": quote, "normalisation": "N1"}, {"project": proj, "run": proj}

    def test_T18_quotes_must_match_exactly_after_normalisation(self):
        rec = {"id": "1", "descriptionPlain": "It’s “great”\xa0fun  \n   times for everyone.", "additional": "<p>Foo<b>bar</b> baz&nbsp;qux today</p>"}
        cases = [("/descriptionPlain", "It’s “great” fun times", True), ("/descriptionPlain", "It's \"great\" fun times", False),
                 ("/descriptionPlain", "it’s “great” fun times", False), ("/additional", "Foo bar baz qux today", True),
                 ("/additional", "Foobar baz qux today", False)]
        for ptr, quote, expected in cases:
            loc, roots = self.locator_for(rec, ptr, quote)
            self.assertEqual(both(loc, roots), (expected, expected), (ptr, quote))

    def test_T18_real_html_fields_with_nbsp_entities_are_quotable_in_both_implementations(self):
        n = 0
        for rec in PALANTIR:
            for ptr, text in text_fields(rec, "palantir"):
                if ptr.endswith("/content") or ptr == "/additional":
                    raw = json.dumps(rec, ensure_ascii=False)
                    if "&nbsp;" in raw and len(text) > 60:
                        sentence = next(s for s in __import__("common").sentences(text) if len(s) > 30)
                        self.assertEqual(both(loc_for(rec, ptr, sentence)), (True, True))
                        n += 1
                        break
            if n >= 5:
                break
        self.assertGreaterEqual(n, 1)


class T19RemotePrecedence(unittest.TestCase):
    def test_T19_palantir_structured_workplace_type_decides_and_nothing_is_contradicted(self):
        boiler = set(orchestrator.compute_boilerplate(ROOT, B)["palantir"])
        self.assertTrue(any("in-person work affords" in s for s in boiler))
        sha = sha256_file(ROOT / "data/raw/02.json")
        counts = {"SUPPORTED": 0, "INSUFFICIENT": 0, "CONTRADICTED": 0}
        hybrid_total = hybrid_supported = 0
        for rec in PALANTIR:
            v = verifier.judge_remote(snap_ev("palantir", rec, boiler, sha))[0]
            counts[v["label"]] += 1
            if v["label"] == "SUPPORTED":
                self.assertEqual(v["observed"], rec["workplaceType"])
                self.assertEqual(v["locator"]["field_path"], "/workplaceType")
            if rec["workplaceType"] == "hybrid":
                hybrid_total += 1
                hybrid_supported += v["label"] == "SUPPORTED"
        self.assertEqual(counts["CONTRADICTED"], 0)
        self.assertEqual(sum(counts.values()), 304)
        self.assertEqual(hybrid_total, 189)
        self.assertGreaterEqual(hybrid_supported, int(0.9 * hybrid_total), "the boilerplate sentence must not flip hybrid postings")

    def test_T19_gitlab_remote_location_label_is_found_in_223_of_252_snapshot_records(self):
        sha = sha256_file(ROOT / "data/raw/00.json")
        supported = [r for r in GITLAB if verifier.judge_remote(snap_ev("gitlab", r, snapshot_sha=sha))[0]["label"] == "SUPPORTED"]
        self.assertEqual(len(supported), 223)
        v = verifier.judge_remote(snap_ev("gitlab", supported[0], snapshot_sha=sha))[0]
        self.assertEqual((v["observed"], v["extra"]["kind"]), ("remote", "location_label"))  # recorded as a label, not employer policy

    def test_T19_the_boilerplate_registry_is_what_stops_generic_sentences_flipping_structured_answers(self):
        boiler = set(orchestrator.compute_boilerplate(ROOT, B)["palantir"])
        flipped = []
        for rec in PALANTIR:
            with_reg = verifier.judge_remote(snap_ev("palantir", rec, boiler))[0]
            without = verifier.judge_remote(snap_ev("palantir", rec))[0]
            if with_reg["label"] != without["label"]:
                flipped.append((with_reg["label"], without["label"], without["reason"]))
        # observed during development: two generic sentences ("Many teams do offer hybrid options ...", "If the posting is
        # specified as Onsite ...") abstain a posting whenever the registry is absent; with it the structured value wins.
        self.assertGreater(len(flipped), 0, "the registry should matter on this data")
        self.assertTrue(all(w == "SUPPORTED" and wo == "INSUFFICIENT" and r == "structured_vs_text_disagree" for w, wo, r in flipped), flipped[:3])

    def test_T19_a_sentence_about_a_customer_site_is_not_workplace_policy(self):
        v = run_case(next(c for c in load_json(FIXTURES / "matrix.json")["cases"] if c["case"] == "remote-customer-site-sentence-is-not-workplace-policy"))
        self.assertEqual((v["label"], v["observed"]), ("SUPPORTED", "hybrid"))

    def test_T19_structured_vs_text_disagreement_and_unrecognised_values_abstain(self):
        by_name = {c["case"]: c for c in load_json(FIXTURES / "matrix.json")["cases"]}
        for name in ("remote-structured-vs-text-disagree-insufficient", "remote-unrecognised-workplacetype-insufficient"):
            self.assertEqual(run_case(by_name[name])["label"], "INSUFFICIENT")
        v = run_case(by_name["remote-structured-vs-text-disagree-insufficient"])
        self.assertIn("structured", v["extra"])
        self.assertIn("text", v["extra"])


class T22RealDataAbstention(unittest.TestCase):
    def verdicts(self, worker, recs, fn):
        sha = sha256_file(ROOT / SNAPSHOT_FILE[worker])
        return [(r, fn(snap_ev(worker, r, snapshot_sha=sha))) for r in recs]

    def test_T22_no_palantir_posting_supports_a_sponsorship_claim_and_an_independent_search_agrees(self):
        independent = sum(1 for r in PALANTIR if re.search(r"sponsor", json.dumps(r), re.I))
        self.assertEqual(independent, 0)
        for r, out in self.verdicts("palantir", PALANTIR, verifier.judge_sponsorship):
            self.assertEqual(out[0]["label"], "INSUFFICIENT")
            self.assertTrue(out[0]["extra"]["cannot_tell"])

    def test_T22_gitlab_snapshot_has_no_text_so_text_dimensions_all_abstain(self):
        for fn in (verifier.judge_sponsorship, verifier.judge_work_authorization, verifier.judge_pay):
            for r, out in self.verdicts("gitlab", GITLAB, fn):
                self.assertEqual(out[0]["label"], "INSUFFICIENT")

    def test_T22_work_authorization_and_pay_verdicts_are_backed_by_text_an_independent_search_also_finds(self):
        wa = [(r, o[0]) for r, o in self.verdicts("palantir", PALANTIR, verifier.judge_work_authorization) if o[0]["label"] == "SUPPORTED"]
        indep = sum(1 for r in PALANTIR if re.search(r"right to work|authori[sz]ed to work", json.dumps(r), re.I))
        self.assertLessEqual(len(wa), indep)
        for r, v in wa:
            self.assertRegex(v["quote"], r"(?i)work")
        pay = [(r, o) for r, o in self.verdicts("palantir", PALANTIR, verifier.judge_pay) if o[0]["label"] == "SUPPORTED"]
        for r, outs in pay:
            self.assertTrue(re.search(r"\$\s?\d", json.dumps(r)))
            for v in outs:
                self.assertIn("$", v["quote"])
                self.assertTrue(verifier.validate_locator(v["locator"], ROOTS)[0])
        self.assertLessEqual(len(pay), 229)  # at most the postings that contain a $ figure at all

    def test_T22_positive_paths_are_proved_by_fixtures_only_and_the_report_says_so(self):
        text = (support.golden_run()["reports"] / "final-golden.md").read_text()
        self.assertIn("positive paths are tested with synthetic fixtures", text)


if __name__ == "__main__":
    unittest.main()
