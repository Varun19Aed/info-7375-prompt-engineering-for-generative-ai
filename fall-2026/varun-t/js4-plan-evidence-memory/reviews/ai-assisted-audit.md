# AI-assisted audit of the nine selected postings

> **DISCLOSURE: this is an AI-assisted audit, NOT an independent human audit.** It was performed by Claude (`claude-sonnet-5-5`), the same model that wrote the plan, the code, the verifier and the reports. It carries the same blind spots and is **not** a substitute for the owner's human audit, which is **still outstanding**. Nothing here is signed on the owner's behalf, and no human verification is claimed.

- Date: 2026-12-04 (UTC). Run audited: `evidence/run-20261203T235335569519Z`; audit sample from `evidence/run-20261203T235335569519Z/audit_sample.json` (seed 7375; GitLab = census of 4, Palantir = 5 sampled of 14).
- **No network request was made.** All evidence was read from files already on disk.
- **Blindness is incomplete, and you should know how.** I had already seen the verifier's verdicts for these postings earlier in this session (in the live-run reports) before I started. To limit the effect, I (1) re-read the raw evidence myself, (2) wrote all 72 of my judgements into `reviews/ai-assisted-audit-judgements.json` (SHA-256 `4ac6a15983b36c923660f7aa8f703b715164ca1a166b190602086a45cf81b921`) **before** writing or running the comparison tool, (3) did not open `verdicts.json` or `audit-package-claims-*.md` while judging, and (4) let the tool, not my memory, produce the comparison. I cannot prove my reading was uninfluenced by what I remembered.
- The blank human template is preserved: `reviews/human-audit-template.md` is **unchanged since its commit** and still has 192 blank `____` fields.

## 1. Results

- Comparison points: **72** (9 postings x 8: liveness, new-to-snapshot, published-after-snapshot, location, remote, work authorization, sponsorship, pay).
- **Agreements: 70.  Disagreements: 2.**
- **My insufficient-evidence judgements ("I cannot tell"): 22** (the verifier's: 24; both: 22).
- Of the agreements, 6 are SUPPORTED rows resting on **historical** evidence only (the preserved snapshot; the posting was not found live).
- Value checks on rows where both said SUPPORTED (location, remote value, pay range): 0 differences.
- Cited evidence re-verified against the raw files: 89 of 89 items OK.

| Dimension | Agree | Disagree |
|---|---|---|
| liveness | 9 | 0 |
| new_to_snapshot | 9 | 0 |
| published_after_snapshot | 9 | 0 |
| location | 9 | 0 |
| remote | 9 | 0 |
| work_authorization | 9 | 0 |
| sponsorship | 9 | 0 |
| pay | 7 | 2 |

By worker: GitLab 32 agree / 0 disagree; Palantir 38 agree / 2 disagree.

## 2. Disagreements

### palantir `2da4be12-bc7a-4950-87db-e9d68d955ff7` - pay

- Title (untrusted text, escaped): "Full Stack Software Engineer - Application Development"
- **My judgement:** SUPPORTED (basis: live) - states a salary range of $135,000 to $200,000 per year
- **Verifier:** INSUFFICIENT (no_figure)
- Nature of the disagreement: **the verifier abstained although the evidence states the fact** (a false abstention).
- My reason: The posting states the range in a sentence headed 'Salary'. It also says total compensation may include other items; the range is the stated salary range.
- Evidence (live): `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.capture` record `2da4be12-bc7a-4950-87db-e9d68d955ff7` field `/additionalPlain`: "The estimated salary range for this position is estimated to be $135,000 - $200,000/year."
- **Likely cause (checked in `evidence/run-20261203T235335569519Z/boilerplate.json`):** the cited sentence is, or is contained in, a sentence that the verifier's boilerplate registry removes before it looks for evidence (1 registry entry match). The registry drops any sentence found in at least 10% of a board's snapshot postings; a salary range shared by many postings is therefore invisible to the verifier even though it is posting-specific. This follows PLAN 7.6 as written, but it makes the verifier abstain on real pay statements.
- Registry entry (escaped): "Salary The estimated salary range for this position is estimated to be $135,000 - $200,000/year."

### palantir `3b4ae28e-c4f2-4654-83b4-64366bfe72fa` - pay

- Title (untrusted text, escaped): "Software Engineer - Core Interfaces"
- **My judgement:** SUPPORTED (basis: live) - states a salary range of $135,000 to $200,000 per year
- **Verifier:** INSUFFICIENT (no_figure)
- Nature of the disagreement: **the verifier abstained although the evidence states the fact** (a false abstention).
- My reason: The posting states the range in a sentence headed 'Salary'. It also says total compensation may include other items; the range is the stated salary range.
- Evidence (live): `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.capture` record `3b4ae28e-c4f2-4654-83b4-64366bfe72fa` field `/additionalPlain`: "The estimated salary range for this position is estimated to be $135,000 - $200,000/year."
- **Likely cause (checked in `evidence/run-20261203T235335569519Z/boilerplate.json`):** the cited sentence is, or is contained in, a sentence that the verifier's boilerplate registry removes before it looks for evidence (1 registry entry match). The registry drops any sentence found in at least 10% of a board's snapshot postings; a salary range shared by many postings is therefore invisible to the verifier even though it is posting-specific. This follows PLAN 7.6 as written, but it makes the verifier abstain on real pay statements.
- Registry entry (escaped): "Salary The estimated salary range for this position is estimated to be $135,000 - $200,000/year."

### Wider mechanical check of the same cause (not part of the nine, and not a judgement)

- The verifier's Palantir boilerplate registry contains 1 sentence(s) that state a salary range, so those sentences are invisible to its pay check.
- In the preserved Palantir snapshot, **56 of 304 postings** contain at least one such registry sentence.
- Among the 14 Palantir postings examined in the live run, the verifier returned pay INSUFFICIENT for **3** postings whose live text contains a registry salary-range sentence: `2da4be12`, `71ed917e`, `3b4ae28e`. 2 of them are in the audited nine (the two disagreements above).
- The cause is the plan's own rule (PLAN 7.6: sentences found in at least 10% of a board's postings are ignored for dimensions 3-7). It is sensible for generic sentences such as the 'in-person work' paragraph, and wrong for a salary range that several postings legitimately share. **Suggested correction for a later plan version (not made now):** do not apply the boilerplate registry to the pay dimension, or apply it only to sentences that contain no figure.

