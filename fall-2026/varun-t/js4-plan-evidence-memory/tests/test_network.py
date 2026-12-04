"""T07-T12: URL validation, redirects, static scan, retries, budget enforcement, response-size caps. No real network."""
import ast
import json
import re
import unittest
from pathlib import Path

import support
from support import ROOT, FakeResponse, RouteTransport, make_tmp

import fetch
import orchestrator
from common import FixedClock, load_budgets, load_json, no_sleep, read_lines
from fetch import Allowance, FetchResult, Refused, build_url, fetch as do_fetch, rows_from_budgets, validate_url

B = load_budgets()
ROWS = rows_from_budgets(B)
UUID = "3b4ae28e-c4f2-4654-83b4-64366bfe72fa"
GL = "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs"
LV = "https://api.lever.co/v0/postings/palantir"


class T07UrlValidation(unittest.TestCase):
    def test_T07_built_urls_for_all_four_rows_validate(self):
        self.assertEqual(validate_url(build_url(ROWS, "gitlab-list"), ROWS).name, "gitlab-list")
        self.assertEqual(validate_url(build_url(ROWS, "gitlab-detail", "8638232002"), ROWS).name, "gitlab-detail")
        self.assertEqual(build_url(ROWS, "palantir-list"), LV + "?mode=json")
        self.assertEqual(validate_url(build_url(ROWS, "palantir-detail", UUID), ROWS).name, "palantir-detail")
        self.assertEqual(validate_url("https://boards-api.greenhouse.io:443/v1/boards/gitlab/jobs", ROWS).name, "gitlab-list")  # explicit 443 is fine

    def test_T07_every_bad_url_is_refused(self):
        bad = {
            "userinfo-prefix-trick": "https://boards-api.greenhouse.io@evil.example/v1/boards/gitlab/jobs/1",
            "userinfo-with-password": "https://user:pw@boards-api.greenhouse.io/v1/boards/gitlab/jobs",
            "host-with-suffix": "https://boards-api.greenhouse.io.evil.example/v1/boards/gitlab/jobs",
            "host-with-prefix": "https://evil-boards-api.greenhouse.io/v1/boards/gitlab/jobs",
            "other-greenhouse-host": "https://job-boards.greenhouse.io/gitlab/jobs/1",
            "http-not-https": "http://boards-api.greenhouse.io/v1/boards/gitlab/jobs",
            "wrong-port": "https://boards-api.greenhouse.io:8443/v1/boards/gitlab/jobs",
            "fragment": GL + "#x",
            "content-true-query": GL + "?content=true",
            "questions-query": GL + "/1?questions=true",
            "lever-list-without-required-query": LV,
            "lever-list-extra-query": LV + "?mode=json&skip=1",
            "lever-list-limit": LV + "?mode=json&limit=5",
            "percent-encoded-dots": GL + "/%2e%2e/x",
            "backslash": GL + "\\1",
            "newline": GL + "\n",
            "space": GL + " /1",
            "double-slash": "https://boards-api.greenhouse.io//v1/boards/gitlab/jobs",
            "dot-segment": "https://boards-api.greenhouse.io/v1/boards/gitlab/./jobs",
            "dotdot-segment": "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/../jobs",
            "non-ascii-host": "https://boards-api.greenhouse.io".replace("a", "а") + "/v1/boards/gitlab/jobs",
            "gitlab-id-letters": GL + "/abc",
            "gitlab-id-too-long": GL + "/" + "1" * 21,
            "gitlab-id-traversal": GL + "/../1",
            "lever-uppercase-uuid": LV + "/" + UUID.upper(),
            "lever-short-uuid": LV + "/1234",
            "other-board": "https://boards-api.greenhouse.io/v1/boards/other/jobs",
            "apply-path": GL + "/1/apply",
            "other-company-lever": "https://api.lever.co/v0/postings/other",
            "too-long": GL + "/" + "1" * 300,
            "empty": "",
            "not-a-string": None,
        }
        for name, url in bad.items():
            with self.subTest(name):
                with self.assertRaises(Refused):
                    validate_url(url, ROWS)

    def test_T07_malicious_ids_cannot_be_built_into_urls(self):
        for ident in ("../1", "1/apply", "1?x=1", "abc", "", None, "1" * 21, "1%2f"):
            with self.subTest(ident):
                with self.assertRaises(Refused):
                    build_url(ROWS, "gitlab-detail", ident)

    def test_T07_a_refused_url_makes_no_request_and_charges_nothing(self):
        t = RouteTransport({})
        a = Allowance.for_worker(B, "gitlab")
        with self.assertRaises(Refused):
            do_fetch("https://boards-api.greenhouse.io@evil.example/v1/boards/gitlab/jobs/1", ROWS, a, 1000, t, B, no_sleep)
        self.assertEqual((t.calls, a.requests_made, a.requests_left), ([], 0, 30))


