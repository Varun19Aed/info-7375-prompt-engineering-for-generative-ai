"""Independent evidence verifier (PLAN sections 7 and 13; step S9 and SR2).

* No network. It reads captured bytes and the frozen snapshot only. It never reads worker notes
  or worker conclusions, and it imports nothing from worker.py, fetch.py or claimcheck.py.
* Every SUPPORTED / CONTRADICTED verdict carries a locator {source, record id, field path, quote}
  and is re-validated against the source bytes before it is emitted (section 7.2).
* Abstention is always allowed: absence of text is never evidence of absence.
* Pattern sets below were written before any result was looked at. They are deliberately small.
"""
import sys

sys.dont_write_bytecode = True

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from common import (COMPANY, LABELS, WORKERS, SNAPSHOT_FILE, field_value_text, load_json, n1, read_lines,
                    records_in, resolve_pointer, rid, sentences, sha256_file, text_fields)

REMOTE_VOCAB = ("remote", "hybrid", "onsite")
QUOTE_WINDOW = 400

WORKAUTH = {
    "required": [re.compile(p, re.I) for p in (
        r"\b(?:must|required to|need to|have to)\b[^.]{0,80}\b(?:authori[sz]ed|eligible|right)\s+to\s+work\b",
        r"\bwork\s+authori[sz]ation\b[^.]{0,40}\brequired\b",
        r"\blegally\s+authori[sz]ed\s+to\s+work\b")],
    "preferred": [re.compile(p, re.I) for p in (
        r"\b(?:particularly interested in|prefer(?:red)?|encourage)\b[^.]{0,100}\bright\s+to\s+work\b",
        r"\bright\s+to\s+work\b[^.]{0,40}\bpreferred\b")],
}
SPONSOR = {
    "not_offered": [re.compile(p, re.I) for p in (
        r"\b(?:unable|not able|cannot|can ?not|will not|won't|do(?:es)? not|don't|doesn't)\b[^.]{0,40}\bsponsor",
        r"\bno\s+(?:visa\s+)?sponsorship\b",
        r"\bsponsorship\b[^.]{0,30}\bnot\s+(?:available|offered|provided)\b")],
    "offered": [re.compile(p, re.I) for p in (
        r"\b(?:visa|immigration|work\s+permit)\s+sponsorship\s+(?:is\s+)?(?:available|offered|provided|supported)\b",
        r"\b(?:we|company)\s+(?:will\s+|can\s+|do\s+|are able to\s+)?sponsor\s+(?:your\s+|a\s+)?(?:visas?|work\s+permits?|immigration)\b")],
}
REMOTE_TEXT = {
    "remote": [re.compile(p, re.I) for p in (r"\b(?:fully|100%|completely)\s+remote\b", r"\bremote[- ]first\b",
                                            r"\bthis\s+(?:is\s+a\s+)?remote\s+(?:position|role|job)\b")],
    "hybrid": [re.compile(r"\bhybrid\b", re.I)],
    "onsite": [re.compile(p, re.I) for p in (r"\bon[- ]?site\b", r"\bin[- ]office\b")],
}
# A sentence about a customer's or candidate's site is not the employee's workplace policy ("often on site with customers").
# ADDED AFTER LOOKING AT REAL DATA (see reviews/IMPLEMENTATION_FINDINGS.md, IMPL-2): it is not a pre-registered pattern.
NOT_WORKPLACE_POLICY = re.compile(r"\b(?:customers?|clients?|interviews?|interviewing|candidates?|analysts?|engagements?)\b", re.I)
_AMT = r"\$\s?\d[\d,]*(?:\.\d+)?"
PAY_RANGE = re.compile(r"(%s)\s*(?:-|–|—|to)\s*(\$?\s?\d[\d,]*(?:\.\d+)?)" % _AMT, re.I)


# ---------------------------------------------------------------- locators
def title_ptr(worker):
    return "/title" if worker == "gitlab" else "/text"


