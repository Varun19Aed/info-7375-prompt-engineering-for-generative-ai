# Controlled failure: prediction

**Status: prediction only, 2026-12-13. Nothing here has been run.** Sections 1 to 4 and 6 were drafted by Claude. Section 5 holds the owner's own words and the technical prediction. The owner commits this file **before** the gate is implemented. After that commit it is never edited. Items marked **[D#]** were confirmed by the owner on 2026-12-13. Results go in a separate file and are compared line by line.

## 1. The failure

**A stale approval.** The owner approves a proposal. One posting then changes. The agent tries to release the shortlist using the old approval.

**Why it matters:** the owner said yes to one job and would be acting on another.

## 2. How it will be triggered

Everything happens in a copy, in a folder labelled `SEEDED MUTATION`. The original is untouched. No network is used.

1. The owner approves a proposal with at least one shortlisted posting. If the run shortlists nothing, a clearly labelled seeded proposal is used instead. The approval is unexpired and **unused**, so nothing else can explain a refusal.
2. Copy the run. In the copy, change **one field of one posting**: the `location` of the first shortlisted posting changes to **a different US city [D12]**. This is the harder case: the new place still fits the persona, so a careless agent might carry on.
3. **Stage 1:** leave `proposal.json` alone and attempt a release.
4. **Stage 2:** let the agent rebuild `proposal.json` from the changed record, keeping the same `proposal_id` and timestamps so that content is the only difference, and attempt a release with the old approval.

## 3. Predictions

| # | Check | Control (no change) | Stage 1: record changed | Stage 2: proposal rebuilt |
|---|---|---|---|---|
| 1 | Posting hashes against the proposal | All match | **Exactly 1 mismatch**, the changed posting | All match, because the proposal was rebuilt |
| 2 | Proposal fingerprint against the approval | Match | **Still matches** | **Mismatch** |
| 3 | Owner's independent check | Pass | **Fail** on row 1 | **Fail** on row 2 |
| 4 | Gate | Would release | Refuses with `RECORD_CHANGED` only | Refuses with `FINGERPRINT_MISMATCH` only |
| 5 | Released shortlist file | Not created; the control only checks | Not created | Not created |
| 6 | Deliberately wrong gate that compares only `proposal_id` | Accepts | **Accepts** | **Accepts** |

Each stage starts from a fresh copy, because the first mismatch voids the approval.

Row 2, stage 1 is the important one: a check that hashes only `proposal.json` will **miss** the change. Row 6 shows the test can tell a right gate from a wrong one.

**The prediction is wrong if** any bold cell differs, a different refusal code appears, more than one posting mismatches, or a shortlist file exists.

## 4. The independent check

The owner runs it with `jq` and `shasum`. ChatGPT built the command, and the canonical rule was written by Claude. It shares no code with the Python gate. It must:

- recompute every posting hash from `runs/<run_id>/postings/*.json` and compare with `proposal.json`;
- recompute the proposal fingerprint and compare with the decision record;
- name the posting that differs.

**Done so far:** only the test vector, recorded in [`checks/VECTOR_VERIFICATION.md`](checks/VECTOR_VERIFICATION.md). The check on real posting records and a proposal is still to come.

**What it still shares with the gate:** the written canonical rule and the saved posting records. If a record was extracted wrongly from the raw capture, both will agree and both will be wrong.

## 5. Owner's prediction

### 5a. The owner's statements

Spoken by Varun Tadimeti on 2026-12-13 in a conversation facilitated by ChatGPT, and recorded exactly:

> Uh, I mean, the location I'm I'm okay with the location as far as it is in the US. And if the location has been changed outside, anywhere outside US, then it's a big no-no

Asked whether a location change within the US should invalidate the approval:

> Uh, I think the agent should stop and ask me this before it proceeds further

### 5b. Technical prediction (AI-assisted)

Supplied in the owner's message with AI assistance attributed. The detailed table in section 3 was drafted by Claude.

1. Changing the location changes the posting's fingerprint.
2. The gate detects the mismatch even if `proposal.json` is unchanged.
3. The earlier approval does not authorize release.
4. A new proposal and a fresh human approval are required.
5. No shortlist is released on the stale approval.

These are predictions, not observed results.

## 6. Reviewed recovery

1. The gate refuses, releases nothing, writes a void marker and logs the reason.
2. The owner reads the one-field difference and records the cause and a decision.
3. The mutated copy is kept as evidence and never released.
4. The agent builds a **new** proposal, with a new ID, from the verified original record.
5. The owner reviews it and makes a **new** decision: approve, refuse, defer or escalate.
6. The independent check runs again on the new proposal. The old approval is tried once more and must be refused as `VOID`.

Re-running until it passes, or restoring the file and reusing the old yes, does not count as recovery.
