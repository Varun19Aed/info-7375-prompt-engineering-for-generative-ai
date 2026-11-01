"""Hand-label CSV, rule-vs-human evaluation, sampling experiment, and baseline-vs-revision prompt experiment.
Nothing here invents labels or metrics: unlabeled rows make a split unusable instead of being skipped."""
import csv
import hashlib
import json
import random
from collections import Counter
from datetime import datetime
from pathlib import Path

from jobagent import config
from jobagent.errors import JobAgentError
from jobagent.evidence import load_evidence, stamp, utcnow
from jobagent.models import Posting, Resume, parse_postings
from jobagent.rules import rule_verdict

LABEL_COLUMNS = ["posting_id", "split", "title", "url", "source_evidence", "source_sha256", "human_label", "human_notes"]
LABELS = ("relevant", "not_relevant")
PER_SPLIT = 10


def sample_labels(postings: list[Posting], resume: Resume, seed: int, min_rule_relevant: int = 0, extra_ids=(), min_extra: int = 0) -> list[dict]:
    """Seeded draw of 10 dev + 10 held-out postings. Two opt-in strata are drawn first and split evenly between the
    splits: `min_rule_relevant` rule-relevant postings, and `min_extra` postings from the caller-supplied `extra_ids`.
    Both make the sample depend on how the pools were chosen: documented selection bias."""
    if len(postings) < 2 * PER_SPLIT:
        raise JobAgentError(f"need at least {2 * PER_SPLIT} valid postings, have {len(postings)}")
    by_id = {p.id: p for p in sorted(postings, key=lambda p: int(p.id))}
    rng = random.Random(seed)
    relevant = [i for i, p in by_id.items() if rule_verdict(p, resume).verdict == "relevant"]
    extra = [i for i in dict.fromkeys(extra_ids) if i in by_id]
    picked, taken = {"dev": [], "heldout": []}, set()
    for name, pool, minimum in (("rule-relevant", relevant, min_rule_relevant), ("extra", extra, min_extra)):
        k = minimum // 2
        pool = [i for i in pool if i not in taken]
        if len(pool) < 2 * k:
            raise JobAgentError(f"only {len(pool)} {name} postings available, need {2 * k}")
        rng.shuffle(pool)
        picked["dev"] += pool[:k]
        picked["heldout"] += pool[k : 2 * k]
        taken.update(pool[: 2 * k])
    rest = [i for i in by_id if i not in taken]
    rng.shuffle(rest)
    need = PER_SPLIT - len(picked["dev"])
    picked["dev"] += rest[:need]
    picked["heldout"] += rest[need : need + PER_SPLIT - len(picked["heldout"])]
    return [
        {"posting_id": i, "split": split, "title": by_id[i].title, "url": by_id[i].url, "human_label": "", "human_notes": ""}
        for split in ("dev", "heldout")
        for i in sorted(picked[split], key=int)
    ]


