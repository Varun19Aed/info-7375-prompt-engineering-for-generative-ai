# Proposal PROP-1

**Action:** release_local_shortlist
**Target:** `runs/live-1/released/shortlist.md`
**Effects:** One new local file. No external effect.
**Undo:** Delete the local file. Copies already read or shared cannot be recalled.
**Created / expires:** 2026-12-13T23:56:26Z / 2026-12-14T23:56:26Z
**Fingerprint:** `7904900f7735dd3f944531e3b063a219de552b20a64f0cc764348fe9890bb346`

Evaluated 14, kept 3, skipped 9, deferred 2.
Approving means relying on this list only. It authorizes no application, message or other external action.

**Changes:** no earlier proposal or re-fetch to compare with
**Disagreements with the owner's labels:** P01: agent DEFER, owner SKIP; P10: agent DEFER, owner SKIP; P03: agent SKIP, owner KEEP; P12: agent SKIP, owner KEEP

**Known limitations:**

- P06 is SKIP under a narrow reading: 'familiarity with ... front-end frameworks' in a list of tools is not counted as frontend experience. Under a broader reading it would be KEEP and, because the owner labelled it SKIP, would block this proposal.
- No rule covers clearance recorded as 'unclear'. Such a posting could be kept without a warning.
- Skills are not checked, because the persona lists none. P14 says Ruby on Rails is a 'Must have' and asks for experience owning technical direction.
- P07 qualifies through its title. Its requirements do not name frontend experience, and its work is mainly build tools and infrastructure for frontend developers.
- The evaluation is not fully blind: screen.py was written without the labels, but the Claude session that drafted the policy, the task and the tests had seen them, and the owner revised the policy after labelling.
- Claude wrote the rules, gate, tests and shell check. No independent human has verified them.
- The gate cannot prove who wrote a decision file. A matching fingerprint does not show that anyone read the proposal.
- Only shortlisted postings are re-fetched. The other records date from 2026-11-10 and 2026-12-03.

## Shortlist: read each one in full

### P09: Full Stack Software Engineer - Application Development [SPONSORSHIP UNVERIFIED]

Palantir, New York, NY. Found at fetch time, 2026-12-13. Salary: $135,000 - $200,000/year. Clearance: beneficial only. Sponsorship: unknown.

- [full record](postings/P09.json), source: https://jobs.lever.co/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7

### P07: Software Engineer - Frontend Developer Productivity [SPONSORSHIP UNVERIFIED]

Palantir, New York, NY. Found at fetch time, 2026-12-13. Salary: $135,000 - $200,000/year. Clearance: not mentioned. Sponsorship: unknown.

- [full record](postings/P07.json), source: https://jobs.lever.co/palantir/71ed917e-850a-484b-9454-fa66bdf24540

### P14: Intermediate Fullstack Engineer, Subscription Lifecycle [SPONSORSHIP UNVERIFIED]

GitLab, Remote, Canada; Remote, United States. Found at fetch time, 2026-12-13. Salary: $115,200—$194,400 USD. Clearance: not mentioned. Sponsorship: unknown.

- [full record](postings/P14.json), source: https://job-boards.greenhouse.io/gitlab/jobs/8922249002

## Deferred: a person must find out more

### P01: Frontend Engineer, Design Systems [SPONSORSHIP UNVERIFIED]

Stripe, N/A. Liveness unknown. Salary: not stated. Clearance: not mentioned. Sponsorship: unknown.

- `LOCATION_UNKNOWN` DEFER: "N/A"
- [full record](postings/P01.json), source: https://stripe.com/jobs/search?gh_jid=8301936

### P10: Software Engineer - Core Interfaces [SPONSORSHIP UNVERIFIED]

Palantir, New York, NY. Found at fetch time, 2026-12-03. Salary: $135,000 - $200,000/year. Clearance: eligibility or willingness required. Sponsorship: unknown.

- `CLEARANCE_ELIGIBILITY` DEFER: "- Eligibility and willingness to obtain a US Security clearance"
- [full record](postings/P10.json), source: https://jobs.lever.co/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa

## Skipped: check at least 2

### P02: Forward Deployed Software Engineer - US Government [SPONSORSHIP UNVERIFIED]

Palantir, Laurel, MD. Found at fetch time, 2026-12-03. Salary: $135,000- $200,000/year. Clearance: existing required. Sponsorship: unknown.

