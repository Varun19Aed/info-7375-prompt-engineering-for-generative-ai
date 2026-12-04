# JS4 job-search agent: how to run and test it

Implements `PLAN.md` v1.1 (approved blobs in `reviews/approval.md`). Standard library only, Python 3.

**Never**: applies, emails, messages, logs in, reads resumes, or contacts anything outside the four allow-listed URLs in `budgets.json`.
The JS3 files (`engine.py`, `FILTER.md`, `test_engine.py`, `data/**`) and `PLAN.md` / `budgets.json` are not modified by anything here.

## Files

| File | Role (PLAN step) |
|---|---|
| `common.py` | hashing, normalisation N1, JSON pointers, atomic writes, clocks |
| `fetch.py` | **the only network module**: URL validation, bounded fetch, budgets, no redirects |
| `listcheck.py` | list shape and COMPLETE / INCOMPLETE rule |
| `adapter.py` | maps live list records to what `engine.load()` builds; calls the unchanged scorer |
| `memory.py` | versioned shared notes, atomic check-and-write under one lock, hash chain |
| `worker.py` | one board worker, S4-S7 (list, new postings, canary, details, notes, ledger) |
| `verifier.py` | independent evidence verifier, 7 dimensions, locator validation (S9) |
| `claimcheck.py` | separate, simpler summary claim checker (S11) |
| `summary.py` | structured claims, safe rendering, no extrapolation (S10) |
| `survival.py` | memory survival check and request-log reconciliation (S8) |
| `seeded.py` | seeded replay, posting differences, fresh-is-not-true demo (SR1-SR4) |
| `orchestrator.py` | S0-S3, S8-S12, workers, CLI |
| `tests/` | T01-T44 (`test_*.py`), `support.py`, `broken_memory.py`, `tests/fixtures/synthetic/`, `check_inventory.py` |
| `reviews/IMPLEMENTATION_FINDINGS.md` | what was found or deviated while implementing |

## Commands

Everything below that is marked **offline** reads local files only.

```bash
cd /Users/bapi/Desktop/js4-plan-evidence-memory

# offline: the test suite (test doubles only; skips the 5 failure-phase tests and says so)
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests

# offline: one test file, verbose
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -p 'test_memory.py' -v

# offline: every planned test id T01-T44 has a test; lists the gated ones
python3 -B tests/check_inventory.py

# offline: the inherited JS3 tests
python3 -B -m unittest test_engine

# offline, needs reviews/approval.md: the S0 gate only (also runs a small lock probe in evidence/)
python3 -B orchestrator.py preflight
```

### Next phase only (needs the owner's explicit approval)

```bash
# failure-triggering tests, including the premortem trigger T26
JS4_FAILURE_PHASE=1 PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -p 'test_memory.py' -v
JS4_FAILURE_PHASE=1 PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v

# LIVE run: contacts boards-api.greenhouse.io and api.lever.co (60 requests at most). The flag is a deliberate speed bump.
python3 -B orchestrator.py run --execute-live --seed 7375

# offline: seeded replay on an existing run directory (fabricated inputs, elapsed_real_days 0)
python3 -B orchestrator.py seeded --run-dir evidence/run-<id> --seed 7375
```

A real run creates `evidence/run-<id>/` (create-only, append-only) and `reports/final-<id>.md`.
Seeded output goes to `evidence/seeded-<seed>/` and `reports/seeded-summary-<seed>.md` (a JSON version sits beside it) with a banner on every file.

## Reading the results

- `reports/final-<id>.md` says first whether the run is COMPLETE, STOPPED or INVALID. An INVALID run prints no posting summary.
- Counts always carry their sample size ("3 of the 18 examined postings"). Nothing is extrapolated to a whole board.
- "Not found at fetch time" is never "gone". It needs a validated endpoint, a detail 404 **and** a complete list lacking the id. The Palantir list is always INCOMPLETE in v1.1.
- No human audit verdicts exist anywhere; `audit_sample.json` is only the list of ids to judge.

## After a live run (offline, read-only on evidence)

```bash
python3 -B report_run.py evidence/run-<id> evidence/seeded-<seed>   # writes reports/live-run-results-*, memory-history-*, provenance-*, seeded-replay-results-*, audit-package-*
python3 -B audit_show.py evidence/run-<id> <gitlab|palantir> <posting id>   # blind raw-evidence viewer for the human audit (no verdicts shown)
```
`reviews/human-audit-template.md` is intentionally blank: the owner fills it in personally.
