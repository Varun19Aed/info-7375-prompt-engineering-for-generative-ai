# PLAN.md: changes from v1.0 to v1.1

**Date:** 2026-12-03
**Author of the revision:** Claude (`claude-sonnet-5-5`), at the project owner's request
**Original plan:** preserved in Git history, commit `e4cd0be` ("Draft JS4 plan before review"). View it with `git show e4cd0be:PLAN.md`.
**Review being answered:** `reviews/PLAN_REVIEW.md`, commit `15af60f`.
**Status of v1.1:** DRAFT, not approved by the owner.

## Read this first

- The review was written by the same AI model that drafted v1.0. It is **not independent**.
- **No finding below has been confirmed by the project owner.** "Observed" means I counted it in the files with a read-only script, using my own regexes, not `engine.py`. Where the owner has not reproduced a number, treat it as unconfirmed.
- Nothing has been implemented or run. Every "resolution" is a change to a plan, to be tested later.
- The owner's chat decisions D1–D7 and "option A" are recorded as stated; they are not yet in an approval file.

## 1. Owner requirements and the sections that meet them

| # | Requirement | v1.1 section | Tests |
|---|---|---|---|
| 1 | Bind every quotation to posting ID, source, field | §7.2, §7.3 | T17, T18 |
| 2 | Allow-listed list requests to discover new postings | §2 S4–S5, §5.1, §7.5 | T13, T15 |
| 3 | Justified, bounded size limit fitting the Palantir list | §6.2 | T12 |
| 4 | Prefer structured `workplaceType` over boilerplate | §7.6 | T19 |
| 5 | Parsed host/scheme/path validation; reject userinfo and redirects | §5.2, §5.3 | T07, T08 |
| 6 | Endpoint validation before job-specific requests | §5.4, S4–S6 | T13, T14 |
| 7 | Incomplete lists, failures, small samples never prove "gone" | §7.4 | T16 |
| 8 | Version check and write atomic under one lock | §8.3 | T24, T25 |
| 9 | Deterministic lost-update premortem test | §11 | T26 |
| 10 | Final report checks both workers' updates survived | §8.5, S8, S12 | T29 |
| 11 | Real and seeded memory separate | §8.6, §9 | T30, T33 |
| 12 | Labelled synthetic fixtures for missing evidence | §7.7 | T20–T22 |
| 13 | Planted numerical error and correct control | §13.3 | T35, T36 |
| 14 | Audit up to five per worker; all if fewer | §14 | T42 |
| 15 | Budget enforcement across both workers | §6.3 | T11 |

## 2. Blocking findings

Each block gives: **Original assumption** (v1.0), **Finding** (review), **Correction** (v1.1), **Reason**.

### C1 Quote check validated against the whole file

- **Original assumption.** v1.0 §7.3: a quote is valid if it is "a contiguous substring of the cited raw file"; a note's `source` was "a file path".
- **Finding.** The string `$135,000 - $200,000/year` appears in 65 Palantir postings (10 locations, 38 titles); "in-person work affords…" appears in 298 of 304. A quote taken from posting B would "validate" a claim about posting A.
- **Correction.** Every quotation carries a locator: source kind, file, SHA-256, **record id**, **JSON-pointer field path**, quote, normalisation version. The quote must be found in the normalised text of that field of the one record with that id. Zero or several records with the id → FAIL. A quote found only in another record or field → FAIL (§7.2). Normalisation is one documented function with fixed order (§7.3), which also answers review finding F15.
- **Reason.** This is the core Chapter 11 mechanic. Checking "somewhere in the file" proves the text exists, not that it belongs to the claim's posting.

### C2 "New postings" could never be SUPPORTED; size cap blocked the list

