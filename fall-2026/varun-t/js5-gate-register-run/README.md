# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

Varun Tadimeti, INFO 7375, December 13, 2026.

The agent screens public job postings for a **fictional** persona, "Alex Morgan", and proposes a short list. Nothing is released until the owner approves that exact list. It never applies, emails, messages or logs in.

## What happened

| | Result | Evidence |
|---|---|---|
| Screening | 14 postings: 3 KEEP, 2 DEFER, 9 SKIP. **Skip rate 64.29%** (at least 50% required) | [`evaluation/COMPARISON.md`](evaluation/COMPARISON.md) |
| Against the owner's labels | Same on 10 of 14. No posting the owner labelled SKIP was shortlisted | Same file |
| Live re-fetch | 3 requests of 5 allowed. All three jobs were still on their boards at 23:56 UTC on December 13 | [`runs/live-1/`](runs/live-1/refetch.json) |
| First decision | The owner **deferred** PROP-1 and asked for more prominent warnings | [`decisions/DEC-1.json`](decisions/DEC-1.json) |
| Controlled failure | A changed posting was caught by the owner's `jq` check and refused by the gate, in the version PROP-1 was built with. All 18 predictions in section 3 matched; [one recovery prediction did not](CONTROLLED_FAILURE_RECORD.md#corrections-after-the-review) | [`CONTROLLED_FAILURE_RECORD.md`](CONTROLLED_FAILURE_RECORD.md) |
| Second decision | The owner **approved** PROP-2. One local file was released, once, by the version now in `as_released/` | [`decisions/DEC-2.json`](decisions/DEC-2.json), [`shortlist.md`](runs/live-2/released/shortlist.md) |
| Review | 16 findings. The gate did less than its policy said; seven code defects were fixed afterward | [Owner's judgments](audit/OWNER_JUDGMENTS.md), [technical check](audit/FINDINGS_VERIFICATION.md) |
| **Owner's decision** | **Narrow:** job research and preliminary shortlisting only, never automated applications | [`transfer-reflection.md`](packet/transfer-reflection.md) |

Every claim is traced in [`CLAIM_GRAPH.md`](CLAIM_GRAPH.md), including the ones that are **not** supported.

## Two versions of the code

| | Released version | Post-audit version |
|---|---|---|
| Where | [`as_released/`](as_released/gate.py) | This folder |
| Policy | [v1.1](as_released/APPROVAL.md) | [v1.2](APPROVAL.md) |
| Released PROP-2 under DEC-2 | **Yes** | **No** |
| Known defects from the review | Findings 1, 2, 3, 4, 5, 9 and 14 | Fixed, tested on invented approvals |
| Ever used with a real approval or the live network | Yes | **No** |

**DEC-2 approved nothing about the post-audit version.** The screening rules and warnings are the same in both. The controlled failure ran on a third, earlier version, kept in [`demo_code/`](demo_code/gate.py).

## Where things are

| Asked for | File |
|---|---|
| Gate | [`APPROVAL.md`](APPROVAL.md), [`gate.py`](gate.py), [`tests/`](tests/test_gate.py) |
| Register | [`REGISTER.md`](REGISTER.md) |
| Controlled failure | [Prediction](CONTROLLED_FAILURE_PREDICTION.md), [procedure](CONTROLLED_FAILURE_PROCEDURE.md), [record](CONTROLLED_FAILURE_RECORD.md), [owner's review](OWNER_FAILURE_REVIEW.md) |
| Claim-to-evidence graph | [`CLAIM_GRAPH.md`](CLAIM_GRAPH.md) |
| Ten-document packet | Start at [`packet/brief.md`](packet/brief.md) |
| Audit note and Gap Account | [`packet/audit-note.md`](packet/audit-note.md); [predictions](audit/OWNER_PREDICTIONS.md), [review](audit/REVIEW_OUTPUT.md), [judgments](audit/OWNER_JUDGMENTS.md) |
| Decision and transfer reflection | [`packet/transfer-reflection.md`](packet/transfer-reflection.md) |
| Sign-off; Frictional | [`SIGNOFF.md`](SIGNOFF.md), [`FRICTIONAL.md`](FRICTIONAL.md) |
| Who decided what; AI help | [`DRIVERS_SEAT.md`](DRIVERS_SEAT.md), [`SOURCES.md`](SOURCES.md) |

## Run it

Python 3.13.5 (standard library only), jq 1.7.1 and `shasum`, on macOS. No installation. Nothing below uses the network.

```bash
python3 -B -m unittest discover -s tests          # 84 tests
python3 -B tests/break_the_gate.py                # removes 38 safeguards one at a time; about 3 minutes
python3 -B evaluation/compare.py runs/eval-1      # frozen decisions against the owner's labels
sh checks/independent_check.sh . live-2 DEC-2     # recomputes every fingerprint with jq: PASS
python3 -B checks/check_claims.py                 # opens the record behind each claim and tests what it says
python3 -B checks/verify_snapshots.py             # as_released/ is exactly what DEC-2 was bound to
python3 -B as_released/agent.py check --run live-2 --decision DEC-2 --root .
python3 -B agent.py check --run live-2 --decision DEC-2

# the audit defects: fail on the released version, pass on this one
JS5_CODE=as_released python3 -B -m unittest discover -s tests -p test_audit_fixes.py
python3 -B -m unittest discover -s tests -p test_audit_fixes.py
```

Checking DEC-2 with the released version prints `ALREADY_USED`: an approval works once. This version also prints `OUT_OF_SCOPE`, because the code has changed since. After 2026-12-15 00:40 UTC both also print `EXPIRED`. All of that is correct. The salary regression test needs the JS4 folder beside this one and is skipped without it.

`agent.py refetch` contacts job boards and needs `--execute-live`. It is not needed to check this work.

## How it works

1. `screen.py` applies the owner's rules and records every reason with an exact quote.
2. `cautions.py` adds warnings. It never changes a decision.
3. `agent.py propose` writes `proposal.json` and a readable page. The fingerprint covers the whole proposal, and the proposal holds a hash of each posting.
4. The owner completes a decision file personally. The agent and gate have no function that creates one.
5. `gate.py` checks eleven conditions, works the facts out again from the records (`facts.py`), and reports everything that fails. If all pass, it writes one local file.

## Main limits

- **The corrected gate is tested only on invented approvals.** The agent and gate share `facts.py`, so a mistake there would pass both.
- The evaluation is **not blind or independent**. Claude wrote the code and tests, and had seen the owner's labels when it drafted the policy.
- One reading of one rule decides P06. A broader reading would have blocked the proposal ([test](results/rule_sensitivity.txt)).
- The agent does not check skills. P14 requires Ruby on Rails. Sponsorship is unverified for all three jobs.
- The gate cannot prove who wrote a decision file.
- Fourteen chosen postings say nothing about accuracy in general.

Links to JS1, JS3 and JS4 work when this folder sits beside theirs, as it does in the course repository. Commit hashes refer to the project's own history, listed in [`results/git_history.txt`](results/git_history.txt).
