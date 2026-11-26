# Sign-off and Driver's Seat

Student: Varun Tadimeti
Date: November 25, 2026

Status: Full sign-off withheld pending independent
verification of the outstanding requirements.

## Verification performed

| Item | Method | Result |
|---|---|---|
| Baseline filter | AI-assisted automated tests run locally | 9 passed |
| Dataset filtering | Local execution | 1332 processed |
| Reject audit | AI-assisted labels and recomputation | 42 recorded |
| False friend | Actual posting text inspection | Two examples |
| Scoring experiment | Local recomputation | No decision changes |
| Shortlist | Local generation | Four entries |
| Own tool server | Local protocol tests | 9 passed |
| Dataset integrity | SHA-256 comparison | Four unchanged |
| External server | Local protocol interaction | Checks passed |
| Claude connection | Claude MCP CLI | Connected |
| Claude invocation | Actual execution attempt | HTTP 429 |

## Not independently checked

1. Independent human relevance judgments for
   every audit and held-out entry.

2. Successful Claude model-generated tool calls.

3. Comprehensive MCP protocol conformance.

4. Comprehensive filesystem and security isolation.

5. Eligibility, sponsorship and current availability
   of shortlisted jobs.

6. Positive-class recall on held-out examples.

## Claims explicitly not made

- Perfect population accuracy.
- Successful Claude model interaction.
- Comprehensive security.
- Model training or learned scoring weights.
- Employment or sponsorship eligibility.

## Driver's seat

| Decision | Origin | Verification |
|---|---|---|
| Candidate persona | AI-assisted proposal | FILTER.md |
| Filter weights | AI-assisted manual design | Automated tests |
| Audit labels | AI suggestions entered by owner | Independent review outstanding |
| False friend | Actual source evidence | Local inspection |
| Candidate scoring change | AI-assisted proposal | Held-out experiment |
| Retain baseline | AI-assisted recommendation | No measured decision improvement |
| Read-only tool scope | Assignment contract | Local tests |
| External server selection | AI suggestion | Local execution |
| Final submission | Student responsibility | Pending |

Full sign-off is withheld rather than claiming
completion of unverified requirements.