def validate_locator(loc, roots, min_len=8):
    """Re-check one locator against source bytes. Returns (ok, problems, info)."""
    problems, info = [], {}
    try:
        kind = loc["source_kind"]
        base = Path(roots["project"] if kind in ("snapshot", "synthetic") else roots["run"]).resolve()
        path = (base / loc["source_file"]).resolve()
        if base != path and base not in path.parents:
            return False, ["source_file escapes its root"], info
        if sha256_file(path) != loc["source_sha256"]:
            return False, ["source hash differs from the recorded hash"], info
        doc = json.loads(path.read_text(encoding="utf-8"))
        matches = [r for r in records_in(doc) if isinstance(r, dict) and rid(r) == str(loc["record_id"])]
        if len(matches) != 1:
            return False, ["record id matched %d records (must be exactly 1)" % len(matches)], info
        value = resolve_pointer(matches[0], loc["field_path"])
        text = field_value_text(value, loc["field_path"])
        q = n1(loc["quote"])
        whole = q == text
        long_enough = len(q) >= min_len and not re.fullmatch(r"[\d\s]*", q)
        if not isinstance(value, str):
            if not whole:
                problems.append("scalar field value differs from the quote")
        else:
            if q not in text:
                problems.append("quote is not a substring of the cited field")
            elif not (long_enough or whole):
                problems.append("quote shorter than %d characters and not the whole field" % min_len)
        # informational: in how many records of the same file does the same field contain the quote
        n = 0
        for r in records_in(doc):
            try:
                t = field_value_text(resolve_pointer(r, loc["field_path"]), loc["field_path"])
            except (KeyError, TypeError):
                continue
            n += 1 if q and q in t else 0
        info["shared_text_count"] = n
    except (KeyError, TypeError, ValueError, OSError) as exc:
        problems.append("locator unusable: %s" % exc)
    return not problems, problems, info


def _get(rec, ptr):
    if not isinstance(rec, dict):
        return None
    try:
        return resolve_pointer(rec, ptr)
    except (KeyError, TypeError):
        return None


def _verdict(ev, dim, claim, label, observed=None, reason="", src=None, ptr=None, quote=None, numbers=None, extra=None):
    loc = None
    if src is not None and quote is not None:
        s = ev["sources"][src]
        loc = {"source_kind": s["kind"], "source_file": s["file"], "source_sha256": s["sha256"], "record_id": s["record_id"],
               "field_path": ptr, "quote": quote, "normalisation": "N1"}
    return {"posting_id": ev["posting_id"], "company": ev["company"], "dimension": dim, "claim": claim, "label": label,
            "observed": observed, "reason": reason, "locator": loc, "quote": quote, "numbers": numbers, "extra": extra or {},
            "synthetic": bool(ev.get("synthetic"))}


def _insufficient(ev, dim, claim, reason, extra=None):
    return _verdict(ev, dim, claim, "INSUFFICIENT", None, reason, extra=extra)


def _compare(values, claim):
    """Generic rule: judge observed values against a claim (or, with no claim, accept one distinct value)."""
    distinct = sorted(set(values))
    if not distinct:
        return None, "none_found"
    if claim is None:
        return (distinct[0], None) if len(distinct) == 1 else (None, "conflicting_values")
    return (claim if claim in distinct else distinct[0]), None


def _pick(ev, order):
    for src in order:
        rec = ev.get(src + "_record")
        if rec is not None and src in ev["sources"]:
            return src, rec
    return None, None


def _text_sentences(ev):
    """(src, pointer, sentence) for non-boilerplate sentences of the best source that has free text."""
    for src in ("detail", "list", "snapshot"):
        rec = ev.get(src + "_record")
        if rec is None or src not in ev["sources"]:
            continue
        fields = text_fields(rec, ev["worker"])
        if fields:
            out = []
            for ptr, text in fields:
                for sent in sentences(text):
                    if sent not in ev["boilerplate"]:
                        out.append((src, ptr, sent))
            return out
    return []


def _window(sentence, match):
    if len(sentence) <= QUOTE_WINDOW:
        return sentence
    start = max(0, min(match.start(), len(sentence) - QUOTE_WINDOW))
    return sentence[start:start + QUOTE_WINDOW].strip()


