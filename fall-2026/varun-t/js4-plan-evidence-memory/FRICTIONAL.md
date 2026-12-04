# FRICTIONAL: what actually happened while building this

This is a factual development log, built from the git history, the committed reports and the owner's recorded statements. It is written by the AI (Claude), not by the owner. **It contains no personal reflection by the owner; those are marked `OWNER INPUT NEEDED`.** Every claim points to a commit, a file or a test output.

All dates are 2026-12-03 (the whole project, from the JS3 starting point to the audit, took place in one day, according to the git log).

## 0. Timeline

| Commit | Time | What |
|---|---|---|
| `ad08d6e` | 16:40 | JS3 starting point preserved (inherited files, no JS4 work) |
| `e4cd0be` | 16:49 | **PLAN.md v1.0** drafted, marked DRAFT - NOT REVIEWED |
| `15af60f` | 16:56 | **Critical review** of v1.0 (`reviews/PLAN_REVIEW.md`) |
| `af63dc1` | 18:07 | **PLAN.md v1.1** finalized with the premortem (+ `reviews/PLAN_CHANGES.md`, endpoint record, audit seed) |
| `8dd39ba` | 18:12 | `budgets.json` |
| `03aa188` | 18:14 | Owner's approval record (blob hashes of PLAN.md and budgets.json) |
| `d777383` | 18:45 | **Implementation** and tests T01-T44 |
| `8d000bb` | 18:51 | **Offline test evidence**, failure-phase results, premortem outcomes |
| `1f7b677` | 18:59 | **Live run evidence**, seeded replay, blind audit package |
| `b847fbe` | 19:09 | **AI-assisted audit** (found the salary-boilerplate flaw) |

## 1. The original plan and its critical review

`PLAN.md` v1.0 (641 lines, `e4cd0be`) set out steps, a graph, evidence conditions, budgets, a premortem and tests, **before any code existed**. The AI then reviewed its own plan (`15af60f`, `reviews/PLAN_REVIEW.md`): **19 findings** (four counterexamples C1-C4, then F03-F17) and the verdict "do not approve as written". The review says plainly that it was not independent (same model). Four counterexamples were backed by counts from the real snapshot:

- **C1:** the v1.0 quote check searched the *whole file*, so a pay quote copied from another posting would pass. The string `$135,000 - $200,000/year` occurs in 65 Palantir postings.
- **C2:** "new postings" could never be SUPPORTED, because candidates came from the snapshot, and the 2 MB response cap would have refused the 5.9 MB Palantir list.
- **C3:** the remote-status rule collided with boilerplate: 298 of 304 Palantir postings contain the same "in-person work" sentence.
- **C4:** the allow-list check was unspecified and bypassable (next section).

## 2. The URL-prefix security counterexample

C4: a string-prefix test accepts `https://boards-api.greenhouse.io@evil.example/...`, but the parsed hostname is `evil.example`. The reviewer's check printed `evil.example True`. **The owner reproduced it personally** in their own terminal and reported `Prefix check: True` and `Actual hostname: evil.example` (`reviews/owner-verifications.md`, V1). That verifies the flaw, **not** the fix. The v1.1 fix (parsed scheme, hostname, port and path checks; userinfo rejected; redirects disabled) is exercised by tests T07 and T08 on test doubles, run by the AI, not by the owner.

## 3. Plan changes after the review

