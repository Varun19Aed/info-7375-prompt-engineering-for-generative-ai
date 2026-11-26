import csv
import json
import re
from pathlib import Path
from engine import load, score

def candidate_score(posting):
    result = score(posting)

    hits = result["technologies"].copy()

    if "React" in hits:
        if not re.search(r"\bReact\b", posting["description"]):
            hits.remove("React")

    reasons = result["reasons"].copy()
    reasons["R3"] = min(4, len(hits))

    total = sum(reasons.values())

    return {
        "score": total,
        "keep": total >= 5,
        "reasons": reasons,
        "technologies": hits
    }

def evaluate(rows, lookup, scorer):
    metrics = dict(tp=0, tn=0, fp=0, fn=0, excluded=0)

    for row in rows:
        label = row["human_relevant"]

        if label not in ("0", "1"):
            metrics["excluded"] += 1
            continue

        actual = label == "1"
        predicted = scorer(lookup[row["id"]])["keep"]

        if actual and predicted:
            metrics["tp"] += 1
        elif not actual and not predicted:
            metrics["tn"] += 1
        elif predicted:
            metrics["fp"] += 1
        else:
            metrics["fn"] += 1

    n = sum(metrics[k] for k in ("tp", "tn", "fp", "fn"))
    metrics["evaluated"] = n
    metrics["accuracy"] = (
        (metrics["tp"] + metrics["tn"]) / n if n else None
    )

    return metrics

if __name__ == "__main__":
    postings = load()
    lookup = {p["id"]: p for p in postings}

    with open("reports/heldout.csv") as f:
        rows = list(csv.DictReader(f))

    if any(not r["human_relevant"].strip() for r in rows):
        raise SystemExit("Complete held-out labels first.")

    changed = []

    for p in postings:
        before = score(p)
        after = candidate_score(p)

        if before["score"] != after["score"]:
            changed.append({
                "id": p["id"],
                "title": p["title"],
                "before": before["score"],
                "after": after["score"],
                "decision_changed": before["keep"] != after["keep"]
            })

    report = {
        "change": "Case-sensitive React matching only",
        "baseline": evaluate(rows, lookup, score),
        "candidate": evaluate(rows, lookup, candidate_score),
        "population_score_changes": len(changed),
        "population_decision_changes": sum(
            p["decision_changed"] for p in changed
        ),
        "changed_postings": changed
    }

    Path("reports/experiment.json").write_text(
        json.dumps(report, indent=2)
    )

    print(json.dumps(report, indent=2))