# ---------------------------------------------------------------- 1 liveness
def judge_liveness(ev, claim="live_at_fetch"):
    meta, canary, lc = ev.get("detail_meta"), ev.get("canary_ok"), ev.get("list_check")
    if meta is None:
        return [_insufficient(ev, "liveness", claim, "not_requested")]  # list absence alone is never enough
    status = meta.get("status")
    if status == 200 and meta.get("id_match") and canary:
        return [_verdict(ev, "liveness", claim, "SUPPORTED", "live_at_fetch", "detail_200_id_match_canary_ok",
                         "detail_meta", "/status", "200")]
    if status == 200:
        return [_insufficient(ev, "liveness", claim, "endpoint_not_validated" if not canary else "id_mismatch")]
    if status in (404, 410):
        absent = bool(lc and lc.get("complete") and ev["id"] not in set(lc.get("ids", [])))
        if canary and absent:  # two independent signals, canary passed (PLAN 7.4 table)
            return [_verdict(ev, "liveness", claim, "CONTRADICTED", "not_found_at_fetch", "detail_%d_and_complete_list_lacks_id" % status,
                             "detail_meta", "/status", str(status), extra={"corroboration": {"list_complete": True, "id_absent_from_list": True}})]
        why = "single_signal_list_incomplete_or_id_present" if canary else "canary_not_passed"
        return [_insufficient(ev, "liveness", claim, why, {"detail_status": status})]
    return [_insufficient(ev, "liveness", claim, meta.get("reason") or "no_response")]


# ---------------------------------------------------------------- 2 new postings
def _ts_to_dt(value):
    try:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return datetime.fromtimestamp(value / 1000.0, tz=timezone.utc)
        if isinstance(value, str):
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None
    return None


def judge_new(ev, claim="new_to_snapshot"):
    out, tp = [], title_ptr(ev["worker"])
    src, rec = _pick(ev, ("list", "detail", "snapshot"))
    title = _get(rec, tp)
    quote = n1(title) if isinstance(title, str) else None
    if ev.get("in_snapshot"):
        stitle = _get(ev.get("snapshot_record"), tp)
        if isinstance(stitle, str) and "snapshot" in ev["sources"]:
            out.append(_verdict(ev, "new", "new_to_snapshot", "CONTRADICTED", "in_snapshot", "id_present_in_snapshot", "snapshot", tp, n1(stitle)))
        else:
            out.append(_insufficient(ev, "new", "new_to_snapshot", "no_quotable_title"))
    elif ev.get("in_list") and quote:
        out.append(_verdict(ev, "new", "new_to_snapshot", "SUPPORTED", "new_to_snapshot", "in_list_not_in_snapshot", "list", tp, quote))
    else:
        out.append(_insufficient(ev, "new", "new_to_snapshot", "not_in_list_and_not_in_snapshot"))
    # published_after_snapshot: needs a timestamp and the owner-approved, inferred T0
    t0 = ev.get("t0")
    tsptr = "/first_published" if ev["worker"] == "gitlab" else "/createdAt"
    tsrc = next((s for s in ("detail", "list", "snapshot") if s in ev["sources"] and _get(ev.get(s + "_record"), tsptr) is not None), None)
    if not t0 or not tsrc:
        out.append(_insufficient(ev, "new", "published_after_snapshot", "no_timestamp_or_t0", {"t0_basis": (t0 or {}).get("basis")}))
        return out
    value = _get(ev[tsrc + "_record"], tsptr)
    dt, t0dt = _ts_to_dt(value), _ts_to_dt(t0["iso"])
    if dt is None or t0dt is None:
        out.append(_insufficient(ev, "new", "published_after_snapshot", "unparsable_timestamp"))
        return out
    after = dt >= t0dt
    extra = {"t0_basis": t0["basis"], "t0": t0["iso"], "wording": "after the inferred snapshot time"}
    if not ev.get("in_snapshot") and not after:
        extra["snapshot_may_have_missed_it"] = True
    out.append(_verdict(ev, "new", "published_after_snapshot", "SUPPORTED" if after else "CONTRADICTED",
                        "published_after_inferred_snapshot_time" if after else "published_before_inferred_snapshot_time",
                        "timestamp_compared_with_inferred_t0", tsrc, tsptr, str(value), extra=extra))
    return out


# ---------------------------------------------------------------- 3 location
def _location(ev, order=("detail", "list", "snapshot")):
    ptr = "/location/name" if ev["worker"] == "gitlab" else "/categories/location"
    for src in order:
        rec = ev.get(src + "_record")
        v = _get(rec, ptr)
        if v is None and ev["worker"] == "palantir":
            v, ptr2 = _get(rec, "/location"), "/location"
            if isinstance(v, str) and v.strip():
                return src, ptr2, v
        if isinstance(v, str) and v.strip() and src in ev["sources"]:
            return src, ptr, v
    return None, ptr, None


