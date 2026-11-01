# Deterministic rule vs. labels: evaluation report

**Status: computed from saved files. Two evaluations: Part A on the original `labels/labels.csv`, Part B on `labels/labels_v2.csv`. Label provenance is NOT independent human labeling in either (see below).**

## Part A: original sample (`labels/labels.csv`)

## What was evaluated
- Rule: CONTRACT.md section 4, implemented in `jobagent/rules.py`. No model is involved.
- Postings: 20 real GitLab postings sampled (seeded) from `evidence/raw/gitlab_20261101T001413274591Z.json` (sha256 `60d347d0...dae5a`, fetched 2026-11-01T00:14:13Z).
- Labels: `labels/labels.csv`, 10 `dev` and 10 `heldout`.
- Command: `python -m jobagent evaluate` -> `evidence/experiments/rule_eval_20261101T003028940671Z.json`.
- Re-verified by `python scripts/check_evidence.py` (recomputes the metrics from the CSV and the evidence and compares them with the saved file: they match).

## Label provenance (read before quoting any number)
The labels were **initially AI-suggested**. The repository does not record whether, when or how much a human reviewed or changed them, so the column name `human_label` overstates what these values are. Do not describe them as independently hand-labeled. In addition, the label notes cite the persona's target-title list and skills, which are the same criteria the rule encodes, so agreement here measures consistency between two applications of one definition, not external validity.
TODO(human): state exactly what review you did (which rows, when) if you want to claim any human involvement.

## Results
| Split | n | correct | accuracy | tp | fp | fn | tn |
|---|---|---|---|---|---|---|---|
| dev | 10 | 9 | 0.90 | 0 | 0 | 1 | 9 |
| heldout | 10 | 10 | 1.00 | 0 | 0 | 0 | 10 |
| overall | 20 | 19 | 0.95 | 0 | 0 | 1 | 19 |

(Positive class = `relevant`. "Overall" is the sum of the two saved splits.)

## Why these numbers are weak evidence
- **Class balance:** 1 of 20 labels is `relevant`, and 0 of 20 postings are rule-relevant. The rule predicted `not_relevant` for all 20, so it never produced a positive. An "always `not_relevant`" predictor also scores 19/20 = 0.95. Accuracy therefore says almost nothing about whether the rule finds relevant postings; recall on `relevant` is 0 of 1 and precision is undefined.
- **Held-out is uninformative:** held-out contains 10 `not_relevant` labels, so 10/10 is what any predictor that says `not_relevant` would get.
- **Experience clause untested:** among the full real board, no posting whose title matched a contract phrase had an explicit years requirement parsed, so the experience comparison never changed a verdict on a real positive candidate.
- **Small n:** one posting is 10 points of accuracy within a split.

## The one disagreement (dev, posting 8698330002)
Title: "Fullstack Engineer (TypeScript), AI Engineering: Duo Client SDK". Rule: `not_relevant`, because the title contains none of the contract's phrases (`full stack`, `full-stack`, ...). Label: `relevant`. The rule followed CONTRACT.md literally; "Fullstack" (one word) is not in the phrase list. This is a gap between the contract wording and the labeler's intent, not an implementation bug. CONTRACT.md was deliberately left unchanged. On the full board, 5 titles have this shape: 8698330002, 8911684002, 8891836002, 8845277002, 8739391002.

## Rule behavior on all 238 real postings (descriptive, no ground truth)
- 238 valid, 0 invalid, 0 duplicate IDs.
- 4 rule-relevant: 8688078002, 8826920002, 8738179002, 8826965002. **None is in the original 20-posting `labels.csv` sample** (all four are in `labels_v2.csv`). Whether these four are truly relevant has not been adjudicated by a human. Two are "Software Engineer, Security Factory" titles that matched on a single skill word (JavaScript / Python) and may be worth a close look.
- 8 title-phrase matches; 32 postings with a skill match; 22 with a parsed years requirement.
- 2 `manual_review` flags, both on non-engineering postings (8638232002, 8872500002). The second quotes "a multi-year ... roadmap", which does not look like an experience requirement, so the parser flag looks like noise there. TODO(human): confirm by reading the posting text.

## Contract section 6 failure prediction
The contract predicted an ambiguous experience requirement could yield a wrong verdict. This evaluation neither confirms nor refutes it: no real title-matched posting exercised an ambiguous requirement. Do not cite this report as evidence either way.

## Part B: experiment sample (`labels/labels_v2.csv`)

Command: `python -m jobagent evaluate --labels labels/labels_v2.csv` -> `evidence/experiments/rule_eval_20261101T022409141742Z.json` (records `labels_file` and the labels sha256). Deterministic; no model was called. Labels: **AI-assisted, reviewed and finalized by the owner as a self-attested lock**; not independent human labels. The sample is stratified (4 rule-relevant, 4 of the 5 "Fullstack" near-miss titles, 12 random; seed 20261101), so it is biased toward the cases where the rule is interesting.

| Split | n | correct | accuracy | tp | fp | fn | tn |
|---|---|---|---|---|---|---|---|
| dev | 10 | 7 | 0.70 | 1 | 1 | 2 | 6 |
| heldout | 10 | 8 | 0.80 | 0 | 2 | 0 | 8 |

All 10 held-out labels are `not_relevant`, so held-out only measures false positives. Dev has 3 `relevant` labels.

The five disagreements (rule vs label):
- 8891836002 and 8911684002 ("Intermediate Fullstack Engineer (Ruby/Vue.js), Growth", dev): rule `not_relevant` (the contract's phrase list has `full stack` / `full-stack`, not `fullstack`), label `relevant`.
- 8738179002 ("Senior Software Engineer, Security Factory: Code Security", dev): rule `relevant` (title phrase `software engineer` + the skill word Python), label `not_relevant`.
- 8688078002 ("Intermediate Software Engineer, Security Factory: Vulnerability Management") and 8826965002 ("Staff Frontend Engineer"), both held-out: rule `relevant`, label `not_relevant`.

None of the five involves the experience clause: no posting in `labels_v2` has a parser `manual_review` flag and only one (8880947002, 5 years, irrelevant by title) has a years requirement above 4. The rule's errors come from the title-phrase list (false negatives for "Fullstack") and from accepting a `software engineer` title on a single incidental skill match (false positives).

## Rule vs Claude, on the same labels
Claude (both prompts, mostly Claude Code CLI) scored 9/10 dev and 10/10 or 9/10 held-out on these labels versus the rule's 7/10 and 8/10 (`reports/PROMPT_EXPERIMENT_REPORT.md`). Treat this as agreement with AI-assisted labels, not as proof that Claude is more correct than the rule: the labels and the judge may be correlated, and n = 10 per split.

## Contract section 6 prediction
CONTRACT.md predicted that an ambiguous experience requirement could give a wrong rule verdict. In the labeled data this was **neither observed nor tested** (see above). The observed rule failures are of a different kind (title-phrase gap and incidental skill match). The prediction was therefore not borne out on this data, and the data was not able to test it.
