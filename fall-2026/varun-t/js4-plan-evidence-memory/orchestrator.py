"""Orchestrator: steps S0-S3, S8-S12 and the CLI (PLAN sections 2-4, 6.3, 9).

Nothing in this file runs by itself. The real run needs an explicit `run --execute-live` command, which
the owner has NOT yet authorised (see README_JS4.md). Tests drive run_pipeline() with a scripted transport.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import io
import json
import multiprocessing
import os
import random
import re
import shutil
import subprocess
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

import claimcheck
import engine
import seeded
import summary
import survival
import verifier
import worker
from common import (COMPANY, RUN_REAL, ROOT, WORKERS, SNAPSHOT_FILE, Clock, load_budgets, load_json, paths_for, pretty_json, read_lines,
                    records_in, rid, sentences, sha256_bytes, sha256_file, text_fields, write_json_new)
from fetch import RealTransport, TEMPLATES, rows_from_budgets
from memory import NotesStore, looks_cloud_synced, lock_probe

PLAN_VERSION = "1.1"
PROTECTED = ("data", "engine.py", "FILTER.md", "test_engine.py")
MANIFEST_FILES = ("data/raw/00.json", "data/raw/01.json", "data/raw/02.json", "data/js2_summary.json", "engine.py", "FILTER.md")


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__("%s: %s" % (code, message))
        self.code, self.message = code, message


# ---------------------------------------------------------------- S0 preflight
def _git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def parse_approval(text):
    def grab(pattern):
        m = re.search(pattern, text, re.M)
        return m.group(1) if m else None
    return {"plan_version": grab(r"^Plan version:\s*(\S+)"), "plan_blob": grab(r"^PLAN\.md blob:\s*([0-9a-f]{40})\s*$"),
            "budgets_blob": grab(r"^budgets\.json blob:\s*([0-9a-f]{40})\s*$")}


def preflight(repo_root, evidence_parent, budgets_path=None, probe=True):
    """S0 gate. Returns a list of (code, message) failures; empty means the gate is open."""
    repo, fails = Path(repo_root), []
    budgets_path = Path(budgets_path or repo / "budgets.json")

    def fail(code, msg):
        fails.append((code, msg))

    ap = repo / "reviews" / "approval.md"
    if not ap.exists():
        fail("STOP-APPROVAL", "reviews/approval.md does not exist")
    else:
        rec = parse_approval(ap.read_text(encoding="utf-8"))
        if rec["plan_version"] != PLAN_VERSION:
            fail("STOP-APPROVAL", "approval does not name plan version %s" % PLAN_VERSION)
        for name, key, path in (("PLAN.md", "plan_blob", repo / "PLAN.md"), ("budgets.json", "budgets_blob", budgets_path)):
            if not rec[key]:
                fail("STOP-APPROVAL", "approval has no %s blob hash line" % name)
                continue
            _, working = _git(repo, "hash-object", str(path))
            _, committed = _git(repo, "rev-parse", "HEAD:" + name)
            if working != rec[key]:
                fail("STOP-APPROVAL", "%s differs from the approved blob (working %s, approved %s)" % (name, working, rec[key]))
            if committed != rec[key]:
                fail("STOP-APPROVAL", "%s in HEAD differs from the approved blob" % name)
    if budgets_path.exists() and budgets_path.stat().st_mode & 0o222:
        fail("STOP-APPROVAL", "budgets.json is writable; it must be read-only during a run")
    plan = repo / "PLAN.md"
    if plan.exists():
        status = next((l for l in plan.read_text(encoding="utf-8").splitlines() if l.startswith("**Status:**")), "")
        if status.replace("**Status:**", "").strip().upper().startswith("DRAFT"):
            fail("STOP-APPROVAL", "PLAN.md status is still a DRAFT")
    budgets = load_budgets(budgets_path) if budgets_path.exists() else None
    ev = repo / "reviews" / "endpoint-verification.md"
    if not ev.exists():
        fail("STOP-APPROVAL", "reviews/endpoint-verification.md missing")
    elif budgets:
        text = ev.read_text(encoding="utf-8")
        for row in budgets["allow_list"]:
            tmpl = TEMPLATES[row["row"]]
            if row["host"] not in text or tmpl not in text:
                fail("STOP-APPROVAL", "endpoint-verification.md has no entry for row %s" % row["row"])
    seed = repo / "reviews" / "audit-seed.md"
    if not seed.exists() or (budgets and str(budgets["audit"]["seed"]) not in seed.read_text(encoding="utf-8")):
        fail("STOP-APPROVAL", "reviews/audit-seed.md missing or does not record the budgeted seed")
    for p in (repo, Path(evidence_parent)):
        if looks_cloud_synced(p):
            fail("STOP-FS", "%s looks cloud-synced or networked; advisory locks are unreliable there" % p)
    if probe and not lock_probe(Path(evidence_parent)):
        fail("STOP-FS", "lock probe failed: a second process was able to take a held lock")
    rc, out = _git(repo, "status", "--porcelain", "--", *PROTECTED)
    if out:
        fail("STOP-HASH", "protected JS3 files are modified: %s" % out.replace("\n", "; "))
    return fails


# ---------------------------------------------------------------- S1 freeze
def compute_boilerplate(project_root, budgets):
    """Sentences that occur in at least the threshold fraction of a board's snapshot records (owner-approved 10%)."""
    frac = budgets["owner_approved_heuristic_thresholds"]["boilerplate_fraction_of_board_snapshot"]
    out = {"threshold": frac, "note": "owner-approved heuristic, not empirically validated"}
    for w in WORKERS:
        recs = records_in(load_json(Path(project_root) / SNAPSHOT_FILE[w]))
        counts = {}
        for r in recs:
            seen = set()
            for _, text in text_fields(r, w):
                seen.update(sentences(text))
            for s in seen:
                counts[s] = counts.get(s, 0) + 1
        out[w] = sorted(s for s, c in counts.items() if recs and c >= frac * len(recs))
        out[w + "_records"] = len(recs)
    return out


