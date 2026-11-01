# Job-Search Agent 1 — Contract

**Date:** October 31, 2026  
**Language:** Python  
**Scope:** One public job board, one fictional résumé, and new postings only.

## 1. Inputs

The agent accepts:

- A configured public Greenhouse job board identifier.
- A fictional résumé stored as JSON.
- Previously seen posting IDs stored in a local state file.
- Public job posting data containing an ID, title, description, and URL.

The résumé contains `name`, `email`, `phone`, `skills`, `target_roles`, and `years_experience`.

## 2. Outputs

For every newly discovered posting, the agent produces:

- Posting ID and title.
- Rule-based verdict: `relevant` or `not_relevant`.
- Claude verdict: `relevant` or `not_relevant`.
- Justification identifying the exact résumé and posting fields used.
- An explicit distinction between deterministic record and model judgment.

The first successful run establishes a baseline and reports zero new postings.

## 3. Refusals and Boundaries

The agent must not:

- Fetch URLs outside its explicitly configured host allow-list.
- Display, upload, or commit a real résumé.
- Treat Claude's judgment as an objective fact.
- Apply for jobs, send messages, log in, or modify external services.
- Invent missing job requirements or résumé qualifications.
- Silently accept malformed model responses.
- Advance state after a failed fetch or invalid response.

## 4. Deterministic Relevance Rule

A posting is relevant if all of the following are true:

1. Its title contains at least one of these case-insensitive phrases: `frontend`, `front-end`, `full stack`, `full-stack`, `software engineer`, or `web developer`.
2. Its title or description contains at least one skill from the fictional résumé's `skills` array, matched as a whole word or exact multiword phrase, case-insensitively.
3. Its description does not explicitly require more years of experience than the résumé provides.

If the description contains multiple explicit minimum-year requirements, use the largest. If no explicit requirement is present, the experience check passes. If a requirement cannot be reliably parsed, flag it for manual review rather than inventing a number.

Missing titles or descriptions cause validation failure, not an assumed positive verdict.

Every justification must identify the posting title match, matched résumé skill, and experience comparison.

## 5. Plausible Wrong Implementations

**Wrong version A:** The program sorts posting titles but does not reorder their IDs or verdicts, producing mismatched records.

**Required test:** Confirm that every verdict, title, and justification remains associated with its original posting ID.

**Wrong version B:** Claude returns `relevant` with a generic explanation such as "This is a good fit."

**Required test:** Reject justifications that do not identify both a résumé field and a posting field, including their actual supporting values.

## 6. Failure Prediction

**October 31, 2026 — Before execution:** I predict that a posting with an ambiguous experience requirement may receive an incorrect relevance verdict because a simple text-based parser cannot reliably interpret every hiring requirement.

## 7. Model Judgment Contract

Claude must return one JSON object containing:

- `posting_id`
- `verdict`
- `resume_evidence`
- `posting_evidence`
- `justification`

The verdict must be either `relevant` or `not_relevant`.

The validator must reject invalid JSON, missing fields, unsupported verdicts, mismatched IDs, empty evidence, and evidence not present in the supplied inputs.

Claude's output is a judgment, not a verified hiring decision.
