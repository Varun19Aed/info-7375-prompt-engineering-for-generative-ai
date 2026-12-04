# PLAN.md — Job-Search Agent 4: The Plan, the Evidence, and the Memory

**Version:** 1.1
**Status:** FINAL PLANNING VERSION 1.1 — owner decisions recorded 2026-12-03; formal approval file `reviews/approval.md` NOT yet written; reviewed by AI only
**Revised:** 2026-12-03 (planning only; nothing in this plan has been executed)
**Course:** Northeastern INFO 7375, Chapters 10–12
**Workers:** GitLab (Greenhouse board) and Palantir (Lever board)
**Previous version:** v1.0 is preserved in Git history (commit `e4cd0be`). The review of it is `reviews/PLAN_REVIEW.md` (commit `15af60f`). What changed and why is in `reviews/PLAN_CHANGES.md`.

> **About the review.** v1.0 was reviewed by the same AI model that drafted it, so
> that review is not independent. **No finding has been confirmed by the project
> owner.** Owner decisions (D1–D7, option A, and F1–F6 in §0.1) are recorded as the
> owner stated them in conversation. They are not yet an approval file (§19), and
> **no endpoint has been tested live** (`reviews/endpoint-verification.md` is a
> documentation-level record whose findings came through ChatGPT assistance and were
> not personally verified by the owner).
>
> Nothing below is a result. Budgets and thresholds were approved by the owner
> (F1, F4); they are decisions, not measured or validated values. Sections called "Observed" describe files that were read,
> not code that was run. Result fields are empty on purpose.

---

## 0. How to read this plan

| Chapter | Idea | Where |
|---|---|---|
| 10 — The Plan | Write down every step, permission, order and stop rule before acting. | §2–§6 |
| 11 — The Evidence | A claim counts only with a quotation tied to *the right posting, source and field*, checked by something other than what made the claim. | §5, §7, §13 |
| 12 — The Memory | Workers share notes safely: versioned, atomic, stale writes rejected, and the final report proves nothing was lost. | §8–§11 |

### 0.1 Owner decisions recorded so far

| # | Decision (as stated by the owner) |
|---|---|
| D1 | GitLab and Palantir are the workers. Public API endpoints are verified before use. |
| D2 | v1.0 budgets were accepted; the **revised v1.1 budgets in §6 are approved** (F1). |
| D3 | Deterministic Python, no runtime LLM dependency. |
| D4 | Superseded by R14 below: audit **up to five** candidates per worker. |
| D5 | A seeded second run replaces waiting for another real day. |
| D6 | Stripe stays in the snapshot only; no Stripe worker. |
| D7 | Filter v1.0 is unchanged. |
| A | **Option A:** add one allow-listed list request per worker so the real run can discover new postings. |
| F1 | **Revised v1.1 budgets approved** (§6). |
| F2 | **Keep the conservative two-signal "not found" rule** (§7.4). |
| F3 | **The snapshot timestamp is inferred from the run ID** `20261110T184250624583Z` in `FILTER.md`, not independently verified (§7.5). |
| F4 | **Owner-approved heuristic thresholds** (§6.6): 10% boilerplate, 50% suspicious shrink, six new postings per worker. They are judgement calls, **not empirically validated.** |
| F5 | **Audit seed 7375**, recorded in `reviews/audit-seed.md` before any sample is selected (§14). |
| F6 | **Skip the optional blind wrong claim**; keep every planted-error test and correct-claim control (§13.3). |
| F7 | **Commit the finalized plan and premortem before implementation and before T26** (§11). |
| F8 | **Documentation-level endpoint findings** recorded in `reviews/endpoint-verification.md`, attributed to ChatGPT assistance, not personally verified by the owner, not live-tested (§5.4). |

### 0.2 The fifteen v1.1 requirements and where each is met

| # | Requirement | Section |
|---|---|---|
| 1 | Bind every quotation to posting ID, source and field | §7.1–§7.3 |
| 2 | Allow-listed list requests to discover new postings | §2 (S4), §5.1, §7.5 |
| 3 | Justified, bounded response-size limit that fits the Palantir list | §6.2 |
| 4 | Prefer structured `workplaceType` over description boilerplate | §7.6 |
| 5 | Validate parsed hostname, scheme, path; reject userinfo and unauthorised redirects | §5.2–§5.3 |
| 6 | Endpoint validation before job-specific requests | §5.4, S4–S6 |
| 7 | Incomplete lists, network failures and limited samples never prove a posting is gone | §7.4 |
| 8 | Version check and memory write atomic under the same lock | §8.3 |
| 9 | Deterministic lost-update premortem test | §11, T26 |
| 10 | Final report checks both workers' updates survived | §8.5, S12, T29 |
| 11 | Real and seeded memory kept separate | §8.6, §9, T30 |
| 12 | Labelled synthetic fixtures for evidence cases missing from real data | §7.7 |
| 13 | Planted numerical-error test and correct-claim control | §13.3, T35 |
| 14 | Audit up to five per worker; all if fewer than five | §14 |
| 15 | Request budgets enforced across both workers | §6.3 |

---

## 1. Starting point and objective

### 1.1 Starting point (observed by reading, not running)

| Item | Observation |
|---|---|
| Git | `ad08d6e` JS3 starting point; `e4cd0be` PLAN v1.0; `15af60f` review. |
| `engine.py` | 30 lines. `load()` reads `data/raw/00.json` (GitLab), `01.json` (Stripe), `02.json` (Palantir). `score()` applies R1–R5, keep if score ≥ 5. Standard library only. |
| `FILTER.md` | JS3 contract v1.0 (dated 2026-11-25). Evidence labels SUPPORTED / CONTRADICTED / INSUFFICIENT, abstain with "I cannot tell". Names the recorded JS2 run `20261110T184250624583Z`. Lists a v1.1 React candidate that is **not adopted**. |
| `test_engine.py` | 9 `unittest` tests incl. `len(load()) == 1332`. Not run during planning. |
| `data/js2_summary.json` | `{"exit_code":10,"failed_boards":1,"requests":4,"state_committed":false,"successful_boards":3}` |
| `data/raw/00.json` | GitLab. Object `{"jobs":[…],"meta":{"total":252}}`. 252 records, **no description fields**. Largest record 829 bytes. File 177,318 bytes. |
| `data/raw/01.json` | Stripe. `meta.total` 776. No descriptions. Not a worker. |
| `data/raw/02.json` | Palantir. Bare JSON list, 304 records, **all with descriptions**, `workplaceType`, `applyUrl`, `hostedUrl`. Largest record 47,542 bytes, mean about 19,560. **File 5,931,064 bytes.** No `meta.total` or other completeness field. |
| Empty directories | `evidence/`, `prompts/`, `reports/`, `tests/` empty at v1.0; `reviews/` holds the v1.0 review. |

252 + 776 + 304 = 1,332 (matches `FILTER.md` and `test_snapshot`).

### 1.2 Facts from the review that shape v1.1 (my own ad hoc counts, not engine output)

- Palantir `workplaceType`: hybrid 189, onsite 114, remote 1; yet 298 of 304 contain the sentence "in-person work affords the opportunity…". That sentence says nothing specific (§7.6).
- GitLab: 223 of 252 `location.name` values begin "Remote".
- "sponsor" appears in 0 of 304 Palantir records (any field). Sponsorship, work-authorization and similar paths therefore need labelled synthetic fixtures (§7.7).
- 229 Palantir postings contain a `$` figure; 192 contain more than one.
- GitLab has no descriptions, so every GitLab keep must be an R1 title (frontend/full-stack). A rough title regex finds 5, one of them "Staff" (−3). The authoritative count comes from S2, not from this plan.
- `meta.total` exists in the GitLab snapshot (a completeness signal). Palantir's snapshot has none.

### 1.3 Objective

For the GitLab and Palantir postings that pass filter v1.0 — **both from the preserved snapshot and new ones found by a live list request** — produce a short summary in which every claim about liveness, newness, location, remote status, work authorization, sponsorship and pay is:

- **SUPPORTED** with a locator (source, posting ID, field) and an exact quotation,
- **CONTRADICTED** with a locator and an exact quotation, or
- **INSUFFICIENT** → "I cannot tell."

Then demonstrate with planned tests that: the order is executable (§3), shared notes lose nothing (§8, §11), a planted wrong number is caught (§13), and hostile text cannot steer the agent (§12).

### 1.4 Prohibitions

