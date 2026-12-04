# Submission checklist

**Important limit:** the official INFO 7375 assignment document was **not available** to the AI. This checklist is built from what the owner wrote in this project (the original 13-point request, the later phase instructions and the final deliverables list). **OWNER INPUT NEEDED:** compare it with the official rubric and tell the AI about anything missing.

Status key: **DONE** = file exists and was checked; **PARTIAL** = exists with a stated gap; **OWNER** = only the owner can complete it; **NOT DONE** = deliberately not done yet.

## Incomplete or at-risk items (read first)

| Item | Status | Why |
|---|---|---|
| Independent human audit | **OWNER / NOT DONE** | `reviews/human-audit-template.md` is blank; the AI-assisted audit is not a substitute |
| Owner sign-off, attestation and signature | **OWNER** | `SIGNOFF.md` section 5 is blank; sign-off is withheld |
| Owner reflections | **OWNER** | `FRICTIONAL.md` section 13 |
| Textbook / course citations, ChatGPT model name, permission to share third-party posting text | **OWNER** | `SOURCES.md` (marked OWNER INPUT NEEDED) |
| Salary-boilerplate flaw (pay missed on shared salary sentences) | **NOT FIXED (by instruction)** | Documented in `FRICTIONAL.md` section 9 and `reviews/IMPLEMENTATION_FINDINGS.md` (IMPL-11) |
| ZIP file and GitHub push | **NOT DONE** | Awaiting the owner's approval. A ZIP **must include `.git`** (see `README.md` section 5) |
| An untracked file `reviews/human-audit.md` and two empty `notes.json.lock` files | **EXCLUDE** | Not part of the commit; do not put them in a ZIP |

## A. The original 13-point request (PLAN.md v1.0, then v1.1)

| # | Requirement | Where it is met | Status |
|---|---|---|---|
| 1 | Starting point and objective | `PLAN.md` section 1; `README.md` section 2 | DONE |
| 2 | Every step with inputs, outputs, permissions | `PLAN.md` section 2 | DONE |
| 3 | Acyclic dependency graph and why the order is executable | `PLAN.md` section 3; test T01 | DONE |
| 4 | Testable evidence condition on every edge | `PLAN.md` section 3.3; tests named there | DONE |
| 5 | Stop conditions, refusal paths, bounded retries | `PLAN.md` section 4; `fetch.py`; T10 | DONE (GitLab guard is stricter than the plan, IMPL-10) |
| 6 | Explicit budgets and who may change them | `PLAN.md` section 6; `budgets.json`; `reviews/approval.md`; T02 | DONE (tamper-evidence, not prevention) |
| 7 | Independent verification of liveness, new postings, location, remote, work authorization, sponsorship, pay | `PLAN.md` section 7; `verifier.py`; `reports/live-run-results-20261203T235335569519Z.md` | **PARTIAL**: pay is under-reported (salary-boilerplate flaw); sponsorship has no real positive case |
| 8 | Versioned shared memory with stale-write rejection | `memory.py`; T23-T30; `reports/lost-update-demonstration.md` | DONE (live contention did not occur) |
| 9 | Seeded second run, distinguished from real elapsed days | `seeded.py`; `evidence/seeded-7375/`; `reports/seeded-replay-results-20261203T235335569519Z.md`; T31-T33, T43 | DONE (fabricated mutations) |
| 10 | Two workers (GitLab, Palantir) writing one shared notes file | `worker.py`; `evidence/run-20261203T235335569519Z/notes.json` | DONE |
| 11 | Premortem predicting a shared-memory failure **before** triggering it | `PLAN.md` section 11; `reviews/premortem-commit.md`; `reports/premortem-outcomes.md`; T41 | DONE |
| 12 | Untrusted posting text treated as data | `PLAN.md` section 12; T37-T39 | DONE |
| 13 | Planned test detecting a deliberately wrong summary claim | `PLAN.md` section 13; T35, T36; `reports/planted-errors.md` | DONE |
| - | Plan marked DRAFT - NOT REVIEWED; beginner-friendly explanation | `PLAN.md` v1.0 at `e4cd0be`; `README.md` section 1 | DONE |
| - | Never apply, email, message, log in, read resumes, or use non-allow-listed endpoints | `fetch.py`; T07-T09; `reports/live-run-results-20261203T235335569519Z.md` | DONE (20 requests, 4 allow-listed URL patterns) |

## B. The 15 requirements added in plan v1.1

