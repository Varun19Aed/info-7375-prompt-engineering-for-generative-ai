# Sign-off: Job-Search Agent 5

**LIMITED SIGN-OFF.** It covers the historical supervised run (PROP-1 to the release of PROP-2) and the checks listed under "Checked, by the owner". **It does not approve any release by the corrected gate.** Claude drafted this page from saved records; the owner authorized it.

## Checked, by the owner

| What | How | Record |
|---|---|---|
| 14 postings labelled KEEP or SKIP before any code existed | By hand, from the evidence worksheet, with ChatGPT facilitating | [`human_labels.csv`](evaluation/human_labels.csv) |
| The controlled failure: one unchanged copy and two changed ones | **By recomputation** with jq and shasum, before the gate ran. ChatGPT supplied the direct commands; Claude wrote the verification script that made these outputs | [Control: PASS](demo/owner_check_control.txt), [stage 1: FAIL](demo/owner_check_stage1_record_changed.txt), [stage 2: FAIL](demo/owner_check_stage2_proposal_rebuilt.txt) |
| PROP-1 and PROP-2, and postings P07, P09, P14, P02 and P12 | By reading; about 10 and 15 minutes, estimated | [`DEC-1`](decisions/DEC-1.json), [`DEC-2`](decisions/DEC-2.json) |
| PROP-2's fingerprint, its 14 postings and 6 evidence files match DEC-2 | **By recomputation**, with Claude's script: PASS | [8:46 pm](results/owner_final_checks.txt) |
| The released file is unchanged | **By recomputation:** SHA-256 starts `899773ce`, as in the [gate log](gate_log.jsonl) | [8:46 pm](results/owner_final_checks.txt) |
| The full test suite | **By running Claude's tests:** 84 tests, OK | [8:47 pm](results/owner_full_test_suite.txt) |
| Tests for the seven code defects | **By running Claude's tests:** 21 failures on the released code, as expected; OK on the corrected code | [8:46 pm](results/owner_final_checks.txt) |
| What the records say for 15 claims | **By running Claude's checker:** 15 of 15 | [8:46 pm](results/owner_final_checks.txt) |

**Run by the owner is not the same as written by the owner.** Claude wrote every automated test and checker here. The owner wrote none, and no test was written independently of Claude.

**Reported by the owner, output not saved:** the two hash test vectors, the direct jq commands in the controlled failure, and the owner's checks of DEC-1 and DEC-2 before the release.

**Accepted, not reproduced:** Claude's technical assessment of the [16 review findings](audit/OWNER_JUDGMENTS.md).

## Checked, by Claude only

The 38 deliberate breaks, the comparison with the labels, the check of the released file's warnings, the reproduction of the findings, and the link and privacy checks ([results](results/final_validation.txt)). Claude also wrote the code, so none of these is independent.

## Cleared by

| Gate | Who |
|---|---|
| Policy and labels, before the code | Varun Tadimeti, commit `514996f` |
| Live re-fetch | Varun Tadimeti, by message |
| PROP-1 | Varun Tadimeti: **deferred** |
| Controlled failure | Varun Tadimeti, after their own check |
| PROP-2 and its release | Varun Tadimeti: **approved** in DEC-2. The released version of the gate carried it out |
| Corrections after the review | Varun Tadimeti approved the plan. **No one has approved a release by the corrected gate** |

## Not checked

1. Whether the corrected gate works with a real approval. It has had none.
2. Who typed the decision files. Nothing in the project can prove it.
3. Whether either shortlisted employer, Palantir or GitLab, would sponsor a visa.
4. Whether every field in the saved records was extracted correctly from the original job-board responses. Claude compared only the titles of the three shortlisted jobs.
5. Whether the other 11 postings are still open. They were not fetched again.
6. The job boards' terms of use.
7. The dispute route. No instructor or TA has been asked to receive reports.
8. Every evidence link, by the owner. Claude's script found that the targets exist; the owner did not open them all.

## Not claiming

- That the agent screens accurately in general. It saw 14 chosen postings and disagreed with the owner on 4.
- That the evaluation was blind, or that any review was independent of Claude.
- That the owner independently reproduced the review findings.
- That the three jobs suit anyone, or are still open.
- That the gate has no other defects.
- That DEC-2 covers the corrected code.

```text
Signed (limited, as stated above): Varun Tadimeti, December 13, 2026
```

*Claude entered this line on the owner's written instruction: "I authorize a limited sign-off covering the historical supervised run and the properties I personally verified. I do not approve a new release using the corrected gate."*
