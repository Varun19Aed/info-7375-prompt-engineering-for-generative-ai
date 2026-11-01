# Errata and known discrepancies

Evidence files are immutable and were **not** edited. Each item says what is wrong, where, and how it is handled.

1. **Final replay banner misstates the source.**
   - Where: `evidence/replay/replay_20261101T021759841104Z/replay_report.json`, field `banner` ("MANUAL CLAUDE JUDGMENTS (fresh claude.ai conversations, self-attested; NOT API calls)").
   - Truth: the three judgments are Claude Code CLI runs (`claude_code_cli`, `run_by_batch_run`, alias `sonnet`, CLI 2.1.316), not claude.ai web conversations. The per-judgment fields `source`, `model_label` and `via_api` in the same file are correct, and so are the import records.
   - Cause: `cmd_replay` hard-coded that banner text for any manual judgments. Fixed afterwards: the banner is now derived from the imports (`describe_replay_sources`), with a regression test. The existing report was not regenerated or edited.
   - Detection: `python scripts/check_evidence.py` prints a WARN for it.
2. **Placeholder model label.** Sampling import `sampling-20261101T011619968896Z-01` has `model_label: "MODEL_NAME"` (the README placeholder, not a real label). Preserved as recorded; it makes the sampling plan a multi-label plan (scored with `--allow-mixed-sources`, result marked mixed).
3. **Byte-identical replies for two trials.** Sampling imports `-01` and `-04` (trials 2 and 4 of posting 8826965002) share the same response sha256 and both are invalid (`invalid_json`, curly quotes). Cause unknown. Both are kept as separate trials; flagged by a `check_evidence.py` WARN.
4. **Invalid sampling replies.** 4 of 20 sampling trials are invalid (Claude app, curly quotes from copied rendered text). This is a recorded result, not an error to fix.
5. **Mixed sources in two results.** The dev prompt experiment (4 Claude app + 16 CLI) and the sampling experiment (4 app + 16 CLI) mix provenances; both result files are marked `mixed`.
6. **Superseded draft statements.** Earlier drafts of the README, reports and `FRICTIONAL.md` said the Claude experiments were "NOT RUN" or blocked by missing API credentials. Both statements are obsolete: the assignment does not require an API key and the experiments were run through the Claude app and the Claude Code CLI. The documents were rewritten from the result files.
7. **Rule-evaluation file lacks a labels reference.** `evidence/experiments/rule_eval_20261101T003028940671Z.json` predates the `labels_file` field and scored `labels/labels.csv`. Newer evaluations record `labels_file` and `labels_sha256`; the checker treats a missing field as `labels/labels.csv`.
8. **First agent configuration was too permissive.** `evidence/action_surfaces/agent/run-20261101T025252...` and `agent-boundary-probe/run-20261101T025450...` used `--allowedTools` for one Bash command without a guard hook. The probe showed `date` still ran. Both runs are kept unchanged; the hardened runs (`.../run-20261101T025744...`, `.../run-20261101T025716...`) add a fail-closed `PreToolUse` guard. `check_evidence.py` prints a WARN for the weaker probe. The task result of the first agent run (verdict, state file, single allow-listed request) is still valid; only its stated authority was wider than intended.
9. **No second real fetch.** The seeded replay's earlier input is a labeled constructed mutation of the single real fetch.
