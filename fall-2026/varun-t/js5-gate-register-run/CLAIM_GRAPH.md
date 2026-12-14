# Claim-to-evidence graph

Drafted by Claude on 2026-12-13 and corrected the same day after the [review](audit/FINDINGS_VERIFICATION.md). "Gate" in C1 to C5 means the released version, in [`as_released/`](as_released/gate.py). An edge says "this record bears on this claim". Open the record before trusting the edge. [`check_claims.py`](checks/check_claims.py) opens each record and tests what it says ([output](results/claim_check.txt)); Claude wrote it, and it cannot judge the gaps.

```mermaid
flowchart LR
  R["The owner can rely on this one shortlist, with its warnings"] --> A["The list is what was approved"]
  R --> S["The screening followed the owner's rules"]
  R --> F["A stale approval is refused"]
  A --> C1 & C2 & C3
  S --> C4 & C5 & C6
  F --> C7 & C8 & C9
  C1["C1 exact approval"] --> D2[("decisions/DEC-2.json")]
  C2["C2 warnings kept"] --> V[("live2_release_verification.txt")]
  C3["C3 released once"] --> L[("gate_log.jsonl")]
  C4["C4 skip rate 64.29%"] --> E[("decisions_frozen.json")]
  C5["C5 no owner SKIP listed"] --> E
  C6["C6 on the board when fetched"] --> W[("runs/live-1/raw")]
  C7["C7 owner's jq check caught it"] --> O[("demo/owner_check_*.txt")]
  C8["C8 gate refused it"] --> G[("demo/observed.json")]
  C9["C9 old approval stays dead"] --> Y[("demo/recovery_output.txt")]
```

## Supported, within the stated gap

