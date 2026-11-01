# Sampling report (TEMPLATE: nothing below has been run or judged)

> If the conversations were manual (fresh claude.ai chats, the `manual-*` commands): say so, give the model label you used (self-reported), state that fresh-conversation status is self-attested, and never call them API calls. Source files are under `evidence/manual/results/` and `evidence/manual/imports/`.

Fill this from `evidence/experiments/sampling_<posting_id>_<timestamp>.json`. Copy numbers from that file; do not estimate.

| Field | Value |
|---|---|
| Posting ID | TODO(human) |
| Posting title | TODO(human) |
| Command run | `python -m jobagent sample --evidence <file> --posting-id <id> --n <N>` |
| Result file | TODO(human) |
| Requested model / `response_model` values in the call logs | TODO(human) |
| Prompt name + sha256 | TODO(human) |
| N independent requests | TODO(human) |
| Valid responses (passed validation) | TODO(human) |
| Verdict counts (`relevant` / `not_relevant` / `invalid`) | TODO(human) |
| Deterministic rule verdict for this posting | TODO(human) |

## What varied between the N responses?
TODO(human): verdicts, cited evidence, justification wording. Quote call IDs.

## Interpretation
TODO(human). Notes for honest reading:
- Each request is stateless and identical; no `temperature` is sent (not accepted by the default model), so variation is the model's own.
- N is small; do not present a verdict split as a probability.
- A validation failure is a result, not noise to drop; report it.

## Sign-off
- [ ] I read the call logs listed above (not only the summary file). TODO(human): initials/date
