# Controlled failure: what happened, 2026-12-13

Written by Claude. **Everything here ran on copies with a SYNTHETIC approval and a SEEDED change.** No real approval was used, no employer changed a posting, and no shortlist was released.

| Step | Who | Evidence |
|---|---|---|
| Prediction, before any gate code | Owner's statements; technical table drafted by Claude | [`CONTROLLED_FAILURE_PREDICTION.md`](CONTROLLED_FAILURE_PREDICTION.md), commit `514996f` |
| Procedure and departures, before the run | Claude | [`CONTROLLED_FAILURE_PROCEDURE.md`](CONTROLLED_FAILURE_PROCEDURE.md) |
| Change seeded: P09 location, "New York, NY" to "Austin, TX" | Claude | [`demo/stage1_record_changed/SEEDED_MUTATION.txt`](demo/stage1_record_changed/SEEDED_MUTATION.txt) |
| Independent check with jq and shasum, **before the gate ran** | **Owner**, in their own terminal | [`control`](demo/owner_check_control.txt), [`stage 1`](demo/owner_check_stage1_record_changed.txt), [`stage 2`](demo/owner_check_stage2_proposal_rebuilt.txt) |
| Gate attempt, run once | Claude | [`demo/attempt_output.txt`](demo/attempt_output.txt), [`demo/observed.json`](demo/observed.json) |
| Prediction against result | Generated | [`demo/PREDICTION_VS_RESULT.md`](demo/PREDICTION_VS_RESULT.md) |

## Result

All 18 values predicted in section 3 of the prediction were observed. One prediction in section 6 was not; see [the corrections](#corrections-after-the-review).

| Copy | Owner's check | Gate | A gate that checks only the proposal ID |
|---|---|---|---|
| Control | PASS | Would release (checked only) | Accepts |
| Stage 1: P09 changed | FAIL, posting P09 | Refused, `RECORD_CHANGED` | **Accepts** |
| Stage 2: proposal rebuilt | FAIL, proposal | Refused, `FINGERPRINT_MISMATCH` | **Accepts** |

In stage 1 the proposal fingerprint still matched. Hashing only `proposal.json` would have missed the change; the separate hash of each posting caught it.

## Recovery

| Test, on new copies | Result |
|---|---|
| Same approval tried again | Refused: `RECORD_CHANGED`, `VOID` |
| Original P09 restored, same approval | Refused: `VOID`. Undoing the change does not revive it |
| Old approval tried on PROP-2 | Refused: `FINGERPRINT_MISMATCH` |
| PROP-2's records against the originals | Identical; the jq check passes |

Evidence: [`demo/recovery_output.txt`](demo/recovery_output.txt), [`demo/recovery_prop2_check.txt`](demo/recovery_prop2_check.txt). The technical recovery is complete. The **reviewed** recovery is the owner's own decision on PROP-2, made afterward: [`OWNER_FAILURE_REVIEW.md`](OWNER_FAILURE_REVIEW.md) states the cause, and [`DEC-2`](decisions/DEC-2.json) approves PROP-2. The owner discloses that ChatGPT helped word both.

## Limits

- The approval was synthetic, because the owner had deferred PROP-1. The demonstration accepted the synthetic reviewer in memory only.
- The failure was chosen in advance and the gate was built to catch it. This shows the check works on this change, not on every change.
- Claude wrote both the gate and the shell check. They share no code, but they share the written hashing rule and the saved records. If a record was extracted wrongly, both would agree and both would be wrong.
- PROP-2 was built before this demonstration, in answer to the owner's deferral, and serves as the recovery proposal.

## Corrections after the review

Added 2026-12-13, after the [fresh-session review](audit/REVIEW_OUTPUT.md). Nothing in `demo/` was changed.

- **Which gate was tested (finding 6).** The demonstration ran on the version PROP-1 was built with, kept in [`demo_code/`](demo_code/gate.py) (`gate.py` starts `211ee8e6`). PROP-2 was released by a later one, [`as_released/`](as_released/gate.py) (`81a7a8db`). Claude later ran the same two changes against the [released](results/audit_reproduction_released.txt) and [post-audit](results/audit_reproduction_corrected.txt) versions, lines F6. Both gave the same refusals. Those are regression checks, not a second supervised demonstration.
- **A recovery prediction that did not come out as written (finding 10).** Section 6 said the old approval, tried on the new proposal, "must be refused as `VOID`". The result was `FINGERPRINT_MISMATCH`. It was refused, but for a different reason, because Claude's recovery script did not carry the void marker over. With the marker, the released version reports both codes (lines F10).
- **Who wrote the check (finding 11).** The prediction says ChatGPT built the owner's command. The owner states that **ChatGPT supplied the direct `jq` and `shasum` commands** they ran. **Claude wrote the verification script**, whose output is saved. Claude had also sent direct commands for the same comparison; the output of the direct commands was not saved, so the files cannot show which were used. The use of Claude's script should have been listed in the procedure as a departure. (An earlier version of this note said Claude wrote all of the commands.)
- **Timing (finding 12).** The review questioned how much time the owner had to review the recovery before DEC-2. The records cannot settle it, and Claude offers no explanation.
