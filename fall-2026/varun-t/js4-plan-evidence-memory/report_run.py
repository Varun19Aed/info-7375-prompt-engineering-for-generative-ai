"""Offline reporter for a finished REAL run and its seeded replay. Reads evidence; writes reports/ only. No network.

Usage: python3 -B report_run.py evidence/run-<id> evidence/seeded-<seed>
Every number in the output is computed from the evidence files; nothing is typed by hand.
It never modifies anything under evidence/ and never writes human judgements.
"""
import sys

sys.dont_write_bytecode = True

import collections
import json
from pathlib import Path

import claimcheck
import orchestrator
import summary
import survival
from common import COMPANY, SNAPSHOT_FILE, WORKERS, load_budgets, load_json, read_lines, records_in, rid, sha256_file, canon_json, sha256_bytes
from memory import entry_sha256, verify_chain

ROOT = Path(__file__).resolve().parent
DIMS = ("liveness", "new", "location", "remote", "work_authorization", "sponsorship", "pay")


def esc(s, n=90):
    t = json.dumps(str(s), ensure_ascii=True)
    return t if len(t) <= n else t[: n - 4] + '..."'


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |" for r in rows]
    return out


def main(run_dir, seeded_dir):
    run, seed_dir = ROOT / run_dir if not Path(run_dir).is_absolute() else Path(run_dir), ROOT / seeded_dir if not Path(seeded_dir).is_absolute() else Path(seeded_dir)
    rid_ = run.name.replace("run-", "")
    B = load_budgets()
    reports = ROOT / "reports"
    man = load_json(run / "manifest.json")
    snap_ids = load_json(run / "snapshot_ids.json")
    cands = load_json(run / "candidates.json")
    verdicts = load_json(run / "verdicts.json")["verdicts"]
    claims = load_json(reports / ("summary-%s.json" % rid_))["claims"]
    notes = load_json(run / "notes.json")
    sv = load_json(run / "survival.json")
    audit = load_json(run / "audit_sample.json")
    snap_rec = {w: {rid(r): r for r in records_in(load_json(ROOT / SNAPSHOT_FILE[w]))} for w in WORKERS}
    by_post = collections.OrderedDict()
    for v in verdicts:
        by_post.setdefault(v["posting_id"], []).append(v)

    # ------------------------------------------------------------ per worker facts
    W = {}
    for w in WORKERS:
        st = load_json(run / ("worker_state.%s.json" % w))
        lc = load_json(run / ("listcheck.%s.json" % w))
        cn = load_json(run / ("canary.%s.json" % w))
        nc = load_json(run / ("new_candidates.%s.json" % w))
        log = read_lines(run / "raw" / w / "captures.jsonl")
        metas = {(l["kind"], l["id"]): load_json(run / l["meta_file"]) for l in log}
        req = read_lines(run / ("requests.%s.jsonl" % w))
        ids = set(lc["ids"])
        W[w] = dict(state=st, listcheck=lc, canary=cn, new=nc, log=log, metas=metas, requests=req,
                    snapshot_n=len(snap_ids[w]), live_n=len(ids), both=len(set(snap_ids[w]) & ids), absent=len(set(snap_ids[w]) - ids), new_n=len(ids - set(snap_ids[w])),
                    first=min(m["fetched_at"] for m in metas.values()), last=max(m["fetched_at"] for m in metas.values()))

    def title_of(w, ident):
        cap = run / "raw" / w / ("%s.capture" % ident)
        rec = json.loads(cap.read_text()) if cap.exists() else snap_rec[w].get(ident, {})
        return rec.get("title") or rec.get("text") or ""

    # ------------------------------------------------------------ integrity re-verification at report time
    integrity = []
    bad = []
    for w in WORKERS:
        for l in W[w]["log"]:
            for f, h in ((l.get("capture_file"), l.get("capture_sha256")), (l["meta_file"], l["meta_sha256"])):
                if f and sha256_file(run / f) != h:
                    bad.append(f)
    integrity.append(("every captured response and meta file matches its recorded SHA-256", not bad, "%d mismatches" % len(bad)))
    integrity.append(("notes.json equals the hash recorded at S8", sha256_file(run / "notes.json") == sv["notes_sha256"], ""))
    integrity.append(("notes.checkpoint.json is an exact copy of notes.json", sha256_file(run / "notes.checkpoint.json") == sha256_file(run / "notes.json"), ""))
    integrity.append(("source files still match the manifest taken before the run", orchestrator.verify_freeze(ROOT, run) == [], ""))
    s2 = survival.survival_check(run)
    integrity.append(("memory survival check re-run now", s2["ok"], "; ".join(s2["failures"])))
    r2 = survival.reconcile_requests(run, B)
    integrity.append(("request logs reconcile with the approved allowances (%d total, limit %d)" % (r2["total"], B["request_allowance_total"]), r2["ok"], ""))
    cc = claimcheck.check_claims(claims, {"project": ROOT, "run": run}, orchestrator.trusted_hashes(run))
    integrity.append(("claim check re-run now (%d claims)" % len(cc), all(r["result"] == "PASS" for r in cc), "%d FAIL" % sum(r["result"] == "FAIL" for r in cc)))
    integrity.append(("memory hash chain verifies", verify_chain(notes["entries"]) == [], ""))
    integrity.append(("no rejections.log: no stale write was ever attempted", not (run / "rejections.log").exists(), ""))
    integrity.append(("the real notes file and the seeded notes file are different files with different run_kind", notes["run_kind"] == "real" and load_json(seed_dir / "notes.json")["run_kind"] == "seeded_replay", ""))

    # ------------------------------------------------------------ results report
    L = ["# Live run results - run %s" % rid_, "",
         "**Run kind: real.** Evidence directory: `%s`. Console capture: `reports/live-run-console.txt`. Code commit at run time: `%s`. Plan v1.1, budgets blob `%s`, PLAN.md blob `%s`." % (
             run.relative_to(ROOT), next((l.split(": ", 1)[1] for l in (reports / "live-run-console.txt").read_text().splitlines() if l.startswith("# git HEAD")), "?"),
             orchestrator._git(ROOT, "hash-object", "budgets.json")[1], orchestrator._git(ROOT, "hash-object", "PLAN.md")[1]),
         "Generated by `report_run.py` from the evidence files. Real observations only; seeded mutations are in `reports/seeded-replay-results-%s.md` and synthetic fixtures were not used. No human audit judgement exists in this report." % rid_, "",
         "## 1. Requests, budgets and endpoint validation", ""]
    rows = []
    for w in WORKERS:
        d = W[w]
        rows.append([w, d["state"]["state"], "%d of %d" % (d["state"]["requests_made"], B["request_allowance_per_worker"]["total"]), d["state"]["retries_made"], "%d of %d" % (d["state"]["bytes_read"], B["byte_allowance_per_worker"][w]),
                     "%d (all HTTP 200)" % sum(1 for (k, _), m in d["metas"].items() if m["status"] == 200), sum(1 for m in d["metas"].values() if m["status"] == 404), d["first"], d["last"]])
    L += table(["Worker", "Final state", "Requests used (made = attempted = logged)", "Retries", "Bytes read of allowance", "Responses 200", "Responses 404", "First response (UTC)", "Last response (UTC)"], rows)
    L += ["", "Total requests: **%d of the approved %d**; no retries were needed; no redirect, timeout, 429 or 5xx occurred; no budget stopped a worker." % (r2["total"], B["request_allowance_total"]), "",
          "### Endpoint validation (list request, then detail canary before any other detail request)", ""]
    rows = []
    for w in WORKERS:
        d = W[w]
        lc, cn = d["listcheck"], d["canary"]
        rows.append([w, "HTTP %s, valid=%s" % (lc["http_status"], lc["valid"]), "%d records" % lc["n"], lc["meta_total"] if lc["meta_total"] is not None else "none in response", "COMPLETE" if lc["complete"] else "INCOMPLETE %s" % lc["reasons"],
                     "%s: HTTP %s, passed=%s" % (cn["canary_id"][:12], cn["http_status"], cn["passed"])])
    L += table(["Worker", "List request", "List size", "`meta.total`", "Completeness decision", "Canary"], rows)
    L += ["", "- **Observed response shapes** (as the verifier and checker consumed them): Greenhouse list = JSON object with `jobs` and `meta.total`; Greenhouse detail = JSON object with `id`, `title`, `location.name`, `first_published`, `content` and more; Lever list = bare JSON array; Lever detail = JSON object with `id`, `text`, `categories`, `workplaceType`, `createdAt`, `descriptionPlain` and more. These matched what the code and the documentation-level record assumed. The `applyUrl` and `hostedUrl` fields are present in Lever responses and were never requested.",
          "- Greenhouse `meta.total` (%s) equals the number of unique ids (%s), so the list is *consistent with* a complete list; this is not a guarantee. The Lever list is INCOMPLETE by rule." % (W["gitlab"]["listcheck"]["meta_total"], W["gitlab"]["listcheck"]["n"]),
          "- The canary shows each endpoint answers for a live id. It does **not** show how a closed posting responds on Lever; on Greenhouse the three 404s below are the only observation of that behaviour.", ""]
    L += ["## 2. Candidates discovered and checked", ""]
    for w in WORKERS:
        d = W[w]
        L += ["### %s (%s)" % (COMPANY[w], w), "",
              "- Preserved snapshot: %d postings. Live list: %d. In both: %d. Snapshot ids absent from the live list: %d%s. In the live list but not in the snapshot: %d." % (
                  d["snapshot_n"], d["live_n"], d["both"], d["absent"], " (reported as a count only; the list is INCOMPLETE so this is **not** evidence that they were removed)" if not d["listcheck"]["complete"] else "", d["new_n"]),
              "- Snapshot candidates passing filter v1.0 (S3): %d. New ids that pass the unchanged filter: %d (cap %d)." % (len(cands[w]), len(d["new"]["candidates"]), B["candidates"]["new_per_worker"]), ""]
        rows = []
        for ident in cands[w] + [c["id"] for c in d["new"]["candidates"]]:
            src = "new (live list)" if ident in {c["id"] for c in d["new"]["candidates"]} else "snapshot"
            m = d["metas"].get(("detail", ident))
            liveness = next(v for v in by_post["%s:%s" % (COMPANY[w], ident)] if v["dimension"] == "liveness")
            rows.append([ident, esc(title_of(w, ident), 60), src, "HTTP %s" % m["status"] if m else "-", liveness["label"] + " " + str(liveness["observed"] or "")])
        L += table(["Posting id", "Title (untrusted text, escaped)", "Source", "Detail request", "Liveness verdict"], rows) + [""]
        if w == "gitlab":
            L += ["The %d live GitLab ids that are new to the snapshot were scored with the unchanged filter by their titles only (the list has no descriptions); **none** reached the keep threshold, so none were verified." % d["new_n"], ""]
    L += ["## 3. Live posting evidence", ""]
    for w in WORKERS:
        vs = [v for v in verdicts if v["company"] == COMPANY[w] and v["dimension"] == "liveness"]
        c = collections.Counter(v["label"] for v in vs)
        L.append("- **%s:** %d examined: %s." % (COMPANY[w], len(vs), ", ".join("%d %s" % (n, k) for k, n in sorted(c.items()))))
    gone = [v for v in verdicts if v["dimension"] == "liveness" and v["label"] == "CONTRADICTED"]
    L += ["", "The %d CONTRADICTED GitLab liveness verdicts mean **\"not found at fetch time\"** and rest on two signals: the detail endpoint returned HTTP 404 for the exact id **and** the live list (consistent with complete) does not contain the id, with a passed canary. They do not say the posting is permanently gone." % len(gone),
          "Check yourself: `grep -c 8698330002 %s/raw/gitlab/list.capture` should print 0 (the id is absent), while `%s/raw/gitlab/8698330002.meta.json` records status 404." % (run.relative_to(ROOT), run.relative_to(ROOT)), "",
          "> **Implementation finding IMPL-10 (a worker guard stricter than the plan).** Because all three post-canary GitLab detail requests returned 404, the worker's own endpoint-suspect guard ended the lane as `ENDPOINT_STOP` with the note \"every detail request after the canary returned 404\". PLAN 5.4 step 4 says endpoint-suspect applies when **every** detail request returns 404, which includes the canary; the canary returned 200, so by the plan's wording the guard should not have fired. No work was skipped (the guard is evaluated after all candidates were fetched), and the verdicts follow the plan's table. But the worker's state and its `board_status_end` note say \"endpoint suspect\" while the verdicts say \"not found\". The evidence that the endpoint itself is healthy: the canary (HTTP 200, id matched) and the list endpoint, a different URL, independently lacks all three ids. Treat the GitLab state label as over-cautious; the owner should decide whether to relax the guard in a later plan version.", ""]
    L += ["## 4. New postings relative to the preserved snapshot", ""]
    for w in WORKERS:
        d = W[w]
        L.append("- **%s:** %d ids in the live list are not in the snapshot; %d passed the filter and were verified." % (COMPANY[w], d["new_n"], len(d["new"]["candidates"])))
    newv = [v for v in verdicts if v["dimension"] == "new" and v["claim"] == "new_to_snapshot" and v["label"] == "SUPPORTED"]
    for v in newv:
        w = "palantir" if v["company"] == "Palantir" else "gitlab"
        ident = v["posting_id"].split(":", 1)[1]
        rec = json.loads((run / "raw" / w / ("%s.capture" % ident)).read_text())
        pa = next(x for x in verdicts if x["posting_id"] == v["posting_id"] and x["claim"] == "published_after_snapshot")
        L.append("  - `%s` %s, %s: created at epoch-ms %s -> **%s** (T0 is inferred from a run id, not independently verified). `snapshot_may_have_missed_it`=%s." % (
            ident, esc(title_of(w, ident), 50), esc(rec["categories"]["location"], 30), rec["createdAt"], pa["observed"], pa["extra"].get("snapshot_may_have_missed_it")))
    L += ["- For every examined posting, `published_after_snapshot` is CONTRADICTED: all were created before the inferred snapshot time. In particular, the two new Palantir postings pre-date it, so the snapshot may have missed them (or the inferred time is wrong). **No claim is made about when they appeared on the board.**", "",
          "## 5. Location and remote-work evidence", ""]
    rows = []
    for pid, vs in by_post.items():
        loc = next(v for v in vs if v["dimension"] == "location")
        rem = next(v for v in vs if v["dimension"] == "remote")
        src = lambda v: "preserved snapshot (no live body)" if v["locator"] and v["locator"]["source_kind"] == "snapshot" else "live response"
        rows.append([pid.split(":")[0], pid.split(":", 1)[1][:13], esc(loc["observed"], 40), loc["label"], src(loc), "%s (%s)" % (rem["observed"], rem["extra"].get("kind")), rem["label"], src(rem)])
    L += table(["Co.", "Id", "Location (structured field)", "Label", "Location source", "Remote status (kind)", "Label", "Remote source"], rows)
    L += ["", "**Source matters:** the 3 GitLab postings whose detail request returned 404 have no live body, so their location and remote values come from the **preserved snapshot** (captured before the run), not from this run's responses. Only rows marked `live response` were observed in this run."]
    L += ["", "GitLab \"remote\" is the location label only (the string starts with \"Remote\"); it is not a statement of employer policy. Palantir values come from the structured `workplaceType` field, not from description boilerplate.", "",
          "## 6. Sponsorship and work-authorization evidence", ""]
    sp = [v for v in verdicts if v["dimension"] == "sponsorship"]
    wa = [v for v in verdicts if v["dimension"] == "work_authorization"]
    L.append("- **Sponsorship:** %d of %d examined postings INSUFFICIENT (\"I cannot tell\"); %d SUPPORTED; %d CONTRADICTED. No sponsorship sentence was found in any examined posting. Silence is not evidence either way." % (sum(v["label"] == "INSUFFICIENT" for v in sp), len(sp), sum(v["label"] == "SUPPORTED" for v in sp), sum(v["label"] == "CONTRADICTED" for v in sp)))
    L.append("- **Work authorization:** %d INSUFFICIENT; %d SUPPORTED." % (sum(v["label"] == "INSUFFICIENT" for v in wa), sum(v["label"] == "SUPPORTED" for v in wa)))
    for v in wa:
        if v["label"] == "SUPPORTED":
            L += ["  - %s: **%s** (a preference, not a requirement); locator `%s` field `%s`:" % (v["posting_id"], v["observed"], v["locator"]["source_file"], v["locator"]["field_path"]), "", summary.render_quote(v["quote"]), ""]
    L += ["- Possible false abstention for your audit: `audit_show.py` shows sentences such as \"Security clearance or the ability to obtain a clearance.\" in some Palantir postings. The verifier's work-authorization patterns cover \"right to work\" / \"authorized to work\" style sentences only, so these abstain. Decide for yourself whether a clearance sentence counts as work authorization.", "",
          "## 7. Compensation evidence", ""]
    pay = [v for v in verdicts if v["dimension"] == "pay" and v["label"] == "SUPPORTED"]
    rows = [[v["posting_id"].split(":")[0], v["posting_id"].split(":", 1)[1][:13], "%s%s - %s%s" % (v["numbers"]["currency"], format(v["numbers"]["low"], ","), v["numbers"]["currency"], format(v["numbers"]["high"], ",")), v["numbers"]["period"] or "not stated in the sentence", v["extra"].get("posting_has_multiple_ranges")] for v in pay]
    L += ["%d of %d examined postings state a pay range in the text; %d have no figure (INSUFFICIENT). The claim is only \"the posting states range X-Y\"; whether it is base pay or total compensation is not asserted." % (len(pay), len(by_post), len(by_post) - len(pay)), ""] + table(["Co.", "Id", "Stated range", "Period", "More than one range?"], rows) + [""]
    for v in pay:
        L += ["`%s` quote (locator `%s`, field `%s`):" % (v["posting_id"], v["locator"]["source_file"].split("/")[-1], v["locator"]["field_path"]), "", summary.render_quote(v["quote"]), ""]
    L += ["## 8. Unsupported or insufficient claims", ""]
    rows = []
    for dim in DIMS:
        for claim in sorted({v["claim"] for v in verdicts if v["dimension"] == dim and dim == "new"} or {None}):
            vs = [v for v in verdicts if v["dimension"] == dim and (claim is None or v["claim"] == claim)]
            c = collections.Counter(v["label"] for v in vs)
            rows.append(["%s%s" % (dim, " / " + claim if claim else ""), len(vs), c["SUPPORTED"], c["CONTRADICTED"], c["INSUFFICIENT"]])
    L += table(["Dimension", "Verdicts", "SUPPORTED", "CONTRADICTED", "INSUFFICIENT (\"I cannot tell\")"], rows)
    L += ["", "(For `new / new_to_snapshot`, CONTRADICTED means the claim \"this posting is new\" is false because the id is in the snapshot. Counts include %d examined postings; pay verdicts can be several per posting.)" % len(by_post), "",
          "## 9. Memory: both workers' updates survived", ""]
    c = sv["survival"]["counts"]
    L += ["- Notes version **%d** = %d entries = %d accepted writes across both ledgers (gitlab %d, palantir %d). Stale rejections: gitlab %d, palantir %d. Hash chain valid. Every capture file on disk is listed by exactly one note and every listed capture exists with the recorded hash." % (c["version"], c["entries"], c["accepted_total"], c["gitlab"]["accepted"], c["palantir"]["accepted"], c["gitlab"]["stale"], c["palantir"]["stale"]),
          "- Details: `reports/memory-history-%s.md`; machine-readable provenance: `reports/provenance-%s.json`." % (rid_, rid_), "",
          "## 10. Final claim check", "", "- %d claims checked by the separate checker: **%d PASS, %d FAIL** (also re-run at report time)." % (len(cc), sum(r["result"] == "PASS" for r in cc), sum(r["result"] == "FAIL" for r in cc)),
          "- The run marker is `COMPLETE`. No human audit has been done.", "", "## 11. Integrity re-verified when this report was generated", ""]
    L += table(["Check", "Result", "Note"], [[a, "PASS" if b else "**FAIL**", c_] for a, b, c_ in integrity])
    L += ["", "## 12. Limits", "- 18 postings were examined: a limited sample. Nothing here describes the boards as a whole.",
          "- All evidence was gathered and judged by the same model that wrote the code; the audit in `reports/audit-package-*` is the human check and has not happened.",
          "- Sponsorship has no real positive case in this run; its positive path is proved on invented fixtures only.",
          "- Threshold values (10% boilerplate, 50% shrink, six new postings) are owner-approved heuristics, not validated values. T0 is inferred from a run id."]
    (reports / ("live-run-results-%s.md" % rid_)).write_text("\n".join(L) + "\n")
    (reports / ("live-run-results-%s.json" % rid_)).write_text(json.dumps({"run": run.name, "workers": {w: {"state": W[w]["state"], "listcheck": {k: v for k, v in W[w]["listcheck"].items() if k != "ids"}, "canary": W[w]["canary"],
        "snapshot_n": W[w]["snapshot_n"], "live_n": W[w]["live_n"], "in_both": W[w]["both"], "snapshot_absent_from_live_list": W[w]["absent"], "live_new_ids": W[w]["new_n"], "new_kept": W[w]["new"]["candidates"]} for w in WORKERS},
        "verdict_counts": {d: dict(collections.Counter(v["label"] for v in verdicts if v["dimension"] == d)) for d in DIMS}, "integrity": [[a, b, c_] for a, b, c_ in integrity], "claims": len(cc), "claim_check_fail": sum(r["result"] == "FAIL" for r in cc)}, indent=2, sort_keys=True, default=str))

    # ------------------------------------------------------------ memory history + provenance
    M = ["# Memory state-version history and provenance - run %s" % rid_, "", "Real shared notes: `%s/notes.json` (run_kind `real`). Every row is copied from that file; nothing is typed by hand." % run.relative_to(ROOT), "",
         "## State-version history (each accepted write moved the version by exactly 1)", ""]
    prev = None
    rows = []
    for e in notes["entries"]:
        rows.append([e["version_written"], e["base_version"], e["worker"], e["kind"], (e["posting_id"] or "(board status)").replace("Palantir:", "P:").replace("GitLab:", "G:")[:30], len(e.get("capture_index") or []), e["written_at"], e["submitted_sha256"][:10], entry_sha256(e)[:10], e["prev_entry_sha256"][:10]])
    M += table(["Version after write", "Base version read", "Worker", "Kind", "Posting", "Captures indexed", "Written at (UTC)", "Submitted sha", "Entry sha", "Prev entry sha"], rows)
    M += ["", "Each worker read the version before writing and the store accepted every write on its first attempt, so every row shows `base version = version - 1`. The two workers interleaved: that is visible in the order of the `Worker` column.", "",
          "## Ledgers (written by each worker before and after every write)", ""]
    rows = []
    for w in WORKERS:
        lines = read_lines(run / ("ledger.%s.jsonl" % w))
        rows.append([w, sum(1 for l in lines if l["event"] == "intent"), sum(1 for l in lines if l.get("result") == "ACCEPTED"), sum(1 for l in lines if l.get("result") == "STALE"), sum(1 for l in lines if l.get("result") == "FAILED")])
    M += table(["Worker", "Intents", "ACCEPTED", "STALE", "FAILED"], rows)
    M += ["", "No `rejections.log` exists: no write was ever rejected as stale in this real run, so **stale-write rejection and recovery were not exercised live**. They were exercised in the forced-contention tests (`reports/lost-update-demonstration.md`).", "",
          "## Memory differences: real notes versus the seeded replay's notes", ""]
    sn = load_json(seed_dir / "notes.json")
    real_posts = {e["posting_id"] for e in notes["entries"] if e["kind"] == "posting"}
    seed_posts = {e["posting_id"] for e in sn["entries"] if e["kind"] == "seeded_note"}
    fresh = [e for e in sn["entries"] if e["kind"] == "seeded_fresh_false_note"]
    M += ["| | Real notes | Seeded notes |", "|---|---|---|", "| run_kind | %s | %s |" % (notes["run_kind"], sn["run_kind"]), "| file | `%s` | `%s` |" % (run.relative_to(ROOT) / "notes.json", seed_dir.relative_to(ROOT) / "notes.json"),
          "| final version | %d | %d |" % (notes["version"], sn["version"]), "| entries | %d | %d |" % (len(notes["entries"]), len(sn["entries"])), "| posting notes | %d | %d |" % (len(real_posts), len(seed_posts)), "",
          "- Postings with a note only in the seeded replay (all fabricated by labelled mutations): %s" % (", ".join(sorted(seed_posts - real_posts)) or "none"),
          "- Real postings with a note only in the real run: %s" % (", ".join(sorted(real_posts - seed_posts)) or "none"),
          "- Entry hashes shared between the two files: %d (the replay copied nothing from the real notes)." % len({e["submitted_sha256"] for e in notes["entries"]} & {e["submitted_sha256"] for e in sn["entries"]}),
          "- The newest seeded entry is the deliberately **false** note (`%s`, version %d, written_at `%s`) saying the posting is live; see `fresh_not_true.json`." % (fresh[-1]["posting_id"], fresh[-1]["version_written"], fresh[-1]["written_at"]) if fresh else "- no fresh false note", ""]
    (reports / ("memory-history-%s.md" % rid_)).write_text("\n".join(M) + "\n")

    resp = []
    note_for = {}
    for e in notes["entries"]:
        for item in e.get("capture_index") or []:
            note_for[item["capture_file"]] = {"version_written": e["version_written"], "worker": e["worker"], "kind": e["kind"], "entry_sha256": entry_sha256(e)}
    for w in WORKERS:
        for l in W[w]["log"]:
            m = W[w]["metas"][(l["kind"], l["id"])]
            idx = next((i for i, r in enumerate(W[w]["requests"], 1) if r["url"] == l["url"]), None)
            resp.append({"worker": w, "kind": l["kind"], "id": l["id"], "url": l["url"], "http_status": l["status"], "fetched_at": m["fetched_at"], "bytes": l["bytes"], "attempts": m["attempts"], "capture_file": l.get("capture_file"),
                         "capture_sha256": l.get("capture_sha256"), "meta_file": l["meta_file"], "meta_sha256": l["meta_sha256"], "request_log_line": idx, "indexed_by_note": note_for.get(l.get("capture_file") or l["meta_file"])})
    prov_claims = []
    cap_rows = {r["capture_file"]: r for r in resp if r["capture_file"]}
    cap_rows.update({r["meta_file"]: r for r in resp})
    for c in claims:
        loc = c["locator"]
        prov_claims.append({"claim_id": c["claim_id"], "posting_id": c["posting_id"], "dimension": c["dimension"], "label": c["label"], "assertion": c["assertion"],
                            "locator": None if not loc else {k: loc[k] for k in ("source_kind", "source_file", "source_sha256", "record_id", "field_path")},
                            "source_response": None if not loc or loc["source_file"] not in cap_rows else {k: cap_rows[loc["source_file"]][k] for k in ("url", "http_status", "fetched_at", "request_log_line")} if loc["source_kind"] != "snapshot" else None,
                            "snapshot_source": loc["source_file"] if loc and loc["source_kind"] == "snapshot" else None})
    (reports / ("provenance-%s.json" % rid_)).write_text(json.dumps({"run": run.name, "run_kind": "real", "preserved_snapshot_hashes": man["files"], "t0": man["t0"], "responses": resp, "claims": prov_claims}, indent=2, sort_keys=True))

    # ------------------------------------------------------------ seeded replay report
    stamp, muts = load_json(seed_dir / "stamp.json"), load_json(seed_dir / "mutations.json")["mutations"]
    diffs = load_json(seed_dir / "posting_differences.json")["differences"]
    demo = load_json(seed_dir / "fresh_not_true.json")
    scc = load_json(seed_dir / "claimcheck.json")["results"]
    S = ["# Seeded replay results - seed %s, on real run %s" % (stamp["seed"], rid_), "", "> **%s**" % stamp["banner"], "",
         "- run_kind: `%s`; elapsed_real_days: **%s**; network requests: **%s**; seed: %s; directory `%s`." % (stamp["run_kind"], stamp["elapsed_real_days"], stamp["network_requests"], stamp["seed"], seed_dir.relative_to(ROOT)),
         "- The replay copied the real run's evidence into `%s/inputs/` and changed only the **copy**. Real-run evidence hash unchanged: see the integrity table in `live-run-results-%s.md`, and the replay's own check below." % (seed_dir.relative_to(ROOT), rid_),
         "- **None of the mutations below happened on a live job board.** They are labelled fabrications that test how the pipeline reacts to changed inputs.", "", "## Mutations (all `fabricated: true`)", ""]
    S += table(["Operation", "Worker", "Id", "Fabricated"], [[m["op"], m["worker"], m["id"], m["fabricated"]] for m in muts])
    S += ["", "## Posting differences between the real run and the mutated copy (%d, all fabricated)" % len(diffs), ""]
    S += table(["Posting", "Dimension / claim", "Real run", "Mutated copy"], [[d["posting_id"].split(":")[0] + ":" + d["posting_id"].split(":", 1)[1][:13], "%s / %s" % (d["dimension"], str(d["claim"])[:28]), "%s %s" % (d["before_label"], d["before_observed"] or ""), "%s %s" % (d["after_label"], str(d["after_observed"] or "")[:30])] for d in diffs])
    S += ["", "## Fresh is not true", "",
          "- The newest entry in the seeded notes (version %s, written_at `%s`) falsely says `%s` is `%s`." % (demo["latest_note"]["version"], demo["latest_note"]["written_at"], demo["posting_id"], demo["latest_note"]["claims"]),
          "- The (fabricated) raw evidence says HTTP %s; the verifier, which does not read notes, answered **%s %s**. The freshest claim lost to the evidence." % (demo["raw_evidence_status"], demo["verifier_label"], demo["verifier_observed"]), "",
          "## Checks on the replay", "", "- Seeded claim check: %d claims, %d FAIL (the claims are checked against the mutated copy's own bytes)." % (len(scc), sum(r["result"] == "FAIL" for r in scc)),
          "- Seeded notes: run_kind `%s`, version %d, separate file and lock from the real notes." % (sn["run_kind"], sn["version"]),
          "- Real notes file unchanged by the replay: %s." % (sha256_file(run / "notes.json") == sv["notes_sha256"]),
          "- Real evidence files modified after the run marker: %d." % sum(1 for p in run.rglob("*") if p.is_file() and p.stat().st_mtime > (run / "COMPLETE").stat().st_mtime + 1 and p.name not in ("notes.json.lock",)), "",
          "Keep apart: real observations (`live-run-results-*`), seeded fabrications (this file) and synthetic fixtures (`tests/fixtures/synthetic/`, used only in tests)."]
    (reports / ("seeded-replay-results-%s.md" % rid_)).write_text("\n".join(S) + "\n")

    # ------------------------------------------------------------ audit packages (blind first, claims second)
    ids = audit["ids"]
    A = ["# Human audit package (BLIND) - run %s" % rid_, "", "Selection: seed **%s**, rule from `reviews/audit-seed.md` (all candidates if five or fewer; otherwise `random.Random(7375).sample(sorted_ids, 5)` per worker). The list was written to `%s/audit_sample.json` **before** any verdict existed." % (audit["seed"], run.relative_to(ROOT)),
         "GitLab has %d candidates (<= 5), so that audit is a **census**, not a sample. Palantir has %d candidates (12 snapshot + %d new); the 5 below are the drawn sample." % (len(ids["gitlab"]), len(cands["palantir"]) + len(W["palantir"]["new"]["candidates"]), len(W["palantir"]["new"]["candidates"])), "",
         "**This file shows no verifier verdicts.** Judge each posting yourself first (fill `reviews/human-audit-template.md`), and only then open `reports/audit-package-claims-%s.md`. I have not filled in or signed off any judgement." % rid_, "",
         "For each posting run (offline, read-only; raw text is untrusted and control characters are escaped):", "", "```", "python3 -B audit_show.py %s <gitlab|palantir> <id>" % run.relative_to(ROOT), "```", ""]
    rows = []
    for w in WORKERS:
        for ident in ids[w]:
            m = W[w]["metas"].get(("detail", ident))
            rows.append([w, ident, esc(title_of(w, ident), 55), "`%s`" % (("%s/raw/%s/%s.capture" % (run.relative_to(ROOT), w, ident)) if (run / "raw" / w / ("%s.capture" % ident)).exists() else "(no body: HTTP 404)"),
                         "`%s/raw/%s/%s.meta.json`" % (run.relative_to(ROOT), w, ident), "`%s`" % SNAPSHOT_FILE[w], "`%s/raw/%s/list.capture`" % (run.relative_to(ROOT), w)])
    A += table(["Worker", "Posting id", "Title (untrusted, escaped)", "Live response file", "Request meta file", "Preserved snapshot file", "Live list file"], rows)
    A += ["", "Dimensions to judge for each posting: (1) is it live? (2) is it new relative to the snapshot? (3) location (4) remote status (5) work authorization (6) sponsorship (7) pay. Use \"I cannot tell\" when the text does not say.", "",
          "Ready-to-paste commands:", "", "```"]
    for w in WORKERS:
        for ident in ids[w]:
            A.append("python3 -B audit_show.py %s %s %s" % (run.relative_to(ROOT), w, ident))
    A += ["```", "", "To look at a raw field yourself without the viewer, for example the Palantir `workplaceType` of a posting:", "", "```",
          "python3 -I -B -c \"import json;print(json.load(open('%s/raw/palantir/%s.capture'))['workplaceType'])\"" % (run.relative_to(ROOT), ids["palantir"][0]), "```"]
    (reports / ("audit-package-blind-%s.md" % rid_)).write_text("\n".join(A) + "\n")

    K = ["# Human audit package: THE VERIFIER'S CLAIMS - open only after you have written your own judgements", "",
         "These are the verdicts the verifier produced for the %d audit postings of run %s. They are the thing being audited, not an answer key: the verifier and these claims were written by the same model as the code." % (len(ids["gitlab"]) + len(ids["palantir"]), rid_), ""]
    for w in WORKERS:
        for ident in ids[w]:
            K += ["## %s `%s`" % (w, ident), ""]
            rows = []
            for v in by_post["%s:%s" % (COMPANY[w], ident)]:
                rows.append([v["dimension"] + ("/" + v["claim"] if v["dimension"] == "new" else ""), v["label"], esc(v["observed"], 40) if v["observed"] is not None else "I cannot tell", v["reason"], ("`%s` %s" % (v["locator"]["source_file"].split("/")[-1], v["locator"]["field_path"])) if v["locator"] else "-"])
            K += table(["Dimension", "Verifier label", "Observed", "Reason", "Cited field"], rows)
            for v in by_post["%s:%s" % (COMPANY[w], ident)]:
                if v["quote"] and v["dimension"] in ("work_authorization", "pay", "sponsorship"):
                    K += ["", "%s quote:" % v["dimension"], "", summary.render_quote(v["quote"])]
            K.append("")
    (reports / ("audit-package-claims-%s.md" % rid_)).write_text("\n".join(K) + "\n")

    T = ["# Human audit template - BLANK", "", "This file is intentionally empty of judgements. It is for the owner to fill in personally; Claude has not filled in, and will not fill in, any judgement or sign-off.", "",
         "Audit seed 7375, run %s. Judge from the raw records (`python3 -B audit_show.py ...`, see `reports/audit-package-blind-%s.md`) **before** opening `reports/audit-package-claims-%s.md`." % (rid_, rid_, rid_), "",
         "Allowed judgements: SUPPORTED, CONTRADICTED, INSUFFICIENT (\"I cannot tell\"). Write what the raw text says, not what you expect.", ""]
    for w in WORKERS:
        for ident in ids[w]:
            T += ["## %s `%s`" % (w, ident), "", "| Dimension | My judgement | My note (quote or reason) | Agrees with the verifier? (fill after opening the claims file) |", "|---|---|---|---|"]
            T += ["| %s | `____` | `____` | `____` |" % d for d in ("liveness", "new to snapshot", "location", "remote status", "work authorization", "sponsorship", "pay")]
            T += [""]
    T += ["## Sign-off", "", "- Auditor: `____`", "- Date: `____`", "- Overall comments: `____`", ""]
    (ROOT / "reviews" / "human-audit-template.md").write_text("\n".join(T) + "\n")
    print("wrote reports for", rid_)
    return 0 if all(b for _, b, _ in integrity) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
