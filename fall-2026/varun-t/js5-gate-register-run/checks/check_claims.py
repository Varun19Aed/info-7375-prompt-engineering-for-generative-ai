"""Opens the record behind each claim in CLAIM_GRAPH.md and tests what it SAYS. check_links.py only tests that files exist.

  python3 -B checks/check_claims.py

Written by Claude. It tests the claim as worded, not whether the record itself is true. C7, C11, C12 and C14 read saved output;
the rest are worked out from the records.
"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
text = lambda f: (ROOT / f).read_text(encoding="utf-8")
load = lambda f: json.loads(text(f))
sha = lambda f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
canon = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

p, d1, d2 = load("runs/live-2/proposal.json"), load("decisions/DEC-1.json"), load("decisions/DEC-2.json")
short = text("runs/live-2/released/shortlist.md")
frozen = load("runs/eval-1/decisions_frozen.json")
with open(ROOT / "evaluation/human_labels.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
label = {r[next(k for k in r if k in ("ref", "id", "posting", "posting_ref"))]: next(v for v in r.values() if v in ("KEEP", "SKIP")) for r in rows}
kept = [x for x in p["postings"] if x["decision"] == "KEEP"]
log = [json.loads(x) for x in text("gate_log.jsonl").splitlines()]
released = [x for x in log if x["event"] == "RELEASED"]
checks = []


def claim(n, what, ok):
    checks.append(bool(ok))
    print("%-4s %-9s %s" % (n, "supported" if ok else "NOT SHOWN", what))


claim("C1", "DEC-2 approves PROP-2 with its recomputed fingerprint", (d2["decision"], d2["proposal_id"], d2["proposal_fingerprint"]) == ("APPROVE", p["proposal_id"], canon(p)))
claim("C2", "every warning, requirement and limitation in PROP-2 is in the released file",
      all(c["text"] in short for x in kept for c in x["cautions"]) and all(r[2:] in short for x in kept for r in x["requirements"]) and all(t in short for t in p["limitations"]))
claim("C3", "one release in the log, its hash is the file's, and the second attempt was refused",
      len(released) == 1 and released[0]["sha256"] == sha("runs/live-2/released/shortlist.md") and "ALREADY_USED" in text("results/live2_second_attempt.txt"))
skips = sum(v["decision"] == "SKIP" for v in frozen.values())
claim("C4", "%d of %d skipped, %.2f%%" % (skips, len(frozen), 100 * skips / len(frozen)), (skips, len(frozen)) == (9, 14))
claim("C5", "labels of the shortlisted postings: %s" % ", ".join("%s %s" % (x["ref"], label[x["ref"]]) for x in kept), all(label[x["ref"]] != "SKIP" for x in kept))
raw = {x["ref"]: load("runs/live-1/postings/%s.json" % x["ref"]) for x in kept}
claim("C6", "each answered 200, at %s" % ", ".join(r["fetched_at"] for r in raw.values()), all(r["http_status"] == 200 and r["fetched_at"].startswith("2026-12-13T23:56") for r in raw.values()))
owner = [text("demo/owner_check_%s.txt" % s) for s in ("control", "stage1_record_changed", "stage2_proposal_rebuilt")]
claim("C7", "the owner's saved checks say PASS, FAIL on P09, FAIL", [o.split()[-1] for o in owner] == ["PASS", "FAIL", "FAIL"] and "MISMATCH posting P09" in owner[1])
pvr = text("demo/PREDICTION_VS_RESULT.md")
claim("C8", "both refusal codes are recorded and neither changed copy holds a release",
      "RECORD_CHANGED" in pvr and "FINGERPRINT_MISMATCH" in pvr and not [f for s in ("stage1_record_changed", "stage2_proposal_rebuilt") for f in (ROOT / "demo" / s).rglob("shortlist.md")])
claim("C9", "the recovery output records VOID", "VOID" in text("demo/recovery_output.txt"))
claim("C10", "DEC-1 says DEFER and PROP-1 was never released", d1["decision"] == "DEFER" and not (ROOT / "runs/live-1/released").exists())
claim("C11", "saved output says 38 of 38", "38 of 38 broken versions noticed" in text("results/break_the_gate_run13.txt"))
claim("C12", "saved output says 192 of 192, JS4 hid 56", "192 of 192 stated ranges found (JS4 hid 56)" in text("results/tests_run10.txt"))
logs = {f.read_text() for f in (ROOT / "runs").glob("*/requests.jsonl")}
claim("C13", "%d requests in the only distinct log" % sum(len(x.splitlines()) for x in logs), len(logs) == 1 and len(logs.pop().splitlines()) == 3)
before, after = text("results/audit_tests_on_released_code.txt"), text("results/audit_tests_on_corrected_code.txt")
failed = {f for f in re.findall(r"^FAIL: test_f(\d+)_", before, re.M)}
claim("C14", "findings with tests failing before: %s; all pass after" % ", ".join(sorted(failed, key=int)), failed == set("1 2 3 4 5 9 14".split()) and "\nOK" in after)
hashes = p["scope"]["hashes"]
claim("C15", "as_released/ equals the %d hashes approved in PROP-2" % len(hashes), all(sha("as_released/" + ("evaluation/human_labels.csv" if k == "owner_labels" else k)) == v for k, v in hashes.items()))
print("%d of %d claims supported by the content of their records" % (sum(checks), len(checks)))
sys.exit(not all(checks))
