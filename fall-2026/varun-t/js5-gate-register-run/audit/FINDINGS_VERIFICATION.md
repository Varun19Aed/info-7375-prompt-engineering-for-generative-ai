# Technical check of the 16 review findings

Written by Claude on 2026-12-13. **This is a technical assessment, not the owner's judgment.** The owner still decides genuine or false positive for each. Claude wrote the project, and the reviewer is also Claude, so agreement between the two is weak evidence. The reproduced results carry more weight than the opinions.

**Sections from "Summary" to "What needs the owner" were written before any correction. What was then done is in [the last section](#what-was-done-with-the-owners-approval).** [`REVIEW_OUTPUT.md`](REVIEW_OUTPUT.md) and [`OWNER_PREDICTIONS.md`](OWNER_PREDICTIONS.md) are unchanged.

## Summary

| Assessment | Findings |
|---|---|
| Genuine | 14: numbers 1 to 10, 13, 14, 15, 16 |
| Partially valid | 1: number 11 |
| Inconclusive | 1: number 12 |
| False positive | None |

**Did any of them affect the real PROP-2 release? No sign of it.** The page the owner was given is exactly what `proposal.json` renders to. Rebuilding PROP-2 from its saved records gives the same fingerprint. All six evidence files match their hashes. Three requests were made in total. All three re-fetches succeeded.

**But the gate is weaker than `APPROVAL.md` says.** Findings 2, 3, 5 and 9 are places where the code does not do what the policy promises. All 67 tests passed and 28 of 28 deliberate breaks were noticed, and none of that revealed these gaps, because Claude wrote the tests with the same assumptions as the code.

## How to repeat the code checks

```bash
python3 -B -W ignore audit/reproduce_findings.py
```

It is offline, works in temporary folders with invented approvals, and only reads the project. Saved output: [`results/audit_reproduction.txt`](../results/audit_reproduction.txt). Lines are marked F1 to F14. To repeat it on the released code now, put `JS5_CODE=as_released` in front.

## Code findings

| # | Reviewer | Assessment | What was observed | Proposed correction |
|---|---|---|---|---|
| **1** | High | **Genuine** | `proposal.md` was edited to say "SPONSORSHIP CONFIRMED". The gate would still release, and the shell check said PASS in both modes. *One example is wrong:* PROP-1's false sentence came from the code that renders the page, so comparing page and proposal would not have caught it | Gate refuses if the page differs from a fresh rendering |
| **2** | Medium | **Genuine** | One release typed with the wrong run gave `FINGERPRINT_MISMATCH`. The valid approval was then refused on its own unchanged run as `VOID`, "content changed earlier", which is false | Separate "wrong proposal" from "changed content"; only the second voids |
| **3** | Medium | **Genuine, all parts** | (a) A change seen by `check` and then undone: would release. (b) A changed label file, refused at release and then restored: would release. (c) After a void, a new decision on the same proposal: would release. (d) The same after a `REFUSE`: would release | Void on scope changes too; close a proposal ID after a void or refusal. Part (a) needs the owner's choice, below |
| **4** | Medium | **Genuine** | Only `decisions/DEC-1.revoked` worked. `DEC-1-revoked.json`, `DEC-1.revoke` and `REVOKED.md` were ignored, and the release could go ahead. No document gives the right name | Document the exact command; make the gate also stop on similar names |
| **5** | Medium | **Genuine** | If the owner approved a proposal with a false company, salary or liveness, the gate released it with the false value. A Paris posting relabelled KEEP was released. A replaced evidence file was not noticed by the gate, but **was** noticed by the shell check | Gate recomputes these facts and decisions from the records, and checks the evidence hashes |
| **9** | Medium | **Genuine** | Two `refetch` commands made 10 requests. The policy says at most 5 in total. The real total was 3 | Count earlier requests for the same source run |
| **14** | Low | **Genuine** | After a timeout, the job stayed KEEP and showed "Listed on 2026-12-03; page not checked". The proposal page did report the failure, under changes; the released file did not. The policy says liveness must be "unknown" | Show "Liveness unknown: re-fetch failed" in both |

Findings 1 and 5 need someone to alter a proposal or page before the owner approves it. The fingerprint still catches any change made afterward.

## Documentation findings

| # | Reviewer | Assessment | Evidence | Exact correction |
|---|---|---|---|---|
| **6** | Medium | **Genuine** | Demonstration gate hash `211ee8e6`; release gate `81a7a8db`. Only the procedure says so. *New check:* the current gate also refuses both seeded changes, with the same codes, on a copy of PROP-2 | Add to `CONTROLLED_FAILURE_RECORD.md`, the README row and C8: "run against the PROP-1 version of the gate. The later version gave the same refusals in a separate regression check by Claude" |
| **7** | Medium | **Genuine** | No output of the owner's DEC-2 check is saved. It is known only from their message | `results/dec2_independent_check.txt` stays as it is. C1 gains: "The owner reports running it before release; that output was not saved" |
| **8** | Medium | **Genuine** | DEC-2 says "my target" roles and "which I currently lack". The persona lists no skills | DEC-2 stays unedited. Add a note in `CLAIM_GRAPH.md`: the reason speaks as the owner, not the persona, and is not evidence of fit |
| **10** | Low | **Genuine** | Section 6 predicted `VOID` on the new proposal; the result was `FINGERPRINT_MISMATCH`, because the script did not copy the void marker. *New check:* with the marker, both codes appear | Add to the record: "One recovery prediction did not come out as written", with the reason. Limit "all 18" to section 3 |
| **11** | Low | **Partially valid** | The prediction says ChatGPT built the command; the script says Claude wrote it. The change is disclosed in the script and in C7, but is missing from the procedure's list of departures. The Phase 1 line was an early suggestion, later replaced when the owner asked Claude for the commands | Add the change to `CONTROLLED_FAILURE_RECORD.md`. Leave the prediction and Phase 1 report as they were |
| **12** | Low | **Inconclusive** | The times are right: PROP-2 created 00:40:58, recovery 00:53:05, failure review 00:57:28, DEC-2 00:58:47. They leave 17 min 49 s in all, and 5 min 42 s after the recovery. They cannot show how the time was used | **Only the owner can answer.** State the times in C1's gap. Claude will not explain them |
| **13** | Low | **Genuine** | The scripts behind four saved outputs (release check, P06 sensitivity, raw comparison, privacy scan) were typed directly and never saved | Save them in `checks/`, labelled "added after the review", and rerun. If any output differs, keep both |
| **15** | Low | **Genuine** | `packet/plan.md` says the gates enforce the stops; `REGISTER.md` says partly | "Some stops are enforced by the gates. Nothing pauses the agent automatically" |
| **16** | Low | **Genuine** | The scan did list `results/tests_run6.txt`, which shows the local account name in a path. The register's summary left that out, and later files were not scanned | Correct the summary and rescan at the end. The path contains only a folder name; replacing it would alter a kept failure record, so the owner should choose |

## The three predictions against the review

Prepared with ChatGPT's help and committed in `d4a7b38` before the review. The last column is Claude's suggestion; **the owner scores them.**

| Prediction | What the reviewer did | Suggested |
|---|---|---|
| 1. Approval authenticity; false positive if called undisclosed | Not a finding. Listed first under "least able to check", and forgery risk is credited as "stated openly" | Partly matched |
| 2. Salary test depends on JS4; genuine limitation | Not a finding. Noted one skipped test "as the README says", and that 192 of 192 could not be confirmed | Partly matched |
| 3. Evaluation independence; false positive if called undisclosed | Not a finding. Credited as "stated openly" | Missed as a finding; right that it was already disclosed |

All three predictions concerned limits the project already disclosed. None anticipated the largest group of findings: code that does less than the policy says (2, 3, 5, 9). Prediction 3 also cites `packet/gates.md`, which does not discuss evaluation independence.

## Proposed remediation

**A. Correct the documents (recommended).** Findings 4, 6, 7, 8, 10, 11, 13, 15 and 16, as above, plus the times in 12. Corrections are dated additions. No historical record is edited.

**B. Fix the code as a later version (recommended).** Findings 1, 2, 3, 4, 5, 9 and 14, each with a test that fails on the current code.

- First copy the exact released code to `as_released/`, so PROP-2's source hashes can still be checked.
- DEC-2 has already been used, so nothing is lost when its scope ends. `agent.py check` on PROP-2 will then also print `OUT_OF_SCOPE`, and the README must explain that.
- **Cost:** the corrected gate will have been tested only on invented approvals. No real approval will have passed through it. That must be stated.

**If B is declined,** the same seven findings go into the README and claim graph as known defects. That is honest, but leaves the gate short of its own policy.

## What needs the owner

1. Approve A, B, or both.
2. For 3(a): should `check` also void an approval when it sees a change? It currently promises to change nothing. Claude suggests keeping that promise and saying in the policy that a void is recorded at a release attempt.
3. For 16: leave the local path in the failed-test record, or redact it with a note?
4. For 12: whether to add their own account of the review time.
5. Their own judgment on every finding.

## What was done, with the owner's approval

The owner approved A and B, chose to keep `check` read-only, and chose redaction for finding 16.

| # | Result | Where |
|---|---|---|
| 1, 2, 3, 4, 5, 9, 14 | Fixed in the post-audit version. The tests for them **fail on the released code and pass on the corrected code** | [Before](../results/audit_tests_on_released_code.txt), [after](../results/audit_tests_on_corrected_code.txt), [side by side: released](../results/audit_reproduction_released.txt) and [corrected](../results/audit_reproduction_corrected.txt) |
| 3, 4 | Policy clarified in v1.2. Version 1.1 is kept | [`APPROVAL.md`](../APPROVAL.md), [`as_released/APPROVAL.md`](../as_released/APPROVAL.md) |
| 6, 10, 11 | Corrections added | [`CONTROLLED_FAILURE_RECORD.md`](../CONTROLLED_FAILURE_RECORD.md) |
| 7, 8 | Corrections added. DEC-2 is unedited | [`CLAIM_GRAPH.md`](../CLAIM_GRAPH.md) |
| 13 | Scripts saved, labelled as added after the review. Three reruns match the first results byte for byte; the privacy scan was run afresh | [`checks/added_after_review/`](../checks/added_after_review/README.md) |
| 15 | Sentence corrected | [`packet/plan.md`](../packet/plan.md) |
| 16 | Account name redacted with a note, summary corrected, new scan | [`privacy_scan_2.txt`](../results/privacy_scan_2.txt) |
| **12** | **Still inconclusive.** The owner says the 15 minutes was an estimate and cannot divide it | [Owner's statement](../packet/audit-note.md) |

**A mistake in the first reproduction:** the "false liveness" tried for finding 5 was in fact the invented posting's true value, so that line proved nothing. With a value that really is false, the released gate did accept it. The conclusion stands; the first evidence for that part did not.

**What remains in the post-audit version**

- It has been tested only on invented approvals. **DEC-2 does not cover it.**
- `facts.py` builds the proposal and checks it, so a mistake there passes both.
- If someone changes only the `proposal_id` inside a proposal, the release is refused but no void is recorded, because it looks like a mistyped run.
- `check` records nothing, by the owner's choice. A change that is made, seen only by `check` and undone leaves the approval valid.
- The shell check still does not compare the page text with the proposal.
- The unredacted test output remains in the local git history. It must not be pushed with that history.

The owner later accepted this assessment without independently reproducing it, and ran Claude's regression tests for the seven code findings: [`OWNER_JUDGMENTS.md`](OWNER_JUDGMENTS.md).
