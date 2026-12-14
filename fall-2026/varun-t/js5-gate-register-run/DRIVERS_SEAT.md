# Driver's seat: who decided what

Policy decisions for JS5, recorded 2026-12-13. Claude wrote this file from four messages the owner sent that day. The owner states that the decisions and labels were selected by them, in a discussion assisted by ChatGPT. Claude did not see that discussion and cannot say what ChatGPT suggested. This file records what was chosen, not why. It is not a signature or an approval.

## 1. Persona: chosen by the owner, no recommendation from Claude

Claude listed which constraints needed a value and declined to suggest any, because they affect the labels. Whether ChatGPT suggested any is not recorded.

| Constraint | Owner's selection |
|---|---|
| Location | Anywhere in the United States |
| Work authorization | Currently authorized to work in the US; requires future sponsorship |
| Experience | 3 years; junior and mid-level frontend and full-stack roles |
| Security clearance | None held |
| Internships | Excluded |
| New graduate roles | May be kept if they otherwise qualify |

Target roles and technologies carry over from JS3, where the persona was recorded as an AI-assisted proposal.

## 2. Gate decisions

| Decision | AI recommended first | Owner selected | Comparison |
|---|---|---|---|
| Shortlisted items per review | 5, then adjust from measured minutes | Maximum 5 | Accepted the number |
| Approval expiry | 24 hours | 24 hours | Accepted |
| Re-fetch shortlisted postings | Yes, at most 5 requests on the JS4 allow-list | Yes, at most 5, also within the existing request budgets | Accepted; budget limit stated |
| Effect of one owner-labelled SKIP on the shortlist | Blocks the proposal | Blocks the entire proposal | Accepted |
| Fix salary and clearance defects | Fix both | Fix both | Accepted |
| Final packet reviewer | A classmate, because Claude's review is not independent | Claude in a fresh session, disclosed as AI-assisted | **Owner chose differently** |

## 3. Additional requirements set by the owner

| Requirement | Was it already in an AI draft? |
|---|---|
| Unknown sponsorship stays unknown | Partly: the draft register said not to infer from silence |
| Separate mandatory existing clearance from willingness to obtain one | Partly: the report suggested deferring conditional wording |
| Never invent missing salary information | **No.** Added by the owner |
| Defer postings beyond 5 to a separate review | Partly: the draft listed them as "held"; **the owner changed this to a deferral with its own review** |
| Approval covers reliance on one specific shortlist, never external actions | Partly: the draft barred external actions; **the owner added "reliance on a specific shortlist only"** |

## 4. Second message: decisions that still stand

| Decision | Claude recommended first | Owner selected | Comparison |
|---|---|---|---|
| Clearance that is only beneficial | No recommendation | Not an automatic rejection | Owner's own |
| Non-US location | No recommendation | SKIP, including when the page returns 404 | Owner's own |
| New graduate roles | No recommendation | Eligible if they otherwise qualify | Owner's own |
| Change to approved content | Any change invalidates the approval | Stop and obtain fresh approval, even for a location still in the US | Accepted and made explicit |

## 5. Decision history: rules the owner changed

| Rule | First draft (Claude) | Owner's second message | **Owner's third message, now in force** |
|---|---|---|---|
| Unknown sponsorship | Open question; Claude recommended allowing it with a warning | DEFER until confirmed | **Allowed, with a prominent "unverified" warning** |
| Explicit refusal of sponsorship | SKIP | Not mentioned | **SKIP** |
| Existing mandatory clearance | SKIP | SKIP | **SKIP** |
| Mandatory eligibility to obtain clearance, unverified | Open question, no recommendation | SKIP | **DEFER** |

**What happened between the second and third messages:** Claude reported that no saved description mentions sponsorship, so deferring every unknown would leave nothing to shortlist. It offered three options and recommended keeping the owner's rule and demonstrating the gate on invented postings. The owner, after discussion with ChatGPT, revised the rule instead. The owner has not stated reasons beyond that, and none are supplied here.

**Why the timing matters:** both changes were made after the labels were chosen and after Claude described the effect of the earlier sponsorship rule. Agreement with the labels is therefore weaker evidence than if the rules had come first.

## 6. Evaluation labels

The owner chose all 14 in a conversation ChatGPT facilitated. Claude transcribed them unchanged and suggested none. They were not altered when the policy changed. See [`evaluation/WORKSHEET.md`](evaluation/WORKSHEET.md).

## 7. Prediction and hash check

| Item | Owner | ChatGPT | Claude |
|---|---|---|---|
| Statements in section 5 of the prediction | Spoke them | Asked the question; helped transcribe | Copied them exactly |
| Technical prediction | Adopted it in their message | Assisted | Drafted the original table |
| Both hash test vectors | Ran the commands and reported the results | Helped build the commands | Designed the vectors and the canonical rule |

## 8. Fourth message: the remaining 14 items

Claude proposed all 14 and recommended accepting them. The owner accepted 13 as proposed and changed one.