def judge_location(ev, claim=None):
    src, ptr, value = _location(ev)
    if value is None:
        return [_insufficient(ev, "location", claim, "field_missing")]
    q = n1(value)
    if claim is None and ev.get("snapshot_record") is not None and src != "snapshot":
        ssrc, sptr, sval = _location(ev, ("snapshot",))
        claim = n1(sval) if sval else None
    if claim is not None and n1(claim) != q:
        return [_verdict(ev, "location", claim, "CONTRADICTED", q, "structured_field_differs", src, ptr, q)]
    return [_verdict(ev, "location", claim or q, "SUPPORTED", q, "structured_field", src, ptr, q)]


# ---------------------------------------------------------------- 4 remote status
def _remote_structured(ev, order):
    if ev["worker"] == "palantir":
        for src in order:
            v = _get(ev.get(src + "_record"), "/workplaceType")
            if v is not None and src in ev["sources"]:
                return (src, "/workplaceType", v, "workplaceType") if v in REMOTE_VOCAB else (src, "/workplaceType", v, "unrecognised")
        return None
    src, ptr, value = _location(ev, order)
    if value and n1(value).lower().startswith("remote"):
        return src, ptr, "remote", "location_label"
    return None


def _remote_text(ev):
    hits = []
    for src, ptr, sent in _text_sentences(ev):
        if NOT_WORKPLACE_POLICY.search(sent):
            continue
        for assertion, pats in REMOTE_TEXT.items():
            for pat in pats:
                m = pat.search(sent)
                if m:
                    hits.append((assertion, src, ptr, _window(sent, m)))
                    break
    return hits


def judge_remote(ev, claim=None):
    live = _remote_structured(ev, ("detail", "list", "snapshot"))
    if live and live[3] == "unrecognised":
        return [_insufficient(ev, "remote", claim, "unrecognised_workplaceType", {"value": live[2]})]
    text_hits = _remote_text(ev)
    if live:
        src, ptr, value, kind = live
        other = [h for h in text_hits if h[0] != value]
        if other:  # structured value and a qualifying non-boilerplate sentence disagree
            return [_insufficient(ev, "remote", claim, "structured_vs_text_disagree",
                                  {"structured": {"value": value, "field_path": ptr}, "text": [{"assertion": h[0], "quote": h[3]} for h in other]})]
        if claim is None and ev.get("snapshot_record") is not None and live[0] != "snapshot":
            snap = _remote_structured(ev, ("snapshot",))
            claim = snap[2] if snap and snap[3] != "unrecognised" else None
        extra = {"kind": kind}
        label = "SUPPORTED" if claim in (None, value) else "CONTRADICTED"
        return [_verdict(ev, "remote", claim or value, label, value, "structured_field_" + kind, src, ptr, n1(_get(ev[src + "_record"], ptr)) if kind == "location_label" else str(value), extra=extra)]
    vals = sorted({h[0] for h in text_hits})
    if not vals:
        return [_insufficient(ev, "remote", claim, "no_structured_or_text_evidence")]
    if len(vals) > 1:
        return [_insufficient(ev, "remote", claim, "conflicting_text", {"values": vals})]
    h = next(x for x in text_hits if x[0] == vals[0])
    label = "SUPPORTED" if claim in (None, vals[0]) else "CONTRADICTED"
    return [_verdict(ev, "remote", claim or vals[0], label, vals[0], "text_pattern", h[1], h[2], h[3], extra={"kind": "description_text"})]


# ---------------------------------------------------------------- 5 / 6 text claims
def _judge_text_dimension(ev, dim, patterns, claim, order):
    hits = []
    for src, ptr, sent in _text_sentences(ev):
        for assertion in order:
            m = next((p.search(sent) for p in patterns[assertion] if p.search(sent)), None)
            if m:
                hits.append((assertion, src, ptr, _window(sent, m)))
                break
    values = [h[0] for h in hits]
    observed, problem = _compare(values, claim)
    if observed is None:
        return [_insufficient(ev, dim, claim, "no_sentence_found" if problem == "none_found" else problem,
                              {"cannot_tell": True})]
    h = next(x for x in hits if x[0] == observed)
    label = "SUPPORTED" if claim in (None, observed) else "CONTRADICTED"
    return [_verdict(ev, dim, claim or observed, label, observed, "explicit_sentence", h[1], h[2], h[3])]


