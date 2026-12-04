# Audit seed

**Seed:** `7375`
**Chosen by:** the project owner, stated in conversation on 2026-12-03
**Recorded by:** Claude (`claude-sonnet-5-5`), 2026-12-03
**Applies to:** PLAN.md v1.1, §14

## Status

This file is created **before** any audit sample is selected. No candidates exist yet (the scorer has not been run on a real run), so **no sample has been drawn and none is recorded here.**

## Selection rule (fixed now)

1. Candidates = the kept snapshot candidates plus the kept new-posting candidates of one worker, as recorded in that run's `candidates.json` and `new_candidates.<w>.json`. Synthetic fixtures are excluded.
2. If a worker has **five or fewer** candidates, audit **all** of them. The report then calls the audit a census, not a sample.
3. Otherwise sort the worker's candidate ids ascending (plain string order) and draw five with `random.Random(7375).sample(sorted_ids, 5)`, separately for each worker.
4. The draw is made once per run, after S3 and S5 have produced the candidate lists, and the drawn ids are written down before the owner sees any verifier verdict.
5. The owner is shown the raw record text and field values, not the verdicts, writes their own judgement per dimension, and only then compares.

## Limits

- The seed gives reproducibility, not representativeness. The sample is small and most verdicts are expected to be INSUFFICIENT, so it supports **agreement counts only**, never an error rate (see `FILTER.md`).
- Python's `random.Random(7375).sample` output is not documented here because it has not been run; no sample is claimed.