| Item | Rule | Owner |
|---|---|---|
| D2 | The owner is the only approver; the fresh Claude session may only comment | Accepted |
| D5 | A mismatch voids the approval permanently, even if the content is restored | Accepted |
| D6 | Eligibility questions go to a qualified adviser or official recruiting contact; data concerns go to the instructor | Accepted |
| D9 | Keep data until grades are final, plus 30 days | Accepted |
| D10 | Publish only the 14 posting excerpts | Accepted |
| **D11** | Claude proposed public GitHub Issues | **Changed:** a private instructor or TA channel |
| D12 | The controlled failure moves a shortlisted posting to a different US city. Claude's first draft used "Nowhere" | Accepted |
| I1 | The 5 requests include retries | Accepted |
| I2 | A re-fetched posting not found is deferred unless another rule skips it; Stripe cannot be re-fetched | Accepted |
| I4 | Skip senior, staff, principal, director or lead titles, and any stated minimum above 3 years | Accepted; **the owner restated this one explicitly** |
| I5 | A target role names frontend or full-stack work in its title or a stated experience requirement, and scores at least 5 on the JS3 filter | Accepted |
| I6 | Skip if a required authorization is one the persona lacks | Accepted |
| I7 | A missing page alone does not prove a job is gone; a missing location is deferred | Accepted |
| I8 | Clearance wording in a "Require" section is mandatory; "existing or eligible to obtain" is DEFER | Accepted |

I3, that a SKIP label on the shortlist blocks release, was confirmed in the third message.

**Labels and policy may disagree.** The owner asked for the 14 original labels to be kept even where they conflict with these rules. Neither will be changed to match the other.

## 9. Still the owner's work (at that point; see section 12)

Judging the shortlist, the failure and the recovery; audit predictions and judgments; the Gap Account; the final ship, narrow, defer or stop decision; Frictional; the transfer reflection; the sign-off.

## 10. Phase 2: who did what (added 2026-12-13, after implementation)

| Work | Who |
|---|---|
| Committed the policies, labels and predictions (`514996f`) and authorized implementation | Owner |
| `screen.py` | A separate Claude process without the labels |
| Gate, agent, tests, shell check, failure demonstration, report | Claude |
| Interpretation of `NOT_TARGET`, which decides P06 | The separate Claude process; **not yet reviewed by the owner** |
| Whether `unclear` clearance needs a rule | **Open, for the owner** |

## 11. Phase 3: who did what (added 2026-12-13, after the release)

| Step | Owner | Claude | ChatGPT, as the owner disclosed |
|---|---|---|---|
| PROP-1 | **Deferred it** and asked for clearer warnings, after first stating an approval that never took effect ([both messages](runs/live-1/OWNER_STATEMENT.md)) | Re-fetched, built the proposal, reported its own wording error | Discussed the decision |
| Controlled failure | **Ran the jq check before the gate** and chose the commit to use | Wrote the check script, seeded the change, ran the gate once, wrote the record | Supplied the direct `jq` and `shasum` commands, as the owner later stated |
| Failure review | Submitted [`OWNER_FAILURE_REVIEW.md`](OWNER_FAILURE_REVIEW.md) as their own | Supplied the command to save it | Helped word it |
| PROP-2 | **Approved it** in [`DEC-2`](decisions/DEC-2.json) and authorized the release | Built the warnings, ran the release once | Helped word the reason |
| P06 reading and the `unclear` clearance gap (open in section 10) | Both were listed in PROP-2, which the owner approved. The owner has not commented on either separately | Recommended leaving the rules alone | Not stated |
| README, claim graph, packet, review procedure | To be reviewed | Drafted | Not stated |

**Still the owner's at that point:** audit predictions and judgments, the Gap Account, the final decision, the reflection, Frictional and the sign-off.

## 12. Review and post-audit version (added 2026-12-13)

| Step | Owner | Claude | ChatGPT |
|---|---|---|---|
| Predictions | Committed before the review | - | Helped prepare them |
| Review | Ran it | Reviewer, in a fresh session | - |
| Technical check | Set the priorities and limits | Reproduced and assessed | - |
| Remediation | **Approved both plans; kept `check` read-only; chose redaction** | Recommended all three, then did the work | - |
| Judging the 16 findings | **Accepted Claude's assessment; did not test it independently** | Gave the assessment; wrote the reasons and evidence | Helped draft |
| Scoring the predictions | **Three partial matches.** Claude had suggested "missed" for the third | Suggested | Helped draft |
| Finding 12 | **Said the 15 minutes was an estimate; kept it inconclusive** | Offered no explanation | Helped draft |
| Gap Account, decision (narrow), reflection | **The owner's text** | Arranged it and added links | Helped draft |
| Frictional | **Reviewed it and confirmed it is accurate** | Wrote it up from dated records | Helped draft the points |
| Final checks, 8:46 and 8:47 pm | **Ran them and saved the output** ([1](results/owner_final_checks.txt), [2](results/owner_full_test_suite.txt)) | Wrote every test and command | Not stated |
| Sign-off | **Authorized a limited sign-off** | Drafted it and entered the owner's name on that instruction | Not stated |
| Publishing the Ruby on Rails statement in DEC-2 | **Consented** | Raised it | Not stated |
