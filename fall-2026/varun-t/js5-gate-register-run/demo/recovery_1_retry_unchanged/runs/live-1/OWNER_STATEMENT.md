# The owner's statement on PROP-1

Recorded by Claude from the owner's message in the Claude Code session, received shortly before 2026-12-14T00:07Z. **This is not the decision record.** The gate does not read it. Approval takes effect only through `decisions/DEC-1.json`, completed by the owner (APPROVAL.md, section 3).

> I, Varun Tadimeti, approve PROP-1 containing postings P07, P09 and P14 for local shortlist release only, subject to all approval-gate checks passing.
>
> Approved proposal fingerprint:
> 7904900f7735dd3f944531e3b063a219de552b20a64f0cc764348fe9890bb346
>
> My approval requires all sponsorship warnings, eligibility concerns and known limitations to remain visible.

**Checked by Claude:** the fingerprint equals the one recomputed from `proposal.json` with jq, and the three postings are the shortlist.

**Found by Claude: the current gate would not meet the owner's visibility condition.** A scratch test with an invented reviewer showed that the released file carries "SPONSORSHIP UNVERIFIED" for each posting, but not the eligibility concerns or known limitations, which appear only in `proposal.md`. The gate cannot enforce a condition written in words. Fixing `gate.py` would end PROP-1 (condition A7), so PROP-1 should not be released with this version. The fix belongs before the recovery proposal.

## Superseded by a later decision

The owner then reviewed PROP-1 and changed the decision to **DEFER**. The approval above was never entered in a decision record, so it was never in force. From the owner's message, received about 2026-12-14T00:26Z:

> My final decision for PROP-1 is **DEFER**, following my review and discussion with ChatGPT.
>
> I spent approximately 10 minutes reviewing the proposal and the five posting records: P07, P09, P14, P02 and P12.
>
> I want the eligibility and mandatory technical skill limitations to be made more prominent before authorizing the actual shortlist release.

This is still not the decision record. That is `decisions/DEC-1.json`, completed by the owner.
