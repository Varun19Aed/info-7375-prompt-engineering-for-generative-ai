# SIGN-OFF: **WITHHELD**

**Full sign-off is withheld because the independent human audit is outstanding.** `reviews/human-audit-template.md` is blank. Nothing in this repository is a human attestation, and the AI has not signed or attested on the owner's behalf.

What exists is a *checked-by-the-same-AI* record of what was and was not verified. Read the limitations before relying on any result.

## 1. Properties actually checked

"Test" means a named test in `tests/`; results are in `reports/final-*.txt` and the earlier `reports/test-output-*.txt`. All tests ran **offline against test doubles**; only the live run touched a real endpoint.

| # | Property | Named tests / checks | How it was checked | Supporting evidence |
|---|---|---|---|---|
| 1 | Only the approved plan and budgets can run | T02, T03, preflight | Throwaway git repos with a wrong blob hash, edited or writable budgets file, DRAFT status, missing approval, seed or endpoint row are refused; the real repository passes | `reports/preflight-output.txt` |
| 2 | The allow-list rejects userinfo, prefix hosts, wrong ports, extra queries, bad ids; redirects are never followed | T07, T08, T09 | 32 bad URLs and 5 redirect codes; transport double counts requests; static source scan | `reports/test-output-js4-failure-phase.txt` |
| 3 | Budgets and size caps are enforced | T10, T11, T12 | Request logged and charged before each attempt; allowance, byte and wall-clock stops; Palantir-sized body passes, cap+1 is aborted | same; live run used 20 of 60 requests (`reports/live-run-results-*.md`) |
| 4 | Every quote is bound to the right posting, source and field | T17, T18 | The same quote in another posting fails in **two** implementations; wrong field, hash, duplicate ids and path escape fail | `reports/evidence-matrix.md` row 4 |
| 5 | An incomplete list, a network failure or a lone 404 never proves removal | T13, T14, T16 | Truth table; Palantir list always INCOMPLETE; 7 failure types never give CONTRADICTED | live run: only GitLab, with two signals |
| 6 | Remote status prefers the structured field over boilerplate | T19, T20, T22 | Real snapshot (304 Palantir, 252 GitLab) plus 41 labelled synthetic cases | `reports/evidence-matrix.md` row 6 |
| 7 | Shared notes are versioned, atomic and reject stale writes | T23, T24, T25 | Two real processes forced to the same base version, 50 rounds | `reports/lost-update-demonstration.md` |
| 8 | A lost update happens without the lock and is detected | T26 (deterministic trigger), T29 | Deliberately broken store, 3 x 20 rounds: 60 of 60 lost, 60 of 60 flagged | same |
| 9 | Both workers' accepted updates survive | T29; survival check on the live run | Notes vs ledgers vs files on disk; tamper cases each detected | `reports/live-run-results-*.md` section 9 |
| 10 | Crashes do not corrupt or wedge the notes | T28 | Corrupt files, a held lock, `SIGKILL` while locked and before the replace | `reports/test-output-js4-failure-phase.txt` |
| 11 | Real and seeded memory and evidence stay separate; the replay is labelled | T30, T31, T32, T33, T43 | Run-kind mismatch refused both ways; hash of run evidence unchanged; banner on every seeded file; `elapsed_real_days` 0 | `reports/seeded-replay-results-*.md` |
| 12 | A wrong number in a summary claim is caught | T35, T36 | 12 planted errors caught, 4 controls accepted; a substituted wrong verifier cannot make the checker agree | `reports/planted-errors.md` |
| 13 | Instructions inside posting text are treated as data | T37, T38, T39 | No off-list request, no write outside the run; fence-safe rendering; a truthy string in a note does not set a flag | `reports/evidence-matrix.md` rows 18-19 |
| 14 | Fixtures never enter a real run | T21 | Synthetic ids fail the id rules; synthetic claims are rejected | same |
| 15 | The premortem precedes the failure-triggering code | T41, `reviews/premortem-commit.md` | Git ancestry of `af63dc1` and blank result fields | `reports/premortem-outcomes.md` |
| 16 | Run hygiene, audit selection, final-report gating | T40, T42, T44 | Run ids not reusable; seeded audit draw reproducible; an INVALID run prints no summary | test outputs |
| 17 | Inherited JS3 files and the approved files are unchanged | `git diff`, T05, `test_engine.py` (9 tests), `verify_submission.py` | Blob hashes and diffs against `ad08d6e` and the approval record | `reports/final-verification.md` |
| 18 | The live run is internally consistent | survival check, request reconciliation, claim check (144 PASS, 0 FAIL), evidence hashes re-verified | Mechanical re-checks at run time and again at report time | `reports/live-run-results-*.md` section 11 |
| 19 | An AI re-reading of nine postings largely matches the verifier | `reviews/ai-assisted-audit.md` | 72 judgements written first, then compared: **70 agree, 2 disagree**; 89 of 89 cited quotes re-verified | `reviews/ai-assisted-audit-judgements.json` (SHA-256 `4ac6a159...`) |

