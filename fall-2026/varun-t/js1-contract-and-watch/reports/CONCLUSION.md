# Conclusion: what the evidence shows

Every number below comes from saved files; re-check with `python scripts/check_evidence.py`. Claude judgments came from **Claude Code CLI runs and Claude app conversations (not API calls)**; labels are **AI-assisted and self-attested**, not independently human-created.

## Question
Can a deterministic rule and a Claude judgment, kept as separate records, be compared fairly on new job postings, and does one changed prompt instruction change Claude's accuracy?

## 1. Format validity (did replies follow the fixed JSON contract?)
- Sampling 16/20 valid; dev experiment 20/20; held-out 20/20; replay 3/3.
- All 4 invalid replies came from the Claude app (curly quotes introduced when copying rendered text). All 55 Claude Code CLI replies were valid.
- Conclusion: the strict validator works as a gate; reply channel mattered more than prompt wording for format validity. The invalid replies are preserved, not repaired.

## 2. Repeatability (same prompt, independent conversations)
- 5 postings x 4 conversations, baseline prompt. For 4 of 5 postings all valid replies gave the same verdict (4/4, 4/4, 3/3, 3/3); one posting (8826965002) gave both verdicts from 2 valid replies.
- All 16 valid replies were textually different, so agreement is not copy-paste. Two invalid replies for the split posting are byte-identical (independence unverified, see `reports/ERRATA.md`).
- Conclusion: verdicts were mostly stable, with at least one posting where a single conversation can flip the answer. That posting is the same one on which the prompt revision differed in held-out.

## 3. Source support (are citations grounded in the inputs?)
- Every accepted reply passed the validator: each cited resume value exists in the persona and each quote appears in the posting title or description; the justification names a supported resume field and posting field with their values.
- Conclusion: citations are grounded in the supplied text. This says nothing about whether the judgment is right.

## 4. Correctness (agreement with labels)
- Dev: baseline 9/10, revision 9/10 (identical predictions, both wrong on 8861748002). Held-out: baseline 10/10, revision 9/10 (8826965002). Rule on the same labels: dev 7/10, held-out 8/10.
- Conclusion: Claude agreed with these labels more often than the rule did, mainly because the rule's title-phrase list misses "Fullstack" and it accepts a "Software Engineer" title on one incidental skill word. **This is agreement with AI-assisted, self-attested labels, not ground truth.** Claude as judge and AI-assisted labels may be correlated.

## The prompt revision
No evidence it helps or hurts. Dev predictions were identical; the single held-out difference is within the run-to-run variability seen in sampling; only 1 of 20 labeled postings had a years requirement above 4, so the revised instruction had almost nothing to act on; held-out contains no positives, so it measures false positives only; dev mixes two sources.

## Claude vs the deterministic rule
On the 16 valid sampling verdicts Claude agreed with the rule 4 times. The disagreements are consistent (Claude says `not_relevant` on three "Software Engineer" postings the rule accepts; `relevant` 4/4 on the "Fullstack" posting the rule rejects). In the replay both agreed on all 3 new postings (all `not_relevant`). The two-judge requirement is satisfied for those 3 postings with Claude Code CLI judgments.

## Action surfaces (Chapter 3)
The same real posting (8826920002) was judged on three surfaces in separate Claude Code CLI sessions: chat (no tools), file (`Read` only) and agent (a guarded fetch command plus confined `Read`/`Write`, writing its own state file). All three returned the same validated verdict with the same cited evidence; more authority cost more turns and time (1, 2, 4 turns; 3.3, 4.9, 13.6 s) and added side effects only for the agent (one GET to the allow-listed host, one state file in a temp directory; the live `state.json` was unchanged). A boundary probe showed the first agent configuration was **too permissive** (`date` ran although only the fetch tool was allow-listed), which led to a guard hook that was then re-verified (`reports/ACTION_SURFACES.md`). Conclusion: for judging a posting already in hand, the response-only surface is sufficient; fetching and state-writing belong in deterministic code. One posting and one run per surface, so this is a demonstration, not a statistical comparison.

## Contract section 6 prediction
Predicted: an ambiguous experience requirement may give a wrong rule verdict. In the labeled data this was neither observed nor tested; the rule's observed errors were a title-phrase gap and an incidental-skill match.

## Threats to validity (all documented)
Mixed sources in two results; AI-assisted self-attested labels; n = 10 per split and 4 per sampled posting; one trial per arm; purposive posting selection; held-out all negative; sampling parameters not controlled; model labels are aliases or self-reported, not resolved model IDs; the CLI session carries Claude Code's own system prompt and configuration; no second real fetch; the API path was never used.

## What would strengthen it (not done)
A second real fetch; labels created independently of Claude, with positives in held-out; several trials per arm from a single source; an experiment with a revision that the labeled postings can actually exercise; a literal claude.ai chat run, and more than one posting per surface, for the action-surface comparison.
