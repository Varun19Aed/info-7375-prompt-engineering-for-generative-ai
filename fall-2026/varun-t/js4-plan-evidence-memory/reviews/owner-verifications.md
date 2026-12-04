# Owner statements and personal verifications

**Recorded:** 2026-12-03 by Claude (`claude-sonnet-5-5`), from the owner's messages in conversation.
Only what the owner said they did is recorded as their verification. Claude did not observe the owner's terminal and cannot independently confirm these statements.

## V1. URL-prefix flaw: personally verified by the owner (their report)

| | |
|---|---|
| What the owner reports | They ran the URL-parsing check in their own terminal and observed: `Prefix check: True` and `Actual hostname: evil.example` |
| What it verifies | The security flaw named in the plan review (finding **C4**, `reviews/PLAN_REVIEW.md`): a string-prefix test accepts `https://boards-api.greenhouse.io@evil.example/...` while the URL's parsed hostname is `evil.example`. |
| What it does **not** verify | That plan v1.1's fix works. The fix (parsed scheme, hostname, port and path checks; userinfo rejected; redirects disabled) is exercised only by test T07/T08 on test doubles, run by Claude, not by the owner. No other review finding, test result or endpoint behaviour is verified by the owner. |
| Where it is used | `reports/evidence-matrix.md` row 2 |

For reference, the reviewer's own run of the same kind of check (in `reviews/PLAN_REVIEW.md`, C4) printed `evil.example True`. The owner's wording lists the two values in the other order; the values agree.

## S1. Location of the project: owner statement, not verified by Claude

The owner states they are **not using iCloud at all** and asks to keep the project in `/Users/bapi/Desktop/js4-plan-evidence-memory`. This answers blocker 2 of `reviews/IMPLEMENTATION_FINDINGS.md` as an owner statement. Claude has not inspected the machine's iCloud settings. The S0 lock probe (`reports/preflight-output.txt`) passed on this directory, which shows advisory locking works here at that moment, not why.

## Not claimed

No personal verification by the owner is claimed for: the plan or its review, the endpoint documentation (ChatGPT-assisted), any test result, the premortem outcomes, the planted-error results, the evidence matrix, or any audit judgement (no audit has been done).