- **Original assumption.** v1.0 §7.2/§2: candidates come from the snapshot; "no list-page crawling"; responses ≤ 2 MB.
- **Finding.** Every candidate id is in the snapshot by construction, so "absent from the snapshot" is false for all of them. The Palantir list is 5,931,064 bytes, over the 2 MB cap.
- **Correction (owner chose option A).** One allow-listed list request per worker (S4). New ids are those in the list but not in the snapshot (S5), scored by the unchanged scorer through an adapter (§7.5) and capped at 6 per worker. Caps are set per response class with stated reasons (§6.2): Palantir list 12 MiB (about 2.1× the observed list), GitLab list 1 MiB (about 5.9× observed), detail 256 KiB (about 5.5× the observed Palantir maximum; GitLab detail size is unobserved and flagged as a guess).
- **Also added.** "New to the snapshot" and "published after the snapshot" are separate claims; the second needs a snapshot reference time T0, proposed from the run id in `FILTER.md` and left for the owner to confirm (§7.5, §15). An id that is new to the snapshot but whose timestamp predates T0 is reported as such, not called "new".
- **Reason.** Without a list there is nothing to compare against the snapshot. The cap must be above the real response size or the plan refuses its own required request.

### C3 Remote-status rule collided with boilerplate

- **Original assumption.** v1.0 §7.2 row 4: description sentences saying "on-site or hybrid" can contradict a remote claim; GitLab remote status "likely INSUFFICIENT".
- **Finding.** Palantir `workplaceType`: hybrid 189, onsite 114, remote 1; yet 298 of 304 postings (all 189 hybrid ones) contain the "in-person" sentence. GitLab: 223 of 252 locations begin "Remote".
- **Correction.** Closed vocabulary `remote|hybrid|onsite`. Precedence (§7.6): Palantir structured `workplaceType` is authoritative and a description sentence never contradicts it; GitLab "Remote…" location is a labelled `location_label`; description sentences count only from a pre-written pattern list and never from sentences on an automatically computed boilerplate registry (a sentence in at least 10% of a board's snapshot records, computed at S1). Disagreement between structured and non-boilerplate text → INSUFFICIENT with both quotes.
- **Reason.** A sentence found in almost every posting distinguishes none of them. A structured field is the provider's own statement of the property.

### C4 Allow-list matching was unspecified and bypassable

- **Original assumption.** v1.0 §5.3: "exact (scheme, host, path-template)", method not stated; redirects only forbidden "to a different host".
- **Finding.** With `urllib.parse`, `https://boards-api.greenhouse.io@evil.example/…` starts with the allowed prefix but its parsed hostname is `evil.example`. A same-host redirect to another path was not covered.
- **Correction.** `validate_url` (§5.2) parses with `urlsplit` and requires: HTTPS; no userinfo and no `@`; hostname equal to the row host; port absent or 443; no fragment; exact query; path `re.fullmatch` of an anchored regex; no `//`, dot-segments, `%`, backslash, whitespace or non-ASCII; id passes its own regex (`[0-9]{1,20}` or lowercase UUID). **All redirects are disabled** (§5.3): any 3xx is a failed attempt and its `Location` is logged but never followed. Proxies off. Exactly one module may open sockets (T09).
- **Reason.** Prefix tests confuse a string with a host. Disabling redirects is simpler and safer than re-validating each hop, since no endpoint needs one.

## 3. Findings that were blocking in the review (F03)

### F03 No step verified the endpoints

- **Original assumption.** Endpoints were "proposed"; confirmation was an open question.
- **Finding.** Owner decision D1 requires verification before use; no step, budget or test did it. A wrong board token would return 404 for every id and be read as "all closed".
- **Correction (§5.4).** Four stages: (1) owner documentation check recorded in `reviews/endpoint-verification.md` before approval (not yet done); (2) list request validation (S4); (3) a detail canary on a live id before any other detail request (S6); (4) an endpoint-suspect guard: all-404 means "endpoint suspect" (STOP-ENDPOINT), never "all gone". The canary does not prove that a closed posting returns 404; the report says so.
- **Reason.** Evidence from an unvalidated endpoint is not evidence.

## 4. Other findings

| Finding | Original assumption | Correction in v1.1 | Reason |
|---|---|---|---|
| **F04** memory was decorative | Verifier ignored notes; workers' notes never reached the output | Notes are a **capture index** (each capture ↔ exactly one note, both directions) plus a shared `board_status` note each worker must reconcile after a stale rejection (§8.2); S8 and S12 check survival (§8.5) | A lost update must change something checkable, or the memory tests protect nothing |
| **F05** 3 stale retries could starve a worker | One note per dimension (up to 84 writes); retry bound 3; STOP-STALE ended the worker | One note per posting (about ≤ 24 writes); retry bound 10 with randomised back-off; the pending note is saved to a side file before stopping; starvation test T27 | Contention alone should not end a run |
| **F06** premortem trigger was probabilistic | "A lost update within 200 rounds" | **Deterministic** broken variant (tests only) with a barrier between check and replace → lost update every round (target 20/20); correct variant uses barrier before write and checks invariants (§11, T25, T26). Premortem extended with starvation, falsely passing survival check, seeded-writes-real, shared budget counter | A test that may or may not trigger the failure proves little |
| **F07** verifier and checker shared code | Claim checker reused the verifier's verdicts and §7.3 | Checker is a deliberately simpler program that imports nothing from the verifier; numbers parsed by its own parser; mutation test swaps in a wrong verifier (§13.2, T36) | Two components sharing a bug agree with each other |
| **F08** sponsorship etc. untested on real data | Real data assumed to exercise all dimensions | "sponsor" appears in 0 of 304 Palantir records. Labelled synthetic fixtures (`synthetic: true`, ids `SYNTH-…`) for every dimension × verdict; real runs refuse them (STOP-SYNTHETIC); real data tests abstention only (§7.7, T20–T22) | Otherwise a verifier that always says INSUFFICIENT would pass |
| **F09** pay underspecified | "Range quoted exactly" | Claim `states_range {low, high, currency, period}`; all ranges per posting reported with their own sentence; no base/total assertion unless the sentence says it; location-specific pay only if the sentence names the location (§7.6) | 192 of 304 Palantir postings have more than one `$` figure |
| **F10** budget authority was convention | Only the owner may change budgets | Approval records git blob hashes of `PLAN.md` and `budgets.json`; working files must match; `budgets.json` read-only; described honestly as **tamper-evidence, not prevention** (§6.4) | The agent runs with the owner's OS permissions |
| **F11** cross-process budget unspecified | "Kept by the orchestrator" | Fixed non-transferable allowances passed at start; no shared counter; one `fetch()` decrements before every attempt; per-attempt request logs reconciled by the orchestrator, mismatch → INVALID; wall clock by terminating the process (§6.3, T11) | A shared counter would reintroduce the same race the memory design is about |
| **F12** audit sample | Sample size undecided; assumed enough candidates | **Up to five per worker; all if five or fewer;** seeded and pre-registered by the owner; owner judges raw text before seeing verdicts; counts only, no error rate (§14, T42). A rough regex suggested GitLab has about 4–5 candidates, so a census is likely; S2 gives the real number | A "sample" that is the whole set should be called a census |
| **F13** seeded replay had hidden steps | S9 internally "re-ran S6–S8" | SR1–SR4 are graph steps with edges and conditions; seeded memory in a separate file with run-kind checks; mutation of a list's completeness signal to exercise the CONTRADICTED path, labelled fake (§2, §3, §8.6, §9, T43) | Hidden steps have no tests |
| **F14** injection tests could pass vacuously | Guard assumed; fence assumed safe | Vulnerable-stub control must make the test FAIL (T37); fence longer than longest backtick run or JSON-escaped (T38); notes re-read as untrusted (T39) | A test that cannot fail does not test |
| **F15** normalisation underspecified | "Both sides normalised the same way" | N1: parse JSON, then unescape/strip tags for HTML fields only, NFC, NBSP to space, collapse whitespace; case and curly quotes preserved (§7.3, T18) | The Palantir file has 8,651 curly quotes and 7,043 `&nbsp;` |
| **F16** run hygiene | Nothing prevented reuse of a run directory | `exist_ok=False`, markers for complete/stopped, final report only from a terminal run (T40, T44) | Overwriting evidence defeats preservation |
| **F17** document defects | Duplicate test ids T11/T12; empty §4; STOP-AMBIGUOUS compared notes the verifier ignores; two retry caps | Unique T01–T44; §4 removed; STOP-AMBIGUOUS replaced by the verifier/checker rule; one retry pool (§4.2, §6.1); injectable clock | Reviewability |

## 5. Rules added by owner requirements that were not review findings

- **Requirement 7 (never "gone" from weak signals).** v1.0 treated a 404 as CONTRADICTED once the endpoint was assumed valid. v1.1 (§7.4): CONTRADICTED requires **both** a detail 404/410 *and* a COMPLETE list lacking the id, with the canary passed. A COMPLETE list needs a completeness signal the owner has recorded; **the Palantir list is INCOMPLETE by default** (the snapshot shows no completeness field). Network failures, oversize responses, redirects and incomplete lists are INSUFFICIENT. A suspicious-shrink guard (fewer than 50% of the snapshot count) marks a list INCOMPLETE. Summary claims are per posting; extrapolation from the sampled 18 postings per worker is forbidden.
  - *Consequence the owner should know:* with the default rule, Palantir liveness can reach SUPPORTED but probably not CONTRADICTED in the real run.
- **Requirement 8 (atomic check-and-write).** v1.0 said the check and replace happen under the same lock, but only stated it. v1.1 spells out the protocol (§8.3) with the temp-file, fsync, atomic replace and directory fsync inside the single critical section, a bounded lock timeout, and a lock probe at preflight (T03) that also refuses cloud-synced paths.
- **Requirement 10 (survival check).** Six checks over notes, worker ledgers, capture files and request logs; failure makes the run INVALID and suppresses the posting summary (§8.5).
- **Requirement 13 (planted numerical error).** Cases E1–E6 and controls C1–C2 with rules fixed before any run (§13.3).

## 6. Budgets: before and after

| Item | v1.0 | v1.1 | Why changed |
|---|---|---|---|
| Requests per worker | 20 | **30** (1 list + 1 canary + 18 detail first attempts + 10 retry pool) | List request, canary, up to 6 new postings |
| Requests total | 40 | **60** | Sum of workers |
| Candidates per worker | 12 | 12 snapshot + 6 new | Option A |
| Response limit | 2 MB each | **Palantir list 12 MiB; GitLab list 1 MiB; detail 256 KiB** | Palantir list is 5.9 MB |
| Byte allowance | 20 MB total | **Palantir 40 MiB; GitLab 12 MiB** | Three list attempts at the cap |
| Retries per URL | 2 | 2 (pool 10 per worker) | One consistent rule |
| Stale-write retries | 3 | **10** with back-off | Starvation (F05) |
| Notes per worker | 100 | **60** (batched per posting) | Fewer, larger notes |
| Wall clock | 10 min | 10 min | Unchanged |
| Lock timeout | none | 30 s | Bounded waiting |

All values are proposals awaiting owner approval. The GitLab detail cap is a guess because the snapshot contains no GitLab descriptions.

## 7. What did not change

Steps S0–S3, the engine and the persona; filter v1.0 (D7); Stripe excluded from workers (D6); deterministic Python with no runtime LLM (D3); the prohibitions on applying, email, messaging, login and resume access; the premortem is still written before any failure-triggering test, and its results fields are still blank.

## 8. Where v1.1 is still weak (not hidden)

1. The endpoints are still unverified. Section 5.4 step 1 is an owner task and nothing contacts a network without it.
2. The verifier and claim checker are separate programs by the same author. The owner's audit is the human check.
3. Ledgers are written by the workers; the survival check proves consistency among independent records, not the honesty of a malicious worker.
4. Process-local budget counters and request logs detect a buggy worker but cannot stop a hostile process with the owner's permissions.
5. Synthetic fixtures show the verifier's positive paths work on invented text; they say nothing about real postings.
6. Several thresholds (10% boilerplate, 50% shrink, caps) are proposals, not measured values.
7. This revision was again written by the same model that wrote v1.0 and reviewed it. A human reading of PLAN.md v1.1 is still outstanding.

## 9. How the owner can check this revision (none of these has been done by the owner)

- `git show e4cd0be:PLAN.md` versus the current file: the original is intact.
- `git diff e4cd0be -- PLAN.md`: read the changes section by section against §1 above.
- §3.1 edge list and §3.2 levels: confirm every edge goes from a lower level to a higher one.
- §6.2: compare the cap figures with `wc -c data/raw/*.json` (177,318 / 483,831 / 5,931,064 bytes).
- §16 test IDs: every ID referenced in §3.3, §8.4, §11, §12 and §13 appears in the inventory (T01–T44).
- Re-run the counts behind C1, C3 and F08 using the snippets in `reviews/PLAN_REVIEW.md` and say whether you get the same numbers.

## 10. Finalization after owner decisions (2026-12-03)

Made after the owner approved the revised budgets and the decisions below. Original v1.0 and the v1.1 revision above remain in Git history (`e4cd0be`, then the commit that preceded this finalization).

| Change | Reason |
|---|---|
| Revised budgets recorded as owner-approved (F1) | Owner approval |
| Two-signal "not found" rule kept (F2) | Owner decision; most conservative option |
| Snapshot time T0 recorded as inferred from the run ID `20261110T184250624583Z`; claims carry `t0_basis: "inferred_from_run_id"` (F3) | Owner decision; the identifier format is the only evidence |
| 10% boilerplate, 50% shrink and six-new-postings thresholds recorded as **owner-approved heuristics, not empirically validated** (new §6.6) (F4) | Owner decision; no analysis supports them |
| Audit seed 7375 (`reviews/audit-seed.md`, created before any sample exists); selection rule `random.Random(7375).sample(sorted_ids, 5)` per worker, or all candidates if five or fewer (F5) | Owner decision |
| Optional blind wrong claim skipped; E1–E6 and C1–C2 retained (F6) | Owner decision |
| Premortem commit authorised before implementation and before T26; since a commit cannot contain its own hash, T41 finds it by message and path (F7) | Owner decision; v1.1 §11 had assumed the hash would be recorded in the same commit |
| `reviews/endpoint-verification.md` written; §5.1 allow-list gained exact query column: Lever list `mode=json`, others empty; `content=true`, `questions=true`, `skip`, `limit`, application endpoints forbidden (F8) | Documentation findings supplied via ChatGPT; **not personally verified by the owner and not live-tested** |
| Greenhouse completeness: `meta.total` vs unique ids is "consistent with a complete list", not a guarantee (§7.4) | Owner's instruction not to treat it as infallible |
| **Palantir list always INCOMPLETE in v1.1**; Palantir liveness cannot reach CONTRADICTED in the real run (§7.4) | Documentation says one list response does not establish completeness; paging is not budgeted |
| S0 condition: header "no longer a DRAFT", audit seed file checked, endpoint record checked (§3.3); §15 split into resolved and still-open (§15.1, §15.2); §17 lists which files exist | Consistency |
| Status line changed to "FINAL PLANNING VERSION 1.1", while stating that `reviews/approval.md` is not yet written and the only review is by AI | Honesty about what has and has not happened |

`reviews/PLAN_REVIEW.md` is unchanged.
