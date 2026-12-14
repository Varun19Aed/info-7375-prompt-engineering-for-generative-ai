# 9. Audit note

**Process:** [procedure](../audit/PROCEDURE.md), then [three predictions](../audit/OWNER_PREDICTIONS.md) committed first, then [the review, unedited](../audit/REVIEW_OUTPUT.md), then [Claude's technical check](../audit/FINDINGS_VERIFICATION.md), then [the owner's judgments](../audit/OWNER_JUDGMENTS.md).

The reviewer was Claude in a fresh session: **AI-assisted review, not independent human verification**. The owner's sections below are the owner's, drafted with ChatGPT's help. Claude arranged them and added links.

## Findings

Sixteen: **14 genuine, 1 partially valid (11), 1 inconclusive (12), no false positives.** Seven were code defects, now fixed in the [post-audit version](../gate.py). The [released version](../as_released/gate.py) keeps them.

## Predictions, scored by the owner

They were prepared with ChatGPT's help.

| Prediction | Owner's score | Owner's reason |
|---|---|---|
| Approval authenticity | Partially matched | The reviewer acknowledged that approval records cannot establish human identity |
| Reproducibility | Partially matched | The salary regression test was skipped without JS4 |
| Evaluation independence | Partially matched | Raised as an acknowledged limitation, not a new defect |

**"None of my predictions anticipated the most significant gate defects."** Claude had suggested scoring the third as missed; the owner's score stands.

## Review timing (finding 12)

> My reported 15-minute review duration was an approximate estimate, not an independently measured duration. I cannot establish the precise division of time before and after the controlled-failure demonstration.

The finding stays inconclusive.

## Other failures and corrections on record

| What went wrong | How it was found | Correction |
|---|---|---|
| The [premortem's](premortem.md) main risk, a stale approval | Triggered on purpose; the owner's check, then the gate | [Recovery](../CONTROLLED_FAILURE_RECORD.md) and PROP-2 |
| Tests missed 4 of 24 broken gates | Removing safeguards one at a time | 4 tests added |
| Warnings were too easy to miss | **The owner's review of PROP-1** | Warnings moved beside each title |
| PROP-1's page denied a re-fetch that happened | Claude, reading the page | [Correction](../runs/live-1/CORRECTION.md), then fixed |
| A commit cited an empty evidence file | Claude, reading the command output | Rerun and [disclosed](../IMPLEMENTATION_REPORT.md) |
| A claim had no saved record | Building the [claim graph](../CLAIM_GRAPH.md) | Removed |

## Gap Account

The owner's text. Claude added only the two headings.

> The fresh-session review was useful because it identified problems that the original tests failed to detect.

**What this kind of reviewer could not reach**

> However, the reviewer could not independently establish who performed the human checks, how thoroughly I understood the postings, or whether the original employer information was accurate and current.

**What a better review could still find**

> A stronger review could include an independent human reviewer, independently written tests and additional adversarial cases.
>
> The corrected implementation has not undergone a genuine human-approved release.

## Sign-off

[`SIGNOFF.md`](../SIGNOFF.md). Next: [transfer reflection](transfer-reflection.md)