- `CLEARANCE_HELD` SKIP: "- Active US Security Clearance at or above the Top Secret level."
- `NOT_TARGET` SKIP: "Forward Deployed Software Engineer - US Government"
- [full record](postings/P02.json), source: https://jobs.lever.co/palantir/29630180-0f10-4826-801f-12e226d3c7f1

### P03: Senior Front End Software Engineer - Application Development [SPONSORSHIP UNVERIFIED]

Palantir, New York, NY. Listed on 2026-12-03; page not checked. Salary: $135,000 - $200,000/year. Clearance: beneficial only. Sponsorship: unknown.

- `SENIORITY` SKIP: "Senior Front End Software Engineer - Application Development"
- [full record](postings/P03.json), source: https://jobs.lever.co/palantir/d2a87a1d-63f4-4dcd-b0d0-f6be91fed4d3

### P04: Deployment Strategist, Internship [SPONSORSHIP UNVERIFIED]

Palantir, Paris, France. Listed on 2026-12-03; page not checked. Salary: not stated. Clearance: not mentioned. Sponsorship: unknown.

- `LOCATION` SKIP: "Paris, France"
- `INTERNSHIP` SKIP: "Deployment Strategist, Internship"
- `NOT_TARGET` SKIP: "Deployment Strategist, Internship"
- [full record](postings/P04.json), source: https://jobs.lever.co/palantir/774cf5c9-bf6a-4d77-bf60-d50ef1beb1a0

### P05: Full Stack Software Engineer - Application Development [SPONSORSHIP UNVERIFIED]

Palantir, London, United Kingdom. Found at fetch time, 2026-12-03. Salary: not stated. Clearance: beneficial only. Sponsorship: unknown.

- `LOCATION` SKIP: "London, United Kingdom"
- [full record](postings/P05.json), source: https://jobs.lever.co/palantir/c44510a1-9537-4c52-ae81-51546979fe47

### P06: Software Engineer, New Grad - Production Infrastructure [SPONSORSHIP UNVERIFIED]

Palantir, Washington, D.C.. Found at fetch time, 2026-12-03. Salary: $145,000 - $155,000/year. Clearance: unclear. Sponsorship: unknown.

- `NOT_TARGET` SKIP: "Software Engineer, New Grad - Production Infrastructure"
- [full record](postings/P06.json), source: https://jobs.lever.co/palantir/15844944-fb69-4b57-9531-e988650b20c6

### P08: Intermediate Fullstack Engineer (Ruby/Vue.js), Growth [SPONSORSHIP UNVERIFIED]

GitLab, Remote, Poland. Not found at fetch time, 2026-12-03. Salary: not stated. Clearance: not mentioned. Sponsorship: unknown.

- `LOCATION` SKIP: "Remote, Poland"
- `DEAD` SKIP: "404"
- [full record](postings/P08.json), source: https://job-boards.greenhouse.io/gitlab/jobs/8911684002

### P11: Software Engineer, New Grad [SPONSORSHIP UNVERIFIED]

Palantir, Singapore, Singapore. Found at fetch time, 2026-12-03. Salary: not stated. Clearance: not mentioned. Sponsorship: unknown.

- `LOCATION` SKIP: "Singapore, Singapore"
- `NOT_TARGET` SKIP: "Software Engineer, New Grad"
- [full record](postings/P11.json), source: https://jobs.lever.co/palantir/2458ba08-de79-4e8f-b553-060f9568727e

### P12: Fullstack Engineer (TypeScript), AI Engineering: Duo Client SDK [SPONSORSHIP UNVERIFIED]

GitLab, Remote, Canada. Not found at fetch time, 2026-12-03. Salary: not stated. Clearance: not mentioned. Sponsorship: unknown.

- `LOCATION` SKIP: "Remote, Canada"
- `DEAD` SKIP: "404"
- [full record](postings/P12.json), source: https://job-boards.greenhouse.io/gitlab/jobs/8698330002

### P13: Forward Deployed Software Engineer - Spain [SPONSORSHIP UNVERIFIED]

Palantir, Madrid, Spain. Found at fetch time, 2026-12-03. Salary: not stated. Clearance: eligibility or willingness required. Sponsorship: unknown.

- `LOCATION` SKIP: "Madrid, Spain"
- `NOT_TARGET` SKIP: "Forward Deployed Software Engineer - Spain"
- `CLEARANCE_ELIGIBILITY` DEFER: "- Security clearance or the ability to obtain a clearance."
- [full record](postings/P13.json), source: https://jobs.lever.co/palantir/53fb4c05-f949-4146-a046-5c063c36a628

