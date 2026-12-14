# 5. Gates

*The policy was written before the code: [v1.1](../as_released/APPROVAL.md), commit `514996f`. After the review it became [v1.2](../APPROVAL.md). This page is Claude's summary.*

| Gate | Who clears it | What happened |
|---|---|---|
| Policy and labels before code | Owner | Committed by the owner, `514996f` |
| Live requests | Owner | Authorized; 3 made |
| PROP-1 | Owner | **[DEFER](../decisions/DEC-1.json)** |
| Controlled failure | Owner, after their own check | [Run once](../CONTROLLED_FAILURE_RECORD.md) |
| PROP-2 | Owner | **[APPROVE](../decisions/DEC-2.json)** |
| Release | The [released gate](../as_released/gate.py), all eleven conditions | [One file](../runs/live-2/released/shortlist.md) |

**What a yes binds to:** the fingerprint of the whole proposal, which includes a hash of each of the 14 postings. It expires after 24 hours, works once, and covers one local file.

**While waiting:** nothing is released. Silence is a refusal.

**After the review:** the released gate did less than its policy said ([findings 1 to 5, 9 and 14](../audit/FINDINGS_VERIFICATION.md)). The [post-audit gate](../gate.py) fixes those defects. **No one has approved anything through it.**

**Not shown by any gate:** who typed a decision, or whether they understood it.

What could go wrong anyway: [premortem](premortem.md)
