# Prompt experiment report (TEMPLATE: nothing below has been run or judged)

> If the conversations were manual (fresh claude.ai chats, the `manual-*` commands): say so, give the model label you used (self-reported), state that fresh-conversation status is self-attested, and never call them API calls. Source files are under `evidence/manual/results/` and `evidence/manual/imports/`.

Compares `prompts/baseline.txt` with `prompts/revision.txt`. The two files differ by exactly one instruction line (enforced by `tests/test_privacy_and_prompts.py`).

## Pre-registration (write BEFORE running anything)
- Changed instruction (line 4), baseline: "If the posting states a minimum number of years of experience, compare it to the candidate's years_experience."
- Changed instruction (line 4), revision: "If the posting states a minimum number of years of experience greater than the candidate's years_experience, the verdict must be \"not_relevant\"."
- Hypothesis: TODO(human) (state which direction you expect and why, before seeing results)
- Labeling guideline used for `human_label`: TODO(human)
- Date hypothesis written: TODO(human)

## Fixed across both arms
Model, `max_tokens`, resume, posting set, one request per posting per arm, no sampling parameters. Values are recorded under `fixed_parameters` in the result file.

## Results (copy from `evidence/experiments/prompt_experiment_<split>_<timestamp>.json`)
| Split | Arm | n | valid | correct | accuracy (invalid = wrong) | accuracy (valid only) | tp / fp / fn / tn |
|---|---|---|---|---|---|---|---|
| dev | baseline | TODO | TODO | TODO | TODO | TODO | TODO |
| dev | revision | TODO | TODO | TODO | TODO | TODO | TODO |
| heldout | baseline | TODO | TODO | TODO | TODO | TODO | TODO |
| heldout | revision | TODO | TODO | TODO | TODO | TODO | TODO |

Paired counts (`paired` in the result file): TODO(human)

## Held-out discipline
- [ ] Held-out was run once, after the revision was frozen. TODO(human): date, result file
- Any prompt edit after seeing held-out results invalidates this experiment.

## Interpretation and limits
TODO(human). With 10 postings per split, one posting is 10 percentage points; say what the data can and cannot support.

## Sign-off
- [ ] I labeled every row myself, without looking at rule or model output. TODO(human): date
