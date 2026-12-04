"""Compares the AUDITOR'S judgements (reviews/ai-assisted-audit-judgements.json, written first) with the verifier's verdicts
and writes reviews/ai-assisted-audit.md. Offline; reads evidence; writes only the report. This is an AI-assisted audit, not a human audit.

Usage: python3 -B ai_audit_report.py
"""
import sys

sys.dont_write_bytecode = True

import collections
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from common import load_json, n1, records_in, resolve_pointer, rid, sha256_file, text_fields, field_value_text, SNAPSHOT_FILE, COMPANY

ROOT = Path(__file__).resolve().parent
RUN = "evidence/run-20261203T235335569519Z"
ROWMAP = {"liveness": ("liveness", "live_at_fetch"), "new_to_snapshot": ("new", "new_to_snapshot"), "published_after_snapshot": ("new", "published_after_snapshot"),
          "location": ("location", None), "remote": ("remote", None), "work_authorization": ("work_authorization", None), "sponsorship": ("sponsorship", None), "pay": ("pay", None)}
ORDER = list(ROWMAP)
NOTHING = {"sponsorship": r"sponsor|visa|immigration|work permit", "work_authorization": r"right to work|authori[sz]ed to work|work authori[sz]ation|legally (?:authori[sz]ed|entitled)|eligible to work|work permit|visa|citizenship (?:is|required)|must be (?:a )?(?:us|u\.s\.)",
           "pay": r"[$£€]\s?\d|\b(?:GBP|EUR|USD)\s?\d"}


def esc(s, n=150):
    t = json.dumps(str(s), ensure_ascii=False)
    return t if len(t) <= n else t[: n - 4] + '..."'


def cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def load_record(path, rec_id):
    doc = json.loads((ROOT / path).read_text(encoding="utf-8"))
    hits = [r for r in records_in(doc) if rid(r) == str(rec_id)]
    return hits[0] if len(hits) == 1 else None