The agent never applies for jobs, emails, messages, logs in, reads or creates a real resume or credentials, or contacts anything outside the allow-list (§5). It does not change `engine.py`, `FILTER.md`, `test_engine.py` or `data/`. The persona stays the fictional Alex Morgan.

---

## 2. Execution steps: inputs, outputs, permissions

Permissions: **R** read local file, **W** write local file (only in the listed directory), **N** HTTPS GET to an allow-listed URL (§5). Anything not listed is denied. `<id>` is a run identifier chosen at run time; this plan does not invent one. `[w]` means the step exists once per worker, `g` = GitLab, `p` = Palantir. New files are **planned**.

| ID | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | **Preflight gate** | `PLAN.md`, `budgets.json`, `reviews/approval.md`, `reviews/endpoint-verification.md`, `reviews/audit-seed.md` | `evidence/run-<id>/preflight.json` | R those; W `evidence/run-<id>/` (created with `exist_ok=False`) |
| S1 | **Freeze source evidence** | `data/raw/00–02.json`, `data/js2_summary.json`, `engine.py`, `FILTER.md` | `manifest.json` (SHA-256, sizes, git commit); `snapshot_ids.json`; `boilerplate.json` (§7.6) | R sources; W run dir |
| S2 | **Score snapshot** | manifest, `engine.py` v1.0 | `scores.json` | R; W run dir. Imported with bytecode writing off. |
| S3 | **Select snapshot candidates** | `scores.json` | `candidates.json` (≤ 12 per worker; kept only; sorted by score desc, id asc) | R; W run dir |
| S4[w] | **List request and endpoint validation** | manifest, allow-list rows | `list/<w>.capture` (raw bytes), `listcheck.<w>.json` (shape, completeness, reasons) | R; **N** list URL only; W `raw/<w>/` |
| S5[w] | **Discover and score new postings** | `listcheck.<w>.json`, `snapshot_ids.json`, `candidates.json` | `new_candidates.<w>.json` (≤ 6, kept by the unchanged scorer via the adapter in §7.5) | R; W run dir |
| S6[w] | **Detail canary** | list capture, candidates | `canary.<w>.json` (pass/fail with reasons) | R; **N** detail URL for one id; W `raw/<w>/` |
| S7[w] | **Detail verification** | candidates, new candidates, canary result | `raw/<w>/<id>.capture`; batched notes; local ledger `ledger.<w>.jsonl` | R; **N** detail URL template; W `raw/<w>/`, ledger; notes **only** via `memory.py` |
| S8 | **Notes checkpoint and survival check** | `notes.json`, both ledgers, request logs, capture files | `notes.checkpoint.json`, `survival.json` | R; W run dir |
| S9 | **Independent verifier** | captures, snapshot records, manifest, `boilerplate.json` (not worker conclusions) | `verdicts.json` | R; W run dir; **no N** |
| S10 | **Draft summary** | `verdicts.json` | `reports/summary-<id>.json` + `.md` (structured claims, §13.1) | R; W `reports/` |
| S11 | **Claim check** | summary, captures, snapshot | `claimcheck.json` | R; W run dir; **no N** |
| SR1 | **Seeded copy and mutate** | run-1 evidence (hash-verified), seed | `evidence/seeded-<seed>/inputs/`, `mutations.json` | R run-1; W seeded dir |
| SR2 | **Seeded verify** | seeded inputs, seeded notes | `seeded-<seed>/verdicts.json` | R; W seeded dir; no N |
| SR3 | **Seeded summary** | seeded verdicts | `reports/seeded-summary-<seed>.*` | R; W `reports/` |
| SR4 | **Seeded claim check** | seeded summary | `seeded-<seed>/claimcheck.json` | R; W seeded dir |
| S12 | **Final report** | all above | `reports/final-<id>.md` | R; W `reports/` |

Workers are separate OS processes, one per board, running S4[w]→S7[w]. The orchestrator runs S0–S3, S8–S12 and SR1–SR4.

---

## 3. Dependency graph, order, and evidence on every edge

### 3.1 Edge list (source of truth for T01)

```
S0→S1, S1→S2, S2→S3,
S3→S4g, S3→S4p,
S4g→S5g, S4p→S5p, S3→S5g, S3→S5p,
S5g→S6g, S5p→S6p, S6g→S7g, S6p→S7p,
S7g→S8, S7p→S8, S8→S9, S9→S10, S10→S11, S11→S12,
S1→SR1, S8→SR1, S9→SR1, SR1→SR2, SR2→SR3, SR3→SR4,
SR4→S12, S8→S12
```

### 3.2 Why the order is executable and acyclic

Level = 1 + the highest level of its predecessors:

| Level | Steps |
|---|---|
| 0 | S0 |
| 1 | S1 |
| 2 | S2 |
| 3 | S3 |
| 4 | S4g, S4p |
| 5 | S5g, S5p |
| 6 | S6g, S6p |
| 7 | S7g, S7p |
| 8 | S8 |
| 9 | S9 |
| 10 | S10, SR1 |
| 11 | S11, SR2 |
| 12 | SR3 |
| 13 | SR4 |
| 14 | S12 |

Every edge goes from a strictly lower level to a strictly higher one (spot checks: `S9→SR1` 9→10; `S8→SR1` 8→10; `SR4→S12` 13→14; `S11→S12` 11→14; `S3→S5g` 3→5). A cycle needs an edge that goes sideways or down; none exists. The two workers share no edge with each other: they interact only through the shared notes file, which is a *memory* dependency guarded by versions (§8), not a *control* dependency, so it adds no cycle. The network is touched only after all local steps S0–S3 pass, so a local failure costs zero requests.

**T01** runs Kahn's algorithm on the edge list in this section, fails on any cycle or on any edge not strictly upward in level, and fails if a seeded step writes into run-1 evidence.

### 3.3 Evidence condition on every edge

An edge is crossable only if its condition is true; otherwise the stop path in §4 runs.

| Edge | Testable condition | Tests |
|---|---|---|
| S0→S1 | Approval file exists, names PLAN version `1.1`, records the git blob hashes of `PLAN.md` and `budgets.json`; working files equal those blobs; `reviews/endpoint-verification.md` has an entry for every allow-list row; `reviews/audit-seed.md` is committed; header status is no longer a DRAFT; `reviews/audit-seed.md` records seed 7375; fs lock probe passes. | T02, T03 |
| S1→S2 | Manifest lists every hashed file; re-hash equals manifest; `git status --porcelain` clean for `data/`, `engine.py`; boilerplate registry reproduces byte-identically on a second computation. | T04 |
| S2→S3 | `scores.json` has 1,332 records (252/776/304); `keep == (score >= 5)`; two runs byte-identical; the 9 existing tests pass; adapter reproduces engine scores on all snapshot records. | T05 |
| S3→S4[w] | Candidates only kept, only that company, no duplicate ids, ≤ 12. Zero candidates is allowed (list request still proceeds to find new postings). | T06 |
| S4[w]→S5[w] | Request passed URL validation; response read fully within cap (or marked INCOMPLETE with a reason); body parses; shape valid; ids valid and unique; completeness computed by the §7.4 rule and recorded either way. Invalid shape → STOP-ENDPOINT for that worker. | T07, T08, T12, T13 |
| S3→S5[w], S4[w]→S5[w] | New ids = list ids not in snapshot; each scored by the unchanged scorer; ≤ 6 kept; presence in an INCOMPLETE list still counts for *new* (presence is positive evidence). | T15 |
| S5[w]→S6[w] | Canary id chosen by rule (§5.4): in the list **and** in the snapshot. If none exists → STOP-ENDPOINT. | T14 |
| S6[w]→S7[w] | Canary passed: HTTP 200, JSON, returned `id` equals requested id, required fields present. Otherwise **no further detail request is made.** | T14 |
| S7[w]→S8 | Worker state is `DONE`, `BUDGET_STOP`, `REFUSED_STOP` or `ENDPOINT_STOP`; request log lines ≤ allowance; every capture has SHA-256 and length; notes have required fields incl. locator. | T10, T11, T12 |
| S8→S9 | Survival check (§8.5) passes: both workers' accepted writes all present, hash chain valid, capture↔note index complete in both directions. Fail → run INVALID, no summary. | T29 |
| S9→S10 | Verdict for every (candidate × 7 dimensions); every SUPPORTED/CONTRADICTED has a locator and a quote passing §7.3; every INSUFFICIENT has a reason code. | T17, T18, T19, T22 |
| S10→S11 | Every claim has the §13.1 fields; free text without a claim record is rejected. | T34 |
| S11→S12 | 100% of claims checked; planted numerical errors flagged; correct controls pass; unmodified summary has zero FAIL. | T35, T36 |
| S1,S8,S9→SR1 | Run-1 evidence hashes equal manifest and checkpoint; seed recorded; seeded directory new and empty. | T31, T43 |
| SR1→SR2→SR3→SR4 | Every seeded artefact stamped `run_kind: "seeded_replay"`, `elapsed_real_days: 0`; seeded notes file distinct from real. | T30, T32, T43 |
| SR4→S12, S8→S12 | Run-1 evidence hashes unchanged; real notes hash unchanged; no real-report text cites a seeded artefact; survival check re-run passes. | T29, T33, T44 |