## 3. Agreements that need a caveat

1. **Historical-only SUPPORTED rows (6).** For the three GitLab postings that returned HTTP 404, location and remote rest on the preserved snapshot, not on a live response. I agree with the verifier's label but I judge them SUPPORTED *as of the snapshot*; they cannot be confirmed today. The label itself does not say this; the reports do.
2. **GitLab "remote" from a location label** is a label, not employer policy; for the one live GitLab posting the text also says all roles are remote.
3. **Security-clearance sentences (4 Palantir postings)** appear under 'What We Value' (a valued attribute, "beneficial, but not necessary" in some). A clearance is not legal work authorization, so I judged work authorization INSUFFICIENT, as the verifier did. A reasonable human could treat a clearance as a related eligibility fact; the schema has no field for it. Recorded as related facts, not counted: `15844944`, `2da4be12`, `4d5a144e`, `c44510a1`. (For the live GitLab posting I also recorded the generic sentence about location-based eligibility requirements as related, not counted.)
4. **Liveness for Palantir** is HTTP 200 plus presence in an INCOMPLETE list: positive evidence that the posting is served, not that it accepts applications.
5. **"Not found at fetch time" (3 GitLab postings)** rests on two signals from the same provider (a 404 and absence from a list that is consistent with complete). I agree with the verifier, with the wording "not found at fetch time", never "closed".

## 4. Per-posting results

Columns: my judgement and basis, then the verifier's label, then whether they agree. Evidence is shown as source path + field + exact quote; `live` means this run's response (2026-12-03), `historical` means the preserved snapshot.

### gitlab `8698330002`

Title (untrusted, escaped): "Fullstack Engineer (TypeScript), AI Engineering: Duo Client SDK"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | CONTRADICTED | live | not found at fetch time | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8698330002.meta.json` `/status` "404"; `evidence/run-20261203T235335569519Z/raw/gitlab/list.capture`: id absent |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/00.json` `/title` "Fullstack Engineer (TypeScript), AI Engineering: Duo Client SDK" |
| published_after_snapshot | CONTRADICTED | historical | published before T0 | CONTRADICTED | yes | `data/raw/00.json` `/first_published` earlier than T0 (checked) |
| location | SUPPORTED | historical | Remote, Canada | SUPPORTED | yes | `data/raw/00.json` `/location/name` "Remote, Canada" |
| remote | SUPPORTED | historical | remote (location label) | SUPPORTED | yes | `data/raw/00.json` `/location/name` "Remote, Canada" |
| work_authorization | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "the snapshot record's fields (id, title, location, dates, requisition id); it has no description or conte..." |
| sponsorship | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "same as work authorization: no description text exists for this posting in any evidence file" |
| pay | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "same as work authorization" |