def write_labels_csv(path: Path, rows: list[dict], source: dict) -> None:
    with open(path, "x", newline="") as f:  # never overwrite hand labels
        w = csv.DictWriter(f, fieldnames=LABEL_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({**r, "source_evidence": source["file"], "source_sha256": source["sha256"]})


def read_labels(path: Path, split: str | None = None) -> list[dict]:
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != LABEL_COLUMNS:
            raise JobAgentError(f"{path}: unexpected columns {reader.fieldnames}")
        rows = list(reader)
    ids = [r["posting_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise JobAgentError(f"{path}: duplicate posting_id rows")
    counts = Counter(r["split"] for r in rows)
    if counts != Counter({"dev": PER_SPLIT, "heldout": PER_SPLIT}):
        raise JobAgentError(f"{path}: expected {PER_SPLIT} dev and {PER_SPLIT} heldout rows, found {dict(counts)}")
    chosen = [r for r in rows if split in (None, r["split"])]
    unlabeled = [r["posting_id"] for r in chosen if r["human_label"].strip() == ""]
    if unlabeled:
        raise JobAgentError(f"{len(unlabeled)} unlabeled row(s) in split {split or 'all'} (e.g. {unlabeled[:3]}); label them by hand first. No metrics will be produced from partial labels.")
    bad = [(r["posting_id"], r["human_label"]) for r in chosen if r["human_label"].strip() not in LABELS]
    if bad:
        raise JobAgentError(f"invalid label value(s) {bad[:3]}; allowed: {LABELS}")
    return chosen


def score(truth: dict, preds: dict) -> dict:
    """Invalid/missing predictions (None) count as wrong in accuracy_all and are excluded from the confusion matrix."""
    if not truth:
        raise JobAgentError("nothing to score")
    valid = {i: p for i, p in preds.items() if p is not None}
    correct = sum(1 for i, p in valid.items() if p == truth[i])
    conf = Counter()
    for i, p in valid.items():
        conf[("t" if p == truth[i] else "f") + ("p" if p == "relevant" else "n")] += 1
    return {
        "n": len(truth),
        "valid": len(valid),
        "correct": correct,
        "accuracy_all": correct / len(truth),
        "accuracy_valid_only": correct / len(valid) if valid else None,
        "confusion": {"tp": conf["tp"], "fp": conf["fp"], "fn": conf["fn"], "tn": conf["tn"]},
    }


def load_labeled_postings(rows: list[dict]) -> dict[str, Posting]:
    """Resolve labeled IDs against the saved evidence named in the CSV, verifying the recorded hash."""
    out = {}
    for rel in {r["source_evidence"] for r in rows}:
        ev = load_evidence(config.ROOT / rel)
        wanted = {r["source_sha256"] for r in rows if r["source_evidence"] == rel}
        if wanted != {ev.meta["sha256"]}:
            raise JobAgentError(f"{rel}: sha256 differs from the one recorded in the labels CSV")
        out.update({p.id: p for p in parse_postings(json.loads(ev.raw)).postings})
    missing = [r["posting_id"] for r in rows if r["posting_id"] not in out]
    if missing:
        raise JobAgentError(f"labeled postings missing from evidence: {missing}")
    return out


def _save(out_dir: Path, name: str, now: datetime, data: dict) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}_{stamp(now)}.json"
    with open(path, "x") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def run_rule_evaluation(rows: list[dict], postings: dict[str, Posting], resume: Resume, out_dir: Path, now: datetime | None = None, labels_path: Path | None = None) -> dict:
    now = now or utcnow()
    result = {"kind": "rule_vs_human", "created_at": now.isoformat(), "splits": {}}
    if labels_path is not None:  # which labels file was scored (older result files lack this; they used labels/labels.csv)
        p = Path(labels_path).resolve()
        result["labels_file"] = str(p.relative_to(Path(config.ROOT).resolve())) if p.is_relative_to(Path(config.ROOT).resolve()) else str(p)
        result["labels_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    for split in ("dev", "heldout"):
        sub = [r for r in rows if r["split"] == split]
        if not sub:
            continue
        truth = {r["posting_id"]: r["human_label"].strip() for r in sub}
        preds = {i: rule_verdict(postings[i], resume).verdict for i in truth}
        result["splits"][split] = score(truth, preds)
    result["file"] = str(_save(out_dir, "rule_eval", now, result))
    return result


def run_sampling(judge, posting: Posting, resume: Resume, n: int, out_dir: Path, now: datetime | None = None) -> dict:
    """n independent stateless requests for the same posting and prompt; each is logged by the Judge."""
    now = now or utcnow()
    calls = []
    for _ in range(n):
        o = judge(posting, resume, purpose="sampling")
        calls.append({"call_id": o.call_id, "ok": o.ok, "verdict": o.judgment["verdict"] if o.ok else None, "errors": o.errors, "call_log": o.call_log})
    result = {
        "kind": "sampling",
        "created_at": now.isoformat(),
        "posting_id": posting.id,
        "prompt": judge.prompt.name,
        "prompt_sha256": judge.prompt.sha256,
        "requested_model": judge.model,
        "n_requests": n,
        "rule_verdict": rule_verdict(posting, resume).verdict,
        "valid_responses": sum(c["ok"] for c in calls),
        "verdict_counts": dict(Counter(c["verdict"] or "invalid" for c in calls)),
        "calls": calls,
    }
    result["file"] = str(_save(out_dir, f"sampling_{posting.id}", now, result))
    return result


def run_prompt_experiment(judges: dict, rows: list[dict], postings: dict[str, Posting], resume: Resume, split: str, out_dir: Path, now: datetime | None = None) -> dict:
    """`judges` maps arm name -> Judge. Both arms must share model and max_tokens; only the prompt differs."""
    now = now or utcnow()
    arms = list(judges)
    if len({(j.model, j.max_tokens) for j in judges.values()}) != 1:
        raise JobAgentError("arms must use identical model and max_tokens")
    truth = {r["posting_id"]: r["human_label"].strip() for r in rows}
    result = {
        "kind": "prompt_experiment",
        "split": split,
        "created_at": now.isoformat(),
        "fixed_parameters": {"requested_model": judges[arms[0]].model, "max_tokens": judges[arms[0]].max_tokens, "posting_ids": sorted(truth, key=int), "calls_per_posting_per_arm": 1},
        "arms": {},
    }
    preds = {}
    for arm in arms:
        per, preds[arm] = [], {}
        for pid in sorted(truth, key=int):
            o = judges[arm](postings[pid], resume, purpose=f"prompt-experiment:{split}:{arm}")
            preds[arm][pid] = o.judgment["verdict"] if o.ok else None
            per.append({"posting_id": pid, "human_label": truth[pid], "prediction": preds[arm][pid], "call_id": o.call_id, "errors": o.errors})
        result["arms"][arm] = {"prompt_sha256": judges[arm].prompt.sha256, "scores": score(truth, preds[arm]), "per_posting": per}
    if len(arms) == 2:
        a, b = arms
        right = lambda arm, i: preds[arm][i] == truth[i]
        result["paired"] = {
            "both_correct": sum(right(a, i) and right(b, i) for i in truth),
            f"{a}_only_correct": sum(right(a, i) and not right(b, i) for i in truth),
            f"{b}_only_correct": sum(right(b, i) and not right(a, i) for i in truth),
            "neither_correct": sum(not right(a, i) and not right(b, i) for i in truth),
        }
    result["file"] = str(_save(out_dir, f"prompt_experiment_{split}", now, result))
    return result
