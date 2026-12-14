# Fresh-session review: reply, unedited

Claude Code, model claude-opus-5-5. Commit d4a7b38. Started 2026-12-14T01:08:14Z, saved 2026-12-14T01:11:29Z. AI-assisted review, not independent human verification.

---

# Review of js5-gate-register-run

No finding shows that the actual PROP-2 release differed from what DEC-2 approved. The main problems are gaps between the gate and its written policy, and evidence described more strongly than the record allows.

Findings marked "code reading" were traced but not triggered. My attempts to simulate them and to run `agent.py check` were blocked by this session's permissions.

## High

**1. The gate never checks the page the owner actually reads.**
- **Where:** `APPROVAL.md:27` says the reviewer reads `proposal.md`, "rendered only from `proposal.json`". `gate.py` never mentions `proposal.md`.
- **Problem:** If that page is edited, stale or badly rendered, the owner can approve one thing while the gate releases another with every condition passing. This has happened in a mild form: PROP-1's page denied a re-fetch that took place (`runs/live-1/CORRECTION.md`). With a decision ID, `checks/independent_check.sh` ignores the page too. Without one, it compares only the printed fingerprint line.
- **Checked:** Searched and read `gate.py` and the script. PROP-2's printed fingerprint is correct, but I did not re-render the page.

## Medium

**2. Trying an approval against the wrong run permanently destroys it.**
- **Where:** `gate.py:141` and `gate.py:215-216`.
- **Problem:** `release --run live-1 --decision DEC-2`, a simple typo, gives `FINGERPRINT_MISMATCH` and writes a permanent void. The valid approval is then refused on its correct run, with the false explanation "content changed earlier".
- **Checked:** Code reading. Test 21 takes this path but never checks that the approval still works on its own run.

**3. "Permanent" voiding and "closed" proposals are not enforced as written.**
- **Where:** `APPROVAL.md:89-91` and `APPROVAL.md:98`.
- **Problem:**
  - `check()` finds a mismatch but writes no void, so restoring the content revives the approval.
  - An `OUT_OF_SCOPE` change to code, persona or labels writes no void either.
  - Voids belong to a decision ID, not a proposal. After a void or a `REFUSE`, a new decision ID can approve the same proposal, though the policy requires a new proposal ID.
- **Checked:** Code reading of `gate.py:112-172` and `gate.py:210-224`.

**4. The owner is never told how to revoke.**
- **Where:** `gate.py:162` recognises only an empty-or-not file named `decisions/<id>.revoked`.
- **Problem:** `APPROVAL.md` and `REGISTER.md` promise revocation, but no Markdown file gives that filename. A revocation recorded any other way is silently ignored, and the release can proceed.
- **Checked:** Searched every `.md` file for "revok" and ".revoked".

**5. The gate does not check several facts it releases, or the evidence hashes.**
- **Where:** `gate.py:88-109`. Its docstring says it confirms the proposal "describes it truthfully".
- **Problem:**
  - Company, salary, liveness, sponsorship status and the KEEP decision are not compared with the record or the rules. Company, salary and liveness are printed in the released file.
  - The proposal's `evidence` hashes for raw responses and `refetch.json` are never read by the gate. Only the shell check covers them.
- **Checked:** Code reading. Test 29 relabels Paris postings as KEEP, and the gate objects only to the list size.

**6. The controlled failure tested an older gate, and the record does not say so.**
- **Where:** `CONTROLLED_FAILURE_RECORD.md`, README "refused by the gate", and claim C8.
- **Problem:** The demonstration used `gate.py` hash `211ee8e6…`. The gate that released PROP-2 is `81a7a8db…`. Only `CONTROLLED_FAILURE_PROCEDURE.md:17` explains this. For the current gate, the two seeded stages rest on invented-data tests. Only the "old approval on PROP-2" step used the main project.
- **Checked:** Compared the hashes in the demo and live proposals with the current file.

**7. Another unsaved owner check is stated as fact.**
- **Where:** `results/dec2_independent_check.txt`: "The owner ran the same check before it." Claim C1 cites this file.
- **Problem:** No output from that owner run exists. `CLAIM_GRAPH.md` removed the hash-vector claim for this same reason.
- **Checked:** Looked through `results/`, `demo/`, `checks/` and `decisions/`.

