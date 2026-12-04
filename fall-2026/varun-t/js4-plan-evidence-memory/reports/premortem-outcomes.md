# Premortem outcomes compared with the predictions

**Predictions:** `PLAN.md` section 11, committed in `af63dc18bba660ec0b805bbe1b577f132c5730e5` **before** any test existed. `PLAN.md` is preserved: its result fields are still blank (`____`) by design; outcomes are recorded only here.
**Code and tests:** implementation commit `d7773831c947a79a865fa6d11c06f29b0054297e`.
**Evidence files:** `reports/test-output-js4-failure-phase.txt` (final run), `reports/test-output-js4-failure-phase-run1.txt` (first run), `reports/lost-update-demonstration.{md,json}`, `reports/premortem-outcomes.md` (this file).
**What these outcomes are:** results from offline tests on one local macOS disk with forced interleavings. They are not live results and not an estimate of how often the failures would occur in a real run. The predictions concern the author's own harness, and the author wrote both; that is a weakness of the exercise, stated here and not hidden.

## Summary

| # | Prediction | Test | Outcome | Verdict |
|---|---|---|---|---|
| P1 | Correct store: exactly one of two forced simultaneous writers accepted per round, the other rejected as stale, both entries present after retry, version 2; 50 of 50 rounds | T25 | 50 of 50 rounds exactly as predicted; 50 stale rejections; both workers' updates survived in 50 of 50 | **Right** |
| P2 | Broken store (check outside lock, barrier between check and replace): a lost update in 20 of 20 rounds and the survival check flags 20 of 20 | T26 | 20 of 20, repeated 3 times (60 of 60 rounds); survival check flagged 60 of 60 | **Right** (with one detail below) |
| P3 | A writer that loses k races succeeds if k is within the bound (10) and otherwise saves its pending note and stops; no early end under the batched load | T27 | k=10 succeeded on attempt 11 with the builder re-judging each time; k=11 saved `pending.json`, logged FAILED, raised STOP-STALE; the golden run had 0 stale rejections and at most 24 notes per worker | **Right, but only for a scripted loser** |
| P4 | A process killed at each of three points leaves a valid, unchanged notes file and releases the lock | T28 | Killed while holding the lock: next write succeeds. Killed after a temp file was written and before the replace: notes bytes unchanged and next write succeeds | **Right, with a clarification** (below) |
| P5 | A seeded process asked to write the real notes file raises and writes nothing | T30 | `RunKindMismatch` in both directions; file bytes unchanged | **Right** |

## Details and honest qualifications

### P1 (T25, correct variant)
- Expected 50/50; observed 50/50 in the test and again in the demonstration (`reports/lost-update-demonstration.md`): 50 of 50 rounds with exactly one ACCEPTED and one STALE on the first attempt; 50 of 50 with both workers' entries present, version 2 and a valid hash chain; 50 stale rejections logged.
- The early-warning signal predicted "stale rejections greater than 0; exactly 0 would make me suspect the check is not firing": observed 50, one per round.
- Round 0 of the demonstration shows the recovery sequence: `palantir` ACCEPTED at base 0; `gitlab` rejected (base 0, current 1, logged in `rejections.log`); `gitlab` re-read and was ACCEPTED at base 1 as seq 2; survival check ok.

### P2 (T26, the premortem trigger)
- Expected a lost update in 20 of 20 rounds; observed 20 of 20 in the first repetition and in two further repetitions. In every round both writers' queue records said ACCEPTED.
- The predicted symptom "the version number and entry count could still agree" was **observed**: in the broken rounds `notes_version` was 1, there was 1 entry and the hash chain was valid. The notes file's own counters and chain looked healthy. Only the cross-check against the workers' ledgers exposed the loss ("accepted entry ... is missing from notes.json (lost update)", "notes version 1 != accepted writes across both ledgers 2").
- Why this proves little about real frequency: the barrier forces the interleaving, so 20 of 20 is the designed outcome, not a measured rate.
- The test would have been vacuous if the broken variant had not lost updates; the demonstration shows it does, and that the correct variant does not under the identical harness.