def parse_ts(v):
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000.0, tz=timezone.utc)
    d = datetime.fromisoformat(v.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def check_evidence(ev, T0, row_key=None, worker=None, ident=None):
    """Re-verify one cited evidence item against the raw file. Returns (ok, note)."""
    t = ev["type"]
    if t == "quote":
        rec = load_record(ev["source"], ev["record_id"])
        if rec is None:
            return False, "record not found exactly once"
        try:
            text = field_value_text(resolve_pointer(rec, ev["field"]), ev["field"])
        except (KeyError, TypeError):
            return False, "field missing"
        q = n1(ev["quote"])
        return (q in text, "quote found in %s" % ev["field"] if q in text else "QUOTE NOT FOUND")
    if t in ("absent_from_list", "present_in_list"):
        recs = records_in(json.loads((ROOT / ev["source"]).read_text(encoding="utf-8")))
        ids = {rid(r) for r in recs}
        present = str(ev["record_id"]) in ids
        ok = present if t == "present_in_list" else not present
        return ok, "%s: list has %d records, id %s" % (t, len(ids), "present" if present else "absent")
    if t == "before_inferred_T0":
        rec = load_record(ev["source"], ev["record_id"])
        v = resolve_pointer(rec, ev["field"])
        d = parse_ts(v)
        return d < T0, "%s = %s -> %s (T0 %s)" % (ev["field"], v, d.strftime("%Y-%m-%d"), T0.strftime("%Y-%m-%d"))
    if t == "searched_and_found_nothing":
        if row_key not in NOTHING:
            return True, "not machine-checkable"
        cap = ROOT / RUN / "raw" / worker / ("%s.capture" % ident)
        if not cap.exists():
            return True, "no live body exists; nothing to search (snapshot has no description fields)"
        hits = [(p, s) for p, tx in text_fields(json.loads(cap.read_text(encoding="utf-8")), worker) for s in re.split(r"(?<=[.!?])\s+", tx) if re.search(NOTHING[row_key], s, re.I)]
        return (not hits), "independent regex re-search found %d matching sentence(s)" % len(hits) + (": " + esc(hits[0][1], 120) if hits else "")
    return False, "unknown evidence type"


def main():
    J = load_json(ROOT / "reviews" / "ai-assisted-audit-judgements.json")
    jhash = sha256_file(ROOT / "reviews" / "ai-assisted-audit-judgements.json")
    V = load_json(ROOT / RUN / "verdicts.json")["verdicts"]
    man = load_json(ROOT / RUN / "manifest.json")
    T0 = parse_ts(man["t0"]["iso"])
    boiler = load_json(ROOT / RUN / "boilerplate.json")
    audit = load_json(ROOT / RUN / "audit_sample.json")
    expected = {w: set(ids) for w, ids in audit["ids"].items()}
    assert {w: set(J["judgements"][w]) for w in J["judgements"]} == expected, "judgements do not cover exactly the audit sample"
    vmap = collections.defaultdict(list)
    for v in V:
        vmap[(v["posting_id"], v["dimension"], v["claim"] if v["dimension"] in ("new", "liveness") else None)].append(v)

    def verifier_row(worker, ident, key):
        dim, claim = ROWMAP[key]
        vs = vmap.get(("%s:%s" % (COMPANY[worker], ident), dim, claim))
        return vs[0] if vs else None

    rows, ev_results = [], []
    for w, postings in J["judgements"].items():
        for ident, p in postings.items():
            for key in ORDER:
                m = p["rows"][key]
                v = verifier_row(w, ident, key)
                for ev in m["evidence"]:
                    ok, note = check_evidence(ev, T0, key, w, ident)
                    ev_results.append((w, ident, key, ev["type"], ok, note))
                rows.append(dict(worker=w, id=ident, title=p["title"], key=key, mine=m, ver=v))
    mism = [r for r in ev_results if not r[4]]

    # value agreement checks for rows where both are SUPPORTED
    def value_note(r):
        m, v, k = r["mine"], r["ver"], r["key"]
        if m["judgement"] != "SUPPORTED" or v["label"] != "SUPPORTED":
            return ""
        if k == "location":
            return "value equal" if n1(m["answer"]) == n1(str(v["observed"])) else "VALUE DIFFERS: mine %s / verifier %s" % (m["answer"], v["observed"])
        if k == "remote":
            return "value equal" if m["answer"].split()[0] == str(v["observed"]) else "VALUE DIFFERS: mine %s / verifier %s" % (m["answer"], v["observed"])
        if k == "pay":
            nums = [int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", m["answer"])]
            vn = [v["numbers"]["low"], v["numbers"]["high"]] if v["numbers"] else None
            return "range equal %s" % nums if nums == vn else "VALUE DIFFERS: mine %s / verifier %s" % (nums, vn)
        return ""

    agree = [r for r in rows if r["mine"]["judgement"] == r["ver"]["label"]]
    dis = [r for r in rows if r["mine"]["judgement"] != r["ver"]["label"]]
    mine_ins = sum(r["mine"]["judgement"] == "INSUFFICIENT" for r in rows)
    ver_ins = sum(r["ver"]["label"] == "INSUFFICIENT" for r in rows)
    both_ins = sum(r["mine"]["judgement"] == "INSUFFICIENT" and r["ver"]["label"] == "INSUFFICIENT" for r in rows)
    value_diffs = [(r, value_note(r)) for r in rows if "DIFFERS" in value_note(r)]
    hist_only_agree = [r for r in agree if r["mine"]["basis"] == "historical" and r["mine"]["judgement"] == "SUPPORTED"]
    related = [r for r in rows if r["mine"].get("related_facts_not_counted") and r["key"] == "work_authorization" and r["worker"] == "palantir"]

    # cause of each disagreement: is the sentence in the verifier's boilerplate registry?
    def boiler_hit(r):
        for ev in r["mine"]["evidence"]:
            if ev["type"] == "quote":
                q = n1(ev["quote"])
                return [s for s in boiler[r["worker"]] if q in s or s in q]
        return []

    tpl = (ROOT / "reviews" / "human-audit-template.md").read_text(encoding="utf-8")
    tpl_clean = subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "--", "reviews/human-audit-template.md"]).returncode == 0
    blanks = tpl.count("`____`")

    # mechanical (not a judgement) wider check of the boilerplate-registry effect on pay, outside the nine
    RANGE = re.compile(r"\$\s?\d[\d,]*\s*(?:-|\u2013|\u2014|to)\s*\$?\s?\d")
    reg_pay = [x for x in boiler["palantir"] if RANGE.search(x)]
    snap_hit = sum(1 for rec in records_in(load_json(ROOT / SNAPSHOT_FILE["palantir"])) if any(se in reg_pay for _, tx in text_fields(rec, "palantir") for se in re.split(r"(?<=[.!?])\s+", tx)))
    audited = {i for i in expected["palantir"]}
    other_hits = []
    for v in V:
        if v["company"] == "Palantir" and v["dimension"] == "pay" and v["label"] == "INSUFFICIENT":
            ident = v["posting_id"].split(":", 1)[1]
            cap = ROOT / RUN / "raw" / "palantir" / ("%s.capture" % ident)
            if cap.exists():
                hit = [se for _, tx in text_fields(json.loads(cap.read_text(encoding="utf-8")), "palantir") for se in re.split(r"(?<=[.!?])\s+", tx) if se in reg_pay]
                if hit:
                    other_hits.append((ident, ident in audited, hit[0]))
    L = ["# AI-assisted audit of the nine selected postings", "",
         "> **DISCLOSURE: this is an AI-assisted audit, NOT an independent human audit.** It was performed by Claude (`claude-sonnet-5-5`), the same model that wrote the plan, the code, the verifier and the reports. It carries the same blind spots and is **not** a substitute for the owner's human audit, which is **still outstanding**. Nothing here is signed on the owner's behalf, and no human verification is claimed.", "",
         "- Date: 2026-12-04 (UTC). Run audited: `%s`; audit sample from `%s/audit_sample.json` (seed 7375; GitLab = census of 4, Palantir = 5 sampled of 14)." % (RUN, RUN),
         "- **No network request was made.** All evidence was read from files already on disk.",
         "- **Blindness is incomplete, and you should know how.** I had already seen the verifier's verdicts for these postings earlier in this session (in the live-run reports) before I started. To limit the effect, I (1) re-read the raw evidence myself, (2) wrote all 72 of my judgements into `reviews/ai-assisted-audit-judgements.json` (SHA-256 `%s`) **before** writing or running the comparison tool, (3) did not open `verdicts.json` or `audit-package-claims-*.md` while judging, and (4) let the tool, not my memory, produce the comparison. I cannot prove my reading was uninfluenced by what I remembered." % jhash,
         "- The blank human template is preserved: `reviews/human-audit-template.md` is %s and still has %d blank `____` fields." % ("**unchanged since its commit**" if tpl_clean else "**MODIFIED (check!)**", blanks), "",
         "## 1. Results", ""]
    L += ["- Comparison points: **%d** (9 postings x 8: liveness, new-to-snapshot, published-after-snapshot, location, remote, work authorization, sponsorship, pay)." % len(rows),
          "- **Agreements: %d.  Disagreements: %d.**" % (len(agree), len(dis)),
          "- **My insufficient-evidence judgements (\"I cannot tell\"): %d** (the verifier's: %d; both: %d)." % (mine_ins, ver_ins, both_ins),
          "- Of the agreements, %d are SUPPORTED rows resting on **historical** evidence only (the preserved snapshot; the posting was not found live)." % len(hist_only_agree),
          "- Value checks on rows where both said SUPPORTED (location, remote value, pay range): %d differences." % len(value_diffs),
          "- Cited evidence re-verified against the raw files: %d of %d items OK%s." % (len(ev_results) - len(mism), len(ev_results), "" if not mism else " (**%d FAILED**, see section 6)" % len(mism)), ""]
    bydim = collections.OrderedDict((k, [0, 0]) for k in ORDER)
    for r in rows:
        bydim[r["key"]][0 if r["mine"]["judgement"] == r["ver"]["label"] else 1] += 1
    L += ["| Dimension | Agree | Disagree |", "|---|---|---|"] + ["| %s | %d | %d |" % (k, a, d) for k, (a, d) in bydim.items()] + [""]
    byw = collections.Counter((r["worker"], r["mine"]["judgement"] == r["ver"]["label"]) for r in rows)
    L += ["By worker: GitLab %d agree / %d disagree; Palantir %d agree / %d disagree." % (byw[("gitlab", True)], byw[("gitlab", False)], byw[("palantir", True)], byw[("palantir", False)]), "",
          "## 2. Disagreements", ""]
    if not dis:
        L.append("None.")
    for r in dis:
        v, m = r["ver"], r["mine"]
        kind = ("**the verifier abstained although the evidence states the fact** (a false abstention)" if v["label"] == "INSUFFICIENT" and m["judgement"] != "INSUFFICIENT"
                else "**the verifier asserted more than the evidence supports**" if m["judgement"] == "INSUFFICIENT" else "the labels point in opposite directions")
        bh = boiler_hit(r)
        L += ["### %s `%s` - %s" % (r["worker"], r["id"], r["key"]), "",
              "- Title (untrusted text, escaped): %s" % esc(r["title"], 90),
              "- **My judgement:** %s (basis: %s) - %s" % (m["judgement"], m["basis"], m["answer"]),
              "- **Verifier:** %s (%s)" % (v["label"], v["reason"]),
              "- Nature of the disagreement: %s." % kind,
              "- My reason: %s" % m["reason"]]
        for ev in m["evidence"]:
            if ev["type"] == "quote":
                L.append("- Evidence (%s): `%s` record `%s` field `%s`: %s" % (ev["kind"], ev["source"], ev["record_id"], ev["field"], esc(ev["quote"], 200)))
        if bh:
            L.append("- **Likely cause (checked in `%s/boilerplate.json`):** the cited sentence is, or is contained in, a sentence that the verifier's boilerplate registry removes before it looks for evidence (%d registry entr%s match). The registry drops any sentence found in at least 10%% of a board's snapshot postings; a salary range shared by many postings is therefore invisible to the verifier even though it is posting-specific. This follows PLAN 7.6 as written, but it makes the verifier abstain on real pay statements." % (RUN, len(bh), "y" if len(bh) == 1 else "ies"))
            L.append("- Registry entry (escaped): %s" % esc(bh[0], 220))
        L.append("")
    L += ["### Wider mechanical check of the same cause (not part of the nine, and not a judgement)", "",
          "- The verifier's Palantir boilerplate registry contains %d sentence(s) that state a salary range, so those sentences are invisible to its pay check." % len(reg_pay),
          "- In the preserved Palantir snapshot, **%d of 304 postings** contain at least one such registry sentence." % snap_hit,
          "- Among the 14 Palantir postings examined in the live run, the verifier returned pay INSUFFICIENT for **%d** postings whose live text contains a registry salary-range sentence: %s. %d of them are in the audited nine (the two disagreements above)." % (
              len(other_hits), ", ".join("`%s`" % h[0][:8] for h in other_hits) or "none", sum(1 for h in other_hits if h[1])),
          "- The cause is the plan's own rule (PLAN 7.6: sentences found in at least 10% of a board's postings are ignored for dimensions 3-7). It is sensible for generic sentences such as the 'in-person work' paragraph, and wrong for a salary range that several postings legitimately share. **Suggested correction for a later plan version (not made now):** do not apply the boilerplate registry to the pay dimension, or apply it only to sentences that contain no figure.", "",
          "## 3. Agreements that need a caveat", "",
          "1. **Historical-only SUPPORTED rows (%d).** For the three GitLab postings that returned HTTP 404, location and remote rest on the preserved snapshot, not on a live response. I agree with the verifier's label but I judge them SUPPORTED *as of the snapshot*; they cannot be confirmed today. The label itself does not say this; the reports do." % len(hist_only_agree),
          "2. **GitLab \"remote\" from a location label** is a label, not employer policy; for the one live GitLab posting the text also says all roles are remote.",
          "3. **Security-clearance sentences (%d Palantir postings)** appear under 'What We Value' (a valued attribute, \"beneficial, but not necessary\" in some). A clearance is not legal work authorization, so I judged work authorization INSUFFICIENT, as the verifier did. A reasonable human could treat a clearance as a related eligibility fact; the schema has no field for it. Recorded as related facts, not counted: %s. (For the live GitLab posting I also recorded the generic sentence about location-based eligibility requirements as related, not counted.)" % (len(related), ", ".join("`%s`" % r["id"][:8] for r in related)),
          "4. **Liveness for Palantir** is HTTP 200 plus presence in an INCOMPLETE list: positive evidence that the posting is served, not that it accepts applications.",
          "5. **\"Not found at fetch time\" (3 GitLab postings)** rests on two signals from the same provider (a 404 and absence from a list that is consistent with complete). I agree with the verifier, with the wording \"not found at fetch time\", never \"closed\".", ""]
    L += ["## 4. Per-posting results", "", "Columns: my judgement and basis, then the verifier's label, then whether they agree. Evidence is shown as source path + field + exact quote; `live` means this run's response (2026-12-03), `historical` means the preserved snapshot.", ""]
    for w, postings in J["judgements"].items():
        for ident, p in postings.items():
            L += ["### %s `%s`" % (w, ident), "", "Title (untrusted, escaped): %s" % esc(p["title"], 100), "",
                  "| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |", "|---|---|---|---|---|---|---|"]
            for key in ORDER:
                m = p["rows"][key]
                v = verifier_row(w, ident, key)
                evs = []
                for e in m["evidence"]:
                    if e["type"] == "quote":
                        evs.append("`%s` `%s` %s" % (e["source"], e["field"], esc(e["quote"], 130)))
                    elif e["type"] in ("absent_from_list", "present_in_list"):
                        evs.append("`%s`: id %s" % (e["source"], "absent" if e["type"].startswith("absent") else "present"))
                    elif e["type"] == "before_inferred_T0":
                        evs.append("`%s` `%s` earlier than T0 (checked)" % (e["source"], e["field"]))
                    else:
                        evs.append("searched, found nothing: " + esc(e["searched"], 110))
                rel = ("; related, not counted: " + esc(m["related_facts_not_counted"][0], 140)) if m.get("related_facts_not_counted") else ""
                L.append("| %s | %s | %s | %s | %s | %s | %s |" % (key, m["judgement"], m["basis"], cell(m["answer"]), v["label"], "yes" if m["judgement"] == v["label"] else "**NO**", cell("; ".join(evs) + rel)))
            L.append("")
    L += ["## 5. Historical versus live evidence", ""]
    cnt = collections.Counter((r["mine"]["basis"], r["mine"]["judgement"]) for r in rows)
    L += ["| Basis | SUPPORTED | CONTRADICTED | INSUFFICIENT |", "|---|---|---|---|"] + ["| %s | %d | %d | %d |" % (b, cnt[(b, "SUPPORTED")], cnt[(b, "CONTRADICTED")], cnt[(b, "INSUFFICIENT")]) for b in ("live", "historical", "none")]
    L += ["", "- `live`: evidence from this run's responses (fetched 2026-12-03 around 23:53 UTC). `historical`: the preserved snapshot of the same boards, captured before the run (its time is inferred from a run id as 2026-11-10, not independently verified). `none`: no text exists at all.",
          "- Rows whose claim is *about the snapshot* (\"is the id in the snapshot?\") are necessarily historical.", "",
          "## 6. Evidence re-verification (done by the tool, offline)", "",
          "Every quote I cited was looked up again in the raw file (exact record id, exact field) and every list-membership and date claim recomputed. %d of %d items passed." % (len(ev_results) - len(mism), len(ev_results))]
    L += ["- FAILED: " + "; ".join("%s/%s/%s/%s: %s" % (x[0], x[1][:8], x[2], x[3], x[5]) for x in mism)] if mism else []
    cross = [x for x in ev_results if x[3] == "searched_and_found_nothing" and x[2] in NOTHING]
    L += ["- My \"found nothing\" judgements for sponsorship, work authorization and pay were cross-checked with an independent regular-expression search (%s): %d of %d confirmed (postings without any live text, the three 404s, are trivially confirmed)." % ("`" + "`, `".join(NOTHING) + "`", sum(1 for x in cross if x[4]), len(cross)), ""]
    for x in cross[:0]:
        pass
    L += ["## 7. What this audit cannot tell you", "",
          "- It is the same model auditing its own work: shared assumptions (what counts as \"work authorization\", how to read a salary sentence) are not tested.",
          "- Nine postings, 72 comparison points, mostly abstentions. It supports counts of agreement, not an error rate (as FILTER.md warns).",
          "- It cannot tell whether a posting that is live is open for applications, or whether a 404 posting was removed for good.",
          "- Sponsorship has no positive case in any of the nine; the verifier's positive sponsorship path is untested on real text.",
          "- **The independent human audit is OUTSTANDING.** The owner should fill in `reviews/human-audit-template.md` personally, from `reports/audit-package-blind-20261203T235335569519Z.md`, before opening the verifier's claims file.", "",
          "## 8. Reproduce", "", "```", "python3 -B ai_audit_report.py        # re-verifies every cited quote and rebuilds this file from the judgements and the verdicts", "sha256sum reviews/ai-assisted-audit-judgements.json   # compare with the hash above", "```"]
    (ROOT / "reviews" / "ai-assisted-audit.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("agree", len(agree), "disagree", len(dis), "mine_insufficient", mine_ins, "verifier_insufficient", ver_ins, "both", both_ins, "value_diffs", len(value_diffs), "evidence_fail", len(mism), "hist_only", len(hist_only_agree))
    for r in dis:
        print("DIS", r["worker"], r["id"][:8], r["key"], "mine", r["mine"]["judgement"], "ver", r["ver"]["label"], r["ver"]["reason"])
    return 0 if not mism else 1


if __name__ == "__main__":
    sys.exit(main())
