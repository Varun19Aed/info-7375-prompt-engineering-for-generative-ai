# 4. Plan

*The plan was written before the code, in commit `514996f`: [`PREIMPLEMENTATION_CHECKPOINT.md`](../PREIMPLEMENTATION_CHECKPOINT.md), section 3. This page, written afterward by Claude, compares it with what happened.*

| Step | Planned | What happened |
|---|---|---|
| Label 14 postings | Before code | Done by the owner, [with ChatGPT facilitating](../evaluation/labels_note.md) |
| Write rules blind to the labels | Separate context | Done, but [not fully blind](../IMPLEMENTATION_REPORT.md) |
| Freeze, then compare | Yes | [Frozen](../runs/eval-1/decisions_frozen.sha256), committed, then [compared](../evaluation/COMPARISON.md) |
| Re-fetch, propose, **stop for the owner** | One proposal | The owner deferred it, so a second was built |
| Controlled failure | On a real approval | On a **synthetic** one, because PROP-1 was deferred ([why](../CONTROLLED_FAILURE_PROCEDURE.md)) |
| Recover, **stop for the owner** | New proposal | [PROP-2](../runs/live-2/proposal.md), approved |

**Budgets:** 5 requests, 5 postings per review, 24 hours per approval. **Stop conditions:** [`REGISTER.md`](../REGISTER.md), section 2.

Some stops are enforced by the [gates](gates.md). Nothing pauses the agent automatically: the owner must create `PAUSED` ([register, section 8](../REGISTER.md)).