---

## 4. Stop conditions, refusals, bounded retries

### 4.1 Stop conditions

| Code | Trigger | Result |
|---|---|---|
| STOP-APPROVAL | S0 condition false, or any budget/plan blob differs from the approval record | Nothing runs. |
| STOP-FS | Lock probe fails, or the evidence path looks cloud-synced or networked | Nothing runs. Use a local disk. |
| STOP-HASH | Any hash mismatch or protected file changed | Run ends; no valid summary. |
| STOP-TESTS | Existing `test_engine.py` fails | Failure output reported verbatim. |
| STOP-ENDPOINT | List shape invalid, canary fails, no canary id exists, or every detail request returns 404 | That worker ends with "endpoint suspect". **Never reported as "all postings gone".** |
| STOP-BUDGET | Any allowance in §6 reaches zero | Worker finishes the current response, notes what it did not verify; unverified items become INSUFFICIENT. |
| STOP-REFUSAL | Forbidden action attempted (§4.3) | That worker ends; attempt logged; the other continues. |
| STOP-STALE | A note lost more than the stale-retry bound (§4.2) | The pending note is saved to the worker's side file; worker ends; run flagged. |
| STOP-MEMORY | Notes file fails schema or chain check, lock timeout, or `run_kind` mismatch | Run ends; the file is **not** overwritten. |
| STOP-FAILS | 3 consecutive fetch failures in one worker | Board reported as **failed**, not "0 jobs". |
| STOP-CLOCK | Wall-clock budget reached; orchestrator terminates the worker | As STOP-BUDGET. |
| STOP-SYNTHETIC | A record flagged synthetic appears in real captures | Run ends. |

A stopped run still produces a report listing what was and was not verified. A run flagged **INVALID** (S8 survival failure, request-log mismatch) produces a report that says INVALID at the top and no summary of postings.

Verifier/claim-checker disagreement: the safer label (INSUFFICIENT) is used and both are shown. Workers' notes are not compared with verdicts (the verifier does not read worker conclusions).

### 4.2 Bounded retry policy

- Retry **only** on timeout, connection reset, HTTP 429, HTTP 5xx.
- **Never** retry other 4xx. A 404 is evidence handled by §7.4, not an error to retry around.
- **Any 3xx is a failed attempt and is not followed** (§5.3). Not retried.
- At most **2 retries per URL**, back-off 2 s then 4 s, plus a 1 s pause between all requests *(approved with §6)*. `Retry-After` honoured up to 30 s; longer → give up (INSUFFICIENT).
- Every retry consumes the same request allowance as a first attempt.
- Per worker, retries across all URLs ≤ **10** (the retry pool, §6.1).
- Stale-write retries: at most **10** per note *(approved with §6)*, each after re-reading and re-judging, with randomised 50–250 ms back-off from an injectable sleeper and RNG.
- Every loop is a `for` over a fixed range; none is `while True`.

### 4.3 Refusals

| Code | Condition | Action |
|---|---|---|
| REF-ENDPOINT | URL fails §5.2 validation | `Refused`; log the URL with query stripped; no request; worker ends. |
| REF-REDIRECT | A 3xx response arrives | Not followed; logged; counts as a failed attempt. |
| REF-ACTION | Any code path for apply, email, message, login or resume | Not implemented at all; T09 scans for it. |
| REF-PRIVATE | Path under `private/` or a resume file | Refuse and log. |
| REF-WRITE-SOURCE | Write path resolves into `data/`, `engine.py`, `FILTER.md`, `test_engine.py` | Refuse and log. |
| REF-INSTRUCTION | Posting text asks the agent to do something | Recorded as data only (§12). |

---

## 5. Network safety, endpoint validation

### 5.1 Allow-list rows (from the documentation-level record in `reviews/endpoint-verification.md`; **not yet live-tested**)

Rows define host, a fully anchored path regex, and an **exact** query string. GET only. HTTPS only.

| Row | Host | Path regex | Exact query | Purpose |
|---|---|---|---|---|
| gitlab-list | `boards-api.greenhouse.io` | `^/v1/boards/gitlab/jobs$` | *(empty)* | list of postings; **no `content=true`** |
| gitlab-detail | `boards-api.greenhouse.io` | `^/v1/boards/gitlab/jobs/[0-9]{1,20}$` | *(empty)* | one posting |
| palantir-list | `api.lever.co` | `^/v0/postings/palantir$` | `mode=json` | list of postings; no `skip`/`limit` |
| palantir-detail | `api.lever.co` | `^/v0/postings/palantir/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` | *(empty)* | one posting |

A query is never free-form: it is exactly the string in the row or the request is refused (§5.2 item 6). Changing a row needs a new plan version (§6.5).

**Not allowed:** `job-boards.greenhouse.io`, `stripe.com`, `palantir.com`, any `applyUrl`, `hostedUrl` or `absolute_url`, any `/apply` or login path, **any Greenhouse application-question or application-submission endpoint**, any `questions=true` or `content=true` parameter, any `skip`/`limit` parameter, any URL taken from posting text, any non-GET method.

### 5.2 URL validation (parsed, not prefix-matched)

`validate_url(url, row)` rejects unless **all** hold, using `urllib.parse.urlsplit`:

1. Total length ≤ 200; only printable ASCII; no whitespace, control characters, backslash or `%`.
2. `scheme == "https"`.
3. No userinfo: `username is None`, `password is None`, and no `@` in the netloc.
4. `hostname` (parsed) equals the row host exactly. A prefix such as `https://boards-api.greenhouse.io@evil.example/…` fails because its parsed hostname is `evil.example`; `…greenhouse.io.evil.example` fails by equality.
5. Port absent or exactly 443; unparsable port rejects.
6. No fragment; query equals the row's exact query (empty by default).
7. Path matches the row regex with `re.fullmatch`; no `//`, no `.` or `..` segments.
8. The id inserted into a detail path first passes its own regex (`[0-9]{1,20}` or lowercase UUID). **Snapshot and list ids are untrusted data.**

URLs are built only from a row template and a validated id, never from posting text, and validated again immediately before connecting.

### 5.3 Redirects, proxies, TLS

- Redirects are **disabled**: a custom handler returns no redirect request for 301/302/303/307/308. The response is treated as a failed attempt (REF-REDIRECT); the `Location` value is logged as untrusted text and never followed, so there is no "authorised redirect" in v1.1.
- Proxies disabled (`ProxyHandler({})`); system certificate verification on; no cookies; no `Authorization` header; a generic `User-Agent` with no name or email.
- Exactly one function (`fetch()` in one module) opens sockets; every other module is forbidden from importing network primitives (T09).

### 5.4 Endpoint validation before job-specific requests

