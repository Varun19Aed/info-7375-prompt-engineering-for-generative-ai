# Friction log

**How to read this file.** This is a retrospective log, not written as events happened. Times are UTC from file timestamps (20:14 on 2026-10-31 local is 00:14 on 2026-11-01 UTC). Entries tagged **[from evidence]** were drafted by Claude Code from the evidence files, timestamps and the build session. Statements about my own experience, expectations and learning come from answers I gave Claude Code during this work; Claude Code only wrote them up in the first person. Anything not answered is marked "unknown", "not recorded" or "not independently verified"; nothing there has been invented. The only open item is the commit hashes in section 5, which cannot exist until I commit.

## 1. Attempts (what I tried, what I expected)
- I wrote `CONTRACT.md` myself and committed it (commit `8328cdf`, 2026-10-31 14:45 local) before any implementation. Per the build session, Claude Code wrote the pytest tests before the implementation.
- **[from evidence]** 2026-11-01 00:14: real fetch of the GitLab board, expecting a baseline with zero new postings. Result: 238 valid, 0 new (`evidence/reports/run_20261101T001413840596Z.json`).
- **[from evidence]** 00:15-00:19: built a labeled constructed mutation (3 real postings removed) to get a second seeded run, then tried a strict replay with Claude judgments. It aborted with `CredentialsError` (no API key), leaving a state-only folder; an offline record-only replay (no Claude judgment) followed (`evidence/replay/replay_20261101T001622014220Z/`, `.../replay_20261101T001945591874Z/`).
- **[from evidence]** 00:29-00:30: ran the rule against a first 20-label sample (dev 9/10, held-out 10/10). What I expected before seeing the result: unknown; not recorded and not independently verified.
- **[from evidence]** Sampling started in the Claude app (4 conversations, 01:20-01:30 UTC, all invalid), then 4 dev-experiment conversations in the app (01:43-01:54, all valid). At 01:56 I generated conversation 5 with the Claude Code CLI (imported 02:04) and the remaining experiment and sampling trials ran through `batch-run` (02:04-02:13), followed by the replay judgments (02:16). **I switched from the Claude web conversations to the Claude Code CLI because it was faster to run multiple conversations.**
- Before running the prompt experiment I expected the revised prompt to perform better. That expectation is documented retrospectively: there is no verified record from before the experiment (see `reports/PROMPT_EXPERIMENT_REPORT.md`).
- Other attempts, if there were any, are not recorded here.

## 2. Friction and response

### Claude web (app) conversations vs the Claude Code CLI
| | Claude app (8 conversations) | Claude Code CLI (55 replies) |
|---|---|---|
| Valid JSON | 4 of 8: sampling 0 of 4, dev experiment 4 of 4 | 55 of 55 |
| How the reply reached the project | Saved from the rendered chat into a file | stdout stored byte-for-byte (54 by `batch-run`, 1 imported with `cli-import`) |
| "Fresh conversation" | Self-attested, unverifiable | `--no-session-persistence`, `--tools ""`, fresh empty working directory, recorded by the tool, not verified server-side; conversation 5 is self-reported |
| Model identity | A label supplied at import ("Claude Sonnet"; one import has the placeholder `MODEL_NAME`) | The alias requested (`sonnet`) |
| Context around my prompt | The app's own | Claude Code's system prompt and my Claude Code configuration |

Neither label is a resolved model ID, so the evidence cannot show that the two channels used the same model. As a consequence the sampling and dev results are marked `mixed`; all 16 valid sampling verdicts come from the CLI, and held-out is CLI-only.