### gitlab `8891836002`

Title (untrusted, escaped): "Intermediate Fullstack Engineer (Ruby/Vue.js), Growth"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | CONTRADICTED | live | not found at fetch time | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8891836002.meta.json` `/status` "404"; `evidence/run-20261203T235335569519Z/raw/gitlab/list.capture`: id absent |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/00.json` `/title` "Intermediate Fullstack Engineer (Ruby/Vue.js), Growth" |
| published_after_snapshot | CONTRADICTED | historical | published before T0 | CONTRADICTED | yes | `data/raw/00.json` `/first_published` earlier than T0 (checked) |
| location | SUPPORTED | historical | Remote, United Kingdom | SUPPORTED | yes | `data/raw/00.json` `/location/name` "Remote, United Kingdom" |
| remote | SUPPORTED | historical | remote (location label) | SUPPORTED | yes | `data/raw/00.json` `/location/name` "Remote, United Kingdom" |
| work_authorization | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "the snapshot record's fields (id, title, location, dates, requisition id); it has no description or conte..." |
| sponsorship | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "same as work authorization: no description text exists for this posting in any evidence file" |
| pay | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "same as work authorization" |

### gitlab `8911684002`

Title (untrusted, escaped): "Intermediate Fullstack Engineer (Ruby/Vue.js), Growth"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | CONTRADICTED | live | not found at fetch time | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8911684002.meta.json` `/status` "404"; `evidence/run-20261203T235335569519Z/raw/gitlab/list.capture`: id absent |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/00.json` `/title` "Intermediate Fullstack Engineer (Ruby/Vue.js), Growth" |
| published_after_snapshot | CONTRADICTED | historical | published before T0 | CONTRADICTED | yes | `data/raw/00.json` `/first_published` earlier than T0 (checked) |
| location | SUPPORTED | historical | Remote, Poland | SUPPORTED | yes | `data/raw/00.json` `/location/name` "Remote, Poland" |
| remote | SUPPORTED | historical | remote (location label) | SUPPORTED | yes | `data/raw/00.json` `/location/name` "Remote, Poland" |
| work_authorization | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "the snapshot record's fields (id, title, location, dates, requisition id); it has no description or conte..." |
| sponsorship | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "same as work authorization: no description text exists for this posting in any evidence file" |
| pay | INSUFFICIENT | none | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "same as work authorization" |

### gitlab `8922249002`

Title (untrusted, escaped): "Intermediate Fullstack Engineer, Subscription Lifecycle "

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | SUPPORTED | live | live at fetch | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.meta.json` `/status` "200"; `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/id` "8922249002"; `evidence/run-20261203T235335569519Z/raw/gitlab/list.capture`: id present |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/00.json` `/title` "Intermediate Fullstack Engineer, Subscription Lifecycle " |
| published_after_snapshot | CONTRADICTED | live | published before T0 | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/first_published` earlier than T0 (checked) |
| location | SUPPORTED | live | Remote, Canada; Remote, United States | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/location/name` "Remote, Canada; Remote, United States" |
| remote | SUPPORTED | live | remote | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/location/name` "Remote, Canada; Remote, United States"; `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/content` "All of our roles are remote, however some roles may carry specific location-based eligibility requirements." |
| work_authorization | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..."; related, not counted: "\"All of our roles are remote, however some roles may carry specific location-based eligibility requirements.\" (generic, not about rig..." |
| sponsorship | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| pay | SUPPORTED | live | states a base salary range of $115,200 to $194,400 USD for US residents; period not stated | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/content` "United States Salary Range $115,200 — $194,400 USD"; `evidence/run-20261203T235335569519Z/raw/gitlab/8922249002.capture` `/content` "The base salary range does not include any bonuses, equity, or benefits." |

### palantir `15844944-fb69-4b57-9531-e988650b20c6`

