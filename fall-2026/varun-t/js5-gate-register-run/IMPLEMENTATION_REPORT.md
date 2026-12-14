# Phase 2: implementation and offline evaluation, 2026-12-13

**This report covers Phase 2 and the changes after PROP-1 was deferred. For the live run, controlled failure and release, see [`README.md`](README.md).**

Written by Claude. At the end of Phase 2, no network request, real proposal, real approval, shortlist release or formal controlled failure had happened. Every approval used in a test is invented and carries the reviewer name `TEST FIXTURE REVIEWER`.

## What was built

| File | Job |
|---|---|
| `screen.py` | Screening rules, salary and clearance extraction |
| `gate.py` | Conditions A1 to A11, fingerprints, void, single use, hash-chained log. Cannot create a decision |
| `agent.py` | `screen`, `refetch` (live, needs a flag), `propose`, `check`, `release` |
| `records.py` | Saved job-board data to posting records |
| `demo_controlled_failure.py` | Prepared demonstration. **Not run on a real approval** |
| `checks/independent_check.sh` | jq and shasum only; shares no code with the gate |
| `reused/` | Exact copies from JS4 commit `9d97518`: `engine.py` (the JS3 filter), `common.py`, `fetch.py`, `memory.py`, `budgets.json` |

JS1 and JS2 ideas (contract, checker, single-use approval) informed the design; no JS1 or JS2 code was copied.

## Order of work, from git

1. `514996f`: the owner's policies, labels and predictions.
2. `da824db`: rules, gate and tests.
3. `bf599ac`: decisions on the 14 postings, frozen. SHA-256 `ccffbfa66fe6bcb9de0ede62e59d7ebb9222547b38e384487183852840baf088`.
4. Only then, the comparison with the labels. `screen.py` has not changed since step 2.

## Tests

| Run | Result | File |
|---|---|---|
| 1 | 51 passed | `results/tests_run1.txt` |
| Removing one safeguard at a time, run 1 | **20 of 24 broken versions noticed** | `results/break_the_gate_run1.txt` |
| 2, after adding 4 tests | 55 passed | `results/tests_run2.txt` |
| Removing safeguards, run 2 | 24 of 24 noticed | `results/break_the_gate_run2.txt` |
| 3, after the policy fixes below | 56 passed; 24 of 24 noticed | `results/tests_run3.txt`, `results/break_the_gate_run3.txt` |

The four misses were gaps in the tests, not in the gate: content swapped between check and write, a lifetime over 24 hours, shortlist size, and `check` reporting a used approval.

**Salary fix:** all 192 of 192 stated ranges in the saved Palantir data are now found. JS4 hid 56.

## Evaluation

Full table: [`evaluation/COMPARISON.md`](evaluation/COMPARISON.md). Agent: 3 KEEP (P07, P09, P14), 2 DEFER, 9 SKIP. Skip rate **9 of 14 = 64.29%**, above the 50% floor. No posting the owner labelled SKIP is on the shortlist. The same decision was reached on **10 of 14 (71.43%)**.

| Ref | Agent | Owner | What the rules and evidence say |
|---|---|---|---|
| P01 | DEFER | SKIP | The location is "N/A", so the rule defers |
| P03 | SKIP | KEEP | The title says "Senior" |
| P10 | DEFER | SKIP | Requires clearance eligibility, which is unverified |
| P12 | SKIP | KEEP | The only location is Canada, and the posting was gone on 2026-12-03 |

The owner has not given reasons for these four labels, and none are guessed here. Labels and rules were both left alone.

## What this does not show

- **The clean result depends on one reading of one rule.** `NOT_TARGET` asks whether "a stated experience requirement" names frontend work. P06 requires "familiarity with ... front-end frameworks". The rules do not count that. If they did, P06 would be KEEP, and because the owner labelled it SKIP, **it would block the whole proposal** (`results/rule_sensitivity.txt`). The reading was chosen without access to the labels.
- **A gap in the policy:** no rule covers clearance recorded as `unclear`. P06 is the only case here, and it is skipped for another reason. Elsewhere such a posting could be kept; its clearance status would be shown, but without a warning.
- **Not fully blind.** The process that wrote `screen.py` saw only the policy and 40 other postings (`evaluation/isolated/`, with its task and every tool call). But the Claude session that drafted the policy, chose the 14 postings, wrote the task and tests, and installed the code had seen the labels. The owner also revised the policy after labelling.
- **Not independent.** The same AI model wrote the rules, gate, tests and shell check. Its tests passing is not outside verification.
- 14 chosen postings are too few to estimate accuracy. The evidence is from 2026-11-10 and 2026-12-03, so nothing is known to be live today.
- All three shortlisted postings have unknown sponsorship. The gate cannot prove who wrote a decision file. Language rules can misread unusual wording; see `evaluation/isolated/NOTES.md`.

## Deviations from the plan

- Posting records have three extra fields: `commitment` (internship rule), `in_complete_list` (`DEAD` rule) and `source`.
- `screen.py` is 272 lines; the target was about 230.
- Checking the finished code against the policy found three omissions, then fixed in `agent.py` only: the proposal now shows changes and label disagreements, and `screen --from-run` builds a recovery run from the original records.
- The planned `status` command was not built. The demonstration writes to `demo/`, not `runs/`.
- The owner's terminal output for the test vector was not in commit `514996f`. Their check is recorded as reported, not as saved evidence.
- Commit `44addb2` contained an empty `results/rule_sensitivity.txt`, because the check had failed on an import path. The P06 claim in that commit was therefore not yet tested. The check was rerun, confirmed it, and the result was committed next.

## After the owner deferred PROP-1 (2026-12-13)

The owner asked for eligibility and mandatory skill limits to be more prominent (`decisions/DEC-1.json`). No screening rule, label or saved evidence changed, and no network request was made.

- **`cautions.py` (new):** warnings with exact quotes, shown beside the title and first in each entry, in both the proposal and the released file. P14 shows `MANDATORY SKILL: RUBY ON RAILS` and `LOCATION ELIGIBILITY`; P07 shows `ROLE FIT UNCERTAIN`. Warnings never change a decision.
- **Gate:** it refuses a proposal that drops or alters a warning or a shortlisted job's requirements, reported under the existing code `RECORD_CHANGED`. The released file repeats all limitations.
- **Proposal fields:** `cautions`, `requirements`, `limitations`, `changes` and `label_disagreements` go beyond the list in APPROVAL.md section 1, which is unchanged. All are inside the fingerprint.
- **Wrong "no re-fetch" sentence:** fixed and tested. An unclear clearance now carries a warning, though it still has no rule.
- **Failures kept:** `results/tests_run6.txt` (an older test with incomplete invented data). A rehearsal also showed that `agent.py` crashed on an import although every test passed, because the test setup hid it. Test 60 now runs the real commands.

**Superseded in part:** the [review](audit/FINDINGS_VERIFICATION.md) later found defects in the gate described above. That version is kept in [`as_released/`](as_released/gate.py).
