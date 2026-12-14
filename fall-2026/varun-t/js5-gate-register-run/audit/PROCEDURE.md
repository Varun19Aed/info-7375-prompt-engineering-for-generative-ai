# Fresh-session review: procedure

Written by Claude on 2026-12-13. **All six steps were completed the same day:** [reply](REVIEW_OUTPUT.md), [judgments](OWNER_JUDGMENTS.md), [scores and Gap Account](../packet/audit-note.md). Steps 4 to 6 had ChatGPT's help. Order matters: the owner's predictions are committed before the reviewer sees anything.

1. **Owner predicts.** At least three findings in `audit/OWNER_PREDICTIONS.md`, committed first. Each names a file, a reason, and whether it would be genuine or a false positive. One should concern two documents that disagree.
2. **Run once:** `sh audit/run_review.sh`. It refuses to start unless the predictions are committed. The reviewer works in a clean copy **without** the predictions, with [`REVIEW_PROMPT.md`](REVIEW_PROMPT.md). It may read, search, run the offline tests and use jq. It may not edit, and the copy is thrown away.
3. **Preserve** the reply unedited in `audit/REVIEW_OUTPUT.md`, with the model and time.
4. **Owner judges** every finding: located or not, genuine or false positive, why, and then revise, defend, or acknowledge as a limit.
5. **Owner scores** each prediction as matched, partly matched or missed.
6. **Owner writes the Gap Account:** what a better prompt or second run could still find, and what this kind of reviewer could not reach.

**Limits:** the reviewer is the same AI family that wrote the project, so it may share its blind spots. It cannot see the owner's conversations with ChatGPT, and it has no stake in the result.
