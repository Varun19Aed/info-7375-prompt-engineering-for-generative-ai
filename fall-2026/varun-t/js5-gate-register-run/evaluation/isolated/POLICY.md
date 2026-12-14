# Screening policy (verbatim extract, approved by the owner)

**Fictional persona [OWNER]:** located anywhere in the United States; currently authorized to work in the US but requires future sponsorship; 3 years of experience, targeting junior and mid-level frontend and full-stack positions; no security clearance; internships excluded; new graduate positions allowed if they otherwise qualify.

Every rule is checked and every reason is recorded. Any SKIP reason outranks any DEFER reason.

| Code | Result | When the saved evidence shows | Source |
|---|---|---|---|
| `LOCATION` | SKIP | Every stated location is outside the US, whatever the HTTP status | Owner |
| `CLEARANCE_HELD` | SKIP | An existing clearance is mandatory, with no alternative of obtaining one | Owner |
| `INTERNSHIP` | SKIP | The title or commitment says intern or internship | Owner |
| `SENIORITY` | SKIP | The title says senior, staff, principal, director or lead, or a stated minimum is above 3 years | **[I4]** |
| `NOT_TARGET` | SKIP | Neither the title nor a stated experience requirement names frontend or full-stack work, or the unchanged JS3 filter scores it below its threshold of 5 | **[I5]** |
| `SPONSORSHIP_REFUSED` | SKIP | The posting explicitly refuses sponsorship | Owner |
| `AUTHORIZATION` | SKIP | The posting requires an authorization the persona lacks | **[I6]** |
| `DEAD` | SKIP | Not found on the detail request **and** absent from a complete list | **[I7]** |
| `LOCATION_UNKNOWN` | DEFER | No usable location | **[I7]** |
| `ONE_SIGNAL` | DEFER | Only one sign that the posting is gone | **[I7]** |
| `CLEARANCE_ELIGIBILITY` | DEFER | Eligibility or willingness to obtain a clearance is mandatory, or is accepted in place of holding one. The persona's eligibility is unverified | Owner; wording **[I8]** |

A posting is `KEEP` only if no rule above applies. New graduate status is never a reason to skip. **Unknown sponsorship is a warning, not a rule result:** every such posting carries "SPONSORSHIP UNVERIFIED" beside its title in the proposal and in any released shortlist **[OWNER]**.

**Facts that are easy to misread [OWNER]**

- **Sponsorship** is `offered`, `refused` or `unknown`. Silence is always `unknown`, never shown as available.
- **Clearance** is recorded as `existing required`, `eligibility or willingness required`, `beneficial only`, `not mentioned` or `unclear`. The first is SKIP and the second is DEFER. `Beneficial only` is never a rejection. Wording in a "Require" section counts as mandatory **[I8]**.
- **Salary** is quoted exactly as stated, otherwise "not stated". It is never estimated or borrowed from another posting.
- **Two inherited defects are fixed in JS5 copies:** salary ranges hidden by the shared-sentence rule, and the missing clearance check. JS4 stays unchanged.

