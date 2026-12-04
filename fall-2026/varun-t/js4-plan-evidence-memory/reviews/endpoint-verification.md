# Endpoint verification record (documentation level)

**Date recorded:** 2026-12-03
**Applies to:** PLAN.md v1.1, §5.1 allow-list rows and §5.4 step 1

## Read this first: what this record is and is not

- It is a **documentation-level record, not a live test.** No request to any endpoint below has been made by the project, by the assistant that wrote this file, or by anyone, as part of this plan.
- The documentation findings were **supplied to the project owner through ChatGPT assistance** and passed on to Claude (`claude-sonnet-5-5`), which wrote them into this file. **The project owner has not personally verified these endpoints or findings.** Claude did not fetch the documentation pages for this record.
- The two documentation sources the owner named are listed below. Whether the ChatGPT summary matches those pages exactly has **not** been independently checked by this project.
- Live behaviour (status codes, response shape, field names, size) is established **only** at run time, by the list request validation (PLAN §5.4 step 2) and the detail canary (§5.4 step 3). Passing those is the only thing that would count as a successful live endpoint test, and it has not happened.

## Official documentation sources named by the owner

| Provider | Source |
|---|---|
| Greenhouse | https://docs.greenhouse.io/job-board.html |
| Lever | https://github.com/Lever/postings-api |

## Greenhouse (worker: GitLab, board token `gitlab`)

Findings supplied through ChatGPT assistance:

| Item | Finding |
|---|---|
| List endpoint | `GET https://boards-api.greenhouse.io/v1/boards/gitlab/jobs` |
| Detail endpoint | `GET https://boards-api.greenhouse.io/v1/boards/gitlab/jobs/{id}` |
| List completeness | Documented as returning all published job posts. |
| `content=true` | Optional; adds descriptions to list responses. **Omit it** for the lightweight list request. |
| `meta.total` | Documented in the response. Compare with the number of **unique** returned ids. **Not to be treated as an infallible guarantee of completeness.** |
| Application endpoints | **Not used.** Do not request application questions or any application-submission endpoint. |

Allow-list rows derived from these findings (PLAN §5.1): the two URLs above with **empty query**.

Consistent with the project snapshot (read from `data/raw/00.json`, a local file, not a live test): the GitLab snapshot has a `meta.total` of 252 and 252 records. That agrees with the documented field's presence but says nothing about the live endpoint today.

## Lever (worker: Palantir, site `palantir`)

Findings supplied through ChatGPT assistance:

| Item | Finding |
|---|---|
| List endpoint | `GET https://api.lever.co/v0/postings/palantir?mode=json` |
| Detail endpoint | `GET https://api.lever.co/v0/postings/palantir/{id}` |
| Pagination | The public list API supports `skip` and `limit`. |
| `mode=json` | Requests JSON output. |
| List completeness | **A single list response does not independently establish completeness.** |
| Application | **Never follow `applyUrl`** and never submit applications. |

Allow-list rows derived from these findings (PLAN §5.1): the list row has the **exact fixed query `mode=json`**; the detail row has an empty query. `skip` and `limit` are **not** used in v1.1.

Decision consequence: the Palantir list stays **INCOMPLETE** (PLAN §7.4, reason `no_completeness_signal`) because no completeness signal is documented and v1.1 does not page. Establishing completeness would need extra paged requests that are **not budgeted**. Absence from the Palantir list therefore never counts as evidence.

## Unknowns that this record does not settle

These will be checked at run time or remain open:

1. Whether live responses actually match the documented shapes (list wrapper `{"jobs": […], "meta": {"total": n}}` for Greenhouse; a bare list for Lever, as in the snapshot).
2. Whether the Greenhouse detail response contains the `id`, location, publication fields and description text the verifier needs. The canary checks for the fields the verifier requires and fails the worker if they are missing.
3. Whether the Lever detail response returns a single JSON object for one posting id.
4. Whether either detail endpoint answers HTTP 404 for a closed posting. No known-closed id exists in the snapshot, so this is **not** established.
5. The size of a GitLab detail response (the snapshot has no GitLab descriptions). The 256 KiB detail cap is a guess.
6. Any rate limits or terms of use beyond the documentation summary. Requests are paced at 1 second.

## Rules carried into the plan

- No `content=true`, no `questions=true`, no `skip`/`limit`, no other query string than the exact one on each row.
- No application endpoints, no `applyUrl`, `hostedUrl` or `absolute_url`.
- GET only, HTTPS only, redirects not followed.
- An endpoint passes only by the live checks in PLAN §5.4, never by this record alone.

## Attribution

- Documentation lookup: ChatGPT assistance, relayed by the project owner.
- Recording of the findings in this file: Claude (`claude-sonnet-5-5`), 2026-12-03.
- Personal verification by the project owner: **none claimed.**
