# Correction to proposal.md for PROP-1

Written by Claude on 2026-12-13, after PROP-1 was built and before any decision.

`proposal.md` says: "**Changes:** no earlier proposal or re-fetch to compare with". That is wrong. P07, P09 and P14 **were** re-fetched on 2026-12-13, and **no changes were found** (`refetch.json`, `results/live1_raw_comparison.txt`).

`proposal.json` is correct: `"changes": []`. Only the sentence shown for an empty list is wrong. It comes from `render()` in `agent.py`. The file has not been edited, because any change to `agent.py` ends PROP-1 (condition A7). It should be fixed before the next proposal.
