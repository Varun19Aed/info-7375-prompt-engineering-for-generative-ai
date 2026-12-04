"""Seeded second run (PLAN section 9; steps SR1-SR4).

A seeded replay is NOT a real elapsed day. It copies preserved run-1 evidence into its own new directory, applies
mutations chosen by random.Random(seed), and re-runs the verifier, summary and claim check on the mutated copy.
Everything it produces is stamped run_kind "seeded_replay" and elapsed_real_days 0. It makes no network request,
writes its own notes file (never the real one), and never modifies run-1 evidence or data/.

It also produces two supplementary demonstrations requested by the owner:
  * posting_differences.json: how verdicts changed between run 1 and the mutated copy (all differences are fabricated);
  * fresh_not_true.json: a newer shared note (higher version, later tick) that is false, which the verifier ignores
    because it derives verdicts from raw evidence. Freshness is not truth.
"""
import sys

sys.dont_write_bytecode = True

import json
import random
import shutil
import uuid
from pathlib import Path

import claimcheck
import summary
import verifier
from common import RUN_SEEDED, FixedClock, load_json, pretty_json, read_lines, rid, sha256_bytes, sha256_file, write_json_new
from memory import NotesStore

COPY_NAMES = ("manifest.json", "snapshot_ids.json", "boilerplate.json", "candidates.json")
FABRICATED_MS = 1795000000000  # an arbitrary fixed millisecond epoch; the record is labelled fabricated anyway


def tree_hash(directory):
    """Hash of every file (relative path + content hash). Used to prove run-1 evidence was not touched."""
    directory = Path(directory)
    lines = []
    for p in sorted(directory.rglob("*")):
        if p.is_file() and not p.name.endswith(".lock") and ".tmp." not in p.name:
            lines.append("%s %s" % (p.relative_to(directory), sha256_file(p)))
    return sha256_bytes("\n".join(lines).encode())


def _copy_inputs(run1, inputs):
    inputs.mkdir(parents=True)
    for name in COPY_NAMES:
        if (run1 / name).exists():
            shutil.copyfile(run1 / name, inputs / name)
    for f in sorted(run1.glob("listcheck.*.json")) + sorted(run1.glob("canary.*.json")) + sorted(run1.glob("new_candidates.*.json")):
        shutil.copyfile(f, inputs / f.name)
    for w in ("gitlab", "palantir"):
        src = run1 / "raw" / w
        if src.is_dir():
            (inputs / "raw" / w).mkdir(parents=True)
            for f in sorted(src.iterdir()):
                if f.is_file():
                    shutil.copyfile(f, inputs / "raw" / w / f.name)


def _rehash(inputs, w):
    """Rebuild captures.jsonl hashes after mutation (the seeded copy's own log; it says nothing about real data)."""
    log = inputs / "raw" / w / "captures.jsonl"
    lines = read_lines(log)
    out = []
    for l in lines:
        if l.get("capture_file") and not (inputs / l["capture_file"]).exists():
            l["capture_file"], l["capture_sha256"] = None, None
        if l.get("capture_file"):
            l["capture_sha256"] = sha256_file(inputs / l["capture_file"])
        l["meta_sha256"] = sha256_file(inputs / l["meta_file"])
        out.append(l)
    log.write_bytes(b"".join(json.dumps(l, sort_keys=True, separators=(",", ":")).encode() + b"\n" for l in out))


def _write_json(path, obj):
    Path(path).write_bytes(pretty_json(obj))


def _list_doc(inputs, w):
    return json.loads((inputs / "raw" / w / "list.capture").read_text(encoding="utf-8"))


def _put_list(inputs, w, doc):
    if w == "gitlab":
        doc.setdefault("meta", {})["total"] = len(doc["jobs"])
    (inputs / "raw" / w / "list.capture").write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")