### P3 (T27)
- Tested with a scripted store that loses exactly k races, not with a real "hog" process. Real starvation under many contending writers was not tested. In the golden pipeline run each worker made 0 stale rejections, so starvation did not arise there.

### P4 (T28)
- The premortem listed three kill points: after taking the lock, after the temp write, before the replace. In this implementation the last two are the same instant (the replace is a single atomic call), so two kill scenarios cover the three listed points. A kill inside the atomic replace itself cannot be tested from user space.
- Only `SIGKILL` was tested. Power loss and fsync behaviour were not tested. Corrupt and truncated files, leftover temp files and an error inside the critical section (ungated T28 tests) also passed.

### P5 (T30)
- Also covered: the seeded notes file, lock file and run id differ from the real ones, every entry carries its own `run_kind`, no entry hash appears in both, and the real notes file hash was unchanged by the seeded replay (T30, T33).

## The premortem's other predicted causes

| Cause (PLAN 11) | Covered by | Status |
|---|---|---|
| 1 check and replace separate (TOCTOU) | T26 broken variant vs T25 | Demonstrated |
| 2 resubmit old note after StaleWrite | T27 (the builder sees newer entries on every attempt) | Tested on a scripted store |
| 3 a module opens the notes file directly | T09 static scan (a heuristic over source text) | Weakly covered: a determined bypass would not be caught |
| 4 non-atomic write | T28, `atomic_write_bytes` (temp, fsync, replace, fsync dir) | Partly: SIGKILL only |
| 5 advisory flock on cloud or network folders | S0 lock probe and path heuristic; the owner states iCloud is not used (not verified by Claude) | Not tested beyond the probe |
| 6 starvation | T27 | Scripted only |
| 7 survival check passes falsely (for example ledger and notes lose the same event) | T29 tamper cases | **Not falsified.** The tests tamper with one record at a time. If the ledger and the notes both lose the same event, the check would pass. That remains a known gap |
| 8 seeded replay writes the real notes | T30 | Tested |
| 9 shared budget counter | Avoided by design (no shared counter), T11 | By design |

## What the premortem did not predict (found while implementing and testing)

Recorded for honesty; none of these was in the premortem, and none concerns shared memory except the last:
1. The claim checker's numeric check was too weak (IMPL-3), found by the planted-error test.
2. A text pattern gave false abstentions on a customer-site sentence and was changed after looking at real data (IMPL-2).
3. A truthy string in another worker's note could have set a shared-cause flag; it was tightened to a literal `true` during implementation and covered by T39 (second-order injection).

## Runs and failures (three complete failure-phase runs; none failed)

| Run | File | Result | Why it was repeated |
|---|---|---|---|
| 1 | `test-output-js4-failure-phase-run1.txt` | 188 OK, 0 skipped, 2 `ResourceWarning` lines | First execution of the five gated tests |
| 2 | `test-output-js4-failure-phase-run2-before-t36-fix.txt` | 188 OK, 0 skipped, 0 warnings | After closing an unclosed pipe in a T28 test (test hygiene; no assertion changed) |
| 3 (final) | `test-output-js4-failure-phase.txt` | 188 OK, 0 skipped, 0 warnings | After rewriting the T36 mutation test (see below) |

- **Tree state:** run 1 ran on the clean implementation commit `d777383`. Runs 2 and 3 ran on `d777383` plus the uncommitted test edits described here; those edits are committed in the evidence commit that follows. The `# git HEAD` line in each output file shows `d777383` and does not capture that uncommitted state.
- The five gated tests had never executed before run 1 and passed on first execution. That is a reason to read the demonstration files, which show the failure and its detection directly, rather than trust a bare "ok".
- **A weak test, found on review and fixed, not a failing one:** the first T36 mutation test patched `verifier.judge_pay`, but `verifier.JUDGES` held its own reference to the original, so the substituted verifier never ran and the wrong claim was built by hand. It passed in runs 1 and 2 without proving what its name says. It now substitutes `verifier.JUDGES["pay"]`, generates claims from the substituted verifier, and checks that the honest verifier's claims PASS, the wrong verifier's claims FAIL and an always-abstaining verifier yields only `cannot_tell` claims. Run 3 includes the corrected test. No other assertion was weakened or removed in any run.