All 15 are listed with sections and tests in `reviews/PLAN_CHANGES.md` section 1. Summary: 1 evidence locators (T17, T18) DONE; 2 list requests (T13, T15) DONE; 3 size caps (T12) DONE; 4 `workplaceType` preference (T19) DONE; 5 URL validation and redirects (T07, T08) DONE; 6 endpoint validation (T13, T14) DONE; 7 no "gone" from weak signals (T16) DONE; 8 atomic write (T24, T25) DONE; 9 deterministic premortem test (T26) DONE; 10 survival check (T29) DONE; 11 real/seeded separation (T30, T33) DONE; 12 synthetic fixtures (T20-T22) DONE; 13 planted error and control (T35) DONE; 14 audit up to five per worker (T42; `reports/audit-package-blind-20261203T235335569519Z.md`) DONE for selection, **OWNER** for the audit itself; 15 budget enforcement across workers (T11) DONE.

## C. Phases requested later

| Requirement | Where | Status |
|---|---|---|
| Implement the agent, modules, fixtures and tests T01-T44 | `*.py`, `tests/`; `reports/inventory-check.txt`, `reports/final-inventory-check.txt` | DONE (44 ids, 188 test methods) |
| Run the complete offline suite incl. failure-phase tests; capture output | `reports/test-output-js4-failure-phase.txt`, `reports/final-test-output-js4-failure-phase.txt` | DONE (188 OK, 0 skipped) |
| Run the inherited JS3 tests | `reports/test-output-js3-inherited.txt`, `reports/final-test-output-js3-inherited.txt` | DONE (9 OK) |
| Preflight; approved blob hashes; JS3 integrity | `reports/preflight-output.txt`, `reports/final-preflight-output.txt`, `reports/final-verification.md` | DONE |
| Deterministic lost-update demonstration; stale-write rejection and recovery | `reports/lost-update-demonstration.md` | DONE (forced contention only) |
| Premortem outcomes vs predictions, plan preserved | `reports/premortem-outcomes.md` | DONE |
| Planted numerical errors and correct controls | `reports/planted-errors.md` | DONE |
| Evidence matrix (claim, check, failure caught, independence limit) | `reports/evidence-matrix.md` (extended for the real run and audit) | DONE |
| Bounded live run and results | `evidence/run-20261203T235335569519Z/`, `reports/live-run-results-20261203T235335569519Z.md` | DONE (one run) |
| Memory history, provenance, fresh-is-not-true | `reports/memory-history-20261203T235335569519Z.md`, `reports/provenance-20261203T235335569519Z.json`, `evidence/seeded-7375/fresh_not_true.json` | DONE |
| Human audit sample, ids, paths, commands | `reports/audit-package-blind-20261203T235335569519Z.md`, `audit_show.py`, `evidence/run-20261203T235335569519Z/audit_sample.json` | DONE |
| Human audit completed | `reviews/human-audit-template.md` | **OWNER / NOT DONE** |
| AI-assisted audit, 70 agreements, 2 disagreements, disclosed as not independent | `reviews/ai-assisted-audit.md` | DONE |
| Implementation findings preserved | `reviews/IMPLEMENTATION_FINDINGS.md` | DONE |

## D. Final deliverables

| Deliverable | File | Status |
|---|---|---|
| Root README (overview, JS3 start, toolchain, architecture, commands, results, evidence, limits) | `README.md` | DONE |
| Sources, provenance, AI tools, attribution | `SOURCES.md` | PARTIAL (owner inputs marked) |
| Actual development story, with commit hashes | `FRICTIONAL.md` | PARTIAL (owner reflections blank) |
| Sign-off properties, non-checked properties, driver's seat, withheld sign-off | `SIGNOFF.md` | DONE; sign-off **WITHHELD** |
| Requirement-to-evidence mapping | this file | DONE |
| Verify references, hashes, history, sensitive files | `verify_submission.py`, `reports/final-verification.md` | DONE |
| Final offline test results | `reports/final-test-output-js4-failure-phase.txt`, `reports/final-test-output-js3-inherited.txt` | DONE |
| Credentials, resumes, transcripts, caches, lock files excluded | `reports/final-verification.md` | DONE for the committed files; two lock files and one working copy are untracked and must stay out |
| Commit of the finalized documentation | `git log` | DONE (final commit hash is reported in conversation) |
| ZIP | `Tadimeti_Varun_INFO7375_JS4.zip` on the owner's Desktop, built from the commit that contains this file, with a sanitized `.git` (checksum reported in conversation, not stored here) | BUILT LOCALLY, **not yet approved for submission** |
| GitHub push | - | **NOT DONE** (awaiting approval) |
| Owner confirmation that the captured third-party posting text may be submitted | `SOURCES.md` section 4 | **NOT RECEIVED**: the ZIP is only a local file; do not submit it until the owner confirms |
| Git history metadata | every commit's author and committer is the owner's git identity, **including a personal Gmail address** | **OWNER DECISION**: kept as is, because rewriting it would change every commit hash that the documents, the premortem-ordering test and the approval record cite |
