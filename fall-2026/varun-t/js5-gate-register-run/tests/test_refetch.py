"""Request-budget and allow-list tests. A fake transport is used; no network is touched."""
import json
import unittest

from fixtures import World, agent, gate, rec
from fetch import Refused, build_url, rows_from_budgets, validate_url
from common import load_budgets

UUID = "00000000-0000-4000-8000-0000000000%02d"


class Resp:
    def __init__(self, status, body=b""):
        self.status, self.headers, self._b = status, {}, body

    def read(self, n):
        b, self._b = self._b, b""
        return b

    def close(self):
        pass


class Fake:
    def __init__(self, answer):
        self.urls, self.answer = [], answer

    def get(self, url, timeout):
        self.urls.append(url)
        return self.answer(url)


def raw(url, city="New York, NY"):
    return json.dumps({"id": url.rsplit("/", 1)[1], "text": "Frontend Engineer", "hostedUrl": "https://example.invalid/x", "workplaceType": "hybrid",
                       "categories": {"location": city, "commitment": "Full-time"}, "descriptionPlain": "An invented job.",
                       "lists": [{"text": "What We Require", "content": "<li>2+ years of frontend software engineering experience.</li>"}], "additionalPlain": ""}).encode()


def world(n):
    return World({"P%02d" % i: rec(UUID % i) for i in range(1, n + 1)})


class Refetch(unittest.TestCase):
    def go(self, n, answer):
        w, t = world(n), Fake(answer)
        notes, dec = agent.refetch(w.root, "R1", "R2", t, sleeper=lambda s: None)
        made = json.loads((w.root / "runs/R2/refetch.json").read_text())["requests_made"]
        self.assertEqual(made, len(t.urls))
        self.assertLessEqual(made, 5)
        w.tmp.cleanup()
        return t, notes, dec

    def test_01_seven_candidates_five_requests(self):
        t, notes, _ = self.go(7, lambda u: Resp(200, raw(u)))
        self.assertEqual((len(t.urls), len(notes)), (5, 5))

    def test_02_retries_count_toward_five(self):
        t, notes, _ = self.go(5, lambda u: Resp(503))
        self.assertEqual(len(t.urls), 5)
        self.assertTrue(all(agent.liveness({"http_status": None, "in_board_list": None}) == "Liveness unknown" for _ in notes))
        self.assertIn("budget", [n["reason"] for n in notes])

    def test_03_not_found_is_deferred_not_skipped(self):
        _, _, dec = self.go(1, lambda u: Resp(404))
        self.assertEqual((dec["P01"]["decision"], dec["P01"]["reasons"][0]["code"]), ("DEFER", "ONE_SIGNAL"))

    def test_04_changed_posting_is_reported_and_rescreened(self):
        _, notes, dec = self.go(1, lambda u: Resp(200, raw(u, "Paris, France")))
        self.assertIn("location", notes[0]["changed_fields"])
        self.assertEqual(dec["P01"]["decision"], "SKIP")

    def test_05_wrong_posting_is_not_accepted(self):
        _, notes, _ = self.go(1, lambda u: Resp(200, raw("x/" + UUID % 99)))
        self.assertEqual(notes[0]["reason"], "wrong_posting_returned")

    def test_06_stripe_is_never_requested(self):
        w, t = World({"P01": rec("123", company="Stripe")}), Fake(lambda u: Resp(200))
        notes, _ = agent.refetch(w.root, "R1", "R2", t)
        self.assertEqual((t.urls, notes[0]["reason"]), ([], "not_on_allow_list"))
        w.tmp.cleanup()

    def test_07_allow_list(self):
        rows = rows_from_budgets(load_budgets())
        for bad in ["http://api.lever.co/v0/postings/palantir/" + UUID % 1, "https://api.lever.co.evil.example/v0/postings/palantir/" + UUID % 1,
                    "https://a@api.lever.co/v0/postings/palantir/" + UUID % 1, "https://api.lever.co/v0/postings/palantir/%s/apply" % (UUID % 1),
                    "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1"]:
            with self.assertRaises(Refused):
                validate_url(bad, rows)
        with self.assertRaises(Refused):
            build_url(rows, "palantir-detail", "../x")

    def test_09_raw_response_is_saved_exactly(self):
        w, t = world(1), Fake(lambda u: Resp(200, raw(u, "Austin, TX")))
        notes, _ = agent.refetch(w.root, "R1", "R2", t)
        saved = (w.root / "runs/R2/raw/P01.json").read_bytes()
        self.assertEqual(saved, raw(t.urls[0], "Austin, TX"))
        self.assertEqual(notes[0]["raw_sha256"], gate.sha256_bytes(saved))
        self.assertEqual(notes[0]["before_and_after"]["location"], ["New York, NY", "Austin, TX"])
        self.assertEqual(len((w.root / "runs/R2/requests.jsonl").read_text().splitlines()), 1)
        w.tmp.cleanup()

    def test_08_live_command_needs_a_flag(self):
        self.assertEqual(agent.main(["refetch", "--run", "X", "--new-run", "Y"]), 2)


if __name__ == "__main__":
    unittest.main()
