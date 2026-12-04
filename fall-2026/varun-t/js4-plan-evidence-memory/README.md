# Job-Search Agent 4: The Plan, the Evidence, and the Memory

Northeastern INFO 7375, Chapters 10-12. A deterministic Python agent that watches two public job boards (GitLab on Greenhouse, Palantir on Lever), keeps shared notes, and says for each posting it checked **what the source text supports, what it contradicts, and what it cannot tell**.

> **Status of this submission.** Everything here was produced by an AI model (Claude) working with the owner's decisions. **The independent human audit is not done, and the owner's sign-off is withheld** (see [`SIGNOFF.md`](SIGNOFF.md)). One flaw found late (the *salary-boilerplate flaw*) is **documented but deliberately not fixed**. Read [Known limitations](#8-known-limitations) before relying on any number.

## 1. What it is, in plain language

Think of a small office with five roles:

1. **A project manager** (`orchestrator.py`) follows a written plan, checks it was approved, counts the budget, and stops everything if a rule is broken.
2. **Two field workers**, one per board (`worker.py`). Each may fetch pages from one allow-listed address and nothing else, and saves the *exact* bytes it receives.
3. **A shared whiteboard** (`memory.py`). Both workers write notes to one file that has a **version number**. A write must say which version it read; if the board has moved on, the write is **rejected as stale** and the writer re-reads and tries again. Checking the version and writing happen as one uninterruptible step.
4. **An independent checker** (`verifier.py`) that never reads the workers' opinions. It reads only the saved raw bytes and the preserved snapshot, and says SUPPORTED, CONTRADICTED or "I cannot tell" for seven things: *liveness, new postings, location, remote status, work authorization, sponsorship, pay*, each with an exact quotation tied to the right posting and field.
5. **A fact-checker for the summary** (`claimcheck.py`), a separate, simpler program that re-reads the source and refuses any claim whose quote, posting or numbers do not match.

The agent **never** applies for jobs, emails, messages, logs in, reads private resumes, or contacts anything outside four allow-listed URLs. Posting text is treated as **data, never as instructions**.

## 2. Starting point: JS3 and inherited files

This work starts from the owner's completed JS3 project, preserved in commit `ad08d6e` ("Preserve JS3 starting point for JS4"). These files are **inherited and unmodified** (checked with `git diff ad08d6e HEAD`):

| File | What it is |
|---|---|
| `engine.py` | The JS3 scoring engine (rules R1-R5, keep if score >= 5). Imported and called unchanged. |
| `FILTER.md` | The JS3 filter contract v1.0. |
| `test_engine.py` | The 9 inherited JS3 tests. |
| `data/raw/00.json`, `01.json`, `02.json` | The preserved snapshot: GitLab 252, Stripe 776, Palantir 304 = 1,332 postings. |
| `data/js2_summary.json` | The JS2 run summary the snapshot came from. |
| `.gitignore` | Inherited. |

Stripe stays in the snapshot only (it keeps the 1,332 count); it has no worker. Filter v1.0 is unchanged.

## 3. Language, dependencies, toolchain

- **Python 3.13.5** (Anaconda build) on macOS (Darwin 24.6.0). **Standard library only: no third-party packages, no pip install, no runtime LLM.** Only 3.13.5 was tested.
- **git** is required: the approval gate and some tests read git history.
- The development used the AI tools listed in [`SOURCES.md`](SOURCES.md).

## 4. Architecture and execution workflow

| Module | Role |
|---|---|
| `common.py` | hashing, text normalisation (N1), JSON pointers, atomic writes |
| `fetch.py` | **the only network module**: parsed-URL validation, bounded fetch, no redirects, budgets |
| `listcheck.py` | validates a board's list response and decides COMPLETE / INCOMPLETE |
| `adapter.py` | maps a live list record to what the unchanged JS3 scorer expects |
| `memory.py` | versioned shared notes, atomic check-and-write under one lock, hash chain |
| `worker.py` | one board worker: list request, new postings, canary, details, notes, ledger |
| `verifier.py` | the independent verifier (seven dimensions) |
| `claimcheck.py` | the separate summary claim checker |
| `summary.py`, `survival.py` | structured claims and safe rendering; the "did both workers' updates survive?" check |
| `seeded.py` | seeded replay (fabricated mutations), posting differences, "fresh is not true" demonstration |
| `orchestrator.py` | the pipeline and the command line |
| `report_run.py`, `audit_show.py`, `ai_audit_report.py`, `verify_submission.py` | offline reporting, blind audit viewer, AI-assisted audit tool, submission verifier |

The order of work (`PLAN.md` section 3 holds the full acyclic graph with a testable condition on every edge):

`S0` approval gate -> `S1` freeze source files (hashes) -> `S2` score the snapshot with the unchanged engine -> `S3` pick candidates (at most 12 per worker) -> per worker: `S4` list request + validation, `S5` find and score new postings, `S6` detail **canary**, `S7` detail requests with one note per posting -> `S8` memory survival check -> `S9` verifier -> `S10` structured summary -> `S11` claim check -> `S12` final report. The seeded replay (`SR1-SR4`) runs on a *copy* and is labelled fabricated.

The plan is [`PLAN.md`](PLAN.md) v1.1 (approved by blob hash in [`reviews/approval.md`](reviews/approval.md)); budgets are in [`budgets.json`](budgets.json).

## 5. Reproduce it

All commands are run from the project root. **Use a `git clone` (or a ZIP that includes `.git`)**: without `.git`, 3 tests fail (T02 on the real repository, and both T41 tests) and one more (T05) would pass vacuously, because they read git history.

```bash
# setup (no packages to install)
python3 --version            # tested: Python 3.13.5
chmod 444 budgets.json       # the approval gate requires budgets.json to be read-only (git does not store this)

# offline tests (no network): default run skips 5 failure-phase tests and says so
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests

# offline tests including the 5 failure-triggering tests (deterministic lost-update demo, process kills, ...)
JS4_FAILURE_PHASE=1 PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v

# inherited JS3 tests
python3 -B -m unittest -v test_engine

# every planned test id T01-T44 has a test
python3 -B tests/check_inventory.py

# approval / integrity gate only (offline; makes a tiny lock probe inside evidence/)
python3 -B orchestrator.py preflight
```

```bash
# LIVE RUN: contacts boards-api.greenhouse.io and api.lever.co, at most 60 requests (about 20 were used).
# It writes a NEW append-only directory evidence/run-<id>/ and reports/final-<id>.md. Results will differ
# from the recorded run because the boards change. Do this only with the owner's approval.
python3 -B orchestrator.py run --execute-live --seed 7375

# seeded replay on an existing run directory (offline; fabricated mutations; elapsed_real_days 0)
python3 -B orchestrator.py seeded --run-dir evidence/run-<id> --seed 7375

# offline reports and the blind audit viewer for a finished run
python3 -B report_run.py evidence/run-<id> evidence/seeded-7375
python3 -B audit_show.py evidence/run-<id> <gitlab|palantir> <posting id>

# verify this submission (references, hashes, history, sensitive-file scan)
python3 -B verify_submission.py
```

### After extracting the submission ZIP

The ZIP contains the project **with a sanitized `.git`** (the committed history only: one branch, no remote, no tags, no stashes, no reflogs, no hooks), because the approval gate and a few tests read git history. Without `.git`, 3 tests fail and 1 passes vacuously.

```bash
unzip Tadimeti_Varun_INFO7375_JS4.zip
cd Tadimeti_Varun_INFO7375_JS4
chmod 444 budgets.json          # REQUIRED: the approval gate refuses a writable budgets.json (some unzip tools drop the permission)
git log --oneline -1            # shows the final project commit
git status --short              # must print nothing
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v test_engine                               # the 9 inherited JS3 tests
JS4_FAILURE_PHASE=1 PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v     # the 188 JS4 tests, offline, no network
python3 -B verify_submission.py   # 57+ offline checks of history, hashes and references (rewrites reports/final-verification.md)
```

Do not run `python3 -B orchestrator.py run --execute-live ...` unless you intend to contact the job boards; it needs `--execute-live` and creates a new, separate evidence directory.

## 6. Actual results

Everything below comes from the committed evidence; nothing was typed from memory. Details: [`reports/live-run-results-20261203T235335569519Z.md`](reports/live-run-results-20261203T235335569519Z.md).

**Tests (offline, on test doubles):** the complete suite with `JS4_FAILURE_PHASE=1` ran 188 tests, OK, 0 skipped, in several runs; the default run is 188 OK with 5 skipped by design; the inherited JS3 tests are 9 OK. Final-submission runs are in `reports/final-*.txt`.

**Real run `20261203T235335569519Z` (2026-12-03, about 24 seconds, 20 of 60 approved requests, no retries):**

| | GitLab (Greenhouse) | Palantir (Lever) |
|---|---|---|
| Live list | 237 postings, `meta.total` 237 (consistent with complete) | 303 postings, **always INCOMPLETE** by rule |
| Candidates verified | 4 (from the snapshot) | 14 (12 from the snapshot + 2 new) |
| Liveness | 1 live; **3 "not found at fetch time"** (HTTP 404 and absent from the list) | 14 of 14 live (HTTP 200) |
| New to the snapshot | 78 live ids not in the snapshot, **0** pass the filter | 20 not in the snapshot; the 2 that pass the filter were both created *before* the inferred snapshot time |
| Remote | 4 "Remote ..." location labels | hybrid 10, onsite 4 (structured `workplaceType`) |
| Sponsorship | 0 of 4 found | 0 of 14 found |
| Work authorization | none found | 1 "preferred" (Singapore) |
| Pay | 1 range ($115,200-$194,400) | 7 ranges found; **at least 3 more were missed** (see the flaw below) |

- **Shared memory:** version 22 = 22 entries = 22 accepted writes (GitLab 6, Palantir 16), hash chain valid, **0 stale rejections** (no contention occurred live).
- **Claim check:** 144 claims, 144 PASS, 0 FAIL.
- **Seeded replay (seed 7375):** 4 labelled mutations, 18 fabricated differences, 160 claims 0 FAIL; real evidence and notes unchanged.
- **Deterministic lost-update demonstration** ([`reports/lost-update-demonstration.md`](reports/lost-update-demonstration.md)): the correct store kept both workers' updates in 50 of 50 forced rounds; a deliberately broken store lost an update in 60 of 60 (3 x 20) and the survival check flagged all 60.
- **Planted numerical errors** ([`reports/planted-errors.md`](reports/planted-errors.md)): 12 of 12 wrong claims caught, 4 of 4 correct controls accepted.
- **AI-assisted audit** ([`reviews/ai-assisted-audit.md`](reviews/ai-assisted-audit.md)): **70 agreements and 2 disagreements across 72 comparisons.** Agreement is **not** independently established accuracy (see below).

## 7. Where the evidence and reports are

| What | Where |
|---|---|
| The plan, its AI review, changes, implementation findings | `PLAN.md`, `reviews/PLAN_REVIEW.md`, `reviews/PLAN_CHANGES.md`, `reviews/IMPLEMENTATION_FINDINGS.md` |
| Approval, endpoint record, audit seed, premortem commit, owner statements | `reviews/approval.md`, `reviews/endpoint-verification.md`, `reviews/audit-seed.md`, `reviews/premortem-commit.md`, `reviews/owner-verifications.md` |
| Raw live responses, request logs, ledgers, notes | `evidence/run-20261203T235335569519Z/` (`raw/`, `requests.*.jsonl`, `ledger.*.jsonl`, `notes.json`) |
| Seeded replay (fabricated) | `evidence/seeded-7375/` |
| Results, memory history, provenance, seeded results | `reports/live-run-results-*`, `memory-history-*`, `provenance-*`, `seeded-replay-results-*` |
| Test outputs | `reports/test-output-*.txt`, `reports/final-*.txt` |
| Premortem outcomes, evidence matrix | `reports/premortem-outcomes.md`, `reports/evidence-matrix.md` |
| AI-assisted audit | `reviews/ai-assisted-audit.md` (+ `-judgements.json`) |
| **Human audit (NOT done)** | `reviews/human-audit-template.md` (blank), `reports/audit-package-blind-*.md` |
| Sign-off, sources, development story, checklist | `SIGNOFF.md`, `SOURCES.md`, `FRICTIONAL.md`, `SUBMISSION_CHECKLIST.md` |

## 8. Known limitations

State these before quoting any result.

1. **The independent human audit is incomplete.** `reviews/human-audit-template.md` is blank. The AI-assisted audit is not a substitute.
2. **The same AI model authored and reviewed much of the project**: the plan, its review, the code, the tests, the reports and the AI-assisted audit. Agreement between them is not independent evidence of accuracy.
3. **The AI-assisted audit's 70 agreements and 2 disagreements (72 comparisons)** come from nine postings, mostly abstentions, with incomplete blindness (the auditor had earlier seen the verifier's verdicts). It shows consistency, not accuracy.
4. **The salary-boilerplate flaw is unresolved.** The plan's 10% boilerplate rule removes a salary sentence shared by many postings, so the verifier says "I cannot tell" about pay where a range is stated. It affects at least 3 of 14 examined Palantir postings (56 of 304 snapshot postings contain the sentence). The proposed correction is recorded, **not applied**, to keep the plan, code and evidence consistent with each other; see `FRICTIONAL.md`.
5. **The seeded replay uses fabricated mutations, not a real second day.** `elapsed_real_days` is 0. Nothing in it describes a change on a live board.
6. **Live stale-write contention did not occur.** Stale-write rejection and recovery were exercised only in forced-contention tests.
7. **Palantir's list is always INCOMPLETE** (the documentation-level record says one response does not establish completeness and paging was not added), so absence from it, and any Palantir "not found", can never establish removal.
8. **GitLab "not found at fetch time"** rests on a 404 plus absence from a list that is only *consistent with* complete. A worker guard also stopped that lane more strictly than the plan says (see `FRICTIONAL.md`).
9. The endpoint documentation findings reached the project through ChatGPT assistance and were **not personally verified by the owner**; live behaviour was observed once. No closed Lever posting was ever observed.
10. Sponsorship has **no real positive case**; its positive path is proved only on invented fixtures. Work-authorization and pay patterns are small hand-written pattern sets; one remote-status pattern was adjusted after looking at the real snapshot.
11. Budgets and thresholds (10% boilerplate, 50% shrink, six new postings) are owner-approved heuristics, not validated values. The snapshot time is inferred from a run id.
12. The evidence directory contains third-party job-posting text captured from public APIs; its terms of use were not reviewed. See `SOURCES.md`.
13. Tested on one machine, one local disk, one Python version.
