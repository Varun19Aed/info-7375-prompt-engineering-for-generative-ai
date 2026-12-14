# Phase 1 report: JS5, the gate, the register and the supervised run

> Historical record of the first planning step. Later decisions are in [`DRIVERS_SEAT.md`](DRIVERS_SEAT.md); current open items are in [`PREIMPLEMENTATION_CHECKPOINT.md`](PREIMPLEMENTATION_CHECKPOINT.md).

2026-12-13. Prepared by Claude (Opus 5.5) for Varun Tadimeti. No gate code exists, no failure has been triggered, and nothing has been committed or pushed. **The brief sets the deadline at 11:59 pm ET today.**

## 1. Documents to review

| File | What it is |
|---|---|
| [`APPROVAL.md`](APPROVAL.md) | Draft gate policy |
| [`REGISTER.md`](REGISTER.md) | Draft data and people register |
| [`CONTROLLED_FAILURE_PREDICTION.md`](CONTROLLED_FAILURE_PREDICTION.md) | Draft prediction; section 5 is yours |
| [`evaluation/WORKSHEET.md`](evaluation/WORKSHEET.md) | 14 real postings with evidence |
| [`evaluation/human_labels.csv`](evaluation/human_labels.csv) | Blank label sheet |
| `evaluation/evidence/`, `evaluation/build_worksheet.py` | Full saved text per posting, and the script that extracted it |

## 2. What can be reused

| From | Component | JS5 use |
|---|---|---|
| JS4 | `fetch.py`, `budgets.json` allow-list | Unchanged, only if you choose a live check (D4) |
| JS4 | `common.py`: canonical JSON, SHA-256, create-only writes | Fingerprints and single-use approvals |
| JS4 | `claimcheck.py` | Check every quote in a proposal against the raw capture |
| JS4 | `memory.py` hash-chain functions | Gate event log. The two-writer notes store is not needed |
| JS3 | `engine.py`, `FILTER.md` | Unchanged relevance score |
| JS2 | `js2/policy.py` | Path rules and the single-use idea. Its approval covers a path and operation but **not the content**, the exact gap JS5 closes |
| JS2 | `js2/checker.py` | Pattern: a checker that shares no code with the agent |
| JS1 | `CONTRACT.md` | Boundaries and refusals for the `brief` |

## 3. Known defects

| # | Defect | Evidence | Proposal |
|---|---|---|---|
| 1 | **JS4 misses stated salaries.** Any sentence shared by 10% of a board's postings is discarded before the salary check | I recounted: 192 of 304 Palantir snapshot postings state a range, and **56 of those 192 are hidden**. JS4 had confirmed 3 in its live run | In a JS5 copy, do not apply that rule to pay. Add a regression test. Leave JS4 as it is |
| 2 | **JS4 has no clearance check.** Its work-authorization patterns do not cover security clearance | New finding. 29 of the 56 Palantir postings the JS3 filter keeps mention clearance in a "Require" section. Some accept willingness to obtain one | Add a rule that quotes the sentence, and defers when the wording is conditional |
| 3 | JS3 has no location rule, and a seniority penalty that a strong title can outweigh | `FILTER.md` rules R1 and R4 | Handle in the JS5 skip rules; keep the engine unchanged |
| 4 | 1,028 of 1,332 snapshot postings have no description | JS3 README | Defer, do not guess |
| 5 | Palantir's list can never prove a posting was removed | JS4 README, limitation 7 | Require two signals for `DEAD` |
| 6 | **No earlier assignment has independent human labels.** JS1 labels were AI-assisted, JS3 labels came from ChatGPT, and the JS4 human audit is blank | JS1 README, JS3 audit report, JS4 sign-off | Your worksheet labels would be the first |
| 7 | JS2 is missing from your course GitHub folder | Local clone, last commit 2026-12-03; GitHub itself not checked | Your decision. It matters because the JS5 packet links to earlier work |

## 4. Minimal architecture

```text
saved evidence -> screen.py -> proposal.json + proposal.md -> YOU decide -> gate.py -> one local file
                  (skip rules)  (fingerprinted)              (decisions/)   (A1-A10)
                                       \-> your independent check (no shared code)
```

- `screen.py`: reused score, five skip rules, the two fixes above.
- `gate.py`: canonical form, fingerprint, predicate, single use, log.
- `agent.py`: commands `propose`, `check`, `release`, `status`.
- `tests/`: one test per gate condition, the two fixes, and wrong gates that must fail.
- `reused/`: unchanged copies, with their source commits and hashes.
- `packet/`: the ten Chapter 15 documents, mostly short pages linking to earlier work.