class T08Redirects(unittest.TestCase):
    def test_T08_every_redirect_status_is_a_failed_attempt_and_is_never_followed(self):
        for code in (301, 302, 303, 307, 308):
            with self.subTest(code):
                url = GL + "/1"
                t = RouteTransport({url: [FakeResponse(code, b"", {"Location": "https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/apply\n\x00"})]})
                a = Allowance.for_worker(B, "gitlab")
                r = do_fetch(url, ROWS, a, 1000, t, B, no_sleep)
                self.assertEqual((r.reason, r.status, r.body), ("redirect", code, None))
                self.assertEqual(len(t.calls), 1, "a redirect must not be followed or retried")
                self.assertEqual(a.requests_made, 1)
                self.assertNotIn("\n", r.location)
                self.assertNotIn("\x00", r.location)

    def test_T08_the_real_transport_cannot_follow_redirects_by_construction(self):
        src = (ROOT / "fetch.py").read_text()
        self.assertNotIn("urllib.request", src)
        self.assertNotIn("HTTPRedirectHandler", src)
        self.assertIn("http.client.HTTPSConnection", src)
        self.assertEqual(src.count("HTTPSConnection("), 1)


def project_sources():
    return [p for p in ROOT.glob("*.py")]


class T09StaticScan(unittest.TestCase):
    FORBIDDEN_IMPORTS = {"smtplib", "imaplib", "ftplib", "poplib", "telnetlib", "webbrowser", "pickle", "marshal", "xmlrpc", "requests", "urllib3", "httpx", "aiohttp"}
    NETWORK = {"socket", "ssl", "http", "urllib"}

    def imports(self, path):
        out = set()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                out |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                out.add(node.module.split(".")[0])
        return out

    def test_T09_no_forbidden_modules_anywhere(self):
        for p in project_sources():
            self.assertFalse(self.imports(p) & self.FORBIDDEN_IMPORTS, p.name)

    def test_T09_only_fetch_py_imports_network_primitives(self):
        for p in project_sources():
            if p.name != "fetch.py":
                self.assertFalse(self.imports(p) & self.NETWORK, "%s imports a network module" % p.name)
        self.assertTrue(self.imports(ROOT / "fetch.py") & self.NETWORK)

    def test_T09_no_eval_exec_or_shell_true_on_any_path(self):
        for p in project_sources():
            for node in ast.walk(ast.parse(p.read_text())):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec", "compile", "__import__"):
                    self.fail("%s calls %s" % (p.name, node.func.id))
                if isinstance(node, ast.keyword) and node.arg == "shell" and getattr(node.value, "value", None) is True:
                    self.fail("%s uses shell=True" % p.name)

    def test_T09_nothing_for_applying_emailing_messaging_or_logging_in_exists(self):
        for p in project_sources():
            names = {n.id for n in ast.walk(ast.parse(p.read_text())) if isinstance(n, ast.Name)} | {n.name for n in ast.walk(ast.parse(p.read_text())) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
            for n in names:
                self.assertNotRegex(n.lower(), r"^(apply|send_?mail|send_?email|send_?message|login|log_?in|submit_application)", "%s defines or uses %s" % (p.name, n))

    def test_T09_only_memory_py_replaces_or_locks_the_notes_file(self):
        for p in project_sources():
            if p.name in ("memory.py", "common.py"):
                continue
            src = p.read_text()
            self.assertNotIn("os.replace", src, p.name)
            self.assertNotIn("flock", src, p.name)
            for line in src.splitlines():
                if re.search(r"notes\.json", line) and re.search(r"write_(bytes|text)|open\(|atomic_write", line):
                    self.fail("%s writes the notes file directly: %s" % (p.name, line.strip()))

    def test_T09_workers_reach_notes_only_through_the_store(self):
        src = (ROOT / "worker.py").read_text()
        self.assertIn("NotesStore", src)
        self.assertNotRegex(src, r"json\.dump[s]?\([^)]*notes")


class T10RetryBounds(unittest.TestCase):
    def run_fetch(self, items, url=GL + "/1", allowance=None, cap=10_000):
        t = RouteTransport({url: items})
        a = allowance or Allowance.for_worker(B, "gitlab")
        sleeps = []
        r = do_fetch(url, ROWS, a, cap, t, B, sleeps.append)
        return r, t, a, sleeps

    def test_T10_404_and_other_4xx_are_never_retried(self):
        for code in (404, 410, 400, 401, 403):
            with self.subTest(code):
                r, t, a, _ = self.run_fetch([FakeResponse(code, b"")])
                self.assertEqual((len(t.calls), r.status, a.requests_made), (1, code, 1))

    def test_T10_5xx_is_retried_twice_with_the_approved_backoff_then_succeeds(self):
        r, t, a, sleeps = self.run_fetch([FakeResponse(503), FakeResponse(503), FakeResponse(200, b"{}")])
        self.assertTrue(r.ok)
        self.assertEqual((len(t.calls), r.attempts, a.requests_made, a.retries_made), (3, 3, 3, 2))
        self.assertEqual(sleeps, [2, 4])

    def test_T10_at_most_two_retries_per_url(self):
        r, t, a, _ = self.run_fetch([FakeResponse(500)])
        self.assertEqual((r.reason, len(t.calls), a.retries_made), ("http_5xx", 3, 2))

    def test_T10_timeouts_are_retried_and_429_honours_retry_after(self):
        r, t, a, sleeps = self.run_fetch([TimeoutError(), TimeoutError(), FakeResponse(200, b"{}")])
        self.assertTrue(r.ok and len(t.calls) == 3)
        r, t, a, sleeps = self.run_fetch([FakeResponse(429, b"", {"Retry-After": "5"}), FakeResponse(200, b"{}")])
        self.assertTrue(r.ok)
        self.assertEqual(sleeps, [5])

    def test_T10_a_retry_after_longer_than_the_ceiling_gives_up(self):
        r, t, a, _ = self.run_fetch([FakeResponse(429, b"", {"Retry-After": "99"})])
        self.assertEqual((r.reason, len(t.calls)), ("retry_after_too_long", 1))

    def test_T10_the_per_worker_retry_pool_is_a_hard_limit(self):
        a = Allowance.for_worker(B, "gitlab")
        a.retries_left = 1
        r, t, a, _ = self.run_fetch([FakeResponse(503)], allowance=a)
        self.assertEqual((r.reason, len(t.calls), a.retries_left), ("retry_pool_exhausted", 2, 0))

    def test_T10_a_pause_precedes_every_request_after_the_first(self):
        t = RouteTransport({GL + "/1": [FakeResponse(200, b"{}")], GL + "/2": [FakeResponse(200, b"{}")]})
        a, sleeps = Allowance.for_worker(B, "gitlab"), []
        do_fetch(GL + "/1", ROWS, a, 100, t, B, sleeps.append)
        self.assertEqual(sleeps, [])
        do_fetch(GL + "/2", ROWS, a, 100, t, B, sleeps.append)
        self.assertEqual(sleeps, [1])

    def test_T10_the_retry_numbers_come_from_the_approved_budgets_file(self):
        self.assertEqual((B["retry"]["max_retries_per_url"], B["retry"]["backoff_seconds"], B["retry"]["stale_write_retries_per_note"]), (2, [2, 4], 10))


class T11BudgetEnforcement(unittest.TestCase):
    def test_T11_each_attempt_is_logged_before_it_is_made_and_charged(self):
        log = make_tmp() / "requests.gitlab.jsonl"
        a = Allowance.for_worker(B, "gitlab", log)
        seen = []

        class Spy:
            def get(self, url, timeout):
                seen.append((len(read_lines(log)), a.requests_made))
                return FakeResponse(200, b"{}")

        do_fetch(GL + "/1", ROWS, a, 100, Spy(), B, no_sleep)
        self.assertEqual(seen, [(1, 1)])  # the log line and the charge both existed before the transport was called
        self.assertNotIn("?", read_lines(log)[0]["url"])

    def test_T11_requests_stop_at_the_allowance_and_the_transport_is_not_called(self):
        a = Allowance.for_worker(B, "gitlab")
        a.requests_left = 2
        t = RouteTransport({GL + "/%d" % i: [FakeResponse(200, b"{}")] for i in (1, 2, 3)})
        for i in (1, 2):
            self.assertTrue(do_fetch(GL + "/%d" % i, ROWS, a, 100, t, B, no_sleep).ok)
        r = do_fetch(GL + "/3", ROWS, a, 100, t, B, no_sleep)
        self.assertEqual((r.reason, len(t.calls)), ("budget", 2))

    def test_T11_byte_allowance_is_charged_as_bytes_arrive(self):
        a = Allowance.for_worker(B, "gitlab")
        a.bytes_left = 1000
        r = do_fetch(GL + "/1", ROWS, a, 10_000_000, RouteTransport({GL + "/1": [FakeResponse(200, b"x" * 5000)]}), B, no_sleep)
        self.assertEqual(r.reason, "budget_bytes")
        self.assertIsNone(r.body)

    def test_T11_each_worker_has_its_own_fixed_allowance_and_the_total_is_their_sum(self):
        g, p = Allowance.for_worker(B, "gitlab"), Allowance.for_worker(B, "palantir")
        self.assertIsNot(g, p)
        self.assertEqual((g.requests_left, p.requests_left), (30, 30))
        self.assertEqual(g.requests_left + p.requests_left, B["request_allowance_total"])
        self.assertEqual((g.bytes_left, p.bytes_left), (12 * 1024 * 1024, 40 * 1024 * 1024))
        g.requests_left -= 5
        self.assertEqual(p.requests_left, 30)  # no shared counter

    def test_T11_the_orchestrator_detects_a_worker_that_exceeded_its_allowance(self):
        run = make_tmp()
        for w, n in (("gitlab", 31), ("palantir", 3)):
            (run / ("requests.%s.jsonl" % w)).write_text("".join(json.dumps({"i": i}) + "\n" for i in range(n)))
        from survival import reconcile_requests
        rq = reconcile_requests(run, B)
        self.assertFalse(rq["ok"])
        self.assertTrue(any("gitlab made 31" in f for f in rq["failures"]))

    def test_T11_a_worker_state_that_disagrees_with_its_request_log_is_flagged(self):
        run = make_tmp()
        (run / "requests.gitlab.jsonl").write_text(json.dumps({"i": 1}) + "\n")
        (run / "worker_state.gitlab.json").write_text(json.dumps({"requests_made": 5, "state": "DONE"}))
        from survival import reconcile_requests
        self.assertFalse(reconcile_requests(run, B)["ok"])

    def test_T11_the_golden_run_reconciles_and_stayed_inside_the_approved_total(self):
        rq = support.golden_run()["result"]["requests"]
        self.assertTrue(rq["ok"], rq)
        self.assertLessEqual(rq["total"], 60)

    def test_T11_the_orchestrator_terminates_a_worker_that_outlives_the_wall_clock(self):
        b = json.loads((ROOT / "budgets.json").read_text())
        b["wall_clock_seconds"] = 4
        bp = make_tmp() / "budgets.json"
        bp.write_text(json.dumps(b))
        run = make_tmp() / "run"
        run.mkdir()
        from common import RUN_REAL
        from memory import NotesStore
        NotesStore(run / "notes.json", RUN_REAL, "x").initialise()
        ids = {w: support.snapshot_ids(w) for w in ("gitlab", "palantir")}
        killed = orchestrator.run_workers(run, "x", support.HangTransport(), ids, {"gitlab": [], "palantir": []}, b, str(bp), no_sleep)
        self.assertEqual(sorted(killed), ["gitlab", "palantir"])


class T12ResponseCaps(unittest.TestCase):
    def test_T12_the_approved_caps_and_the_observed_palantir_list(self):
        caps = B["response_caps_bytes"]
        self.assertEqual(caps, {"palantir_list": 12 * 1024 * 1024, "gitlab_list": 1024 * 1024, "detail": 256 * 1024})
        palantir_file = (ROOT / "data/raw/02.json").stat().st_size
        self.assertEqual(palantir_file, 5931064)
        self.assertLess(palantir_file, caps["palantir_list"])
        self.assertGreater(palantir_file, 2 * 1000 * 1000, "v1.0's 2 MB cap would have refused this list")

    def test_T12_a_palantir_sized_list_passes_and_cap_plus_one_is_aborted(self):
        a = Allowance.for_worker(B, "palantir")
        big = (ROOT / "data/raw/02.json").read_bytes()
        cap = B["response_caps_bytes"]["palantir_list"]
        r = do_fetch(LV + "?mode=json", ROWS, a, cap, RouteTransport({LV + "?mode=json": [FakeResponse(200, big)]}), B, no_sleep)
        self.assertTrue(r.ok)
        self.assertEqual(len(r.body), len(big))
        for size, ok in ((cap, True), (cap + 1, False)):
            a = Allowance.for_worker(B, "palantir")
            r = do_fetch(LV + "?mode=json", ROWS, a, cap, RouteTransport({LV + "?mode=json": [FakeResponse(200, b"x" * size)]}), B, no_sleep)
            self.assertEqual(r.ok, ok, size)
            if not ok:
                self.assertEqual(r.reason, "oversize")
                self.assertIsNone(r.body)

    def test_T12_the_gitlab_list_cap_refuses_the_palantir_sized_body(self):
        a = Allowance.for_worker(B, "gitlab")
        r = do_fetch(GL, ROWS, a, B["response_caps_bytes"]["gitlab_list"], RouteTransport({GL: [FakeResponse(200, b"x" * (2 * 1024 * 1024))]}), B, no_sleep)
        self.assertEqual(r.reason, "oversize")

    def test_T12_a_declared_content_length_over_the_cap_is_refused_without_reading(self):
        t = RouteTransport({GL + "/1": [FakeResponse(200, b"x" * 10, {"Content-Length": "999999999"})]})
        a = Allowance.for_worker(B, "gitlab")
        r = do_fetch(GL + "/1", ROWS, a, B["response_caps_bytes"]["detail"], t, B, no_sleep)
        self.assertEqual((r.reason, r.bytes_read, a.bytes_read), ("oversize", 0, 0))

    def test_T12_an_oversize_list_is_incomplete_and_invalid_never_zero_jobs(self):
        import listcheck
        res = FetchResult(url=GL, status=200, body=None, headers={}, reason="oversize")
        out = listcheck.check_list("gitlab", res, 252, B)
        self.assertFalse(out["valid"])
        self.assertFalse(out["complete"])
        self.assertIn("oversize", out["reasons"])


if __name__ == "__main__":
    unittest.main()
