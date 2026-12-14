# Pre-implementation checkpoint

2026-12-13. No gate code exists. No failure has been triggered, no live request made, no shortlist approved, nothing signed or pushed.

## 1. Decisions

**None are open.** The owner settled the empty-shortlist question in the third message, and the last 14 items in the fourth: 13 accepted as proposed, and D11 changed to a private instructor or TA channel. The table is in [`DRIVERS_SEAT.md`](DRIVERS_SEAT.md), section 8.

The rules were written after Claude had seen the labels. The labels will not be used to change them, and the rules will not be used to change the labels.

## 2. Assignment coverage

Checked again against the full JS5 brief.

| Brief requires | Points | Now | Still to do |
|---|---:|---|---|
| Gate: proposal, predicate, fingerprint, expiry, scope, refusal, deferral, escalation, evaluation set, skip rate, attention budget | 14 | Final policy; 14 human labels | Code, tests, agent skip rate, attempts to fool the agent |
| Register: data, owners, never-list, people, contesting a result, deferral | 10 | Final text | Test the pause and delete steps |
| Controlled failure: predicted, triggered, caught, recovered | 12 | Predicted | Everything else |
| Claim graph, ten linked documents, audit note, Gap Account | 12 | Not started | Includes one removed orphan claim; the owner predicts and judges findings |
| Decision and transfer reflection | 6 | Not started | Owner writes |
| Sign-off with at least three "Not checked" items | 6 | Not started | Owner writes, or withholds |
| Frictional | 10 | Not started | Owner writes |
| GitHub folder matching Canvas, with commit hash | 10 | Not started | Target: `fall-2026/varun-t/js5-gate-register-run/` |
| Relative Quartile | 20 | - | Clear README, plain evidence, real improvements over JS4 |

**Known weaknesses:** the labels have no recorded reasons or times and were AI-facilitated. The owner's check so far covers two test vectors, not the gate. The final AI review is not independent.

## 3. Implementation plan

The owner authorized implementation on 2026-12-13, **conditional on committing these records first**. Estimates, about 2 hours 25 minutes in total.

1. **Build (40 min):** `screen.py`, `gate.py`, `agent.py`, and unchanged copies of the JS3 and JS4 parts used. Python standard library.
   To keep the rules blind to the labels as far as possible, a separate Claude context writes `screen.py` in a folder holding only the rules and posting evidence. The rules themselves were still written after the labels.
2. **Test (15 min):** one test per gate condition; the salary and clearance fixes; a wrong gate that checks only the proposal ID; a few postings designed to fool the agent.
3. **Run (15 min):** screen the 14, freeze and hash the decisions, then compare with the labels. Re-fetch at most 5. No live request and no release until the owner separately approves the supervised run. **Stop for the owner's decision.**
4. **Fail and recover (15 min):** trigger the predicted failure, the owner runs the `jq` check, then a new proposal. **Stop for a fresh decision.**
5. **Package (30 min):** prediction versus result, claim graph, ten short linked documents, README.
6. **Owner (30 min):** predict review findings, run the fresh Claude review, judge the findings, then Gap Account, decision, reflection, Frictional and sign-off. Copy to the course folder, push, and submit to Canvas.

If time runs short, cut extra tests and the live re-fetch first. Never cut the controlled failure or the owner's own writing.