def judge_work_authorization(ev, claim=None):
    # "none_stated" can never be SUPPORTED: silence is not evidence (FILTER.md)
    if claim == "none_stated":
        return [_insufficient(ev, "work_authorization", claim, "absence_is_not_evidence", {"cannot_tell": True})]
    return _judge_text_dimension(ev, "work_authorization", WORKAUTH, claim, ("required", "preferred"))


def judge_sponsorship(ev, claim=None):
    if claim == "none_stated":
        return [_insufficient(ev, "sponsorship", claim, "absence_is_not_evidence", {"cannot_tell": True})]
    return _judge_text_dimension(ev, "sponsorship", SPONSOR, claim, ("not_offered", "offered"))


# ---------------------------------------------------------------- 7 pay
def _num(text):
    t = re.sub(r"[^\d.]", "", text)
    if not t:
        return None
    f = float(t)
    return int(f) if f == int(f) else f


def pay_ranges(ev):
    seen, found = set(), []
    for src, ptr, sent in _text_sentences(ev):
        for m in PAY_RANGE.finditer(sent):
            lo, hi = _num(m.group(1)), _num(m.group(2))
            if lo is None or hi is None or (lo, hi) in seen:
                continue
            seen.add((lo, hi))
            tail = sent[m.end():m.end() + 25].lower()
            period = "year" if re.search(r"/\s?(?:year|yr)|per year|annual|a year", tail) else ("hour" if re.search(r"/\s?(?:hour|hr)|per hour|hourly", tail) else None)
            found.append({"low": lo, "high": hi, "currency": "$", "period": period, "src": src, "ptr": ptr, "quote": _window(sent, m)})
    return found


def judge_pay(ev, claim=None):
    """claim: None, or {"low":..,"high":..}. Each distinct range is reported with its own sentence."""
    ranges = pay_ranges(ev)
    if not ranges:
        return [_insufficient(ev, "pay", "states_range", "no_figure", {"cannot_tell": True})]
    out = []
    if claim is not None:
        match = next((r for r in ranges if (r["low"], r["high"]) == (claim["low"], claim["high"])), None)
        r = match or ranges[0]
        label = "SUPPORTED" if match else "CONTRADICTED"
        return [_verdict(ev, "pay", "states_range", label, "states_range", "range_compared_with_claim", r["src"], r["ptr"], r["quote"],
                         numbers={k: r[k] for k in ("low", "high", "currency", "period")})]
    for r in ranges:
        out.append(_verdict(ev, "pay", "states_range", "SUPPORTED", "states_range", "explicit_range_sentence", r["src"], r["ptr"], r["quote"],
                            numbers={k: r[k] for k in ("low", "high", "currency", "period")},
                            extra={"posting_has_multiple_ranges": len(ranges) > 1}))
    return out


JUDGES = {"liveness": judge_liveness, "new": judge_new, "location": judge_location, "remote": judge_remote,
          "work_authorization": judge_work_authorization, "sponsorship": judge_sponsorship, "pay": judge_pay}
DIMENSIONS = tuple(JUDGES)


def judge_all(ev):
    out = []
    for dim in DIMENSIONS:
        out.extend(JUDGES[dim](ev))
    return out


def vet(verdicts, roots):
    """Re-validate every locator against source bytes; downgrade anything that fails (never emit unchecked evidence)."""
    out = []
    for v in verdicts:
        if v["label"] != "INSUFFICIENT" and v["locator"]:
            ok, problems, info = validate_locator(v["locator"], roots)
            if not ok:
                v = dict(v, label="INSUFFICIENT", observed=None, reason="locator_failed", locator=None, quote=None,
                         extra=dict(v["extra"], locator_problems=problems))
            else:
                v["extra"] = dict(v["extra"], shared_text_count=info.get("shared_text_count"))
        elif v["label"] != "INSUFFICIENT":
            v = dict(v, label="INSUFFICIENT", observed=None, reason="no_locator", extra=v["extra"])
        out.append(v)
    return out