**8. DEC-2's reason mixes the owner with the fictional persona.**
- **Where:** `decisions/DEC-2.json`: roles "remain relevant to **my** target… positions" and Ruby on Rails, "which **I** currently lack".
- **Problem:** The list is for "Alex Morgan", whose file lists no skills. The reason also asserts a fit that `CLAIM_GRAPH.md` marks unsupported ("The three jobs suit the persona"). No document notes this conflict.
- **Checked:** Compared the decision, `persona.json` and the claim graph.

**9. The five-request limit applies per command, not in total.**
- **Where:** `agent.py:65`, against "at most 5 requests in total" (`APPROVAL.md:84`) and `REGISTER.md:54`.
- **Problem:** Each `refetch` creates a new allowance and log. Two runs could make ten requests.
- **Checked:** Code reading of `agent.py` and `reused/fetch.py`. The log shows only three requests were made.

## Low

**10. One recovery prediction did not come out as written, and this is not reported.**
- **Where:** `CONTROLLED_FAILURE_PREDICTION.md:80` says the old approval, tried again after the new proposal, "must be refused as `VOID`".
- **Problem:** On PROP-2 the result was `FINGERPRINT_MISMATCH`, because `demo_recovery.py:34-38` does not copy the void marker. `VOID` was shown only on the restored PROP-1 copy. "All 18 predicted values" covers section 3 only.
- **Checked:** Compared the prediction, script and output.

**11. Documents disagree on who wrote the owner's check.**
- **Where:** `CONTROLLED_FAILURE_PREDICTION.md:39` says "ChatGPT built the command". `checks/independent_check.sh:5` says "Written by Claude". `PHASE1_REPORT.md:69` says Claude "should not write it".
- **Problem:** Claude's authorship is disclosed elsewhere, but the procedure's list of departures omits the change.
- **Checked:** Read all four files.

**12. DEC-2's review time leaves little room for reviewing the recovery.**
- **Problem:** PROP-2 was created at 00:40:58 and approved at 00:58:47, under 18 minutes later, with 15 claimed. The recovery tests ran at 00:53:05, so at most 5 minutes 42 seconds followed them. The failure review is also timestamped in that gap. The procedure wanted the decision made after the demonstration as "a real review of the recovery".
- **Checked:** Compared recorded timestamps. This does not disprove the 15 minutes.

**13. The script behind claim C2 is missing.**
- **Where:** C2 credits a "Script separate from the gate".
- **Problem:** Only its output is saved, so its separateness cannot be checked. The same applies to the P06 sensitivity test, raw comparison and privacy scan.
- **Checked:** Searched for their output strings and found only the result files.

**14. A failed re-fetch would be mislabelled.**
- **Where:** `agent.py:97-104`, against `APPROVAL.md:88`, which requires "unknown".
- **Problem:** After a timeout, a previously listed job would show "Listed on 2026-12-03; page not checked". The released file would not mention the failed attempt.
- **Checked:** Code reading. It did not affect this run.

**15. The plan overstates automatic stops.**
- **Where:** `packet/plan.md:14-16` points to the register's stop conditions, then says "The stops are enforced by the gates".
- **Problem:** `REGISTER.md:113` says enforcement is partial and nothing creates `PAUSED` by itself.
- **Checked:** Read both files and the gate.

**16. The privacy summary omits a result.**
- **Where:** `REGISTER.md:111`.
- **Problem:** The cited scan also flagged a home-folder path in `results/tests_run6.txt`, which exposes a local account name. The scan (01:00:56Z) also predates the commit of the README and packet (01:03:10Z), so "every file" is too broad.
- **Checked:** Read the scan, git history and flagged file.

## Sound areas

- **Fingerprints:** The jq check passes for PROP-2 with DEC-2. I also reproduced both seeded mismatches.
- **Release:** The shortlist's hash matches the gate log. The warnings, requirements and limitations I compared by reading were present.
- **Evaluation:** The counts agree with the labels and frozen decisions: 9 of 14 skipped and 10 of 14 the same.
- **Tests:** 67 ran, with 66 passing and one skipped because the JS4 folder is absent, as the README says.
- **Disclosure:** The P06 reading, lack of blindness and forgery risk are stated openly.

## Least able to check

1. **Who did the human work.** Nothing in the folder proves who ran the checks, wrote the decisions or read the postings. The ChatGPT conversations are not included.
2. **The order of events.** This copy has no git repository, only a text listing. I could not confirm that policies, labels and predictions came before the code, or that they were unchanged afterward.
3. **The original evidence.** Without the network or the JS4 folder, I could not confirm the job-board responses, the extraction from older captures, or the 192-of-192 salary result.
