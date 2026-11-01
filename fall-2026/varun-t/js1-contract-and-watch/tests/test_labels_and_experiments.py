import csv
import json
from pathlib import Path

import pytest

from jobagent.errors import JobAgentError
from jobagent.experiments import LABEL_COLUMNS, read_labels, sample_labels, score, write_labels_csv
from jobagent.models import Posting


def postings(n=60):
    out = []
    for i in range(1, n + 1):
        title = f"Frontend Engineer {i}" if i % 5 == 0 else f"Sales Role {i}"
        out.append(Posting(id=str(i), title=title, description="React and TypeScript." if i % 5 == 0 else "Selling.", url=f"https://x.test/{i}"))
    return out


def test_sampling_is_20_postings_10_dev_10_heldout_disjoint_and_deterministic(resume):
    a = sample_labels(postings(), resume, seed=7)
    b = sample_labels(postings(), resume, seed=7)
    assert a == b and len(a) == 20
    assert [r["split"] for r in a].count("dev") == 10 and [r["split"] for r in a].count("heldout") == 10
    assert len({r["posting_id"] for r in a}) == 20


def test_labels_are_blank_never_prefilled(resume, tmp_path):
    rows = sample_labels(postings(), resume, seed=1)
    assert all(r["human_label"] == "" for r in rows)
    path = tmp_path / "labels.csv"
    write_labels_csv(path, rows, {"file": "e.json", "sha256": "ab"})
    assert list(csv.DictReader(path.open()).fieldnames) == LABEL_COLUMNS
    with pytest.raises(FileExistsError):
        write_labels_csv(path, rows, {"file": "e.json", "sha256": "ab"})


def test_rule_verdict_is_not_leaked_into_the_csv(resume, tmp_path):
    path = tmp_path / "l.csv"
    write_labels_csv(path, sample_labels(postings(), resume, seed=1), {"file": "e.json", "sha256": "ab"})
    header = path.read_text().splitlines()[0]
    assert "rule" not in header and "claude" not in header and "model" not in header


def test_min_rule_relevant_stratification_is_opt_in(resume):
    rows = sample_labels(postings(), resume, seed=3, min_rule_relevant=6)
    n_rel = sum("Frontend" in r["title"] for r in rows)
    assert n_rel >= 6
    with pytest.raises(JobAgentError):
        sample_labels(postings(10), resume, seed=3, min_rule_relevant=10)


def fill(path, labels):
    rows = list(csv.DictReader(path.open()))
    for r, l in zip(rows, labels):
        r["human_label"] = l
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def test_read_labels_refuses_unlabeled_split_rather_than_reporting_metrics(resume, tmp_path):
    path = tmp_path / "l.csv"
    write_labels_csv(path, sample_labels(postings(), resume, seed=1), {"file": "e.json", "sha256": "ab"})
    with pytest.raises(JobAgentError, match="unlabeled"):
        read_labels(path, split="dev")


def test_read_labels_rejects_invalid_label_values(resume, tmp_path):
    path = tmp_path / "l.csv"
    write_labels_csv(path, sample_labels(postings(), resume, seed=1), {"file": "e.json", "sha256": "ab"})
    fill(path, ["yes"] * 20)
    with pytest.raises(JobAgentError, match="invalid label"):
        read_labels(path, split="dev")


def test_score_counts_invalid_predictions_as_wrong_and_computes_confusion():
    truth = {"1": "relevant", "2": "not_relevant", "3": "relevant", "4": "not_relevant"}
    preds = {"1": "relevant", "2": "relevant", "3": None, "4": "not_relevant"}  # 3 = invalid model output
    s = score(truth, preds)
    assert s["n"] == 4 and s["valid"] == 3 and s["correct"] == 2
    assert s["accuracy_all"] == 0.5 and s["accuracy_valid_only"] == pytest.approx(2 / 3)
    assert s["confusion"] == {"tp": 1, "fp": 1, "fn": 0, "tn": 1}


def test_score_refuses_empty():
    with pytest.raises(JobAgentError):
        score({}, {})


class ArmJudge:
    """Judge stand-in for one prompt arm: answers from a fixed per-posting verdict table."""

    def __init__(self, name, table, model="m", max_tokens=1):
        from jobagent.judge import JudgeOutcome, PromptSpec

        self.prompt, self.model, self.max_tokens, self.table, self.Outcome = PromptSpec(name, "t", "h" * 64), model, max_tokens, table, JudgeOutcome

    def __call__(self, posting, resume, purpose="evaluate"):
        v = self.table[posting.id]
        if v is None:
            return self.Outcome(False, None, ["schema: x"], "c", None, "")
        return self.Outcome(True, {"verdict": v}, [], "c", None, "")


def test_prompt_experiment_scores_both_arms_on_identical_postings(resume, tmp_path):
    ps = {p.id: p for p in postings(10)}
    rows = [{"posting_id": i, "human_label": "relevant" if int(i) % 2 else "not_relevant"} for i in ps]
    perfect = {i: r["human_label"] for i, r in zip(ps, rows)}
    flawed = {**perfect, "1": "not_relevant", "2": None}
    from jobagent.experiments import run_prompt_experiment

    res = run_prompt_experiment({"baseline": ArmJudge("baseline", flawed), "revision": ArmJudge("revision", perfect)}, rows, ps, resume, "dev", tmp_path)
    assert res["arms"]["baseline"]["scores"]["correct"] == 8 and res["arms"]["baseline"]["scores"]["valid"] == 9
    assert res["arms"]["revision"]["scores"]["accuracy_all"] == 1.0
    assert res["paired"]["revision_only_correct"] == 2 and Path(res["file"]).exists()


def test_prompt_experiment_refuses_arms_with_different_parameters(resume, tmp_path):
    from jobagent.experiments import run_prompt_experiment

    a, b = ArmJudge("baseline", {}), ArmJudge("revision", {}, model="other")
    with pytest.raises(JobAgentError):
        run_prompt_experiment({"baseline": a, "revision": b}, [], {}, resume, "dev", tmp_path)


def test_heldout_requires_explicit_confirmation(capsys):
    from jobagent.cli import main

    assert main(["prompt-experiment", "--split", "heldout"]) == 1
    assert "confirm-heldout" in capsys.readouterr().err


def test_fetch_failure_exits_nonzero_without_state(tmp_path, capsys, monkeypatch):
    from jobagent import cli
    from jobagent.errors import FetchError

    monkeypatch.setattr(cli, "fetch_board", lambda *a, **k: (_ for _ in ()).throw(FetchError("boom")))
    state = tmp_path / "state.json"
    assert cli.main(["fetch", "--state", str(state)]) == 1
    assert not state.exists() and "boom" in capsys.readouterr().err
