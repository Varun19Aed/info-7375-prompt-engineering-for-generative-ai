# Replay report

**Final report:** `evidence/replay/replay_20261101T021759841104Z/replay_report.json` (replay plan `replay-20261101T021551349957Z`, 3 conversations).

| Field | Value |
|---|---|
| Earlier input | **CONSTRUCTED MUTATION** (`evidence/constructed/...drop3_seed1...CONSTRUCTED-MUTATION.json`): the real fetch with 3 real postings removed, 235 postings. **Not a real fetch.** |
| Later input | The real GitLab fetch of 2026-11-01T00:14:13Z UTC, 238 postings |
| Step 1 | baseline on the earlier input: 0 new |
| Step 2 | 3 new IDs, exactly the removed ones: 8860248002 (Regional Sales Director - France), 8907130002 (Solutions Architect - SLED (West)), 8646544002 (Staff Backend Engineer, Architecture Engineering: Nonlinear Productivity) |
| Rule verdicts | `not_relevant` x3 |
| Claude judgments | `not_relevant` x3, all valid, agreement with the rule 3/3. Source: **Claude Code CLI** (`claude_code_cli`, run by `batch-run`, alias `sonnet`, CLI 2.1.316). Not claude.ai web conversations, not API calls. |
| Live state | untouched (`state.json` still 238 IDs; the replay uses its own state and hashes the live file before/after) |

The three "new" postings are **real** GitLab postings. They are new only relative to the constructed earlier snapshot; no posting was invented. A second **real** fetch was never made, so there is no real-vs-real comparison.

The folder `replay_20261101T001622014220Z/` is an aborted strict replay (no credentials at the time) and `replay_20261101T001945591874Z/` is the offline record-only replay (`NOT_RUN_NO_CREDENTIALS`, no Claude judgment, states that the two-judge requirement is not satisfied). Both are kept as evidence of what happened. **Erratum:** the final report's `banner` text says "fresh claude.ai conversations" although the judgments are Claude Code CLI; see `reports/ERRATA.md`. Every per-judgment field (`source`, `model_label`, `via_api`) is correct.
