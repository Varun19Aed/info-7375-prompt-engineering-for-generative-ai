# 6. Premortem

*Assembled by Claude after the run. The second column shows which risks were written down before any code existed, in commit `514996f`.*

| Risk | Written before? | Detection | What happened | Residual risk |
|---|---|---|---|---|
| A changed posting rides on an old approval | [Yes, the formal prediction](../CONTROLLED_FAILURE_PREDICTION.md) | Hash of each posting | **Triggered on purpose and caught** ([record](../CONTROLLED_FAILURE_RECORD.md)) | Wrong extraction from the raw page would pass both checks |
| A good skip rate hides one serious error | [Yes](../APPROVAL.md), section 7 | One owner SKIP blocks the list | None on the list, [but P06 was close](../results/rule_sensitivity.txt) | Depends on the labels |
| Salary missed, clearance ignored (JS4 defects) | [Yes](../PHASE1_REPORT.md), section 3 | Regression tests | Fixed: 192 of 192 ranges found | Unusual wording |
| Someone forges a decision | [Yes](../APPROVAL.md), section 9 | None | Not tested | **Open** |
| Posting text gives the agent orders | [Yes](../REGISTER.md), section 3 | Rules never obey text; test 12 | One invented attempt failed | Other wordings |
| The same approval is used twice | [Yes](../APPROVAL.md), A11 | One-time claim file | [Refused](../results/live2_second_attempt.txt) | Someone deletes the claim file |
| The proposal page says something false | **No** | Nothing caught it automatically | Found by reading: PROP-1 said no re-fetch was made ([correction](../runs/live-1/CORRECTION.md)) | Other sentences could be wrong |
| The gate does less than the policy says | **No** | None of 67 tests or 28 deliberate breaks | Found by the [review](../audit/REVIEW_OUTPUT.md). PROP-2 was not affected; fixed afterward | Gaps the review missed |
| Every test passes but the command crashes | **No** | A rehearsal | Fixed; a test now runs the real commands | Other untested paths |

The last three were not predicted. None was found by the tests: two came from using the output and one from the review.

What the run produced: [evidence](evidence.md)