def _mutations(inputs, seed):
    rng = random.Random(seed)
    muts = []
    pool = []
    for w in ("gitlab", "palantir"):
        log = read_lines(inputs / "raw" / w / "captures.jsonl")
        for l in log:
            if l["kind"] == "detail" and l.get("status") == 200 and l.get("capture_file"):
                pool.append((w, l["id"]))
    pool.sort()
    # M1: fabricated 404 plus a fabricated COMPLETE list that lacks the id (exercises the CONTRADICTED path)
    if pool:
        w, ident = pool[rng.randrange(len(pool))]
        meta_path = inputs / "raw" / w / ("%s.meta.json" % ident)
        meta = load_json(meta_path)
        meta.update(status=404, reason="http_404", id_match=None, capture_sha256=None, fabricated=True)
        _write_json(meta_path, meta)
        (inputs / "raw" / w / ("%s.capture" % ident)).unlink()
        doc = _list_doc(inputs, w)
        key = doc["jobs"] if w == "gitlab" else doc
        key[:] = [r for r in key if rid(r) != ident]
        _put_list(inputs, w, doc)
        lc = load_json(inputs / ("listcheck.%s.json" % w))
        lc.update(complete=True, reasons=[], ids=sorted(set(lc["ids"]) - {ident}), n=len(lc["ids"]) - 1, fabricated_completeness=True)
        _write_json(inputs / ("listcheck.%s.json" % w), lc)
        muts.append({"op": "fabricated_404_and_fabricated_complete_list", "worker": w, "id": ident, "fabricated": True})
    # M2: fabricated new posting
    for w in ("gitlab", "palantir"):
        if not (inputs / "raw" / w / "list.capture").exists():
            continue
        ident = str(9000000000 + rng.randrange(1000)) if w == "gitlab" else str(uuid.UUID(int=rng.getrandbits(128), version=4))
        if w == "gitlab":
            rec = {"id": int(ident), "title": "FABRICATED Frontend Engineer", "location": {"name": "Remote, FABRICATED"},
                   "first_published": "2026-12-01T00:00:00-05:00", "company_name": "GitLab"}
        else:
            rec = {"id": ident, "text": "FABRICATED Frontend Engineer", "categories": {"location": "FABRICATED"}, "workplaceType": "remote",
                   "createdAt": FABRICATED_MS, "descriptionPlain": "FABRICATED text about React and TypeScript.", "lists": [], "additionalPlain": ""}
        doc = _list_doc(inputs, w)
        (doc["jobs"] if w == "gitlab" else doc).append(rec)
        _put_list(inputs, w, doc)
        (inputs / "raw" / w / ("%s.capture" % ident)).write_text(json.dumps(rec, sort_keys=True), encoding="utf-8")
        _write_json(inputs / "raw" / w / ("%s.meta.json" % ident), {"worker": w, "kind": "detail", "id": ident, "status": 200, "reason": "ok",
                    "id_match": True, "fabricated": True, "attempts": 1, "bytes": 0, "capture_sha256": None, "url": "FABRICATED", "fetched_at": "tick"})
        with open(inputs / "raw" / w / "captures.jsonl", "a") as fh:
            fh.write(json.dumps({"kind": "detail", "id": ident, "capture_file": "raw/%s/%s.capture" % (w, ident), "capture_sha256": "",
                                 "meta_file": "raw/%s/%s.meta.json" % (w, ident), "meta_sha256": "", "status": 200, "bytes": 0, "url": "FABRICATED"}) + "\n")
        nc = load_json(inputs / ("new_candidates.%s.json" % w)) if (inputs / ("new_candidates.%s.json" % w)).exists() else {"candidates": []}
        nc["candidates"].append({"id": ident, "score": 5, "reasons": {"R1": 5}, "fabricated": True})
        _write_json(inputs / ("new_candidates.%s.json" % w), nc)
        muts.append({"op": "fabricated_new_posting", "worker": w, "id": ident, "fabricated": True})
    # M3: fabricated location change on one remaining detail capture
    rest = [(w, i) for (w, i) in pool if not any(m["id"] == i for m in muts) and (inputs / "raw" / w / ("%s.capture" % i)).exists()]
    if rest:
        w, ident = rest[rng.randrange(len(rest))]
        p = inputs / "raw" / w / ("%s.capture" % ident)
        rec = json.loads(p.read_text(encoding="utf-8"))
        if w == "gitlab":
            rec.setdefault("location", {})["name"] = "FABRICATED, Elsewhere"
        else:
            rec.setdefault("categories", {})["location"] = "FABRICATED, Elsewhere"
        p.write_text(json.dumps(rec, sort_keys=True), encoding="utf-8")
        muts.append({"op": "fabricated_location_change", "worker": w, "id": ident, "fabricated": True})
    for w in ("gitlab", "palantir"):
        if (inputs / "raw" / w / "captures.jsonl").exists():
            _rehash(inputs, w)
    return muts


def _diffs(before, after):
    def key(v):
        return (v["posting_id"], v["dimension"], v["claim"])
    b, a = {}, {}
    for v in before:
        b.setdefault(key(v), v)
    for v in after:
        a.setdefault(key(v), v)
    out = []
    for k in sorted(set(b) | set(a), key=str):
        x, y = b.get(k), a.get(k)
        if x is None or y is None or (x["label"], x["observed"]) != (y["label"], y["observed"]):
            out.append({"posting_id": k[0], "dimension": k[1], "claim": k[2], "before_label": x and x["label"], "after_label": y and y["label"],
                        "before_observed": x and x["observed"], "after_observed": y and y["observed"], "fabricated_difference": True})
    return out


