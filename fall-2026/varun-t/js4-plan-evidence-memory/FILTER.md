# JS3 Filter Contract

Version: 1.0
Date: 2026-11-25
Status: Pre-implementation proposal

## Starting point

Build on the JS2 project, commit 541c81d,
using the recorded run 20261110T184250624583Z.

The original run retrieved 1,332 postings:
GitLab 252, Stripe 776, Palantir 304.
The configured Netflix endpoint failed.

## Fictional persona

Alex Morgan is a fictional software engineering
candidate interested in frontend and full-stack roles.

Target technologies: React, Angular, TypeScript,
JavaScript, and Node.js.

Junior and mid-level regular employment is preferred.
No hard geographic restriction is imposed.

## Filter rules

All matching is case-insensitive and uses explicit
word or phrase boundaries.

R1: Frontend, front-end, front end, full-stack,
full stack, or fullstack in the title: +5.
Reason: direct alignment with target roles.

R2: Software engineer, software developer, or
software development engineer in the title: +3.
Reason: potentially relevant engineering work.

R1 and R2 are mutually exclusive; use the larger score.

R3: Each distinct target technology explicitly
mentioned in the description: +1, capped at +4.
Reason: technical alignment without rewarding repetition.

R4: Senior, staff, principal, or director
in the title: -3.
Reason: seniority mismatch.

R5: Intern or internship in the title: -3.
Reason: regular employment is preferred.

Each penalty applies at most once.

Keep a posting when its score is at least 5.

All weights, caps, and thresholds are hand-set,
not trained or fitted.

## Evidence rules

SUPPORTED: The posting explicitly supports the claim.

CONTRADICTED: The posting explicitly states information
incompatible with the claim.

INSUFFICIENT: The posting does not provide enough
information to establish or contradict the claim.

Every supported or contradicted claim must include
a source field and an exact supporting quotation.

A keyword match establishes potential relevance,
not necessarily entailment.

A technology mention does not automatically establish
that the technology is required.

Missing sponsorship, compensation, seniority, or
work authorization information must not be inferred.

When evidence is insufficient, say "I cannot tell."

## Expected sources

GitLab and Stripe: Greenhouse public job board data.
Palantir: Lever public job board data.

Expected fields: source, company, posting ID, title,
location, URL, and description when available.

The original Greenhouse records inspected lack
description fields. Preserve the original snapshot.
Any additional retrieval must be separately recorded.

Missing descriptions contribute zero technology points.
Missing evidence must result in abstention.

Failed sources must be reported, not interpreted as
having zero available jobs.

## Wrong versions to test

W1: Accept any posting containing "React" anywhere.
This may confuse ordinary language with the technology
or accept an unrelated role.

W2: Award points for every repeated keyword occurrence.
This may rank keyword-heavy postings above better roles.

W3: Treat missing sponsorship information as evidence
that sponsorship is available.
This violates the evidence and abstention rules.

## Audit plan

Use a reproducible random sample of at least 30 rejects.
Also inspect borderline postings and a sample of kept jobs.

The project owner must personally judge these samples.

Record measured false friends, proposed rule changes,
accepted changes, and rejected changes.

Keep held-out labels separate from filter tuning.

Change only one scoring object during the experiment.

Do not interpret sample error rates as exact population
error rates.

## Boundaries

Read-only public data and local project files.
No applications, emails, messages, or logins.
No real resume, credentials, or personal contacts.

The tool server must not expose write operations.

## Version 1.1 candidate experiment

Proposed after baseline audit on 2026-11-25.

Change only React matching from case-insensitive
to case-sensitive.

Reason: observed ordinary-language false friend
"react quickly to new stimuli".

No other scoring parameters change.

The baseline remains version 1.0 until the
experiment has been evaluated.

Potential limitation: lowercase technical mentions
may be incorrectly excluded.