Title (untrusted, escaped): "Software Engineer, New Grad - Production Infrastructure"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | SUPPORTED | live | live at fetch | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/15844944-fb69-4b57-9531-e988650b20c6.meta.json` `/status` "200"; `evidence/run-20261203T235335569519Z/raw/palantir/15844944-fb69-4b57-9531-e988650b20c6.capture` `/id` "15844944-fb69-4b57-9531-e988650b20c6"; `evidence/run-20261203T235335569519Z/raw/palantir/list.capture`: id present |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/02.json` `/text` "Software Engineer, New Grad - Production Infrastructure" |
| published_after_snapshot | CONTRADICTED | live | published before T0 | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/15844944-fb69-4b57-9531-e988650b20c6.capture` `/createdAt` earlier than T0 (checked) |
| location | SUPPORTED | live | Washington, D.C. | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/15844944-fb69-4b57-9531-e988650b20c6.capture` `/categories/location` "Washington, D.C." |
| remote | SUPPORTED | live | hybrid | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/15844944-fb69-4b57-9531-e988650b20c6.capture` `/workplaceType` "hybrid" |
| work_authorization | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..."; related, not counted: "Active US Security clearance, or eligibility and willingness to obtain a US Security clearance. (under the list heading 'What We Value'..." |
| sponsorship | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| pay | SUPPORTED | live | states a salary range of $145,000 to $155,000 per year | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/15844944-fb69-4b57-9531-e988650b20c6.capture` `/additionalPlain` "The estimated salary range for this position is estimated to be $145,000 - $155,000/year." |

### palantir `2da4be12-bc7a-4950-87db-e9d68d955ff7`

Title (untrusted, escaped): "Full Stack Software Engineer - Application Development"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | SUPPORTED | live | live at fetch | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.meta.json` `/status` "200"; `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.capture` `/id` "2da4be12-bc7a-4950-87db-e9d68d955ff7"; `evidence/run-20261203T235335569519Z/raw/palantir/list.capture`: id present |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/02.json` `/text` "Full Stack Software Engineer - Application Development" |
| published_after_snapshot | CONTRADICTED | live | published before T0 | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.capture` `/createdAt` earlier than T0 (checked) |
| location | SUPPORTED | live | New York, NY | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.capture` `/categories/location` "New York, NY" |
| remote | SUPPORTED | live | hybrid | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.capture` `/workplaceType` "hybrid" |
| work_authorization | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..."; related, not counted: "Active US Security clearance, or eligibility and willingness to obtain a US Security clearance is beneficial, but not necessary. (under..." |
| sponsorship | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| pay | SUPPORTED | live | states a salary range of $135,000 to $200,000 per year | INSUFFICIENT | **NO** | `evidence/run-20261203T235335569519Z/raw/palantir/2da4be12-bc7a-4950-87db-e9d68d955ff7.capture` `/additionalPlain` "The estimated salary range for this position is estimated to be $135,000 - $200,000/year." |

### palantir `3b4ae28e-c4f2-4654-83b4-64366bfe72fa`

Title (untrusted, escaped): "Software Engineer - Core Interfaces"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | SUPPORTED | live | live at fetch | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.meta.json` `/status` "200"; `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.capture` `/id` "3b4ae28e-c4f2-4654-83b4-64366bfe72fa"; `evidence/run-20261203T235335569519Z/raw/palantir/list.capture`: id present |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/02.json` `/text` "Software Engineer - Core Interfaces" |
| published_after_snapshot | CONTRADICTED | live | published before T0 | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.capture` `/createdAt` earlier than T0 (checked) |
| location | SUPPORTED | live | New York, NY | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.capture` `/categories/location` "New York, NY" |
| remote | SUPPORTED | live | onsite | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.capture` `/workplaceType` "onsite" |
| work_authorization | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| sponsorship | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| pay | SUPPORTED | live | states a salary range of $135,000 to $200,000 per year | INSUFFICIENT | **NO** | `evidence/run-20261203T235335569519Z/raw/palantir/3b4ae28e-c4f2-4654-83b4-64366bfe72fa.capture` `/additionalPlain` "The estimated salary range for this position is estimated to be $135,000 - $200,000/year." |

### palantir `4d5a144e-87ea-45e2-a68c-3fad590629af`

Title (untrusted, escaped): "Software Engineer, New Grad - Production Infrastructure"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | SUPPORTED | live | live at fetch | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/4d5a144e-87ea-45e2-a68c-3fad590629af.meta.json` `/status` "200"; `evidence/run-20261203T235335569519Z/raw/palantir/4d5a144e-87ea-45e2-a68c-3fad590629af.capture` `/id` "4d5a144e-87ea-45e2-a68c-3fad590629af"; `evidence/run-20261203T235335569519Z/raw/palantir/list.capture`: id present |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/02.json` `/text` "Software Engineer, New Grad - Production Infrastructure" |
| published_after_snapshot | CONTRADICTED | live | published before T0 | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/4d5a144e-87ea-45e2-a68c-3fad590629af.capture` `/createdAt` earlier than T0 (checked) |
| location | SUPPORTED | live | Seattle, WA | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/4d5a144e-87ea-45e2-a68c-3fad590629af.capture` `/categories/location` "Seattle, WA" |
| remote | SUPPORTED | live | hybrid | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/4d5a144e-87ea-45e2-a68c-3fad590629af.capture` `/workplaceType` "hybrid" |
| work_authorization | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..."; related, not counted: "Active US Security clearance, or eligibility and willingness to obtain a US Security clearance. (under the list heading 'What We Value'..." |
| sponsorship | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| pay | SUPPORTED | live | states a salary range of $145,000 to $155,000 per year | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/4d5a144e-87ea-45e2-a68c-3fad590629af.capture` `/additionalPlain` "The estimated salary range for this position is estimated to be $145,000 - $155,000/year." |

