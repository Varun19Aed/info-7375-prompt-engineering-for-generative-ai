# Sources and AI assistance

Updated 2026-12-13, after the release. Only sources actually used are listed.

## Course materials

Local copy of `nikbearbrown/info-7375-prompt-engineering-for-generative-ai`, commit `40924ee6`:

- JS5 assignment brief, read in full.
- Chapters 13, 14 and 15, most of each. Lesson 13 reference code, read and not copied.
- AI policy, Frictional, GitHub posting and Relative Quartile pages.

## Earlier work reused as evidence

| Source | Used for |
|---|---|
| JS4 (`js4-plan-evidence-memory`, commit `9d97518`) | Saved live captures from 2026-12-03, and the JS2 snapshot it preserves |
| JS2 run `20261110T184250624583Z` | Original snapshot of 1,332 public postings |
| JS3 `FILTER.md`, `engine.py` | Persona name, target work and scoring |

JS1 to JS4 were only read. Their tracked files are unchanged. Five files were copied later; see "Added in Phase 2".

## Third-party content

`evaluation/` contains the text of 14 public job postings by GitLab, Palantir and Stripe, collected earlier from public job-board APIs. The text belongs to those employers. Their terms of use were not reviewed.

## AI assistance

| Tool | What it did | What it did not do |
|---|---|---|
| **Claude Code, Opus 5.5** | Inspected earlier work; chose the 14 postings; wrote the worksheet script and every policy and planning document here; recommended options; transcribed the owner's decisions, labels and quotes | Choose or suggest a label, write the owner's statements, approve or sign |
| **ChatGPT** (model not recorded) | Facilitated the owner's decision and labelling conversation; helped transcribe; helped build the `jq` commands; assisted with the technical prediction | Its conversation was not seen by Claude, so its influence on the decisions is unknown |

**The owner, Varun Tadimeti**, states that they selected the decisions and labels and made the statements quoted in the prediction. (A further claim here was removed because no output was saved; see [`CLAIM_GRAPH.md`](CLAIM_GRAPH.md).)

The same AI model drafted the policy and wrote the code. Agreement between them is not independent evidence.

## Software

Python 3.13.5 (standard library only), jq 1.7.1, shasum, git, and Node 22 for one cross-check of the hash rule. macOS.

## Added in Phase 2

- `reused/`: unmodified copies from JS4 commit `9d97518`. `engine.py` is the JS3 filter that JS4 carried.
- `evaluation/records/`: the 14 public postings, taken from JS4's saved data.
- `screen.py`: written by a separate Claude Code process (Opus 5.5). Its task, notes and tool calls are in `evaluation/isolated/`. Everything else added in Phase 2 was written by Claude Code (Opus 5.5) in the main session.

## Added after the release

- **ChatGPT helped word two of the owner's texts:** [`OWNER_FAILURE_REVIEW.md`](OWNER_FAILURE_REVIEW.md) and the approval reason in [`decisions/DEC-2.json`](decisions/DEC-2.json). The owner disclosed this. It also took part in the discussion before the DEFER decision. Claude saw neither conversation, so it cannot say which words came from ChatGPT. The decisions are the owner's.
- Claude Code (Opus 5.5) drafted `README.md`, `CLAIM_GRAPH.md`, the packet, the failure record and the reviewer procedure. It did not write the audit judgments, Gap Account, final decision, reflection, Frictional or sign-off.

## Added after the review

- Claude (Opus 5.5, fresh session) wrote `audit/REVIEW_OUTPUT.md`. ChatGPT helped prepare the owner's three predictions, as that file says.
- **ChatGPT helped draft** the owner's audit judgments, prediction scores, timing statement, Gap Account, decision, reflection and Frictional points. The owner disclosed this. Claude did not see that conversation. Claude arranged the texts, wrote the table in [`OWNER_JUDGMENTS.md`](audit/OWNER_JUDGMENTS.md) and drafted `FRICTIONAL.md` and `SIGNOFF.md`, which the owner then reviewed and authorized.
- **Controlled-failure commands:** The owner states that **ChatGPT supplied the direct `jq` and `shasum` commands** they ran. **Claude wrote the verification script**, whose output is saved. Claude had also sent direct commands for the same comparison; the output of the direct commands was not saved.
- Claude Code (Opus 5.5, main session) checked the findings, wrote the post-audit code, its tests and the corrections. The owner approved the plan for them.