def freeze(project_root, run_dir, budgets):
    project_root, run_dir = Path(project_root), Path(run_dir)
    files = {}
    for rel in MANIFEST_FILES:
        p = project_root / rel
        files[rel] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    _, commit = _git(project_root, "rev-parse", "HEAD")
    m = re.search(r"\b(20\d{6}T\d{12}Z)\b", (project_root / "FILTER.md").read_text(encoding="utf-8"))
    t0 = None
    if m:
        dt = datetime.strptime(m.group(1), "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)
        t0 = {"run_id": m.group(1), "iso": dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ"), "basis": "inferred_from_run_id"}
    write_json_new(run_dir / "manifest.json", {"plan_version": PLAN_VERSION, "git_commit": commit, "files": files, "t0": t0})
    ids = {w: sorted(rid(r) for r in records_in(load_json(project_root / f))) for w, f in SNAPSHOT_FILE.items()}
    write_json_new(run_dir / "snapshot_ids.json", ids)
    write_json_new(run_dir / "boilerplate.json", compute_boilerplate(project_root, budgets))


def verify_freeze(project_root, run_dir):
    """Edge S1->S2: re-hash everything and compare with the manifest."""
    man = load_json(Path(run_dir) / "manifest.json")
    return [rel for rel, d in man["files"].items() if sha256_file(Path(project_root) / rel) != d["sha256"]]


# ---------------------------------------------------------------- S2 / S3
def score_snapshot():
    out = []
    for p in engine.load():
        s = engine.score(p)
        out.append({"id": p["id"], "company": p["company"], "score": s["score"], "keep": s["keep"], "reasons": s["reasons"], "technologies": s["technologies"]})
    return out


def run_engine_tests():
    sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.loadTestsFromName("test_engine")
    buf = io.StringIO()
    res = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
    return {"ok": res.wasSuccessful(), "run": res.testsRun, "failures": len(res.failures) + len(res.errors), "output": buf.getvalue()}


def select_candidates(scores, budgets):
    cap = budgets["candidates"]["snapshot_per_worker"]
    out = {}
    for w in WORKERS:
        kept = [s for s in scores if s["company"] == COMPANY[w] and s["keep"]]
        kept.sort(key=lambda s: (-s["score"], s["id"].split(":", 1)[1]))
        out[w] = [s["id"].split(":", 1)[1] for s in kept[:cap]]
    return out


def audit_sample(candidates_by_worker, seed, max_per_worker=5):
    """PLAN section 14: all candidates if five or fewer, else random.Random(seed).sample(sorted_ids, 5). Synthetic ids excluded."""
    out = {}
    for w, ids in candidates_by_worker.items():
        real = sorted(i for i in set(ids) if not str(i).startswith("SYNTH-"))
        out[w] = real if len(real) <= max_per_worker else sorted(random.Random(seed).sample(real, max_per_worker))
    return out


def reject_synthetic(claims):
    """STOP-SYNTHETIC: fixtures never appear in a real run's summary or report."""
    bad = [c["claim_id"] for c in claims if c.get("synthetic") or str(c["posting_id"]).split(":", 1)[-1].startswith("SYNTH-")]
    if bad:
        raise Stop("STOP-SYNTHETIC", "synthetic claims in a real run: %s" % bad[:5])


# ---------------------------------------------------------------- workers
def run_workers(run_dir, run_id, transport, snapshot_ids, candidates, budgets, budgets_path=None, sleeper=time.sleep, seed=None):
    ctx = multiprocessing.get_context("spawn")
    procs = []
    for w in WORKERS:
        spec = {"worker": w, "run_dir": str(run_dir), "run_id": run_id, "transport": transport, "snapshot_ids": snapshot_ids[w],
                "snapshot_count": len(snapshot_ids[w]), "candidates": candidates[w], "budgets_path": budgets_path, "sleeper": sleeper, "seed": seed}
        procs.append((w, ctx.Process(target=worker.run_worker, args=(spec,))))
    for _, p in procs:
        p.start()
    deadline = time.monotonic() + budgets["wall_clock_seconds"]
    killed = []
    for w, p in procs:
        p.join(max(0.0, deadline - time.monotonic()))
        if p.is_alive():  # STOP-CLOCK: the orchestrator ends the worker
            p.terminate()
            p.join(5)
            if p.is_alive():
                p.kill()
                p.join()
            killed.append(w)
    return killed


# ---------------------------------------------------------------- S8 .. S12
def trusted_hashes(run_dir):
    run_dir = Path(run_dir)
    out = {rel: d["sha256"] for rel, d in load_json(run_dir / "manifest.json")["files"].items()}
    for w in WORKERS:
        for l in read_lines(run_dir / "raw" / w / "captures.jsonl"):
            if l.get("capture_file"):
                out[l["capture_file"]] = l["capture_sha256"]
            out[l["meta_file"]] = l["meta_sha256"]
    return out


def write_marker(run_dir, status, detail=None):
    write_json_new(Path(run_dir) / ("COMPLETE" if status == "COMPLETE" else "STOPPED"), {"status": status, "detail": detail, "at": Clock().now()})


def final_report(run_dir, reports_dir, run_id, result):
    """S12. Refuses to run unless the run reached a terminal marker. An INVALID run prints no posting summary."""
    run_dir, reports_dir = Path(run_dir), Path(reports_dir)
    marker = next((run_dir / n for n in ("COMPLETE", "STOPPED") if (run_dir / n).exists()), None)
    if marker is None:
        raise Stop("STOP-HASH", "run %s has no COMPLETE or STOPPED marker; no final report" % run_id)
    status = load_json(marker)["status"]
    L = ["# JS4 final report - run %s" % run_id, "", "Plan version: %s. Run kind: real. Status: **%s**." % (PLAN_VERSION, status), ""]
    L += ["Status of the plan: owner decisions only; reviewed by AI only; no finding confirmed by the owner (see reviews/)."]
    states = {w: (load_json(run_dir / ("worker_state.%s.json" % w)) if (run_dir / ("worker_state.%s.json" % w)).exists() else None) for w in WORKERS}
    L += ["", "## Workers"]
    for w in WORKERS:
        s = states[w]
        L.append("- %s: %s" % (w, "no state file (killed or never started)" if s is None else "%s, %d requests, %d bytes%s" % (s["state"], s["requests_made"], s["bytes_read"], (", " + s["reason"]) if s.get("reason") else "")))
    for w in WORKERS:
        p = run_dir / ("listcheck.%s.json" % w)
        if p.exists():
            lc = load_json(p)
            L.append("- %s list: valid=%s, COMPLETE=%s, reasons=%s (a Palantir list is always INCOMPLETE in v1.1)" % (w, lc["valid"], lc["complete"], lc["reasons"]))
    if status == "INVALID":
        L += ["", "## MEMORY OR BUDGET INTEGRITY FAILURE", "This run is INVALID. No posting summary is printed.", ""]
        L += ["- " + f for f in (result.get("survival", {}).get("failures", []) + result.get("requests", {}).get("failures", []))]
    else:
        sv = result["survival"]
        L += ["", "## Memory survival check", "Passed. Counts: %s" % json.dumps(sv["counts"], sort_keys=True), ""]
        claims = result.get("claims", [])
        n = len({c["posting_id"] for c in claims})
        L += ["## Examined postings", "Examined %d postings (a limited sample; no statement below describes the whole board)." % n, ""]
        groups = sorted({(c["dimension"], c["claim"] if c["dimension"] == "new" else "") for c in claims})
        for dim, sub in groups:
            cs = [c for c in claims if c["dimension"] == dim and (not sub or c["claim"] == sub)]
            for label in ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT"):
                k = sum(1 for c in cs if c["label"] == label)
                L.append("- " + summary.count_sentence("count_of_examined", len(cs), k, "%s%s / %s" % (dim, (" (" + sub + ")") if sub else "", label)))
        failed = [r for r in result.get("claimcheck", []) if r["result"] == "FAIL"]
        L += ["", "## Claim check", "%d claims checked, %d FAIL." % (len(result.get("claimcheck", [])), len(failed))]
    L += ["", "## Limitations (read these)", "- The canary shows an endpoint answers for a live id; it does not show a closed posting returns 404.",
          "- Palantir lists are INCOMPLETE by default, so Palantir liveness cannot reach CONTRADICTED in a real run.",
          "- T0 (snapshot time) is inferred from a run id, not independently verified.",
          "- Boilerplate 10%, shrink 50% and six-new-postings are owner-approved heuristics, not validated values.",
          "- Sponsorship, work authorization and pay paths are exercised on real data only for abstention; positive paths are tested with synthetic fixtures.",
          "- No human audit verdicts exist in this report."]
    if result.get("seeded"):
        s = result["seeded"]
        L += ["", "## Seeded replay (FABRICATED INPUTS, elapsed_real_days: 0)", summary.SEEDED_BANNER,
              "Mutations: %d. Differences from run 1: %d (all fabricated). Run-1 evidence unchanged: %s." % (len(s["mutations"]), s["differences"], s["run1_unchanged"])]
    else:
        L += ["", "Seeded replay: not run for this report."]
    reports_dir.mkdir(parents=True, exist_ok=True)
    out = reports_dir / ("final-%s.md" % run_id)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def run_pipeline(repo_root, evidence_root, reports_root, run_id, transport, budgets_path=None, sleeper=time.sleep, skip_preflight=False, seed=None):
    """S0..S12 for a REAL run. Returns a result dict; raises Stop for gate failures before any evidence exists."""
    repo = Path(repo_root)
    budgets_path = Path(budgets_path or repo / "budgets.json")
    budgets = load_budgets(budgets_path)
    evidence_root = Path(evidence_root)
    evidence_root.mkdir(parents=True, exist_ok=True)
    if not skip_preflight:
        fails = preflight(repo, evidence_root, budgets_path)
        if fails:
            raise Stop(fails[0][0], "; ".join(m for _, m in fails))
    run_dir = evidence_root / ("run-%s" % run_id)
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Stop("STOP-HASH", "run directory %s already exists; evidence is append-only" % run_dir)
    result = {"run_dir": str(run_dir), "run_id": run_id}
    freeze(repo, run_dir, budgets)
    bad = verify_freeze(repo, run_dir)
    if bad:
        write_marker(run_dir, "STOPPED", {"STOP-HASH": bad})
        raise Stop("STOP-HASH", "changed after freeze: %s" % bad)
    scores = score_snapshot()
    again = score_snapshot()
    if json.dumps(scores, sort_keys=True) != json.dumps(again, sort_keys=True):
        write_marker(run_dir, "STOPPED", "scoring not reproducible")
        raise Stop("STOP-TESTS", "scoring is not reproducible")
    counts = {c: sum(1 for s in scores if s["company"] == c) for c in ("GitLab", "Stripe", "Palantir")}
    if counts != {"GitLab": 252, "Stripe": 776, "Palantir": 304}:
        write_marker(run_dir, "STOPPED", counts)
        raise Stop("STOP-HASH", "snapshot counts differ from 252/776/304: %s" % counts)
    t = run_engine_tests()
    if not t["ok"]:
        write_marker(run_dir, "STOPPED", t["output"])
        raise Stop("STOP-TESTS", t["output"])
    write_json_new(run_dir / "scores.json", scores)
    candidates = select_candidates(scores, budgets)
    write_json_new(run_dir / "candidates.json", candidates)
    ids = load_json(run_dir / "snapshot_ids.json")
    NotesStore(run_dir / "notes.json", RUN_REAL, run_id, budgets["memory"]["lock_timeout_seconds"]).initialise()
    killed = run_workers(run_dir, run_id, transport, ids, candidates, budgets, str(budgets_path), sleeper, seed)
    result["killed"] = killed
    # S8
    sv, rq = survival.survival_check(run_dir), survival.reconcile_requests(run_dir, budgets)
    result["survival"], result["requests"] = sv, rq
    shutil.copyfile(run_dir / "notes.json", run_dir / "notes.checkpoint.json")
    write_json_new(run_dir / "survival.json", {"survival": sv, "requests": rq, "killed": killed, "notes_sha256": sha256_file(run_dir / "notes.json")})
    if not (sv["ok"] and rq["ok"]):
        write_marker(run_dir, "INVALID", "survival or request reconciliation failed")
        final_report(run_dir, reports_root, run_id, result)
        return result
    # audit sample: drawn and written BEFORE any verdict exists, so the owner can judge raw text first (PLAN 14)
    new_ids = {w: [c["id"] for c in load_json(run_dir / ("new_candidates.%s.json" % w))["candidates"]] for w in WORKERS}
    write_json_new(run_dir / "audit_sample.json", {"seed": budgets["audit"]["seed"], "ids": audit_sample({w: candidates[w] + new_ids[w] for w in WORKERS}, budgets["audit"]["seed"]),
                                                   "note": "no human verdicts exist; the owner judges raw records before seeing verifier output"})
    # S9 .. S11
    verdicts = verifier.verify_run(run_dir, repo, RUN_REAL)
    write_json_new(run_dir / "verdicts.json", {"run_kind": RUN_REAL, "verdicts": verdicts})
    claims = summary.claims_from_verdicts(verdicts, RUN_REAL)
    try:
        reject_synthetic(claims)
    except Stop:
        write_marker(run_dir, "STOPPED", "STOP-SYNTHETIC")
        raise
    reports = Path(reports_root)
    reports.mkdir(parents=True, exist_ok=True)
    (reports / ("summary-%s.json" % run_id)).write_bytes(pretty_json({"run_kind": RUN_REAL, "claims": claims}))
    (reports / ("summary-%s.md" % run_id)).write_text(summary.render_summary(claims, RUN_REAL, "Examined postings: %d (limited sample; no statement about the whole board)." % len({c["posting_id"] for c in claims})), encoding="utf-8")
    cc = claimcheck.check_claims(claims, {"project": repo, "run": run_dir}, trusted_hashes(run_dir))
    write_json_new(run_dir / "claimcheck.json", {"results": cc})
    result.update(claims=claims, claimcheck=cc)
    write_marker(run_dir, "COMPLETE" if all(r["result"] == "PASS" for r in cc) else "STOPPED", {"claimcheck_failures": [r for r in cc if r["result"] == "FAIL"]})
    if seed is not None:
        result["seeded"] = seeded.seeded_replay(run_dir, evidence_root / ("seeded-%d" % seed), seed, repo, reports, verdicts)
    final_report(run_dir, reports_root, run_id, result)
    return result


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="JS4 job-search agent (PLAN.md v1.1). Nothing runs without an explicit command.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preflight", help="S0 gate only; no network")
    r = sub.add_parser("run", help="full real run S0-S12; contacts the allow-listed endpoints")
    r.add_argument("--run-id", default=None)
    r.add_argument("--execute-live", action="store_true", help="required: confirms the owner has authorised live endpoint use")
    r.add_argument("--seed", type=int, default=None, help="also run the seeded replay with this seed")
    s = sub.add_parser("seeded", help="SR1-SR4 on an existing run directory; no network")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--seed", type=int, required=True)
    a = ap.parse_args(argv)
    ev, rep = ROOT / "evidence", ROOT / "reports"
    if a.cmd == "preflight":
        fails = preflight(ROOT, ev)
        for code, msg in fails:
            print("%s: %s" % (code, msg))
        print("preflight: %s" % ("FAILED" if fails else "passed"))
        return 1 if fails else 0
    if a.cmd == "run":
        if not a.execute_live:
            print("Refusing to run: pass --execute-live only after the owner has approved live execution.")
            return 2
        run_id = a.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        try:
            res = run_pipeline(ROOT, ev, rep, run_id, RealTransport(), seed=a.seed)
        except Stop as exc:
            print(exc)
            return 1
        print("run directory: %s" % res["run_dir"])
        return 0
    if a.cmd == "seeded":
        run_dir = Path(a.run_dir)
        res = seeded.seeded_replay(run_dir, ev / ("seeded-%d" % a.seed), a.seed, ROOT, rep)
        print(json.dumps({k: v for k, v in res.items() if k != "claimcheck_failures"}, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
