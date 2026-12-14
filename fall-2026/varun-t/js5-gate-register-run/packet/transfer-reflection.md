# 10. Decision and transfer reflection

*The decision and reflection are the owner's, drafted with ChatGPT's help. Claude added the headings and the evidence table.*

## Decision: NARROW

> I would use the agent for job research and preliminary shortlisting, but not automated applications.
>
> Sponsorship, eligibility and technical requirements still require manual verification.
>
> I would require a fresh supervised run before trusting the corrected implementation with greater responsibility.

## What I learned

> What stood out to me was that the original tests passed even though the reviewer found several weaknesses.
>
> The controlled failure helped me understand why verifying only the proposal fingerprint is insufficient. The underlying posting records must also be verified.

## What I will delegate more readily

> I would delegate repetitive tasks such as collecting, extracting and comparing job postings more readily.

## What I will keep practicing

> I would continue practicing independent testing, fingerprint verification and reviewing the evidence before approving an agent's actions.

## Evidence for each part

| Statement | Record |
|---|---|
| Requirements need a person | P14's Ruby on Rails requirement, which the agent shows but cannot check: [`shortlist.md`](../runs/live-2/released/shortlist.md) |
| Tests passed while defects remained | [67 passed](../results/tests_run10.txt); [16 findings](../audit/REVIEW_OUTPUT.md) |
| The proposal fingerprint alone is not enough | [Stage 1](../demo/owner_check_stage1_record_changed.txt): the proposal still matched and P09 did not ([recovery](../CONTROLLED_FAILURE_RECORD.md)) |
| A fresh supervised run is needed | [The corrected gate has had no real approval](../CLAIM_GRAPH.md) |
| The narrowed use fits the purpose | [Brief](brief.md): a reading queue, never applications |
