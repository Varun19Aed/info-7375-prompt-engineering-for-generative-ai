# Sampling report (completed; manual / Claude Code CLI conversations, not API calls)

**Source of every number:** `evidence/manual/results/sampling_sampling-20261101T011619968896Z.json` and the 20 import records `evidence/manual/imports/sampling-20261101T011619968896Z-NN.import.json`. Re-check with `python scripts/check_evidence.py`.

## What was run
| Field | Value |
|---|---|
| Plan | `sampling-20261101T011619968896Z`, created 2026-11-01T01:16:19Z UTC, seed 20261101 |
| Design | 5 postings x 4 conversations = **20 trials**, one baseline prompt (sha256 `1ac1b80e66c4...`), the exact prompt text exported as a packet per trial |
| Sources (**mixed**) | **16 trials Claude Code CLI** (`batch-run`, label `sonnet`, tool-recorded) + **4 trials Claude app** (label "Claude Sonnet", one import has the placeholder label `MODEL_NAME`; fresh-conversation status self-reported) |
| API calls | **None.** These were not Anthropic API calls and the CLI trials were not claude.ai web conversations. |
| Sampling parameters | Not controlled or recorded on either path |

## Selection rationale (recorded in the plan before the trials)
"Four rule-relevant postings and one borderline Fullstack Engineer posting." The four are the only postings the deterministic rule marked `relevant` among the 238 real GitLab postings; 8698330002 is a "Fullstack Engineer" title the rule marks `not_relevant` only because the contract's phrase list lacks the one-word "fullstack". The selection is purposive, not random; it says nothing about how often Claude and the rule agree on the whole board.

## Results per posting
| Posting | Title | Rule | Label (`labels_v2`, AI-assisted, self-attested) | Valid / 4 | Valid verdicts | Invalid |
|---|---|---|---|---|---|---|
| 8688078002 | Intermediate Software Engineer, Security Factory: Vulnerability Management | relevant | not_relevant (held-out) | 4 | not_relevant x4 | 0 |
| 8826920002 | Senior Frontend Engineer | relevant | relevant (dev) | 3 | relevant x3 | 1 |
| 8738179002 | Senior Software Engineer, Security Factory: Code Security | relevant | not_relevant (dev) | 3 | not_relevant x3 | 1 |
| 8826965002 | Staff Frontend Engineer | relevant | not_relevant (held-out) | 2 | relevant x1, not_relevant x1 | 2 |
| 8698330002 | Fullstack Engineer (TypeScript), AI Engineering: Duo Client SDK | not_relevant | not in `labels_v2` | 4 | relevant x4 | 0 |

## Separating the four questions
- **Format validity: 16 of 20 valid (80%).** All 4 invalid trials are Claude-app imports (trials of 8826965002 x2, 8826920002 x1, 8738179002 x1). Their saved text contains curly quotes (`“posting_id”`) and stray markup characters, consistent with copying rendered text; the strict validator recorded `invalid_json` and nothing was repaired. **All 16 Claude Code CLI trials were valid**, so all 16 valid verdicts come from the CLI. The invalid responses and the `MODEL_NAME` placeholder import are preserved unchanged.
- **Repeatability (verdict level):** among valid replies, 4 of 5 postings were unanimous (4/4, 4/4, 3/3, 3/3). Posting 8826965002 produced both verdicts (1 `relevant`, 1 `not_relevant`) from only 2 valid replies. **Wording level:** all 16 valid replies are textually different, so agreement is not copying.
- **Source support:** every valid reply passed the validator, which requires each cited resume value to exist in the persona and each quote to appear in the posting's title or description. This shows citations are grounded, not that the reasoning is right.
- **Correctness:** against the `labels_v2` labels available for 4 of the 5 postings, the valid verdicts match 3 postings' labels (8826920002, 8738179002, 8688078002) and the 8826965002 verdicts split (1 of 2 matches). The labels are AI-assisted and self-attested, so this is agreement with those labels, not ground truth.
- **Claude vs the rule:** Claude agreed with the rule on 4 of 16 valid verdicts. The disagreements are consistent, not random (Claude `not_relevant` on three "Software Engineer" postings the rule accepts on a title phrase plus an incidental skill word; Claude `relevant` 4/4 on the "Fullstack" posting the rule rejects on the phrase list).

## Caveat: possible lack of independence
Trials 2 and 4 of posting 8826965002 (`sampling-...-01` and `-04`) have **byte-identical** reply text (same sha256, both invalid). The cause is unknown. They are kept as two trials, as recorded; they do not affect any valid-verdict count. `check_evidence.py` flags this as a WARN.

## Limits
Mixed sources (the 4 app trials all failed validation, so the verdict statistics come from the CLI alone); 5 purposively chosen postings; n = 4 per posting; no sampling-parameter control; the CLI session carries Claude Code's system prompt and the owner's configuration; model labels are not resolved model IDs; no statistical test.