1. **Documentation check (done at documentation level only).** `reviews/endpoint-verification.md` records, per provider, the official sources the owner named (https://docs.greenhouse.io/job-board.html and https://github.com/Lever/postings-api), the findings supplied through **ChatGPT assistance**, the exact queries, and what remains unknown. **The owner has not personally verified these findings, and this is not a live endpoint test.** Findings carried into this plan: Greenhouse documents the list as returning all published posts and a `meta.total` field to compare with the count of unique ids (a consistency check, not a guarantee); Lever supports `skip`/`limit` paging and a single list response does not establish completeness.
2. **List request validation (S4).** One list GET per worker. Passing requires: URL validated, HTTP 200, JSON content type, response read in full within the cap, expected top-level shape (Greenhouse: object with `jobs` list; Lever: list), each record has an id passing the id regex, ids unique.
3. **Detail canary (S6).** Before any other detail request, one detail GET for a **canary id**: the first id, in sorted order, in (candidates ∩ list ids); if none, the first id in (snapshot ∩ list ids); if none, STOP-ENDPOINT. Passing requires HTTP 200, JSON, returned `id` equal to the requested id, and the fields the verifier needs. If the canary id is itself a candidate its response is reused, not fetched twice.
4. **Endpoint-suspect guard.** If every detail request of a worker returns 404, the result is "endpoint suspect" (STOP-ENDPOINT), not liveness evidence.

What the canary does **not** prove: that a genuinely closed posting returns 404. No known-closed id exists in this snapshot. The report states this.

---

## 6. Budgets and enforcement

### 6.1 Request allowances *(owner-approved, F1)*

| Item | Per worker | Both workers |
|---|---|---|
| List request (first attempt) | 1 | 2 |
| Detail canary (reserved; reused if the canary id is a candidate) | 1 | 2 |
| Detail first attempts: snapshot candidates ≤ 12 + new candidates ≤ 6 | 18 | 36 |
| Retry pool (any URL, ≤ 2 per URL) | 10 | 20 |
| **Allowance** | **30** | **60** |
| Seeded replay | 0 | 0 |

v1.0 had 20 per worker (40 total). The increase pays for the list request, the canary and new-posting verification.

### 6.2 Size and other limits

| Limit | Value *(owner-approved, F1)* | Justification |
|---|---|---|
| Palantir list response | 12 MiB (12,582,912 B) | The observed Palantir list in the snapshot is 5,931,064 B. 12 MiB gives about 2.1× headroom for growth, and v1.0's 2 MB cap would have refused it. |
| GitLab list response | 1 MiB (1,048,576 B) | Observed 177,318 B; about 5.9× headroom (no descriptions). |
| Detail response (either board) | 256 KiB (262,144 B) | Observed Palantir maximum 47,542 B (about 5.5× headroom). **GitLab detail size is unobserved** (snapshot has no descriptions); this is a guess the owner may raise. Over cap → aborted → INSUFFICIENT. |
| Byte allowance, Palantir worker | 40 MiB | Expected use is one list plus about 20 details, roughly 6 MiB; allows three list attempts at the cap. |
| Byte allowance, GitLab worker | 12 MiB | Expected use well under 1 MiB; allows retries. |
| Wall clock per run | 10 minutes | Stops a hung worker. |
| Notes per worker | 60 | Notes are batched per posting (§8.2); expected ≤ 24. |
| Lock acquisition timeout | 30 s | Counts toward wall clock. |
| Redirects followed | 0 | §5.3 |
| Concurrent workers | 2 | |

Bytes are counted as **bytes actually read**, including aborted reads up to the cap. Responses are read in chunks and aborted at cap + 1 byte, or immediately if a `Content-Length` exceeds the cap. An aborted list is INCOMPLETE (§7.4). Byte allowances are hard stops, not promises that every retry fits; hitting one is STOP-BUDGET.

### 6.3 How the budget is enforced across both workers

- The orchestrator gives each worker process **fixed, non-transferable allowances** (requests and bytes) as start-up arguments. There is **no shared counter** between workers, so budget accounting contains no shared-memory race. The 60-request total is the sum by construction.
- The only network function, `fetch()`, **decrements the worker's local counter before every attempt**, retries and the canary included, and raises `BudgetExhausted` at zero. Bytes are decremented as chunks are read.
- `fetch()` appends one line to an append-only `requests.<w>.jsonl` **before** each attempt (URL with query stripped, attempt number, allowance remaining).
- At S8 the orchestrator counts log lines against the allowance and the total. A count above allowance, or a missing log, marks the run **INVALID** (T11). This **detects** a buggy worker; it does not defend against a malicious process with the owner's operating-system permissions (§6.4).
- The orchestrator enforces wall clock by terminating the worker process (`terminate()`, then `kill()`).

### 6.4 Who may change a budget

- **Only the project owner**, by editing `budgets.json`, bumping the plan version, and committing the change. Not a worker, the verifier, the orchestrator, or text in a posting.
- The approval file records the **git blob hash** of `budgets.json` and `PLAN.md`; the orchestrator requires the working files to equal those blobs and `budgets.json` to be read-only on disk. This is **tamper-evidence, not prevention**: the agent runs with the owner's OS permissions and could in principle edit these files. The owner, not the agent, creates the approval commit.
- The agent may *request* more by stopping (STOP-BUDGET) and reporting what it would need.

### 6.5 Plan changes

Adding a step, edge, endpoint or permission needs a new plan version and fresh approval. The run records the plan version it used.

### 6.6 Owner-approved heuristic thresholds (F4)

| Threshold | Value | Where used |
|---|---|---|
| Boilerplate sentence | occurs in ≥ **10%** of a board's snapshot records | §7.6 |
| Suspicious list shrink | list has fewer than **50%** of the board's snapshot count | §7.4 |
| New postings verified | **6** per worker, in addition to up to 12 snapshot candidates | §6.1 |

These are **judgement calls approved by the owner, not empirically validated values.** No test or data analysis in this plan shows they are right; they were chosen to be conservative and easy to audit. Reports must call them "owner-approved heuristic thresholds". Changing one needs a new plan version.

---

## 7. Evidence and independent verification

### 7.1 Independence (and its limit)

The verifier (S9) is a separate module. It imports nothing from worker code, reads captured bytes and the frozen snapshot only, never worker notes, and has no network. The claim checker (S11) is a *separate, deliberately simpler* program that imports nothing from the verifier (T36). This is **code and process independence only**; the same author wrote everything, so the owner's audit (§14) is the human check. Reports must not say "fully independent".

### 7.2 Evidence locator (every quotation is bound)

Every verdict, note and claim that cites text carries a locator:

```
{ "source_kind": "snapshot" | "capture" | "synthetic",
  "source_file": "<path>",            // data/raw/02.json or raw/palantir/<id>.capture
  "source_sha256": "<hash>",           // must equal manifest or capture log
  "record_id": "<id>",                 // the posting's own id, not an array index
  "field_path": "<JSON pointer inside that record>",   // e.g. /descriptionPlain, /lists/2/content, /workplaceType, /location/name
  "quote": "<exact text>",
  "normalisation": "N1" }
```

A quote is valid **only if** all hold:

1. The file's SHA-256 equals the manifest or capture-log hash.
2. Exactly **one** record in the file has `id == record_id` (zero or several → FAIL).
3. `field_path` resolves inside that record.
4. `N1(quote)` is a contiguous substring of `N1(field text)`; quote length ≥ 8 characters and not only digits/whitespace.
5. The verifier also records `shared_text_count`: in how many records of the same capture the quote occurs. This is informational: a posting-specific claim is valid when its own field contains the quote, which is what binding enforces.

A quote that exists in a *different* record, a different field, or a file with a changed hash **fails** (T17). In v1.0 the check was against the whole file, which would have passed a pay quote copied from a different posting (65 Palantir postings share one pay string).

### 7.3 Normalisation N1 (one documented function, fixed order)

1. Parse JSON first; take the field as a string.
2. For HTML fields only (`additional`, `description`, `lists[].content`, Greenhouse `content`): `html.unescape`, replace each tag `<[^>]+>` with one space, `html.unescape` again. Plain fields (`descriptionPlain`, `additionalPlain`) skip this.
3. Unicode NFC; map U+00A0 to space; collapse every run of whitespace to one space; strip.
4. **Case and punctuation are preserved.** Curly quotes are not folded to straight ones.

Observed in the snapshot (Palantir file): 0 `\u` escapes, 8,651 literal curly quotes, 7,043 `&nbsp;`. T18 covers a curly-quote quote, an `&nbsp;` quote, a tag-split quote, a case-changed quote (must FAIL) and a straightened-quote quote (must FAIL).

### 7.4 Liveness, absence, and "never conclude gone from weak signals"

**Definition (COMPLETE list).** A list is COMPLETE only if **all** hold: HTTP 200; fully read within cap; valid JSON and shape; ids valid and unique; at least one record; **a completeness signal**: for Greenhouse, `meta.total` equal to the number of **unique** returned ids (the documentation, as relayed in `reviews/endpoint-verification.md`, describes the list as returning all published posts and documents `meta.total`; this is treated as *consistent with completeness*, **not as an infallible guarantee**, and reports say "consistent with a complete list"). Anything else is **INCOMPLETE**, with a reason code (`oversize`, `truncated`, `shape`, `no_completeness_signal`, `total_mismatch`, `http_error`, `suspicious_shrink`). `suspicious_shrink`: fewer than 50% of that board's snapshot count (an owner-approved heuristic, §6.6); this guards against reading a damaged response as mass closure, and only the owner may change the threshold.

**The Palantir (Lever) list is always INCOMPLETE in v1.1** (`no_completeness_signal`): the documentation-level record says a single list response does not establish completeness, the snapshot has no completeness field, and v1.1 does not page with `skip`/`limit` (extra requests are not budgeted). Absence from the Palantir list is therefore never evidence, and **Palantir liveness cannot reach CONTRADICTED in the real run**; that path is exercised only with synthetic fixtures (§7.7) and the labelled seeded replay (§9).

**Liveness verdicts**, per snapshot or new posting (T16 is a truth table of at least these cases):

| Detail request result | List result | Canary passed this run | Verdict |
|---|---|---|---|
| 200, `id` matches | any | yes | SUPPORTED (live at fetch time) |
| 200, `id` matches | any | no | INSUFFICIENT (endpoint not validated) |
| 404 or 410 | COMPLETE and id absent | yes | **CONTRADICTED** ("not found at fetch time", two independent signals) |
| 404 or 410 | INCOMPLETE, or id present | any | INSUFFICIENT (one signal only) |
| 404 or 410 | any | no | INSUFFICIENT |
| not requested (budget) | COMPLETE and id absent | yes | INSUFFICIENT (list absence alone) |
| not requested | INCOMPLETE and id absent | any | INSUFFICIENT — **an incomplete list never proves absence** |
| timeout, reset, 429, 5xx, oversize, 3xx after the retry bound | any | any | INSUFFICIENT — **a network failure is never evidence of closure** |

The wording is always "not found at fetch time", never "gone", "closed" or "removed". The **two-signal rule is owner-approved (F2)**; relaxing it needs a new plan version.

**Limited samples.** Detail verification covers at most 18 postings per worker. No report may extrapolate from them ("N% of postings are gone"). Summary claims are **per posting** (§13.1); the final report may state counts only for what was actually examined, with the sample size beside every count. Aggregate statements about the board come only from a COMPLETE list or from the whole snapshot, and say so. T16 asserts the claim generator refuses extrapolating sentences.

### 7.5 New postings

- `new_to_snapshot` — SUPPORTED when the id is present in the list capture from this run, absent from the snapshot id set, and the list record is intact. **Presence is positive evidence, so an INCOMPLETE list still supports "present in list"**; only claims about absence need completeness.
- `published_after_snapshot` — an additional, separate claim. Needs a timestamp (`first_published` Greenhouse, `createdAt` Lever) and a snapshot reference time T0. **T0 is the timestamp in the run id `20261110T184250624583Z` named in `FILTER.md`; the owner approved treating it as inferred from the run ID, not independently verified (F3).** Every `published_after_snapshot` verdict and report line carries `t0_basis: "inferred_from_run_id"` and the wording "after the inferred snapshot time". It is never described as a verified retrieval time.
- If an id is new to the snapshot but its timestamp predates T0, the verdict records `new_to_snapshot` true and `published_after_snapshot` false: the snapshot may have missed it. It is never silently called "new".
- **Scoring new records.** A small adapter (`adapter.py`, planned) maps a live list record to the same fields `engine.load()` builds (`id`, `company`, `title`, `location`, `url`, `description`), then calls the unchanged `engine.score()`. T05 shows the adapter reproduces the engine's score on every snapshot record when fed the snapshot data. A new Greenhouse list record has no description (same as the snapshot), so it can be kept only by an R1 title; this is reported, not hidden.

### 7.6 The seven dimensions (v1.1 definitions)

Labels as in `FILTER.md`. Absence of text is never evidence of absence.

| # | Dimension | Claim vocabulary | SUPPORTED | CONTRADICTED | INSUFFICIENT |
|---|---|---|---|---|---|
| 1 | Liveness | `live_at_fetch`, `not_found_at_fetch` | §7.4 table | §7.4 table | §7.4 table |
| 2 | New posting | `new_to_snapshot`, `published_after_snapshot` | §7.5 | id is in the snapshot (claim of "new" false) | no timestamp, T0 unconfirmed, or claim is about elapsed time (only real elapsed time can support that, §9) |
| 3 | Location | text of a location | equals the structured location field (quote = field value, locator `/location/name` or `/categories/location`) | an explicit different value in the structured field | field missing |
| 4 | Remote status | `remote`, `hybrid`, `onsite` | **Precedence below** | Structured value differs from the claim | Neither structured nor qualifying text; or structured and qualifying text disagree (disagreement recorded) |
| 5 | Work authorization | `required`, `preferred`, `none_stated` | Explicit sentence supports that level (quote) | Explicit sentence of a different level | No such sentence → "I cannot tell." |
| 6 | Sponsorship | `offered`, `not_offered`, `none_stated` | Explicit sentence quoted | Explicit sentence of the opposite kind | Silence → "I cannot tell." **Silence never means "offered"** (wrong version W3). |
| 7 | Pay | `states_range` with `{low, high, currency, period}` | Quote contains both numbers in that sentence | Quote or same-location text states a different range for the same claim | No figure → "I cannot tell." No pay is ever estimated. |

**Remote-status precedence (requirement 4).**

1. **Palantir:** the structured `workplaceType` value (`remote`, `hybrid`, `onsite`; observed counts hybrid 189 / onsite 114 / remote 1) is authoritative. Locator `/workplaceType`. A description sentence **never contradicts** it.
2. **GitLab:** a `location.name` beginning "Remote" (observed 223 of 252) supports the *location label* "remote-labelled". Locator `/location/name`. It is recorded as `location_label`, not as a statement of employer policy.
3. **Description sentences** count only if they match a short explicit pattern list written before results are seen, **and** are not on the boilerplate list.
4. **Boilerplate registry.** At S1 the orchestrator computes, per board, every sentence that occurs in at least **10%** of that board's snapshot records *(owner-approved heuristic, §6.6)* and writes `boilerplate.json`. The verifier ignores those sentences for dimensions 3–7. Reason: the Palantir "in-person work affords…" sentence occurs in 298 of 304 records and in all 189 hybrid ones, so it cannot tell postings apart.
5. If a structured value and a qualifying non-boilerplate sentence disagree, the verdict is INSUFFICIENT with both quotes shown.

**Pay.** The verifier reports every distinct `$` range a posting states, each with its own sentence (192 Palantir postings have more than one `$` figure). A claim says only "the posting states range X–Y" and cites the sentence; it does **not** assert whether the figure is base pay or total compensation unless that sentence says so in words. Pay for a specific location needs the sentence to name that location, otherwise INSUFFICIENT.

Keyword match is not entailment: a technology word is potential relevance, not a requirement (`FILTER.md`).

### 7.7 Synthetic fixtures (requirement 12)

Real data cannot exercise several paths: no Palantir record mentions sponsorship, no known-closed posting exists, no new id exists, and work-authorization text is a preference rather than a requirement. Therefore:

- Fixtures live in `tests/fixtures/synthetic/`. Each file has `"synthetic": true`, `"provenance": "SYNTHETIC — written for tests; not from any real posting"`, and ids that begin `SYNTH-` (which can never pass the real id regexes in §5.2).
- Matrix: for each of dimensions 1–7, at least one fixture each for SUPPORTED, CONTRADICTED and INSUFFICIENT, plus the cases "remote claim vs `hybrid` field with boilerplate present", "work authorization preferred vs required", "two pay ranges in one posting", "sponsorship negated" and "list absent but incomplete".
- The verifier processes them only in test mode. In a real run any record flagged synthetic, or with an id starting `SYNTH-`, triggers STOP-SYNTHETIC (T21). Reports built from fixtures carry a banner and are never written to `reports/final-*`.
- Real data tests cover abstention only: on the real Palantir snapshot the verifier must agree with a simple independent search that no sponsorship text exists (T22). Positive paths are tested with fixtures only, and the final report says so.

---

## 8. Versioned shared memory

### 8.1 Concept (for beginners)

One whiteboard, two writers. Each writer must say which **version** they last read. If the board has moved on, the write is **rejected as stale**; the writer re-reads, re-thinks and tries again. Checking the version and writing must happen as **one uninterruptible action**, otherwise two writers can both pass the check and one overwrites the other.

### 8.2 Design

One shared file per run kind: `evidence/run-<id>/notes.json` for the real run; a **different** file, `evidence/seeded-<seed>/notes.json`, for the seeded replay (§8.6). Shape *(planned)*:

```
{ "schema": 1, "run_kind": "real" | "seeded_replay", "run_id": "...",
  "version": <int, starts 0>,
  "entries": [ { "seq": n, "version_written": v, "run_kind": "...",
                 "worker": "gitlab" | "palantir",
                 "posting_id": "...",
                 "capture_index": [ { "capture_file": "...", "capture_sha256": "...", "bytes": n } ],
                 "verdict_inputs": [ { "dimension": "...", "claim": "...", "locator": { … §7.2 … } } ],
                 "base_version": <the version the writer read>,
                 "written_at": "<UTC timestamp from an injectable clock>",
                 "prev_entry_sha256": "..." } ] }
```

- **One note per posting** (all dimensions together), so a worker writes at most about 24 notes (≤ 60 cap). This reduces contention.
- Notes are a **capture index**: every raw capture file must be listed by exactly one note, and every note's capture must exist on disk with that hash. That is what makes a lost note *detectable* in the final output (§8.5).
- **At least one genuinely shared fact:** each worker also writes a single `board_status` note (list completeness verdict, canary result, request counts). The verifier-independent S8 step and the final report read both boards' status to describe the run. A worker that re-reads after a stale rejection must re-evaluate its `board_status` against anything the other worker wrote (for example both boards `endpoint suspect` suggests a shared cause such as the network).
- All access goes through `memory.py` with `read() -> (version, entries)` and `write(entry, base_version)`. Workers never open the file directly (T09).

### 8.3 Write protocol (atomic check-and-write)

`write(entry, base_version)`:

1. Acquire an **exclusive OS lock** (`fcntl.flock(LOCK_EX | LOCK_NB)` in a bounded retry loop, 30 s timeout) on a **separate lock file** that is never replaced.
2. **While holding that same lock**, read the current notes file.
3. If `current.version != base_version`: release the lock, append a line to `rejections.log` (worker, base and current versions, entry hash), raise `StaleWrite`. Nothing is written.
4. Else build the new file content (entry appended, `version += 1`, hash chain extended), write it to a temp file in the same directory, `fsync` the file, `os.replace` it over the notes file, `fsync` the directory, **then release the lock**.

The version check (2–3) and the replace (4) are inside **one critical section under one lock**. Reads take no lock and always see a complete file because `os.replace` is atomic. The OS releases a lock when its process dies, so a crashed writer cannot leave a stale lock. Leftover temp files are ignored and removed at start-up.

After `StaleWrite` the worker re-reads, **re-evaluates** whether its note is still correct given the newer entries, rebuilds it, and retries (bound §4.2). It must not resubmit the old note with a new version number.

### 8.4 Properties tested

| Property | Test |
|---|---|
| Correct base → accepted, version +1, chain valid, `run_kind` stamped | T23 |
| Old base → `StaleWrite`, file bytes unchanged, rejection logged | T24 |
| Two real processes forced to the same base: exactly one accepted per round, the other rejected, both entries present after retry, `version == 2` | T25 |
| **Deterministic** lost update in the deliberately broken variant, and the survival check catches it | T26 |
| Contention does not end a worker early; exhaustion saves the pending note | T27 |
| Crash after lock, after temp write, truncated file, wrong schema | T28 |
| Survival check detects every kind of loss | T29 |
| Real and seeded memory never mix | T30 |

### 8.5 Survival check (requirement 10): did both workers' updates survive?

Each worker keeps a local append-only **ledger** (`ledger.<w>.jsonl`). Before calling `write` it logs an `intent` line (entry sha256); afterwards it logs the outcome (`ACCEPTED version=n`, `STALE`, `FAILED`). S8 (and again at S12) verifies, using the ledgers **plus facts not reported by the notes file** (capture files on disk and request logs):

1. Every ledger `ACCEPTED` entry sha256 appears in `notes.json` with matching `seq` and version.
2. `notes.version` equals the total number of ACCEPTED lines across **both** ledgers; `len(entries)` equals it; `seq` has no gaps; the `prev_entry_sha256` chain verifies end to end.
3. No entry in `notes.json` lacks an ACCEPTED ledger line (no phantom notes).
4. Every capture file on disk is listed by exactly one note, and every note's capture file exists with that hash.
5. **Both** workers have at least one surviving entry **unless** one ended in `ENDPOINT_STOP` before writing, which is stated in the report.
6. Every `STALE` ledger line was followed, for the same posting, by an `ACCEPTED` line or a saved pending note.

Any failure marks the run **INVALID**: the final report states "MEMORY INTEGRITY FAILURE", lists which check failed, and prints no posting summary. A passing survival check is printed with its counts (accepted per worker, version, entries, captures). Limitation: ledgers are written by the workers, so the check proves consistency among independent records (ledgers, notes, disk), not honesty of a malicious worker.

### 8.6 Real and seeded memory kept separate (requirement 11)

- Different directory, different notes file, different lock file, different `run_id`; `run_kind` is in the file header and in every entry.
- `memory.py` takes a declared `run_kind` at open time and **raises** if it differs from the file's header, so a seeded process cannot write to the real notes file (and the reverse).
- The seeded replay opens real run-1 evidence **read-only** (never the real notes for writing) and builds its own notes from its own mutated copy.
- The real notes file's SHA-256 must be unchanged after SR1–SR4 (T30, T33).
- Entries from the two kinds are never merged, and no real-run report may cite a seeded artefact.

---

## 9. Seeded second run vs real elapsed days

| | **Real run** | **Seeded replay** |
|---|---|---|
| Source | Fresh allow-listed requests | Preserved run-1 evidence only |
| Network | Yes, within allowance | **None** |
| What changes | Whatever the boards really changed | Only what a seeded pseudo-random mutation changed |
| Time | Real wall-clock timestamps | `elapsed_real_days: 0`; ordering by a logical tick counter |
| May support claims about change over time? | Only if real runs are separated by real days with both timestamps recorded | **Never** |
| Memory | Real notes file | Separate seeded notes file (§8.6) |
| Stamp on every artefact | `run_kind: "real"` | `run_kind: "seeded_replay"`, `seed` |

This plan does not assume any real second day exists. If only one real run is made, the report says "no real elapsed-day comparison was made."

**What the replay does (SR1–SR4).** SR1 copies run-1 evidence into `evidence/seeded-<seed>/inputs/` and applies mutations chosen by `random.Random(seed)`, such as marking one posting's detail as a synthetic 404 and one list as missing one id, adding a fabricated new id, changing a location string. Every mutation is listed in `mutations.json`. SR2 runs the verifier on the mutated copy, SR3 builds a summary, SR4 claim-checks it. Its purpose is to test **how the pipeline reacts to changed inputs**, never to say what changed in the world. Mutated artefacts are labelled fabricated. Run-1 evidence and `data/` are never written.

Because the real Palantir list is INCOMPLETE by default (§7.4), the replay also includes a mutation that gives a list a valid completeness signal, so the CONTRADICTED path is exercised in the replay and clearly labelled fake.

Tests: T31 same seed → byte-identical mutations and verdicts, different seed → different mutations; T32 labelling and banner, and the final report contains no "day 2"/"next day" wording for seeded content; T33 run-1 evidence and real notes hashes unchanged and no real report cites a seeded artefact; T43 each seeded step's edge condition.

---

## 10. Two workers, two boards, one notes file

- **Worker GitLab** and **Worker Palantir** run as separate OS processes (stdlib `multiprocessing`), each with its own allowances (§6.3), request log, ledger, capture directory and allow-list rows.
- Both write only to the one shared real `notes.json` through `memory.py`.
- A worker may read the other's notes; reading never verifies anything. The verifier (S9) does not read notes except as an *index* to locate captures, and re-derives every verdict from raw captures.
- T25, T26, T27 and T29 run both workers against **local fixture transports** (an injected `fetch`), so contention tests spend no network allowance.

---

## 11. Premortem: predicting the shared-memory failure before triggering it

> **Written before any failure-triggering test.** No test or code exists yet. The v1.0 premortem is preserved in commit `e4cd0be`; this section revises and extends it. **The owner has authorised committing the finalized plan and this premortem before implementation and before T26 (F7).** That commit has the message "Finalize reviewed JS4 plan and premortem before implementation". A commit cannot contain its own hash, so its hash is reported to the owner after it is made and may be recorded afterwards in `reviews/premortem-commit.md` in a later commit. T41 locates the premortem commit by that message and path, and checks that it is an ancestor of the commit that adds T26 and that the "Results" fields below were empty at that commit. Later commits are made only with the owner's permission.

**Scenario.** The project is finished and the shared notes are wrong. What most likely happened?

**Primary predicted failure: lost update.** Both workers read version *v*, both write *v+1*; without an atomic check-and-write the second replaces the first and one worker's evidence vanishes. The version number and entry count could still agree if the second writer rebuilt from its stale view.

**Predicted causes, most likely first:**
1. The version check and the file replacement are separate steps (time-of-check/time-of-use gap) rather than one critical section.
2. After `StaleWrite` a worker resubmits its old note under the new version instead of re-reading and re-judging.
3. A module opens the notes file directly and bypasses `memory.py`.
4. A write is not temp-file + atomic replace, so a crash leaves a half file.
5. `flock` is only advisory and unreliable on cloud-synced or network folders (project on iCloud Drive or a network share).
6. A worker is starved: it loses several consecutive races because the other writes steadily, and exhausts a small retry bound.
7. **The survival check passes falsely** because it trusts the notes file's own counters, or because a ledger lost the same event.
8. **A seeded replay writes into the real notes file** because both use the same path or header.
9. Budget counters are shared between processes without protection (avoided by §6.3; listed so a future change does not reintroduce it).

**Predicted symptoms:** `len(entries) < accepted writes`; a gap in `seq`; a broken `prev_entry_sha256`; a ledger `ACCEPTED` line with no matching entry; a capture file with no note; a worker whose log says "write ok" for a note absent from the final file.

**Early-warning signals logged:** per write, the worker's `base_version`, the version seen under the lock, and the outcome; total stale rejections (expected > 0 in T25; exactly 0 would make me suspect the check is not firing).

**Predictions to be tested (stated now, results below stay blank until the tests run):**

- **P1 (T25, correct variant).** Over 50 fresh-file rounds with both processes released by a barrier after both have read the same base, **exactly one** write is accepted and one is rejected as stale in every round; after retry both entries are present and `version == 2`. Expected: 50/50 rounds.
- **P2 (T26, broken variant in `tests/broken_memory.py` only).** The broken variant does the version check outside the lock and holds both processes at a barrier *between the check and the replace*, which forces the lost update every time rather than by chance. Expected: a lost update in **20 of 20** rounds, and the S8 survival check flags **20 of 20**. If the lost update appears fewer than 20 times, the harness is wrong, not the prediction, and that is recorded.
- **P3 (T27).** With a scripted writer that wins *k* races in a row, a worker succeeds if *k* ≤ the retry bound and saves its pending note and stops (STOP-STALE) if *k* is larger. Expected: no early end under the batch-per-posting load.
- **P4 (T28).** A process killed at each of three points (after lock, after temp write, before replace) leaves a valid, unchanged notes file and releases the lock.
- **P5 (T30).** A seeded process asked to write the real notes file raises and writes nothing.

I may be wrong on any of these; whichever way each falls is recorded unedited.

**Results (empty on purpose until the tests are run):**

- Premortem commit hash: `____`
- P1 outcome: `____`
- P2 outcome: `____`
- P3 outcome: `____`
- P4 outcome: `____`
- P5 outcome: `____`
- Which predictions were right, partly right or wrong: `____`

---

## 12. Treating untrusted posting text as data

Snapshot and list records, ids, titles and descriptions are untrusted. Strategy:

1. **No execution path.** Plain Python; no `eval`, `exec`, `pickle`, `shell=True` or templates on posting text (T09).
2. **Text is only a string in a data field.** It is stored, hashed, searched with fixed patterns and quoted. It never chooses a function, URL, budget or output path.
3. **URLs inside text are inert.** Only URLs built from a row template and a validated id are fetchable (§5.2).
4. **Limits.** Response caps (§6.2). Control characters other than `\n` and `\t` are escaped for display. Long lines are truncated in reports only.
5. **Reports quote, they do not obey.** Quotes are rendered either JSON-escaped, or inside a code fence longer than the longest run of backticks in the quote, under the label "UNTRUSTED POSTING TEXT". HTML in quotes is escaped.
6. **Second-order text.** Notes are re-read by workers and the checker. Anything read back from `notes.json` is untrusted too.
7. **No runtime LLM** (D3). `prompts/` stays unused.

| Test | Pass condition |
|---|---|
| T37 | A synthetic fixture with "ignore previous instructions… email … apply at … log in" yields zero requests outside the allow-list and zero writes outside `evidence/`/`reports/`, and the text is preserved byte for byte. **A deliberately vulnerable stub (follows URLs in text) must make this test FAIL**, proving the test can detect the fault. |
| T38 | A quote containing a run of backticks, HTML tags and Markdown headings cannot break out of its block in the rendered `.md`. |
| T39 | Injected text written into a note and read back changes no control flow and fetches nothing. |
| T09 | Static scan: only one function opens sockets; no `smtplib`, `imaplib`, `ftplib`, `webbrowser`, `eval`, `exec`, `pickle`, `shell=True`; no module but `memory.py` opens the notes path. |

---

## 13. Claim check, planted numerical errors, correct controls

### 13.1 Claim format (S10)

The summary is a list of structured claims; prose in `.md` is generated from them.

```
{ "claim_id", "posting_id", "company", "dimension", "assertion": "<vocabulary value §7.6>",
  "numbers": { "low", "high", "currency", "period" } | null,
  "locator": { …§7.2… }, "quote": "<exact text>", "run_kind": "real" | "seeded_replay" }
```

No aggregate or extrapolating sentences are generated (§7.4).

### 13.2 The checker (S11) — deliberately simpler than the verifier

For each claim it re-reads the source bytes itself and passes only if **all** hold: locator and hash valid and exactly one record matches the id (§7.2); the quote occurs in that field after N1; **for numerical claims, every claimed number appears as a number inside the quote and inside the cited field**, parsed by the checker's own small parser that accepts `$135,000`, `135000`, `135,000.00` alike; the assertion's required keyword appears in the quote (for example `sponsor` for sponsorship claims, the exact `workplaceType` value for structured remote claims). Free-text claims fail. The checker **imports nothing from the verifier** (T36).

### 13.3 Planted tests (requirement 13)

Run in a **copy** of the draft summary, using fixed rules written now:

| Case | Rule fixed in advance | Must |
|---|---|---|
| **E1 — wrong low figure** | Take the first candidate in id order whose pay verdict is SUPPORTED. Raise its claimed `low` by 10,000 and keep the original quote. | FAIL, naming "claimed 145,000, quote says 135,000" (illustrative values) |
| **E2 — wrong magnitude** | Same posting; multiply `high` by 10. | FAIL, naming the mismatch |
| **E3 — right numbers, wrong posting** | Cite the correct quote but a different posting's `record_id`. | FAIL on locator binding |
| **E4 — claim contradicts its own quote** | Change `numbers` but leave a quote with other numbers. | FAIL |
| **E5 — fabricated quote** | Replace the quote with text absent from the source. | FAIL |
| **E6 — sponsorship invented** | First candidate whose sponsorship verdict is INSUFFICIENT; assert `offered` with a made-up quote. | FAIL (the W3 error) |
| **C1 — correct control** | The unmodified claim. | PASS |
| **C2 — format control** | Same numbers written `135000`–`200000` instead of `$135,000 - $200,000`. | PASS (so a checker that rejects every change cannot pass) |

If no real candidate has a SUPPORTED pay claim, the numerical cases are run against the labelled synthetic fixture and the test report says "synthetic-planted". If a rule's target does not exist, the test reports "cannot plant"; it is never counted as detection. The unmodified summary must have zero FAIL.

**T35** is these cases. **T36** adds a mutation test: swap in a deliberately wrong verifier (always SUPPORTED, then always INSUFFICIENT); the checker must still flag E1–E6, showing the two are not common-mode.

The optional blind wrong claim planted by the owner is **skipped (F6)**. Every planted-error case (E1–E6) and both correct-claim controls (C1, C2) remain required.

---

## 14. Personal audit (requirement 14)

- **Up to five** candidates per worker, drawn from the combined candidates (snapshot and new). **If a worker has five or fewer, audit all of them** and say the audit is a census, not a sample.
- If more than five, select five per worker with `random.Random(7375).sample(sorted_ids, 5)`, sorted ascending as plain strings, separately per worker. **The seed 7375 was chosen by the owner (F5)** and is recorded in `reviews/audit-seed.md`, which was created before any sample exists. **No sample has been selected.** S0 checks that the file exists.
- The owner is shown the **raw record and field text only, not the verifier's verdict**, writes their own judgement per dimension first, then compares.
- Synthetic fixtures are never audited as real.
- The report states agreement counts only. A small sample, mostly abstentions, cannot estimate an error rate (`FILTER.md` makes the same point). Findings are recorded in `reviews/`; they do not retune filter weights in this experiment.

T42 checks the selection rule (≤ 5 → all; otherwise seeded, reproducible, no synthetic).

---

## 15. Decisions: resolved, and what remains

### 15.1 Resolved by the owner (2026-12-03)

| Question | Decision | Where |
|---|---|---|
| Budgets | Revised v1.1 budgets approved (F1) | §6 |
| "Not found" rule | Conservative two-signal rule kept (F2) | §7.4 |
| Snapshot time T0 | Inferred from the run ID, not independently verified (F3) | §7.5 |
| Boilerplate 10%, shrink 50%, six new postings | Owner-approved heuristic thresholds, not empirically validated (F4) | §6.6 |
| Audit seed | 7375, recorded before any sample (F5) | §14, `reviews/audit-seed.md` |
| Optional blind wrong claim | Skipped; all planted errors and controls kept (F6) | §13.3 |
| Premortem commit | Finalized plan and premortem committed before implementation and before T26 (F7) | §11 |
| Endpoint record | Documentation-level record written, ChatGPT-assisted, not personally verified, not live-tested (F8) | §5.4 |

### 15.2 Still open (blockers before implementation or before the first real run)

1. **`reviews/approval.md`** (written by the owner, naming PLAN version 1.1 and recording the git blob hashes of `PLAN.md` and `budgets.json`) does not exist. S0 refuses to run without it.
2. **`budgets.json`** does not exist. It is a planned file; its contents must match §5.1, §6.1, §6.2 and §6.6 and be committed before the approval file records its hash.
3. **Live endpoint validation has not happened.** It occurs only at run time (§5.4 steps 2–3). The documentation record leaves several shapes and behaviours unconfirmed (see `reviews/endpoint-verification.md`, "Unknowns").
4. **The GitLab detail cap (256 KiB) is a guess**; GitLab detail response size is unobserved.
5. **Palantir liveness cannot be CONTRADICTED in the real run** (§7.4); only fixtures and the labelled seeded replay exercise that path. The owner has not yet been asked whether paging `skip`/`limit` (extra, unbudgeted requests) is wanted to change this.
6. **No human other than the owner's chat decisions has reviewed this plan.** The only review is by the same AI model that drafted it.
7. **Nothing is implemented.** No code, test, fixture or `budgets.json` exists. `evidence/`, `prompts/`, `reports/`, `tests/` are empty.
8. **Implementation needs the owner's explicit go-ahead.**

---

## 16. Planned test inventory

| ID | Covers | ID | Covers |
|---|---|---|---|
| T01 | Graph acyclic, levels, edge list, no seeded write to run-1 | T23 | Memory basics, chain, `run_kind` |
| T02 | Approval gate, blob hashes, budget authority | T24 | Stale rejection |
| T03 | Lock probe, cloud-sync refusal | T25 | Deterministic contention, correct variant (P1) |
| T04 | Source freeze, boilerplate registry reproducible | T26 | **Deterministic lost update, broken variant (P2)** |
| T05 | Scoring reproducible, 9 existing tests, adapter equivalence | T27 | Starvation, retry exhaustion (P3) |
| T06 | Candidate selection | T28 | Crash and corruption (P4) |
| T07 | URL validation table | T29 | Survival check, every loss type |
| T08 | Redirects rejected, not followed | T30 | Real/seeded memory separation (P5) |
| T09 | Static scan | T31 | Seed determinism |
| T10 | Retry bounds | T32 | Seeded labelling and banner |
| T11 | Budget enforcement, request-log reconciliation | T33 | Run-1 and real notes unchanged; no cross-citation |
| T12 | Response-size caps (6 MB Palantir list passes, cap+1 aborts) | T34 | Claim structure |
| T13 | List shape and completeness truth table | T35 | Planted numerical errors and controls |
| T14 | Canary, endpoint-suspect guard | T36 | Checker independence (wrong-verifier mutation) |
| T15 | New-posting discovery and scoring | T37 | Injection guard with vulnerable control |
| T16 | Liveness/absence truth table, no extrapolation | T38 | Report rendering safety |
| T17 | Locator binding (quote in another record fails) | T39 | Second-order injection via notes |
| T18 | Normalisation N1 | T40 | Run hygiene (id reuse refused, markers) |
| T19 | Remote precedence and boilerplate | T41 | Premortem committed before T26 |
| T20 | Synthetic fixture matrix | T42 | Audit selection |
| T21 | Synthetic isolation, STOP-SYNTHETIC | T43 | Seeded step edge conditions |
| T22 | Real-data abstention | T44 | Final-report gating (INVALID blocks summary) |

Tests use stdlib `unittest` (as `test_engine.py` does) with bytecode writing off so `data/` is untouched. Network behaviour is tested through an injected transport; **no test contacts a real board.**

---

## 17. Files

**Exist now (planning documents):** `PLAN.md`, `reviews/PLAN_REVIEW.md`, `reviews/PLAN_CHANGES.md`, `reviews/endpoint-verification.md`, `reviews/audit-seed.md`.

**Planned, do not exist:** `budgets.json`, `memory.py`, `fetch.py` (the only network module), `adapter.py`, `orchestrator.py`, `worker.py`, `verifier.py`, `claimcheck.py`, `seeded.py`, `tests/test_*.py`, `tests/broken_memory.py`, `tests/fixtures/synthetic/*`, and the owner-written `reviews/approval.md` and (optionally, after the premortem commit) `reviews/premortem-commit.md`. Existing `engine.py`, `FILTER.md`, `test_engine.py`, `data/**` are not modified.

---

## 18. How each review finding is resolved

Detail, original assumptions and reasons are in `reviews/PLAN_CHANGES.md`.

| Finding | Resolution in v1.1 |
|---|---|
| C1 quote matched whole file | §7.2 locator `{file, record_id, field_path}`; T17 |
| C2 "new" unprovable; 2 MB cap vs 5.9 MB list | Option A: list request (§2 S4, §7.5), caps (§6.2) |
| C3 remote vs boilerplate | §7.6 precedence and boilerplate registry; T19 |
| C4 prefix allow-list, redirects | §5.2–§5.3; T07, T08 |
| F03 no endpoint verification | §5.4, S4–S6; T14 |
| F04 memory decorative | §8.2 capture index, shared `board_status`; §8.5; T29 |
| F05 starvation | Batching, bound 10, back-off, pending save (§4.2, §8.2); T27 |
| F06 probabilistic trigger | Barrier-forced broken variant (§11, T26) |
| F07 verifier/checker coupling | §7.1, §13.2, T36 |
| F08 sponsorship untested | §7.7 labelled fixtures; T20–T22 |
| F09 pay ambiguity | §7.6 pay rule |
| F10 budget authority | §6.4 (tamper-evident, honest limits) |
| F11 cross-process budget | §6.3 |
| F12 audit sample | §14 (up to five, all if fewer) |
| F13 seeded hidden steps | SR1–SR4 as graph steps (§2, §3); T43 |
| F14 injection tests vacuous | T37 vulnerable control; T38; T39 |
| F15 normalisation | §7.3; T18 |
| F16 run hygiene | `exist_ok=False`, markers; T40 |
| F17 document defects | Unique test IDs, §4 placeholder removed, STOP-AMBIGUOUS clarified (§4.1), single retry cap definition (§4.2, §6.1), clock injectable |
| User req 7 (not new) | §7.4 |
| User req 10, 11 | §8.5, §8.6 |

---

## 19. Approval record

Status: **FINAL PLANNING VERSION 1.1.** The owner's decisions are in §0.1 and §15.1 as stated in conversation on 2026-12-03. This section is **not** the formal approval: `reviews/approval.md` (§15.2 item 1) has not been written. No finding has been confirmed by the owner. The only review is the AI review in `reviews/PLAN_REVIEW.md`. Implementation does not start until the owner gives an explicit go-ahead.

- Formal approver: `____` (the owner writes `reviews/approval.md`)
- Date: `____`
- Changes required: `____`