# ---------------------------------------------------------------- run context (S9 / SR2)
def _src(kind, file, sha, rid_):
    return {"kind": kind, "file": file, "sha256": sha, "record_id": rid_}


def build_contexts(run_dir, project_root, run_kind):
    """Yield one ev dict per posting to verify, from on-disk evidence only."""
    run_dir, project_root = Path(run_dir), Path(project_root)
    manifest = load_json(run_dir / "manifest.json")
    snap_ids = load_json(run_dir / "snapshot_ids.json")
    boiler = load_json(run_dir / "boilerplate.json")
    cands = load_json(run_dir / "candidates.json")
    snapshots = {}
    for w in WORKERS:
        f = SNAPSHOT_FILE[w]
        snapshots[w] = {rid(r): r for r in records_in(load_json(project_root / f))}
    out = []
    for w in WORKERS:
        wdir = run_dir / "raw" / w
        capture_log = {(l["kind"], str(l["id"])): l for l in read_lines(wdir / "captures.jsonl")}
        lc = load_json(run_dir / ("listcheck.%s.json" % w)) if (run_dir / ("listcheck.%s.json" % w)).exists() else None
        canary = load_json(run_dir / ("canary.%s.json" % w)) if (run_dir / ("canary.%s.json" % w)).exists() else None
        newc = load_json(run_dir / ("new_candidates.%s.json" % w)) if (run_dir / ("new_candidates.%s.json" % w)).exists() else {"candidates": []}
        list_records = {}
        llog = capture_log.get(("list", "list"))
        if llog and llog.get("capture_file") and (run_dir / llog["capture_file"]).exists() and sha256_file(run_dir / llog["capture_file"]) == llog["capture_sha256"]:
            list_records = {rid(r): r for r in records_in(json.loads((run_dir / llog["capture_file"]).read_text(encoding="utf-8")))}
        ids = list(cands.get(w, [])) + [c["id"] for c in newc["candidates"]]
        for ident in dict.fromkeys(ids):
            ev = {"id": ident, "worker": w, "company": COMPANY[w], "posting_id": "%s:%s" % (COMPANY[w], ident),
                  "boilerplate": set(boiler.get(w, [])), "t0": manifest.get("t0"), "sources": {}, "run_kind": run_kind,
                  "in_snapshot": ident in snapshots[w], "in_list": ident in list_records,
                  "list_check": lc, "canary_ok": bool(canary and canary.get("passed"))}
            if ident in snapshots[w]:
                ev["snapshot_record"] = snapshots[w][ident]
                ev["sources"]["snapshot"] = _src("snapshot", SNAPSHOT_FILE[w], manifest["files"][SNAPSHOT_FILE[w]]["sha256"], ident)
            if ident in list_records:
                ev["list_record"] = list_records[ident]
                ev["sources"]["list"] = _src("capture", llog["capture_file"], llog["capture_sha256"], ident)
            dlog = capture_log.get(("detail", ident))
            if dlog:
                meta_path = run_dir / dlog["meta_file"]
                if meta_path.exists() and sha256_file(meta_path) == dlog["meta_sha256"]:
                    ev["detail_meta"] = load_json(meta_path)
                    ev["sources"]["detail_meta"] = _src("http_meta", dlog["meta_file"], dlog["meta_sha256"], ident)
                cap = dlog.get("capture_file")
                if cap and (run_dir / cap).exists() and sha256_file(run_dir / cap) == dlog["capture_sha256"]:
                    try:
                        rec = json.loads((run_dir / cap).read_text(encoding="utf-8"))
                        if isinstance(rec, dict) and rid(rec) == ident:
                            ev["detail_record"] = rec
                            ev["sources"]["detail"] = _src("capture", cap, dlog["capture_sha256"], ident)
                    except ValueError:
                        pass
            out.append(ev)
    return out


def verify_run(run_dir, project_root, run_kind="real"):
    """S9 / SR2: verdicts for every posting x seven dimensions, validated against source bytes."""
    roots = {"project": project_root, "run": run_dir}
    verdicts = []
    for ev in build_contexts(run_dir, project_root, run_kind):
        for v in vet(judge_all(ev), roots):
            v["run_kind"] = run_kind
            verdicts.append(v)
    return verdicts