Python standard library only, no model at runtime, no server, no interface beyond the command line.

## 5. The independent check you write

**Write and run it before I show you any gate code.** Put it at `checks/independent_check.sh` (or `.js` or `.py`). The full requirement is in the prediction file, section 4. In short:

1. Reproduce the test vector in `APPROVAL.md`. If you do not get `925d585f…`, stop and fix your check.
2. Make a tiny invented run by hand: two posting records, a proposal and a decision. Confirm that it passes.
3. Change one location. Confirm that it fails and names the right record.
4. Save the output and commit it.

`jq` is the best fit because it shares nothing with the Python gate. Ask me to explain any step, but I should not write it.

## 6. Plan for the three hours

| Minutes | Who | What |
|---|---|---|
| 0–15 | You | Decisions below; edit and commit the three policy files |
| 15–65 | You | Label 14 postings; write and commit your prediction and independent check |
| 65–105 | Claude | Build the gate, rules and tests |
| 105–125 | Both | Run, your review and decision, controlled failure, recovery |
| 125–150 | Claude | Claim graph, packet links, README, sources |
| 150–180 | You | Audit judgments, Gap Account, decision, reflection, Frictional, sign-off, submission |

These times are estimates. If we run late, cut optional tests and the live check first. Never cut the labels, prediction or controlled failure.

## 7. Work that must be yours

Labels; the independent check; your prediction; the approval and recovery decisions; audit predictions and genuine/false-positive judgments; the Gap Account; ship, narrow, defer or stop; `FRICTIONAL.md`; the transfer reflection; the sign-off or its withholding.

## 8. Decisions

**You must decide these before implementation:**

| # | Decision | My recommendation |
|---|---|---|
| **D1** | Persona constraints: base location, acceptable places and remote work, work authorization, sponsorship need, clearance, years of experience, internships | No recommended values, because they determine your labels. JS3 set *no* location limit, and the brief needs location and authorization mismatches. Keep it fictional; do not copy your own circumstances |
| **D4** | Replay saved evidence only, or also re-fetch shortlisted postings (at most 5 requests, JS4 allow-list)? | Replay for evaluation, plus the small re-fetch. Without it, every "live" claim is dated 2026-12-03 |
| **D7** | Does one owner-labelled SKIP on the shortlist block the proposal? | Yes |
| **D8** | Shortlisted items per review | 5, then revise from your measured minutes |
| **D13** | Include both fixes, salary and clearance? | Yes. Both are small and show real improvement |
| **D14** | Who reviews the packet: classmate, TA or Claude? | A classmate if one is free tonight. Claude built this, so its review is not independent |

**Accept or change these defaults:**

| # | Default |
|---|---|
| D2 | You are the only approver |
| D3 | Approvals expire after 24 hours |
| D5 | A mismatch voids an approval permanently |
| D6 | Eligibility questions go to a qualified adviser or official recruiting contact; data concerns go to the instructor |
| D9 | Keep data until grades are final, plus 30 days |
| D10 | Publish only the 14 excerpts of third-party text, not the 6 MB of raw captures |
| D11 | Errors are reported through GitHub issues |
| D12 | The controlled failure changes the first shortlisted posting's location |

## 9. Sources and limits

**Inspected:**

- JS5 brief in full, most of Chapters 13, 14 and 15, the Chapter 13–15 case exams in part, Lesson 13 code, and the AI, Frictional, GitHub and Relative Quartile pages. All from `~/Desktop/info7375-upstream-research`, commit `40924ee6`.
- JS4: README, sign-off, sources, filter, engine, shared helpers, the main verifier rules, saved evidence, and parts of its other files.
- JS3: README, sign-off, Frictional, scripts, and part of the audit report. JS2: gate, README, Frictional, and an outline of its code. JS1: most of the contract, and parts of the README.

**Run today, offline:** the 9 inherited JS3 tests passed. In a scratch clone of JS4, 188 tests ran: 183 passed and 5 were skipped by design. JS1 and JS2 tests were not run.

**Assumptions, not verified:**

- The local brief matches Canvas.
- The saved JS2 snapshot equals what the boards returned; JS4 records the same limit.
- GitHub issues are enabled, and your GitHub folder matches the local clone.
- Employers' terms allow excerpts to be republished.

**Worksheet independence:** I chose the 14 postings and have seen JS4's results for 11 of them. The worksheet carries no hint of these. Section 3 above does describe general defect patterns, so read the evidence, not my summary. JS4's public README also reports some results.

**Privacy:** listing the Desktop showed names of personal files. None were opened. No network request was made to any job board.
