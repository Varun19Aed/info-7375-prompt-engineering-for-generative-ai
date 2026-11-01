# Prompt experiment report (baseline vs one-line revision; manual / Claude Code CLI conversations, not API calls)

**Source of every number:** `evidence/manual/results/experiment_dev_experiment-dev-20261101T014203668774Z.json` and `.../experiment_heldout_experiment-heldout-20261101T020826257749Z.json`, from the import records in `evidence/manual/imports/`.

## Summary
- **Development (10 postings):** baseline **9/10**, revised **9/10**, with identical predictions on every posting. This split mixes sources (16 Claude Code CLI + 4 Claude app).
- **Held-out (10 postings):** baseline **10/10**, revised **9/10** (one false positive, 8826965002). Claude Code CLI only.
- **Held-out limitation:** all 10 held-out labels are `not_relevant`, so held-out accuracy only measures false positives, and positive-class performance cannot be evaluated on held-out data.
- **Expectation:** before the experiment I expected the revised prompt to perform better (documented retrospectively below). The results do not support that expectation, and they cannot show the revised prompt is worse either: the dev difference is zero, the held-out difference is one posting in the opposite direction, and that one posting also received both verdicts under identical prompts in the sampling experiment.
- Labels are AI-assisted and self-attested, not independently human-created.

## Design (fixed before the runs, enforced by the tool)
- Baseline `prompts/baseline.txt` (sha256 `1ac1b80e66c4...`) vs revision `prompts/revision.txt` (`afae6ea2fc46...`): exactly one line differs (instruction 4, enforced by a test). Baseline 4: "If the posting states a minimum number of years of experience, compare it to the candidate's years_experience." Revision 4: "If the posting states a minimum number of years of experience greater than the candidate's years_experience, the verdict must be \"not_relevant\"."
- Labels: `labels/labels_v2.csv` (sha256 `b50e974343eb...`), 10 dev + 10 held-out. **AI-assisted; reviewed and finalized by the owner as a self-attested lock** (2026-11-01T01:40:00Z). Not independently human-created.
- One conversation per posting per arm (20 per split). Both plans (created 01:42:03Z dev, 02:08:26Z held-out) record identical prompt hashes and the same labels hash; export refuses changed prompts. The held-out plan could only be created after the dev result existed (02:07:40Z).
- Hypothesis: see "Expectation (documented retrospectively)" below. It was **not** pre-registered.

## Expectation (documented retrospectively)
Before running the prompt experiment I expected the revised prompt to perform better than the baseline. This is the project owner's own statement, given to Claude Code after the experiment had been run. **It is not a pre-registered hypothesis:** there is no verified record from before the runs that it was written down, and nothing in the repository shows when the expectation was formed. It is recorded here only so the expectation is not hidden, and it should be read as a retrospective statement, not as a test that was set up in advance.

Why I expected improvement, and what specific improvement I expected: unknown; not recorded and not independently verified. The revision itself is one changed instruction (line 4, quoted above); the prompt files are unchanged and their hashes are recorded in the plans.

## Results
| Split | Sources | Arm | n | valid | correct | accuracy | tp / fp / fn / tn |
|---|---|---|---|---|---|---|---|
| dev | **mixed**: 16 Claude Code CLI + 4 Claude app | baseline | 10 | 10 | 9 | 0.90 | 3 / 1 / 0 / 6 |
| dev | same | revision | 10 | 10 | 9 | 0.90 | 3 / 1 / 0 / 6 |
| held-out | Claude Code CLI only (20) | baseline | 10 | 10 | 10 | 1.00 | 0 / 0 / 0 / 10 |
| held-out | same | revision | 10 | 10 | 9 | 0.90 | 0 / 1 / 0 / 9 |

Paired: dev, both correct 9, neither correct 1 (identical predictions on all 10; both wrongly said `relevant` for 8861748002 "People Systems Engineer"). Held-out: both correct 9, baseline only 1, revision only 0 (revision false positive on 8826965002 "Staff Frontend Engineer"). Result files record the `mixed` flag and per-source counts.

## What this does and does not show
- **No evidence the revision helps or hurts.** Dev predictions were identical. The only difference (held-out, 8826965002) is one posting out of 10, and **the same posting received both verdicts in the sampling experiment under identical prompts** (1 `relevant`, 1 `not_relevant`), so the gap is within observed run-to-run variability. One trial per arm cannot separate prompt effect from sampling noise.
- **The experiment could barely test the revision's instruction.** Only 1 of the 20 labeled postings has a parsed years requirement above the persona's 4 years (8880947002, Senior Solutions Architect, 5 years, held-out, irrelevant by title anyway), and none has a parser `manual_review` flag.
- **Held-out has no positives:** all 10 held-out labels are `not_relevant`, so held-out accuracy only measures false positives; positive-class performance cannot be evaluated. A prompt that always answered `not_relevant` would score 10/10.
- **Dev mixes two sources** (Claude app vs Claude Code CLI), which are not directly comparable; `manual-score` refused to score it until `--allow-mixed-sources` was used, and the saved result is marked mixed. Held-out is CLI-only.
- **Labels and the model may be correlated** (AI-assisted labels, Claude as the judge).
- n = 10 per split: one posting = 10 points; no statistical test was run.

## Frozen-artifact checks
Prompts unchanged between plans (same hashes); labels hash equals the lock; held-out was planned after dev scoring; nothing was re-run to change a result. Re-verify with `python scripts/check_evidence.py`.
