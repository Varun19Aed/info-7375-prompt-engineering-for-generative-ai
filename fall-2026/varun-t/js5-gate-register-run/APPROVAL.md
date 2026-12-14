# APPROVAL.md: what a yes is a yes to

**Status: v1.2, post-audit, 2026-12-13.** Version 1.1 was written before any gate code existed, governed the PROP-2 release, and is kept unchanged in [`as_released/APPROVAL.md`](as_released/APPROVAL.md). Version 1.2 adds clarifications after the [review](audit/FINDINGS_VERIFICATION.md), marked **[v1.2]**; the owner approved the remediation plan they come from. **No real approval has been given under v1.2.** Drafted by Claude. **[OWNER]** marks a decision the owner made. **[D#]** and **[I#]** mark wording Claude proposed and the owner then confirmed on 2026-12-13. The full history is in [`DRIVERS_SEAT.md`](DRIVERS_SEAT.md).

## 1. The proposal

The agent may propose exactly one kind of action: **release one shortlist as one local file**. Approval authorizes the owner's **reliance on that specific shortlist only**. It never authorizes an external action: no applying, emailing, messaging, logging in or publishing **[OWNER]**.

**Fictional persona [OWNER]:** located anywhere in the United States; currently authorized to work in the US but requires future sponsorship; 3 years of experience, targeting junior and mid-level frontend and full-stack positions; no security clearance; internships excluded; new graduate positions allowed if they otherwise qualify.

`proposal.json` contains all of the following and nothing is approved outside it.

| Field | Exact content |
|---|---|
| `proposal_id`, `run_id` | Unique identifiers, never reused |
| `action` | `release_local_shortlist` |
| `target` | `runs/<run_id>/released/shortlist.md`, a resolved path inside this project |
| `reason` | Why these postings are put to the persona |
| `effects` | One new local file. No external effect |
| `evidence` | Paths and SHA-256 of the saved evidence used |
| `rollback` | Delete the local file. Copies already read or shared cannot be recalled |
| `scope` | Boards (GitLab, Palantir, Stripe snapshot), evidence dates, persona file hash, filter hash, rules hash, owner-label file hash, and SHA-256 of each agent and gate source file |
| `postings` | **Every** posting evaluated, not just the shortlist: `ref`, `posting_id`, title, location, URL, decision (KEEP, SKIP or DEFER), reason code, exact quote, sponsorship status, clearance status, stated salary or "not stated", `record_sha256` |
| `counts` | Evaluated, kept, skipped, deferred |
| `created_at`, `expires_at` | UTC, ISO 8601, ending in `Z` |

The reviewer reads `proposal.md`, rendered only from `proposal.json`. It shows action and target first, then shortlisted items, then deferred, then skipped with reasons, and highlights changes from any earlier proposal. **[v1.2]** The gate renders the page again and refuses if it differs by one character.

## 2. The fingerprint

Two levels, because evidence can change while the proposal text stays the same.

1. **Posting record.** Each evaluated posting is saved as `runs/<run_id>/postings/<ref>.json` with: `posting_id`, `company`, `title`, `location`, `workplace_type`, `url`, `description_text`, `http_status`, `in_board_list`, `fetched_at`. Its `record_sha256` is the SHA-256 of its canonical form.
2. **Proposal.** `proposal_fingerprint` is the SHA-256 of the canonical form of the whole `proposal.json`, which includes every `record_sha256`.

**Canonical form:** parse the JSON; sort object keys at every level; keep array order; no spaces between tokens; UTF-8 with non-ASCII characters unescaped; no trailing newline. Integers only, no floats. Duplicate keys are rejected. Text is hashed as stored, with no Unicode normalization. The fingerprint is stored outside the proposal.

**Test vector** (an invented record, not a posting):

```json
{ "title": "Café — “React” engineer", "id": "EXAMPLE-1", "n": 2,
  "items": [ {"location": "Nowhere", "id": "b"}, {"id": "a", "location": null} ] }
```

Expected: `925d585f21e8b9d8d5835acd94ae20473c34aa6db33110b2094e90c413657741`. On 2026-12-13, jq 1.7.1, Python 3.13.5 and Node 22 all produced this value. Changing `Nowhere` to `Elsewhere` produced `f6600ccd9abb663a34f704123837b09f3822640fbc36f7941a92f7a1d69949cf`.

A matching fingerprint shows that the decision was recorded against this content. It does not show who decided, or that anyone read it.

## 3. Who may decide

| Role | Who | May do |
|---|---|---|
| Authorized reviewer | **Varun Tadimeti** (sole reviewer) **[D2]** | Approve, refuse, defer, escalate, revoke, pause |
| Agent and Claude | Nobody's delegate | Prepare proposals and evidence. Never write in `decisions/` |
| Classmate, TA or Claude as audit reviewer | Comment only | Cannot approve |

The reviewer writes `decisions/<decision_id>.json` by hand and commits it personally. The gate code has no function that creates a decision. A typed name and a git commit are **not** authentication.

Decision record: `decision_id`, `proposal_id`, `proposal_fingerprint`, `decision`, `reviewer`, `decided_at`, `reviewed_refs`, `minutes_spent`, `reason`, and `escalate_to` (required for an escalation).

## 4. The approval predicate

Release happens once if, and only if, **all** of these hold at the moment of release. The gate reports every condition that fails, not just the first.

| # | Condition | Refusal code |
|---|---|---|
| A1 | The decision record has exactly the required fields and types | `MALFORMED` |
| A2 | `decision` is exactly the string `APPROVE` | `NOT_APPROVED` |
| A3 | `reviewer` is the authorized reviewer in section 3 | `WRONG_REVIEWER` |
| A4 | `proposal_id` matches, and the freshly computed proposal fingerprint equals the recorded one. **[v1.2]** `proposal.md` matches `proposal.json` | `WRONG_PROPOSAL` **[v1.2]**, `FINGERPRINT_MISMATCH` or `PAGE_CHANGED` **[v1.2]** |
| A5 | Every posting record, rehashed from disk, equals its `record_sha256`. **[v1.2]** Every fact, decision, count and limitation in the proposal equals what the records and rules give again, and every evidence file matches its hash | `RECORD_CHANGED` |
| A6 | `created_at` ≤ `decided_at` ≤ now < `expires_at` | `EXPIRED` or `BAD_TIME` |
| A7 | Action, target, and the persona, filter, rules, owner-label and source-file hashes equal the current ones. (Hashes, not the git commit: committing the decision itself moves the commit) | `OUT_OF_SCOPE` |
| A8 | `reviewed_refs` lists every shortlisted item, and their number is within the attention budget | `NOT_REVIEWED` |
| A9 | No revocation, void marker or pause exists. **[v1.2]** The owner has not refused this proposal in another decision | `REVOKED`, `VOID`, `PAUSED` or `CLOSED` **[v1.2]** |
| A10 | No shortlisted posting is labelled SKIP by the owner **[OWNER]** | `LABEL_CONFLICT` |
| A11 | Checked last. The decision is unused; the gate claims it by creating one file that must not already exist | `ALREADY_USED` |

Silence, timeout, a model's confidence, a passing test and a good skip rate approve nothing. If the process stops after A11 but before the file is written, the approval stays used and a new one is needed.

## 5. Expiry and invalidation

- **Expiry:** 24 hours after `created_at`, in UTC **[OWNER]**. At exactly `expires_at`, the approval has expired. The gate receives the current time as an input so this can be tested.
- **Re-fetch before the proposal [OWNER]:** the agent re-fetches the shortlisted postings with **at most 5 requests in total**, retries included (**[v1.2]** counted across every re-fetch command for the same screening run), within the JS4 allow-list and request budgets. The result goes into the posting record before fingerprinting.
  - Unchanged and found: may say "live at fetch time, `<date>`".
  - Content changed: screened again before it can be proposed, and the change is shown to the reviewer.
  - Not found: `DEFER`, because one missing page is a single signal, unless a SKIP rule also applies **[I2]**.
  - Request failed, or the board is not on the allow-list (Stripe): liveness is "unknown", never "live".
- **Any of these ends an approval:** one evaluated posting changes; the persona, filter, rules or code change; the owner revokes it; it is used; or it expires.
- **Any change to approved posting content stops the agent, and it must obtain fresh approval [OWNER].** This holds even when a changed location is still inside the United States. The agent never judges whether a change is harmless.
- **A mismatch voids the approval permanently**, even if the original content is later restored **[D5]**. Recovery always means a new proposal ID and a new decision.
- **When the void is recorded [v1.2]:** during an attempted `release`, never by `check`, which only reads. If a change is made and undone and only `check` saw it, nothing is recorded. A void also follows a changed page, rule, code or label file, and it ends the **proposal**, so a new decision on the same proposal ID is refused too.
- **A mistyped run is not a change [v1.2]:** an approval tried on another proposal is refused as `WRONG_PROPOSAL` and stays valid for its own.
- **How to revoke [v1.2]:** the owner creates any file in `decisions/` with "revoke" or "revoked" in its name, for example `touch decisions/DEC-1.revoked`. If the name does not say which decision it means, everything stops.

## 6. Four possible outcomes

| Decision | Meaning | What the agent does |
|---|---|---|
| `APPROVE` | Yes to this exact content, once | Runs the predicate, then releases the file |
| `REFUSE` | No | Closes the proposal. It cannot be resubmitted unchanged |
| `DEFER` | Not yet. The reason names the missing evidence and who can supply it | Holds; nothing is released. New evidence means a new proposal |
| `ESCALATE` | Someone else must answer | Stops. The **owner**, not the agent, contacts that person |

**Escalation route [D6]:** questions about work authorization, sponsorship or clearance eligibility go to a qualified adviser or the employer's official recruiting contact. A suspected data or terms-of-use problem goes to the instructor. The agent drafts a question at most and never sends it.

## 7. Evaluation: what can embarrass the proposal

Evaluation set: the 14 postings in [`evaluation/WORKSHEET.md`](evaluation/WORKSHEET.md), labelled by the owner with ChatGPT facilitating, to be committed before the gate is built. The supervised run evaluates the same 14.

**Screening rules.** Written from the owner's policy before any code exists, and not to be adjusted to improve agreement with the labels. Every rule is checked and every reason is recorded. Any SKIP reason outranks any DEFER reason.

**Timing, stated plainly:** the owner revised the sponsorship and clearance rules after choosing the labels, and after learning that the earlier sponsorship rule would leave the shortlist empty. The earlier rules are kept in [`DRIVERS_SEAT.md`](DRIVERS_SEAT.md), section 5.

| Code | Result | When the saved evidence shows | Source |
|---|---|---|---|
| `LOCATION` | SKIP | Every stated location is outside the US, whatever the HTTP status | Owner |
| `CLEARANCE_HELD` | SKIP | An existing clearance is mandatory, with no alternative of obtaining one | Owner |
| `INTERNSHIP` | SKIP | The title or commitment says intern or internship | Owner |
| `SENIORITY` | SKIP | The title says senior, staff, principal, director or lead, or a stated minimum is above 3 years | **[I4]** |
| `NOT_TARGET` | SKIP | Neither the title nor a stated experience requirement names frontend or full-stack work, or the unchanged JS3 filter scores it below its threshold of 5 | **[I5]** |
| `SPONSORSHIP_REFUSED` | SKIP | The posting explicitly refuses sponsorship | Owner |
| `AUTHORIZATION` | SKIP | The posting requires an authorization the persona lacks | **[I6]** |
| `DEAD` | SKIP | Not found on the detail request **and** absent from a complete list | **[I7]** |
| `LOCATION_UNKNOWN` | DEFER | No usable location | **[I7]** |
| `ONE_SIGNAL` | DEFER | Only one sign that the posting is gone | **[I7]** |
| `CLEARANCE_ELIGIBILITY` | DEFER | Eligibility or willingness to obtain a clearance is mandatory, or is accepted in place of holding one. The persona's eligibility is unverified | Owner; wording **[I8]** |

A posting is `KEEP` only if no rule above applies. New graduate status is never a reason to skip. **Unknown sponsorship is a warning, not a rule result:** every such posting carries "SPONSORSHIP UNVERIFIED" beside its title in the proposal and in any released shortlist **[OWNER]**.

**Facts that are easy to misread [OWNER]**

- **Sponsorship** is `offered`, `refused` or `unknown`. Silence is always `unknown`, never shown as available.
- **Clearance** is recorded as `existing required`, `eligibility or willingness required`, `beneficial only`, `not mentioned` or `unclear`. The first is SKIP and the second is DEFER. `Beneficial only` is never a rejection. Wording in a "Require" section counts as mandatory **[I8]**.
- **Salary** is quoted exactly as stated, otherwise "not stated". It is never estimated or borrowed from another posting.
- **Two inherited defects are fixed in JS5 copies:** salary ranges hidden by the shared-sentence rule, and the missing clearance check. JS4 stays unchanged.

**Freeze before comparing:** the agent's decisions are saved and hashed first, then compared with the labels. Claude had already seen the labels when it wrote these rules, so this is a safeguard against later tuning, not proof of blindness.

**Skip rate = SKIP ÷ all postings evaluated.** Deferrals stay in the denominator and are reported separately, so a deferral cannot inflate the rate. Counts are always shown beside the percentage.

The proposal may go to review only if:

1. Skip rate is at least 50%, as the brief requires.
2. **No posting labelled SKIP by the owner is on the shortlist [OWNER].** One blocks the entire proposal, because a rate can hide one serious error. The gate enforces this again as A10.
3. Every disagreement with the owner's labels is listed, in both directions. Labels are never edited to match the agent.

The skip rate describes these 14 chosen postings only. The JS3 filter's 1,254 of 1,332 rejected (94.1%) may be given as background, never as this rate. Meeting 50% proves nothing about quality: an agent that skips everything scores 100%.

## 8. Attention budget

- **At most 5 shortlisted items per review [OWNER].** No labelling times were recorded, so whether 5 is realistic remains an unmeasured assumption.
- The reviewer reads each shortlisted item in full and spot-checks at least 2 skipped ones.
- If more than 5 qualify, the agent orders by filter score, then posting ID, proposes 5, and **defers the excess to a separate review [OWNER]** with reason `QUEUE_FULL`. These need their own proposal, fingerprint and decision. They are never approved by carry-over, and are counted apart from evidence deferrals.
- One proposal may be pending at a time. The agent never shortens evidence or marks its own work urgent to fit more in.

## 9. What this gate cannot show

- That the reviewer is who the record says, or that they understood it.
- That anyone with write access to this folder could not forge a decision.
- That the saved record still matches the live posting after `fetched_at`.
- That the step from raw capture to posting record was right. The fingerprint protects the record, not its accuracy.