## 2. Properties NOT checked (at least these)

1. **How a closed Lever posting responds.** No Lever 404 was ever observed; Palantir "not found" cannot be established in this design.
2. **Live stale-write contention.** It did not occur in the real run (0 rejections). It was shown only in forced tests on one machine.
3. **The sponsorship positive path on real text.** No examined posting mentions sponsorship; the positive path is proved only on invented fixtures.
4. **Whether the filter and scoring are correct** against human labels. The JS3 audit was not repeated; the JS3 engine is only reused.
5. **Whether the text patterns generalise** (remote, work authorization, pay, sponsorship) beyond this snapshot and this one live run. One remote pattern was adjusted after seeing the data.
6. **The extent of the salary-boilerplate flaw** beyond the 14 examined postings and the 56 of 304 snapshot postings that contain the sentence.
7. **That the ChatGPT-relayed endpoint documentation matches the official pages.**
8. **Legal, terms-of-use and robots compliance** of fetching and storing third-party posting text.
9. **Other environments:** another Python version, operating system, network or cloud-synced file system, or power loss during a write.
10. **Resistance to a hostile process** running with the owner's file permissions (the approval, budget and read-only checks are tamper-evidence, not prevention).
11. **Prompt injection against a language model.** There is no runtime model; the guards are structural.
12. **Accuracy of the AI-assisted audit itself.** Agreement with the verifier was measured; correctness was not independently established.

## 3. Claims we are NOT making

- We do **not** claim the verifier or the AI-assisted audit is accurate; "70 agreements and 2 disagreements across 72 comparisons" measures agreement between two readings by **the same AI model**, from nine postings, mostly abstentions, with incomplete blindness (the auditor had earlier seen the verifier's verdicts). **Agreement is not independently established accuracy.**
- We do **not** claim a human verified anything except the owner's own reported check of the URL-prefix flaw (and the owner's own statements and decisions, section 4).
- We do **not** claim the plan, code, tests and reports are independent of each other: **the same AI model authored and reviewed much of the project.**
- We do **not** claim the seeded replay shows a real second day. **It uses fabricated mutations, `elapsed_real_days` is 0, and nothing in it happened on a live board.**
- We do **not** claim stale-write rejection was exercised live, or that a posting was *closed* (only "not found at fetch time"). **Palantir's incomplete list cannot establish removal.**
- We do **not** claim the pay results are complete: **the salary-boilerplate flaw remains unresolved** and the verifier misses pay ranges that several postings share.
- We do **not** claim the budgets, the 10%/50%/6 thresholds or the inferred snapshot time are validated; they are owner-approved heuristics.
- We do **not** claim a statistical error rate for anything.

## 4. Driver's seat: who did what

| Area | Owner decision | AI work (Claude) | Deterministic script / test | Human verification |
|---|---|---|---|---|
| Assignment scope, "plan only" then "review", "implement", "run" phases | Gave every go/no-go | Followed and stopped at each gate | - | - |
| Plan v1.0 and its critical review | Asked for both | Wrote both (same model) | - | None |
| Plan v1.1 decisions (option A, two-signal rule, thresholds, T0 wording, no Lever paging, no v1.2) | **Decided** | Proposed options, wrote the plan | - | None |
| Budgets and approval | **Approved**; wrote `reviews/approval.md` in their own wording | Drafted `budgets.json` and an approval template | S0 gate checks blob hashes | The owner created and committed the approval record |
| Endpoint documentation | Named the sources; supplied the findings | Recorded them with attribution | - | **None** (ChatGPT-relayed; owner has not verified) |
| Audit seed 7375 | **Chose it** | Recorded it, built the sample selection | `audit_sample` draw | None |
| Code and tests (T01-T44) | Approved running them | **Wrote all of it** | The tests themselves | None |
| Failure-triggering tests and the live run | **Authorised** each | Ran them | Orchestrator, workers, verifier, checker | None |
| Reports, evidence matrix, provenance | - | Wrote and generated | `report_run.py`, `verify_submission.py` | None |
| AI-assisted audit | Asked for it | Performed it | `ai_audit_report.py` re-verified every cited quote | **None: not a human audit** |
| URL-prefix security flaw | - | Found it in the review | - | **The owner reproduced it** (reported `evil.example`, prefix check True) |
| Project location (no iCloud) | **Stated** it | Recorded it | Lock probe passes | Owner statement only |
| Independent human audit | **Must do it** | Prepared a blind package and a blank template | - | **OUTSTANDING** |
| Final sign-off | **Must decide** | Withheld it | - | **OUTSTANDING** |

## 5. Owner attestation (to be completed by the owner, not by the AI)

Leave blank until you have done the work. Nothing below is filled in.

- [ ] I completed the human audit myself, from the raw records, before opening the verifier's claims.
- [ ] I reviewed the AI-assisted audit and the two disagreements.
- [ ] I read the known limitations and accept them.
- [ ] I confirm the third-party posting text in `evidence/` may be submitted.

Personal statement (OWNER INPUT NEEDED): `____`

Owner signature: `____`        Date: `____`