def seeded_replay(run1_dir, out_dir, seed, project_root, reports_dir, run1_verdicts=None):
    """Run SR1-SR4. out_dir must not exist. Returns a result dict."""
    run1_dir, out_dir, reports_dir = Path(run1_dir), Path(out_dir), Path(reports_dir)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer")
    before_hash = tree_hash(run1_dir)
    real_notes_hash = sha256_file(run1_dir / "notes.json") if (run1_dir / "notes.json").exists() else None
    out_dir.mkdir(parents=True, exist_ok=False)
    stamp = {"run_kind": RUN_SEEDED, "seed": seed, "elapsed_real_days": 0, "banner": summary.SEEDED_BANNER, "network_requests": 0}
    write_json_new(out_dir / "stamp.json", stamp)
    # SR1
    inputs = out_dir / "inputs"
    _copy_inputs(run1_dir, inputs)
    muts = _mutations(inputs, seed)
    write_json_new(out_dir / "mutations.json", dict(stamp, mutations=muts))
    notes = NotesStore(out_dir / "notes.json", RUN_SEEDED, "seeded-%d" % seed, clock=FixedClock("seeded-tick"))
    notes.initialise()
    for v in sorted({c["posting_id"] for c in verifier.build_contexts(inputs, project_root, RUN_SEEDED)}):
        version, _ = notes.read()
        notes.write({"kind": "seeded_note", "worker": "seeded", "posting_id": v, "capture_index": [], "verdict_inputs": []}, version, "seeded")
    # SR2
    verdicts = verifier.verify_run(inputs, project_root, RUN_SEEDED)
    write_json_new(out_dir / "verdicts.json", {"run_kind": RUN_SEEDED, "verdicts": verdicts})
    # SR3
    claims = summary.claims_from_verdicts(verdicts, RUN_SEEDED)
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / ("seeded-summary-%d.json" % seed)).write_bytes(pretty_json({"run_kind": RUN_SEEDED, "banner": summary.SEEDED_BANNER, "claims": claims}))
    (reports_dir / ("seeded-summary-%d.md" % seed)).write_text(summary.render_summary(claims, RUN_SEEDED, "Examined postings: %d (fabricated inputs)." % len({c["posting_id"] for c in claims})), encoding="utf-8")
    # SR4
    results = claimcheck.check_claims(claims, {"project": project_root, "run": inputs})
    write_json_new(out_dir / "claimcheck.json", {"run_kind": RUN_SEEDED, "results": results})
    # supplementary: posting differences
    r1 = run1_verdicts if run1_verdicts is not None else verifier.verify_run(run1_dir, project_root, "real")
    diffs = _diffs(r1, verdicts)
    write_json_new(out_dir / "posting_differences.json", {"run_kind": RUN_SEEDED, "note": "Every difference was produced by a labelled fabricated mutation. None was observed in the world.", "differences": diffs})
    # supplementary: fresh is not true
    demo = {"run_kind": RUN_SEEDED, "demonstrated": False, "reason": "no fabricated 404 mutation was possible"}
    m1 = next((m for m in muts if m["op"].startswith("fabricated_404")), None)
    if m1:
        version, _ = notes.read()
        pid = "%s:%s" % ("GitLab" if m1["worker"] == "gitlab" else "Palantir", m1["id"])
        v, e = notes.write({"kind": "seeded_fresh_false_note", "worker": "seeded", "posting_id": pid, "capture_index": [], "verdict_inputs": [{"observation": "claims", "value": "live_at_fetch"}]}, version, "seeded")
        liveness = next(x for x in verdicts if x["posting_id"] == pid and x["dimension"] == "liveness")
        newest = notes.read()[1][-1]
        demo = {"run_kind": RUN_SEEDED, "demonstrated": True, "posting_id": pid, "latest_note": {"version": v, "written_at": newest["written_at"], "claims": "live_at_fetch"},
                "raw_evidence_status": load_json(inputs / "raw" / m1["worker"] / ("%s.meta.json" % m1["id"]))["status"], "verifier_label": liveness["label"],
                "verifier_observed": liveness["observed"], "conclusion": "The newest note (highest version, latest tick) claims the posting is live, but the raw evidence says otherwise. The verifier ignores notes, so the freshest claim did not win. Fresh is not true."}
    write_json_new(out_dir / "fresh_not_true.json", demo)
    after_hash = tree_hash(run1_dir)
    return {"out_dir": str(out_dir), "mutations": muts, "verdicts": len(verdicts), "claims": len(claims), "claimcheck_failures": [r for r in results if r["result"] == "FAIL"],
            "differences": len(diffs), "fresh_not_true": demo.get("demonstrated"), "run1_unchanged": before_hash == after_hash,
            "real_notes_unchanged": (sha256_file(run1_dir / "notes.json") == real_notes_hash) if real_notes_hash else None}
