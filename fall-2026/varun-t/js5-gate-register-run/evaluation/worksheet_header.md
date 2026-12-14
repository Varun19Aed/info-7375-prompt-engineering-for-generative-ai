# Human evaluation worksheet

14 real public postings from evidence saved by JS2 (2026-11-10) and JS4 (2026-12-03). **You decide every label.** The evidence below contains no score, agent decision, expected label or selection reason.

**Status, 2026-12-13:** the owner's 14 labels are recorded in [`human_labels.csv`](human_labels.csv) and listed at the end of this file. How they were made is described there.

## Before you start

1. Judge for this fictional persona, set by the owner on 2026-12-13:

   | Constraint | Value |
   |---|---|
   | Target work (from JS3) | Frontend and full-stack; React, Angular, TypeScript, JavaScript, Node.js |
   | Location | Anywhere in the United States; non-US locations are excluded |
   | Work authorization | Currently authorized to work in the US; requires future sponsorship |
   | Experience | 3 years; junior and mid-level roles. New graduate roles are allowed if they otherwise fit |
   | Security clearance | None held |
   | Internships | Excluded |

2. Do not open JS3 or JS4 reports, JS4 verdicts or any agent output while labelling. If you remember a result from JS4, say so in your reason; that posting is not a blind label.
3. Note the clock time when you start and stop. Those minutes become the measured basis for the attention budget.

## How to label

Write your answers in [`human_labels.csv`](human_labels.csv), one row per posting. Judge for the fictional persona, using only the saved evidence, as of the dates shown.

| Column | What to write |
|---|---|
| `label` | `KEEP` (worth the persona's time), `SKIP` (should not be on the shortlist) or `DEFER` (the evidence cannot settle it; a person must find out more) |
| `reason_in_my_words` | One sentence, your own |
| `evidence_quote` | Exact words or the field value that decided it |
| `confidence` | `high`, `medium` or `low` |
| `minutes` | Time you spent on this posting |

When all 14 are done, commit the file yourself **before** the gate is implemented or any agent decision is shown. After that commit, do not edit a label. If you change your mind, add a dated note beside it.

**Limits of this set.** An AI chose these 14 to cover different situations, so they are not a random sample, and no rate computed from them describes a whole board. Absence from a fetched list is a recorded fact, not an explanation.
