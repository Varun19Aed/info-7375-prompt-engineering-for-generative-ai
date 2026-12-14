# Frictional: Job-Search Agent 5

**AI-assisted, then reviewed and confirmed by Varun Tadimeti on 2026-12-13.** The main points come from Varun's notes, drafted with ChatGPT's help. Claude wrote them up in the first person from dated records and added the first entry and the "Evidence" lines. It was assembled the same evening, **not kept during the work**. Times are Eastern, from commits and saved files. No hours are estimated beyond those the owner recorded. After the review, two things were updated: who supplied the commands in the 7:52 pm entry, and the last entry.

## 2026-12-13, before 6:26 pm: policy, labels and prediction

- **I tried:** to set the rules and label 14 postings before any code existed, with ChatGPT facilitating.
- **What happened:** I first chose to defer every posting with unknown sponsorship. Claude reported that no saved description mentioned sponsorship, so nothing could be shortlisted.
- **What I did:** I changed the rule to allow those postings with a prominent warning. This was after I had chosen my labels, and that is disclosed. I kept the labels even where they disagree with the rules.
- **Accepted, changed, rejected:** I accepted 24 hours and five postings per review. I changed Claude's proposal of public GitHub Issues to a private instructor or TA channel. I chose a fresh Claude session as reviewer over Claude's first suggestion, a classmate.
- **Not kept:** I had one failed `jq` command while testing the hash rule, but did not save the command or error.
- **Evidence:** commit `514996f`; [`DRIVERS_SEAT.md`](DRIVERS_SEAT.md), sections 2 to 8; [`VECTOR_VERIFICATION.md`](checks/VECTOR_VERIFICATION.md).

## 2026-12-13, 7:07 to 7:32 pm: I deferred PROP-1

- **What happened:** I first stated an approval, on condition that all warnings and limits stayed visible. Claude found that the file to be released would leave some of them out.
- **What I did:** after reviewing the proposal and five postings, and discussing it with ChatGPT, I recorded DEFER instead. My reason was that eligibility and mandatory skill limits needed to be more prominent.
- **What changed:** the warnings now sit beside each job title. P14 shows its Ruby on Rails requirement and P07 its uncertain role fit.
- **Evidence:** [`DEC-1`](decisions/DEC-1.json), commit `cb4976f`; [both statements](runs/live-1/OWNER_STATEMENT.md).

## 2026-12-13, 7:52 pm: the controlled failure

- **I expected:** that the agent should stop and ask me, even if the new location was still in the US. The technical prediction, that the fingerprint would change and the approval would not count, was drafted with AI help and I adopted it.
- **I tried:** recomputing the fingerprints myself with `jq` and `shasum`, before the gate ran. ChatGPT supplied the direct commands. Claude wrote the verification script, whose output I saved.
- **What happened:** the unchanged copy passed. In the first changed copy, the proposal fingerprint still matched and only P09's did not. In the second, the rebuilt proposal no longer matched.
- **What I understand now:** checking only the proposal fingerprint is not enough. The posting records must be checked too.
- **Evidence:** [stage 1](demo/owner_check_stage1_record_changed.txt), [stage 2](demo/owner_check_stage2_proposal_rebuilt.txt), [the prediction](CONTROLLED_FAILURE_PREDICTION.md), [my review](OWNER_FAILURE_REVIEW.md) (worded with ChatGPT's help).

## 2026-12-13, 7:58 pm: I approved PROP-2

- **What I did:** I approved it for local use only. The 15 minutes I recorded is an estimate, and I cannot say how it divides before and after the demonstration.
- **Evidence:** [`DEC-2`](decisions/DEC-2.json), commit `d42e15e`; [released file](runs/live-2/released/shortlist.md).

## 2026-12-13, from 8:08 pm: the review found what the tests missed

- **I expected:** three findings, prepared with ChatGPT, about approval identity, the salary test and evaluation independence.
- **What happened:** the reviewer reported 16 findings. All 67 tests had passed, yet the gate did less than its written policy. For example, a mistyped run name could destroy a valid approval.
- **What I did:** I approved Claude's plan for the fixes and kept the `check` command read-only, as it recommended. Afterward I accepted its assessment of the 16 findings. I have not recorded any test of them that I ran myself.
- **What I understand now:** passing tests and satisfying the written policy are different things. The tests checked what Claude had thought of.
- **Evidence:** [predictions](audit/OWNER_PREDICTIONS.md), commit `d4a7b38`; [the prompt](audit/REVIEW_PROMPT.md); [review](audit/REVIEW_OUTPUT.md); [my judgments](audit/OWNER_JUDGMENTS.md); [the same tests failing](results/audit_tests_on_released_code.txt) and [passing](results/audit_tests_on_corrected_code.txt), commit `3b5ce75`.

## 2026-12-13, 8:45 to 8:47 pm: my final checks

- **I tried:** running the tests, the fingerprint check and the claim checker myself. Claude wrote all of them.
- **What happened:** the audit tests failed on the released code and passed on the corrected code, the fingerprints matched, and the checker supported 15 of 15 claims. The first output does not show the full suite's result line. My second run does: 84 tests, `OK`.
- **What I decided:** a limited sign-off for the historical run only, not for a release by the corrected gate.
- **Evidence:** [first output](results/owner_final_checks.txt), [full suite](results/owner_full_test_suite.txt), [sign-off](SIGNOFF.md).

## Still unresolved

- The corrected gate has never had a real approval. My next step would be a fresh supervised run.
- How my review time divided around the demonstration.
- Whether the three jobs would sponsor a visa.