### Problems and what I did
- **[from evidence] The API-key assumption was wrong.** Claude Code's early drafts treated a missing `ANTHROPIC_API_KEY` as blocking the Claude experiments. I pointed out that the assignment (step 4) asks for fresh Claude conversations and does not explicitly require an API key. The response was a manual path and then a Claude Code CLI path with separate provenance; the superseded "NOT RUN" statements were rewritten (`reports/ERRATA.md` item 6).
- **[from evidence] Invalid JSON.** 4 of 20 sampling replies were invalid; all four came from the Claude app. The saved text has curly quotes (`“posting_id”`), consistent with copying rendered text. The four later app replies (dev) had plain quotes and were valid. What changed between those two batches: unknown; not recorded and not independently verified. The strict validator recorded `invalid_json` and nothing was repaired; imports are immutable, so they stay as recorded.
- **[from evidence] Placeholder label.** One sampling import carries the literal label `MODEL_NAME` (the README placeholder). How that happened: unknown; not recorded.
- **[from evidence] Identical replies.** Sampling trials 2 and 4 of posting 8826965002 have byte-identical text (both invalid). I do not know why, and I am not guessing; the evidence does not say. They are kept as two trials, and `check_evidence.py` flags them.
- **[from evidence] Same prompt, different answers.** Posting 8826965002 received both verdicts in its 2 valid sampling replies, and all 16 valid replies differ textually, so I saw directly that Claude's answers can vary under an identical prompt.
- **[from evidence] Labels.** The original sample had 1 `relevant` of 20, so 9/10 and 10/10 meant little (an always-`not_relevant` guesser scores 19/20). A stratified second sample (`labels_v2`) was drawn; its labels are AI-assisted and my review is self-attested. Its held-out half again has no positives.
- **[from evidence] A contract gap.** My contract's phrase list lacks "fullstack"; the rule rejected "Fullstack Engineer" titles that the labels call relevant. The contract was left unchanged.
- **[from evidence] A prompt revision that could barely be tested.** Only 1 of 20 labeled postings states a years requirement above 4, so the one-line revision had almost nothing to act on; results were identical on dev and differed by one posting on held-out.
- **[from evidence] Source mixing.** The dev experiment and the sampling experiment each mix Claude app and CLI replies; scoring refused until `--allow-mixed-sources` was used, and the results are marked `mixed`.
- **[from evidence] An audit finding.** The final replay report's banner said "claude.ai conversations" although the judgments were Claude Code CLI. The evidence file was not edited; the code was fixed, a regression test added, and the discrepancy recorded (`reports/ERRATA.md` item 1).
- Any other friction or doubt of my own is not recorded here.

## 3. Human and AI contributions
- **Claude Code** wrote the code, tests, prompts, report templates and drafts, built the manual and CLI tooling, generated the blank label samples, and ran the audit. The labels are AI-assisted.
- **What I did:** I wrote `CONTRACT.md` myself. I generated conversation 5 with the CLI and chose to move the remaining trials to the CLI for speed. The records show 63 imports and a label lock in my name (self-attested, 2026-11-01T01:40:00Z).
- **What I reviewed:** I personally reviewed the prompts and the experiment results. Whether I also read the code, the tests, each raw reply or the reports is not recorded and not independently verified.
- **What I accepted or changed from Claude Code.** I requested changes and corrections from Claude Code throughout development. The ones I can point to in the working session are: I corrected the assumption that an API key was required, which led to the manual and CLI paths; I asked for an offline record-only replay option; and I asked that labels never be generated or assigned automatically, that they not be described as independently human-created, and that no model output or evidence be fabricated. Other specific corrections are not listed because they are not confirmed or recorded.

## 4. Learning and uncertainty
My biggest takeaways:
1. **Claude's answers can vary even with the same prompt.** In the sampling experiment one posting got both verdicts from identical prompts, and no two valid replies were word-for-word the same.
2. **Deterministic rules and AI judgments can disagree.** On the 16 valid sampling verdicts Claude agreed with the rule 4 times, and the disagreements were consistent rather than random (the rule's phrase list misses "fullstack"; it accepts a "software engineer" title on one incidental skill word).
3. **Keeping accurate evidence of model responses is important.** Immutable import records, hashes and provenance labels are what let this project find and document its own problems: the placeholder label, the identical replies, and the wrong replay banner.

What I am still unsure about: **how to determine whether one prompt is genuinely better than another, especially with a small dataset.** In this project there were 10 postings per split and one trial per arm. Dev predictions were identical across the two prompts, and the single held-out difference (one posting) is within the variation I saw in sampling. I do not yet know what evidence would settle it.

Other open questions the evidence raises: Would the revision matter on a label set that actually contains years-of-experience cases? Do independent labels agree with the AI-assisted ones? Would a second real fetch change the replay story?

## 5. Traceable process
- At the time of the audit the repository had one commit, `8328cdf` ("Define job search agent contract before implementation"), which pre-dates all implementation. The implementation, evidence and documents were **not yet committed**.
- Evidence that can be traced without commits: file timestamps and sha256 hashes in `evidence/`, the immutable import records, and `python scripts/check_evidence.py`.
- TODO(human): after committing, add the commit hashes of the implementation, evidence and documentation commits here. The final commit's own hash cannot be written inside the commit it identifies, so that one goes in Canvas. None exist yet; none are invented here.

## Additional entries
None recorded here.