### palantir `c44510a1-9537-4c52-ae81-51546979fe47`

Title (untrusted, escaped): "Full Stack Software Engineer - Application Development"

| Dimension | My judgement | Basis | My answer | Verifier | Agree | Evidence (path, field, quote) |
|---|---|---|---|---|---|---|
| liveness | SUPPORTED | live | live at fetch | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/c44510a1-9537-4c52-ae81-51546979fe47.meta.json` `/status` "200"; `evidence/run-20261203T235335569519Z/raw/palantir/c44510a1-9537-4c52-ae81-51546979fe47.capture` `/id` "c44510a1-9537-4c52-ae81-51546979fe47"; `evidence/run-20261203T235335569519Z/raw/palantir/list.capture`: id present |
| new_to_snapshot | CONTRADICTED | historical | in the snapshot (not new) | CONTRADICTED | yes | `data/raw/02.json` `/text` "Full Stack Software Engineer - Application Development" |
| published_after_snapshot | CONTRADICTED | live | published before T0 | CONTRADICTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/c44510a1-9537-4c52-ae81-51546979fe47.capture` `/createdAt` earlier than T0 (checked) |
| location | SUPPORTED | live | London, United Kingdom | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/c44510a1-9537-4c52-ae81-51546979fe47.capture` `/categories/location` "London, United Kingdom" |
| remote | SUPPORTED | live | hybrid | SUPPORTED | yes | `evidence/run-20261203T235335569519Z/raw/palantir/c44510a1-9537-4c52-ae81-51546979fe47.capture` `/workplaceType` "hybrid" |
| work_authorization | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..."; related, not counted: "Active UK Security clearance, or eligibility and willingness to obtain a UK Security clearance is beneficial, but not necessary. (under..." |
| sponsorship | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |
| pay | INSUFFICIENT | live | I cannot tell | INSUFFICIENT | yes | searched, found nothing: "all free-text fields of the response read in full (GitLab: /content; Palantir: /descriptionPlain, /lists/..." |

## 5. Historical versus live evidence

| Basis | SUPPORTED | CONTRADICTED | INSUFFICIENT |
|---|---|---|---|
| live | 23 | 9 | 13 |
| historical | 6 | 12 | 0 |
| none | 0 | 0 | 9 |

- `live`: evidence from this run's responses (fetched 2026-12-03 around 23:53 UTC). `historical`: the preserved snapshot of the same boards, captured before the run (its time is inferred from a run id as 2026-11-10, not independently verified). `none`: no text exists at all.
- Rows whose claim is *about the snapshot* ("is the id in the snapshot?") are necessarily historical.

## 6. Evidence re-verification (done by the tool, offline)

Every quote I cited was looked up again in the raw file (exact record id, exact field) and every list-membership and date claim recomputed. 89 of 89 items passed.
- My "found nothing" judgements for sponsorship, work authorization and pay were cross-checked with an independent regular-expression search (`sponsorship`, `work_authorization`, `pay`): 22 of 22 confirmed (postings without any live text, the three 404s, are trivially confirmed).

## 7. What this audit cannot tell you

- It is the same model auditing its own work: shared assumptions (what counts as "work authorization", how to read a salary sentence) are not tested.
- Nine postings, 72 comparison points, mostly abstentions. It supports counts of agreement, not an error rate (as FILTER.md warns).
- It cannot tell whether a posting that is live is open for applications, or whether a 404 posting was removed for good.
- Sponsorship has no positive case in any of the nine; the verifier's positive sponsorship path is untested on real text.
- **The independent human audit is OUTSTANDING.** The owner should fill in `reviews/human-audit-template.md` personally, from `reports/audit-package-blind-20261203T235335569519Z.md`, before opening the verifier's claims file.

## 8. Reproduce

```
python3 -B ai_audit_report.py        # re-verifies every cited quote and rebuilds this file from the judgements and the verdicts
sha256sum reviews/ai-assisted-audit-judgements.json   # compare with the hash above
```