| # | Claim | Record | Made by | Decision owner | Residual gap |
|---|---|---|---|---|---|
| C1 | The owner approved exactly PROP-2 | [`DEC-2.json`](decisions/DEC-2.json); [jq check](results/dec2_independent_check.txt) | Owner; saved check run by Claude | Owner | Nothing proves who typed the file. The owner reports running the check before release; that output was not saved. The recorded times leave under 18 minutes between PROP-2 and DEC-2, which claims 15. The owner says that figure is an estimate ([finding 12, inconclusive](packet/audit-note.md)) |
| C2 | The released file shows every warning, listed requirement and limitation in the proposal | [`verification`](results/live2_release_verification.txt); [`shortlist.md`](runs/live-2/released/shortlist.md) | [Script](checks/added_after_review/release_check.py) separate from the gate, saved only after the review | Owner | Only warnings the agent found |
| C3 | One file was released, and a second attempt was refused | [`gate_log.jsonl`](gate_log.jsonl); [`second attempt`](results/live2_second_attempt.txt) | Gate | Owner | The log is written by the gate itself |
| C4 | It skipped 9 of 14, **64.29%** | [`COMPARISON.md`](evaluation/COMPARISON.md); [`frozen decisions`](runs/eval-1/decisions_frozen.json) | Agent, frozen first | Owner | 14 chosen postings. Skipping everything would score 100% |
| C5 | No posting the owner labelled SKIP was shortlisted | [`COMPARISON.md`](evaluation/COMPARISON.md); [`human_labels.csv`](evaluation/human_labels.csv) | Agent and owner | Owner | Depends on one reading of one rule for [P06](results/rule_sensitivity.txt) |
| C6 | All three shortlisted jobs were on their boards at 23:56 UTC, 2026-12-13 | [`P07`](runs/live-1/raw/P07.json), [`P09`](runs/live-1/raw/P09.json), [`P14`](runs/live-1/raw/P14.json), [`refetch.json`](runs/live-1/refetch.json) | Re-fetch | Owner | True for that minute. A listed job may not be accepting applicants |
| C7 | The owner's check caught the changed posting before the gate ran | [`stage 1`](demo/owner_check_stage1_record_changed.txt), [`stage 2`](demo/owner_check_stage2_proposal_rebuilt.txt) | Owner, with jq and shasum | Owner | Claude wrote the script behind these saved outputs. The owner also ran direct commands supplied by ChatGPT, whose output was not saved |
| C8 | The gate refused both changed copies and released nothing | [`PREDICTION_VS_RESULT.md`](demo/PREDICTION_VS_RESULT.md) | Gate in the [PROP-1 version](demo_code/gate.py), synthetic approval | Owner | One kind of change. The released and post-audit versions gave the same refusals in [regression checks by Claude](results/audit_reproduction_corrected.txt), not in the formal demonstration |
| C9 | The old approval stayed void after the original was restored | [`recovery_output.txt`](demo/recovery_output.txt) | Gate, synthetic approval | Owner | Tested on copies |
| C10 | The gate can say "not yet" | [`DEC-1.json`](decisions/DEC-1.json), and test 04 in [`tests_run10.txt`](results/tests_run10.txt) | Owner; tests | Owner | Refusal and escalation were tested on invented data only |
| C11 | In the post-audit version, removing any one of 38 safeguards makes a test fail | [`break_the_gate_run13.txt`](results/break_the_gate_run13.txt) | Claude | Owner | Only breaks Claude thought of. The released version passed 28 of 28 and **still had seven defects** |
| C12 | All 192 stated salary ranges in the saved Palantir data are found; JS4 hid 56 | [`tests_run10.txt`](results/tests_run10.txt) | Test 20 | Owner | One employer. The test's own pattern decides what counts as "stated" |
| C13 | Three live requests were made | [`requests.jsonl`](runs/live-1/requests.jsonl) | Agent | Owner | The log is written by the code it describes |
| C14 | The seven code defects from the review are corrected in the post-audit version | [Same tests failing on the released code](results/audit_tests_on_released_code.txt), [and passing on the corrected code](results/audit_tests_on_corrected_code.txt) | Claude | Owner | Invented approvals only. Claude wrote the fix and the tests |
| C15 | `as_released/` is the version DEC-2 was bound to | [`verify_snapshots.txt`](results/verify_snapshots.txt) | Script | Owner | Shows the files match, not that they are correct |

## Marked unsupported

| Claim | Why it is not made |
|---|---|
| The three jobs suit the persona | The persona lists no skills. P14 requires Ruby on Rails; P07's requirements do not name frontend work |
| Any of these employers would sponsor a visa | No posting mentions it |
| The post-audit gate works with a real approval | None has been given. DEC-2 was used by the released version |
| The agent screens accurately in general | 14 chosen postings, and 4 disagreements with the owner |
| Five postings is a realistic limit for one review | The only measurements are the owner's own estimates, 10 and 15 minutes for five postings |
| No one outside was contacted by any means | The code has no such function, but only this project was examined |

**DEC-2 is not evidence of fit.** Its reason speaks as the owner ("my target", "which I currently lack"), not as the fictional persona, and says the roles "remain relevant". It records a decision, not a checked claim.

## Orphan claim, removed

**"The owner ran both hash test vectors before any code existed."**

- **Where it was:** [`SOURCES.md`](SOURCES.md) said the owner "ran both hash checks".
- **What was looked for:** `checks/owner_vector_output.txt`, the file meant to hold that output. It was never saved. The only trace is the owner's message, quoted by Claude in [`VECTOR_VERIFICATION.md`](checks/VECTOR_VERIFICATION.md).
- **What was done:** the claim was removed from `SOURCES.md` and is not used in the README or the packet. The owner's later checks **are** saved, and support C7 instead.

**Narrowed:** "every shortlisted job is live" became C6, "on their boards at 23:56 UTC".
**Corrected:** PROP-1's page said no re-fetch had been made. The record showed three requests ([`CORRECTION.md`](runs/live-1/CORRECTION.md)).