`PLAN.md` v1.1 (805 lines, `af63dc1`; the change log is `reviews/PLAN_CHANGES.md`): evidence now bound to `{file, record id, field}`; list requests added so "new postings" can be tested (owner's option A); a size cap that fits the Palantir list (12 MiB); endpoint validation (list check plus a detail canary) before any other detail request; atomic check-and-write under one lock; a deterministic premortem trigger; a survival check; separate real and seeded memory; synthetic fixtures; planted-error tests; fixed per-worker budget allowances. Budgets changed from 20/40 requests (per worker/total) to **30/60**. The premortem was written and committed **before** any failure-triggering test (`reviews/premortem-commit.md`).

## 4. Implementation deviations and findings

All recorded in `reviews/IMPLEMENTATION_FINDINGS.md` (the plan itself was not edited, because its hash is pinned by the approval):

| ID | What happened |
|---|---|
| IMPL-1 | The plan required quotes of 8 or more characters but also required quoting `workplaceType` values like `hybrid`; resolved with a whole-field exception. |
| IMPL-2 | **A text pattern was adjusted after looking at real data**: a customer-site exclusion for remote-status sentences, after 30 of 189 hybrid Palantir postings abstained. Not a pre-registered pattern. |
| IMPL-3 | The claim checker's numeric check was too weak (section 5). |
| IMPL-4 | The checker also had to bind the claim's posting id to the cited record. |
| IMPL-5 | Liveness evidence is an immutable per-request meta file, because a 404 has no body to quote. |
| IMPL-6 | The pipeline tests use a scripted transport built from the snapshot, so nothing in them shows live behaviour. |
| IMPL-7, 8, 9 | Details the plan left open; the supplementary "posting differences" and "fresh-is-not-true" demonstrations; T41 asserted instead of skipped. |
| IMPL-10 | GitLab's stricter-than-planned stopping condition (section 8). |
| IMPL-11 | The salary-boilerplate flaw (section 9). |

## 5. The numerical claim-checker weakness and its correction

The first checker only required each claimed number to appear *somewhere* in the quote. The planted-error test (E1: raise the claimed low figure by 10,000 and keep the real quote) **passed** when it should have failed. Root cause: on real snapshot text the planted low figure (145,000 + 10,000 = 155,000) happened to equal the posting's genuine **high** figure, which was in the quote. The correction requires the claimed (low, high) to be a range **stated as a pair** in both the quote and the field. After the fix, 12 of 12 planted errors were caught and 4 of 4 controls accepted (`reports/planted-errors.md`).

## 6. The T36 test that initially passed without doing its job

T36's mutation half ("a deliberately wrong verifier cannot make the checker agree") patched `verifier.judge_pay`, but `verifier.JUDGES` held its own reference, so the substituted verifier **never ran** and the wrong claim was built by hand. It passed in runs 1 and 2 of the failure-phase suite. Found on review, not by a failure. It was rewritten to substitute `JUDGES["pay"]` and generate claims from it (run 3). Preserved evidence: `reports/test-output-js4-failure-phase-run1.txt`, `...-run2-before-t36-fix.txt`, `reports/test-output-js4-failure-phase.txt`.

## 7. Deterministic lost-update demonstration, stale-write rejection and recovery

- **Correct store, 50 forced rounds:** exactly one writer accepted and one rejected as stale in 50 of 50; both workers' updates survived in 50 of 50; 50 stale rejections logged.
- **Deliberately broken store (check outside the lock, barrier before the replace), 3 x 20 rounds:** both writers believed they were accepted in 60 of 60; an update was lost in 60 of 60; the survival check flagged 60 of 60. The notes' own version and hash chain looked **valid** in those rounds; only the cross-check against the workers' ledgers exposed the loss.
- **Recovery** (round 0 of `reports/lost-update-demonstration.md`): one worker was accepted at base 0; the other was rejected (base 0, current 1, logged in `rejections.log`), re-read, and was accepted at base 1; both entries and a valid chain remained.
- **Live:** in the real run **no stale write occurred** (0 rejections), so stale-write rejection and recovery were shown only in forced-contention tests. Premortem outcomes: `reports/premortem-outcomes.md` (P1, P2, P5 right; P3 only for a scripted loser; P4 with a clarification).

## 8. GitLab's stricter-than-planned stopping condition (IMPL-10)

In the live run all three post-canary GitLab detail requests returned 404, and the worker ended the lane as `ENDPOINT_STOP` ("every detail request after the canary returned 404"). PLAN 5.4 step 4 applies endpoint-suspect when *every* detail request returns 404, which includes the canary; the canary returned 200. So the guard was stricter than the plan. No work was skipped (it is evaluated after all candidates are fetched) and the verdicts follow the plan's table (CONTRADICTED = "not found at fetch time" for the three, supported by the separate list endpoint also lacking their ids). The worker's label and the verdicts disagree in the committed evidence; this was left as is.

## 9. The salary-boilerplate flaw found by the AI-assisted audit (IMPL-11)

The AI-assisted audit (`reviews/ai-assisted-audit.md`, `b847fbe`) compared its own readings of nine postings with the verifier: 70 agreements, 2 disagreements in 72 comparisons. Both disagreements were pay: Palantir `2da4be12` and `3b4ae28e` state "$135,000 - $200,000/year" but the verifier said "I cannot tell". Cause: PLAN 7.6 drops any sentence found in at least 10% of a board's postings from dimensions 3-7; this salary sentence occurs in 56 of 304 snapshot postings, so it is in `boilerplate.json` and the verifier never sees it. A mechanical wider check found a third affected posting (`71ed917e`) outside the audited nine, so **at least 11 of 18** examined postings state a range, not 8. **No test caught it**: the pay positive path was proved on invented fixtures and a planted-error test, never against "a posting-specific fact that is also common".

**Proposed future correction:** do not apply the boilerplate registry to the pay dimension, or apply it only to sentences that contain no figure.

**Why it was not applied retroactively:** (1) the owner instructed that the approved plan, the preserved evidence and the code not be changed to fix it; (2) the plan is approved by blob hash and the live run is tied to that exact code, so editing either would break the link between the run and what produced it; (3) a correct fix needs a new plan version, a fresh approval, a new live run and a new audit, not an edit to old evidence; (4) leaving it unfixed keeps the flaw and its cost visible. An erratum notes the undercount in `reports/live-run-results-20261203T235335569519Z.md`.

## 10. AI suggestions: accepted, modified, rejected

Only decisions recorded in the conversation and commits are listed.

| Suggestion by the AI | Outcome | Where |
|---|---|---|
| Deterministic Python, standard library, no runtime LLM | **Accepted** (owner decision D3) | `reviews/approval.md` |
| v1.0 budgets | Accepted at first, then **superseded** by the revised v1.1 budgets, which the owner approved | `PLAN.md` 6, `budgets.json` |
| Endpoint allow-list as proposed | **Modified**: the owner required endpoint verification first and supplied documentation findings; the Lever list URL gained `?mode=json` | `reviews/endpoint-verification.md`, `PLAN.md` 5.1 |
| Audit sample size left open | Owner chose 10 (five per worker), then **changed** it to "up to five per worker, all if fewer" after the review | `PLAN.md` 14, `reviews/audit-seed.md` |
| Option A (list requests) vs option B (declare "new" untestable) | **Accepted A** | `PLAN.md` 7.5 |
| Conservative two-signal "not found" rule | **Accepted** | `PLAN.md` 7.4 |
| Snapshot time inferred from the run id | **Accepted**, with the owner's wording "inferred, not independently verified" | `PLAN.md` 7.5 |
| 10% boilerplate / 50% shrink / six new postings | **Accepted** as "owner-approved heuristic thresholds, not empirically validated" (the owner set that wording) | `PLAN.md` 6.6 |
| Optional blind planted wrong claim by the owner | **Rejected** (skipped); all other planted tests kept | `PLAN.md` 13.3 |
| Offer to page Lever with `skip`/`limit` (a possible v1.2) | **Rejected**: "Do not add Lever pagination or create v1.2" | `reviews/approval.md` |
| Commit the plan and premortem before any failure-triggering test | **Accepted** | `reviews/premortem-commit.md` |
| Template wording for the approval record | **Modified**: the owner wrote their own wording and limitations | `reviews/approval.md` |
| Audit seed (the AI asked the owner to choose) | Owner **chose 7375** | `reviews/audit-seed.md` |
| The review's 19 findings | The owner approved v1.1, which addresses all of them, as a whole; no individual finding was rejected in the record | `reviews/PLAN_CHANGES.md` |
| Fix the salary-boilerplate flaw now | **Not applied**, by the owner's instruction (section 9) | this file |
| AI self-corrections: the weak numeric checker, the T36 test, a mistyped count in the evidence matrix (hybrid 11/onsite 5 instead of 10/4), an exit-code field first recorded wrongly in captures, a console header that said "network: none" after the live run | **The AI rejected and replaced its own first versions** | sections 5, 6; `reports/evidence-matrix.md`; `reports/live-run-console.txt` |

## 11. Smaller frictions that were real

- A test capture first recorded the exit code of `echo`, not of the command; found immediately and re-captured.
- `multiprocessing` with `spawn` cannot import a script piped through standard input; scripts needed to be real files.
- The approval gate needs `budgets.json` to be read-only, but git does not store the read-only bit, so a fresh clone must `chmod 444 budgets.json`.
- Without `.git`, three tests fail and one passes vacuously. This was found while preparing the submission.
- The review's verdict paragraph says "eleven further findings" while its numbered list has fifteen (F03-F17). The AI miscounted in the summary; the numbered list is authoritative and `PLAN_CHANGES.md` follows it. The review file was preserved unedited.
- An unclosed pipe in a T28 test produced a `ResourceWarning`; fixed with no assertion change.

## 12. Evidence index

Commits: see section 0. Test outputs: `reports/test-output-*.txt`, `reports/final-*.txt`. Evidence: `evidence/run-20261203T235335569519Z/`, `evidence/seeded-7375/`. Reports: `reports/`. Reviews and findings: `reviews/`.

## 13. Owner reflections (NOT written by the AI)

The AI cannot know what the owner learned or thought. These are left for the owner:

- **OWNER INPUT NEEDED:** What surprised you most while the plan, the review and the code diverged?
- **OWNER INPUT NEEDED:** Which review finding or counterexample changed your mind, and why?
- **OWNER INPUT NEEDED:** What would you do differently if you started again?
- **OWNER INPUT NEEDED:** What did you personally verify or learn that is not recorded in `reviews/owner-verifications.md`?
