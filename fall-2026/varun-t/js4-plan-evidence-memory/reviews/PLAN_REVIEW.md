# Review of PLAN.md v1.0

| | |
|---|---|
| **Document reviewed** | `PLAN.md`, version 1.0, status "DRAFT — NOT REVIEWED" (unchanged by this review) |
| **Review date** | 2026-12-03 |
| **Reviewer** | Claude (Sonnet 5.5, model ID `claude-sonnet-5-5`), an AI assistant running in Claude Code, at the request of the project owner |
| **Reviewer independence** | **Not independent.** The same model, in the same working session, drafted PLAN.md v1.0. This review can catch things the drafter missed on a second look. It shares the drafter's blind spots. Treat it as one input, not as external sign-off. |
| **Review type** | Document review plus read-only inspection of `data/raw/*.json`, `engine.py`, `FILTER.md`, `test_engine.py` |
| **Not done** | No code written. No agent run. No simulations. No network access. `engine.py` and `test_engine.py` were not executed. PLAN.md was not edited. |

## 0. Verdict

**Do not approve PLAN.md v1.0 as written.** Four problems are blocking. Each one
would let a wrong result look verified, or would make a required step
impossible. They are C1–C4 below. Eleven further findings should be fixed in
v1.1 but would not by themselves invalidate the plan.

The overall structure (acyclic graph, separate verifier, version-checked shared
notes, seeded replay clearly labelled) is sound. The weaknesses are mostly in
how evidence is *located*, how some dimensions are *defined against the real
data*, and in a few places where the plan promises something it cannot enforce.

### Your decisions D1–D7, and what they change in the plan

| # | Your decision | Effect on the plan |
|---|---|---|
| D1 | GitLab and Palantir workers; **verify the public API endpoints before use** | **PLAN.md has no step that does this.** See F03. |
| D2 | Budgets accepted | Two of the accepted numbers conflict with each other or with the data (F02, F09, F11). Acceptance should be re-confirmed after v1.1. |
| D3 | Deterministic Python, no runtime LLM | Removes §12 item 6. Simplifies injection risk, but F14–F15 still apply. |
| D4 | Audit sample: 10 postings, 5 per worker | PLAN.md §7.5 still says "size to be decided". For GitLab, 5 may be the *entire* candidate set (F12). |
| D5 | Seeded second run instead of waiting | §9 stands, with the gaps in F13. |
| D6 | Stripe in snapshot only | Fine. No change. |
| D7 | Filter v1.0 unchanged | Fine. No change. |

---

## 1. Counterexamples (blocking)

Each counterexample is either **observed** (a count from the files in this
directory) or **constructed** (reasoned scenario, labelled as such). My counts
come from ad hoc regexes written for this review, not from `engine.py`. They
show a plan defect, they are not scoring results.

### C1 — A wrong quote passes the quote check (observed)

**Plan text.** §7.3: a quote is valid if it "appears as a contiguous substring of
the cited raw file", and a note's `source` is a "file path".

**Counterexample.** The string `$135,000 - $200,000/year` appears in **65**
Palantir postings in `data/raw/02.json`, across **10** distinct locations and
**38** distinct titles. Suppose a claim says "Posting A pays $135,000 – $200,000" and
quotes that string, but Posting A's own text contains a different amount or none.
The quote is a substring of `02.json` (it is in 64 *other* postings), the file
hash matches the manifest, so **the §7.3 check passes a false claim**. The
same applies to the sentence "in-person work affords the opportunity…", which
appears in **298** of 304 postings.

**Why it matters.** This is the central evidence mechanic of Chapter 11. As
written it checks that the quote exists *somewhere in the file*, not that it
belongs to *this posting*.

**Correction.** Evidence references must be a record locator, not a file path:
`{file, record_id, field}` (for Palantir, the posting `id` plus one of
`descriptionPlain` / `lists[i]` / `additionalPlain`; for GitLab, the record `id`
plus field). The quote must be a substring of the **normalised text of that one
field of that one record**. Add the locator fields to notes (§8.2), claims
(§13.1) and verdicts. Add a test where the quote exists in another record and
the check must FAIL.

**How you can verify.** From the project root (read-only, writes nothing):

```
python3 -I -B -c "
import json,re,html
p=json.load(open('data/raw/02.json'))
def clean(t): return html.unescape(re.sub(r'<[^>]+>',' ',html.unescape(t or '')))
def full(x): return '\n'.join([x.get('descriptionPlain') or '', *[(i.get('text') or '')+' '+clean(i.get('content')) for i in x.get('lists',[])], x.get('additionalPlain') or ''])
q='\$135,000 - \$200,000/year'
print(sum(1 for x in p if q in full(x)),'postings contain it')
print(sum(1 for x in p if 'in-person' in full(x).lower()),'contain in-person')
"
```

Expected from my run: `65` and `298`. If your numbers differ, tell me — my claim is wrong.

### C2 — "New postings" can never be SUPPORTED (observed + logical)

**Plan text.** §7.2 row 2: SUPPORTED when the "id [is] absent from the frozen
snapshot **and** a timestamp is present in the response". §2 S3: candidates are
chosen **from the snapshot**. §6.1: "no list-page crawling".

**Counterexample.** Every candidate id comes from the snapshot, so every
candidate id is **present** in the snapshot. Condition 1 of "new" is false for
every candidate by construction. The dimension can only return CONTRADICTED
("not new") or INSUFFICIENT. A summary claim "this posting is new" can never be
supported, and the verification list in your assignment (new postings) is
effectively untested on real data.

A second problem sits next to it. §6.1 caps responses at **2 MB each**, but
`data/raw/02.json` is **5,931,064 bytes** for the Palantir list. Even if a list
fetch were added to discover new postings, the proposed cap would refuse the
Palantir list.

**Correction (choose one, owner's call).**
(a) Add one bounded list request per worker (+1 request each) with a larger
per-response cap for list endpoints (e.g. 8 MB), diffing ids against the
snapshot to find truly new ids, and verify those; **or**
(b) State plainly that "new relative to the snapshot" is **out of scope for the
real run**, report it as "I cannot tell", and exercise it **only** in the seeded
replay (labelled fake, §9).
Either way, change §6.1 to give list and detail responses separate caps.

**How you can verify.** `wc -c data/raw/*.json` shows 177,318 / 483,831 / 5,931,064
bytes. Then read §2 S3 and §7.2 row 2 and ask: can any candidate id be absent
from the snapshot it was taken from?

### C3 — The remote-status rule collides with boilerplate (observed)

**Plan text.** §7.2 row 4: CONTRADICTED when a field or sentence "says on-site
or hybrid while the claim says remote (or the reverse)"; the plan also predicts
GitLab remote status is "likely INSUFFICIENT".

**Counterexamples.**
- Palantir `workplaceType` counts in the snapshot: **hybrid 189, onsite 114,
  remote 1**. Yet **298 of 304** postings contain the sentence "…in-person work
  affords the opportunity for more creative outcomes. Therefore, we encourage
  employees to work from our offices…". All **189** hybrid postings contain it.
  A pattern-matching verifier that treats "in-person" as on-site evidence
  would mark hybrid roles as on-site, in every posting, using one corporate
  boilerplate sentence. Because that sentence appears in almost every posting,
  it does not distinguish anything.
- For GitLab, **223 of 252** snapshot records have a `location.name` beginning
  "Remote". The plan's prediction that remote status is "likely INSUFFICIENT"
  for GitLab is wrong for most of the set: there *is* structured evidence, just
  no description.

**Correction.** Define a closed claim vocabulary `{remote, hybrid, onsite}` and
make the **structured field authoritative** (`workplaceType`; GitLab location
prefix "Remote"). Description sentences count only if they match a short, explicit
list of patterns written *before* looking at results, and boilerplate sentences
that appear in more than, say, 50% of postings are excluded by rule. Say what
happens when a structured field and a sentence disagree (report both; verdict
INSUFFICIENT with the disagreement noted). Fix the GitLab sentence in §7.2.

**How you can verify.**
```
python3 -I -B -c "
import json,collections
p=json.load(open('data/raw/02.json')); g=json.load(open('data/raw/00.json'))['jobs']
print(collections.Counter(x.get('workplaceType') for x in p))
print(sum(1 for x in g if (x['location'].get('name') or '').lower().startswith('remote')),'of',len(g))
"
```
and `grep -c "in-person work affords" data/raw/02.json` (this counts matching
lines in a file that may be one line, so use the Python above for counts per posting).

### C4 — The allow-list check as described can be bypassed (observed behaviour of the standard library)

**Plan text.** §5.3: allow-list "exact `(scheme, host, path-template)` rows",
but the matching method is not specified.

**Counterexample.** A string-prefix test is the obvious implementation and it is
unsafe. I checked with `urllib.parse` (no network):

- `https://boards-api.greenhouse.io@evil.example/v1/boards/gitlab/jobs/1`
  → `startswith('https://boards-api.greenhouse.io')` is **True**, but
  `urlparse(...).hostname` is **`evil.example`**.
- `https://boards-api.greenhouse.io.evil.example/x` → hostname is
  `boards-api.greenhouse.io.evil.example`.

Redirects have the same problem: §5.3 forbids "redirects to a different host" but
a redirect to a *different path on the same host* (for example an account or apply
path) is not covered.

**Correction.** Specify the check: parse with `urllib.parse.urlsplit`; require
scheme `https`; `hostname` exactly equal to the row's host; no userinfo; port
absent or 443; **path matching a fully anchored regex** with the id validated
(`[0-9]+` for Greenhouse, UUID for Lever; I confirmed all 252 GitLab and 304
Palantir ids match those shapes); empty query and fragment. **Disable
redirects entirely** (treat any 3xx as a failed attempt, logged) rather than
re-checking them. Snapshot ids are untrusted too (§12), so the id regex is
part of the allow-list, not a convenience.

**How you can verify.**
```
python3 -I -B -c "
from urllib.parse import urlparse
u='https://boards-api.greenhouse.io@evil.example/v1/boards/gitlab/jobs/1'
print(urlparse(u).hostname, u.startswith('https://boards-api.greenhouse.io'))
"
```
Expected: `evil.example True`.

---

## 2. Further findings

Severity: **B** blocks approval (the four C items are all B), **H** should be fixed in
v1.1, **M** worth fixing, **L** documentation.

### F03 (B) — No step verifies the endpoints, which your decision D1 requires

**Problem.** D1 says to verify the endpoints before using them. PLAN.md only says
the endpoints are "proposed" (§5.3, §14 Q1). No step, budget line or test performs
or records that verification. A wrong endpoint can also silently turn into false
evidence: **constructed scenario** — if the board token is mistyped, every
detail request returns 404, and §7.2 row 1 would then mark all candidates
CONTRADICTED ("not live"). Nothing distinguishes "the posting closed" from "my URL is wrong".

**Correction.** Add a step **S0b — Endpoint verification**, between S0 and S1, with
its own small budget (suggest 1 request per worker, outside the 40) and a
two-part check:
1. *Documentation check* (owner, no network by the agent): the owner reads each
   provider's official public API documentation, and records the URL and what
   they saw in `reviews/endpoint-verification.md` before any request is made.
2. *Canary request*: one GET per worker for one id known to exist in the snapshot.
   Pass only if status 200, JSON content type, the returned `id` equals the
   requested id, and the fields the verifier needs are present. A failed canary
   is STOP-ENDPOINT.

Add a guard: a 404 counts as "not live" evidence **only if the canary passed in the
same run**; and if all requests for one worker return 404, report "endpoint
suspect", not "all postings closed". Note openly that 404 behaviour for a
genuinely closed posting is **not** proven by the canary (no known closed id
exists in this snapshot); say so in the report.

**How you can verify.** Search PLAN.md for any step or test that makes a request
before S4. You will find none. After v1.1, confirm the new step appears in §2, in
the edge list, and with its own T-number.

### F04 (H) — Shared memory is decorative: nothing in the output depends on it

**Problem.** §10 says the verifier "ignores notes and re-derives from raw
captures"; S7 reads only `verdicts.json`. So `notes.json` never influences the final
summary. If the memory design had the lost-update failure of §11, **the final
output would be unchanged**, and the failure would be invisible. Also, the two
workers fetch *different boards*, so their notes never conflict in meaning.
The version check is purely mechanical; "re-evaluate whether your note is still true"
(§8.3) has nothing to evaluate.

**Correction.** Give memory a job that matters and make losing it detectable:
- Notes act as the **capture index**: every raw capture must have a note with
  its hash, and S5/S6 fail if a capture exists with no note, or a note with no
  capture (a lost update then shows up as a missing note).
- Add at least one genuinely shared fact both workers must reconcile, for
  example a run-level `board_status` record, or a duplicate-title/company
  cross-reference, so a stale write has real content to re-judge.
- The S5 condition "version increased by exactly the number of accepted
  writes" relies on worker self-reports. Count accepted writes from the
  orchestrator side (e.g. capture files on disk), not from worker logs.

**How you can verify.** Read §10 and §8.3 and ask: if one note were dropped, would
any final output change? In v1.1, delete one note from a copy and confirm S5 fails.

### F05 (H) — Three stale retries can starve a worker and end the run

**Problem.** §5.2 gives 3 stale-write retries and §5.1 STOP-STALE ends the worker.
Each worker may write up to 7 dimensions × 12 postings = **84 notes** (under the
100 cap). With two workers writing steadily and an advisory lock that is not
first-in-first-out, a worker can lose four races in a row without anything being
wrong. **Constructed scenario**: the worker with the faster fetches wins every time, the
slower one burns its 3 retries and stops, so contention alone ends a run.

**Correction.** (a) Batch: one note per posting carrying all seven verdict
records, so ≤ 12 writes per worker; (b) raise the stale-retry bound (e.g. 10)
with small randomised back-off; (c) treat exhaustion as STOP-STALE only after the
worker has saved its pending note to a side file; (d) make the test adversarial
(F06).

**How you can verify.** In §5.1 and §5.2, count worst-case writes and compare to the bound of 3.

### F06 (H) — The premortem's trigger test is probabilistic

**Problem.** §11's prediction for the broken variant is "at least one lost update
within 200 forced rounds". A race either might not fire (test passes vacuously for the
broken code, or the prediction looks wrong for the wrong reason) or fires only sometimes
(flaky). The premortem also misses two failures: **(i)** advisory `flock` only protects
code that uses it, so any direct file open bypasses it; **(ii)** the budget counter
(F08) is itself unspecified shared state.

**Correction.** Make the trigger **deterministic**: put a test hook between
"check version" and "replace file" in the *broken* variant, and use a
`multiprocessing.Barrier` so the interleaving is forced every time. Keep the
correct variant free of any such hook. Add a "hog writer" test for F05. Add
premortem items (i) and (ii). Keep the rule that the premortem is committed before
the trigger test.

**How you can verify.** Run the trigger test 20 times in a row after implementation;
the broken variant must lose an update **20 out of 20**, the correct variant **0 out
of 20**.

### F07 (H) — Verifier and claim checker are not independent of each other

**Problem.** §13.2 says the checker reuses §7.3 and "the verifier's verdict … recomputed
from source bytes". Same normalisation, same patterns, same author. A mistake in a
sponsorship regex affects both and **agrees with itself**. The T10 test plants wrong
claims chosen by the implementer; it tests the checker against the author's own idea of
a wrong claim.

**Correction.** The claim checker should be a **deliberately dumber** program: only
"does this exact quote occur in this exact field of this exact record, and does its
text contain the dimension's keyword", with no reuse of the verifier's regexes. The
owner plants **one wrong claim blind** (the implementer does not know which). Keep the
planted control.

**How you can verify.** After v1.1, check that `claimcheck.py` imports nothing from
`verifier.py`. Plant your own wrong claim and see whether it is flagged.

### F08 (H) — Sponsorship and work-authorization verdicts will almost all be INSUFFICIENT, so those code paths are untested on real data (observed)

**Observed.** In the Palantir description fields the engine reads (`descriptionPlain`,
`lists`, `additionalPlain`), the word "sponsor" appears in **0 of 304** postings.
GitLab snapshot records have no description at all. Caveat: other fields such as
`opening`/`descriptionBodyPlain` were not searched separately, and the detail
endpoints may supply text the snapshot lacks.

**Consequences.** (1) The §13 plant rule "first candidate whose sponsorship verdict is
INSUFFICIENT" is satisfied by nearly every candidate, which is fine for planting a
wrong claim, but (2) there is **no real SUPPORTED or CONTRADICTED sponsorship case to
test the positive path**, so a verifier that always answers INSUFFICIENT would pass every
real-data check. (3) The one work-authorization-looking sentence I saw — "particularly
interested in applicants who have a current right to work in Singapore" — is a
*preference*, not a *requirement*. §7.2 row 5 does not say which claim it supports.

**Correction.** (a) Add **synthetic, clearly labelled fixtures** under `tests/fixtures/`
covering positive and negative cases for sponsorship, work authorization and pay;
the verifier must pass them. Real data tests abstention only. (b) Define a claim
vocabulary for work authorization (`required` / `preferred` / `none stated`) and what
quotes support each. (c) Report the abstention rate honestly in the final report.

**How you can verify.**
```
python3 -I -B -c "
import json,re
p=json.load(open('data/raw/02.json'))
print(sum(1 for x in p if re.search(r'sponsor',json.dumps(x),re.I)),'of',len(p))
"
```
Expected `0 of 304`, searching every field of every record, which is stricter than my first count.

### F09 (M) — Pay verification is underspecified (observed)

**Observed.** **229** Palantir postings contain a `$` figure, and **192** contain more than
one (for example "position is estimated to be $135,000 - $200,000/year. Total compensation
for…"). Pay also varies by location (65 postings share one range across 10 locations, while
others differ).

**Problem.** "Range quoted exactly" (§7.2 row 7) does not say *which* amount is base pay
versus total compensation, nor how location-dependent ranges tie to a posting's location.

**Correction.** Claims carry `{low, high, currency, period, kind}` with `kind ∈ {base,
total, other}` and a required quote of the sentence containing both numbers; verdict
CONTRADICTED only when a *base* range for the same location differs.

**How you can verify.** List the `$` contexts for a few postings with the earlier snippet; see
whether you can tell base from total in each.

### F10 (M) — Budget authority is convention, not control

**Problem.** §6.2 says only the owner may change budgets. But the agent runs with your
operating-system permissions: it *can* edit `budgets.json` and even `reviews/approval.md`.
The hash comparison catches a change only if the approval file is trustworthy.

**Correction.** State honestly that this is **tamper-evidence**, not prevention. Make the
approval record the **git commit hash** of `budgets.json` and `PLAN.md`; the orchestrator
requires the working file to equal that committed blob and `git status` to show it
unmodified; make both files read-only (`chmod 444`) during a run. The owner creates the
approval commit, not the agent.

**How you can verify.** After implementation, edit a copy of `budgets.json` by one
digit and confirm the run stops with STOP-APPROVAL.

### F11 (M) — Budget enforcement across two processes is unspecified (shared-memory problem in disguise)

**Problem.** §6.1 says "budget accounting is kept by the orchestrator", but workers are
separate processes making their own requests. A shared counter between processes
needs the same version-checking as the notes file, and the plan does not provide it. The
wall-clock budget has the same gap (who kills a hung worker?).

**Correction.** Avoid the shared counter entirely: the orchestrator gives each worker a
fixed, non-transferable allowance at start (20 requests, plus the canary), and the total
is the sum by construction. A single `fetch()` function decrements the local allowance
before every attempt (retries included). The orchestrator enforces wall-clock by
terminating a worker process at the deadline.

**How you can verify.** Ask where the 40-request total is counted at the moment two
workers each make their 20th request. After v1.1 there should be a precise answer.

### F12 (M) — The audit sample (10 postings) needs rules to mean anything

**Observed logic.** GitLab postings in this snapshot have no description, so `R3 = 0` and the
most a non-R1 title can score is R2 = 3 < 5. **Every GitLab keep must therefore be an R1
title (frontend / full-stack).** My rough regex finds **5 of 252** GitLab titles with such
words (before any seniority penalty, which may remove some), so GitLab has **at most about 5
candidates**. The authoritative count must come from step S2, not from me. Consequences:
the 12-candidate cap will not bind for GitLab, and "five GitLab postings audited" may be a
**complete census**, not a sample. Also, 10 postings × 7 dimensions is 70 verdicts,
mostly INSUFFICIENT (F08), so the audit mostly checks abstention.

**Correction.** Pre-register the selection method and seed in `reviews/` *before* the run;
select with `random.Random(seed)` stratified by worker; show you the **raw record** without
the verifier's verdict and have you write your own judgment first, then compare; report
agreement counts without quoting an error rate (a small, partly empty sample cannot
estimate one — `FILTER.md` makes the same point). If GitLab has fewer than 5 candidates,
audit all of them and say so.

**How you can verify.**
```
python3 -I -B -c "
import json,re
g=json.load(open('data/raw/00.json'))['jobs']
r=re.compile(r'(?<!\w)(?:front[- ]?end|full[- ]?stack)(?!\w)',re.I)
print([x['title'] for x in g if r.search(x['title'])])
"
```
I ran this snippet; it printed five titles: one "Fullstack Engineer (TypeScript)…", three
"Intermediate Fullstack Engineer…" (two with the same title) and one "Staff Fullstack
Engineer…". The "Staff" title would take R4 (−3) and fall to 2, so by my reading at most **4**
GitLab candidates exist. That is a reviewer's reading of the rules, to be confirmed by the S2 output.

### F13 (M) — The seeded replay has hidden internal steps

**Problem.** §9.2 says S9 "re-runs S6–S8 on the mutated copy". Those re-runs are not nodes in
§3, have no edge conditions and no tests, and they feed a verifier with **fabricated**
captures (for example a fake 404). The risk is leakage: a seeded verdict ending up in
a real-run report, or the replay being read as evidence about the real boards.

**Correction.** Model S9a–S9d as separate steps with their own edges and conditions. Add
T-tests that (a) no seeded artefact is referenced by any real-run report and
(b) every seeded report starts with a fixed banner. The seeded replay tests
how the **pipeline reacts** to changed inputs, never what changed in the world.

**How you can verify.** In v1.1's edge list, confirm S9 is a group of steps, not a box.

### F14 (M) — The injection tests could pass vacuously, and the report can be broken out of

**Problem.** (a) T20a asserts "zero outbound requests" for hostile text. If the code never
had a path from text to requests, the test passes whether or not the guard works. It
needs a **deliberately vulnerable control** (like the premortem's broken variant) that the
test must catch. (b) §12 puts quotes inside fenced code blocks. A quote containing a run of
three backticks closes the fence and the rest renders as ordinary report text. I found **0**
such strings in the Palantir data, but upstream text is not under our control.
(c) Hostile text is also re-read from `notes.json`, a second-order channel the plan
does not mention.

**Correction.** Mutation-test the guard with a vulnerable stub; render untrusted quotes
as JSON-escaped strings, or use a fence longer than the longest backtick run in the
quote; treat note contents as untrusted when read back.

**How you can verify.** After implementation, add ``` ``` ``` to a synthetic fixture and check the
rendered `.md`; and run the vulnerable stub and confirm T20a fails.

### F15 (M) — Quote normalisation is underspecified against the real file

**Observed.** `data/raw/02.json` contains **0** `\u` escapes, **8,651** literal curly quotes (’ “ ”)
and **7,043** `&nbsp;` entities. §7.3 normalises "both sides the same way" but the file is
JSON containing HTML. Order matters: parse JSON first, then HTML-unescape, then strip tags,
then collapse whitespace. Whether curly quotes are preserved or folded to straight ones, and
whether `\xa0` is treated as whitespace, change whether an otherwise correct quote matches.

**Correction.** Write the normalisation as one documented function with fixed order, preserve
characters otherwise, and test it with: a curly-quote quote, a `&nbsp;` quote and a
tag-split quote. Use the same function, imported from one module, in verifier and
claim checker only if F07's independence is handled otherwise (an alternative is two
simple implementations compared in a test).

**How you can verify.** `grep -c '&nbsp;' data/raw/02.json` (lines containing it) and the
Python counts above.

### F16 (M) — Missing run hygiene

**Problem.** Nothing stops a second run from reusing `evidence/run-<id>/` and
overwriting earlier evidence. Nothing says what happens to a partially written run
directory after STOP. The JS2 summary's `state_committed: false` suggests earlier
work distinguished committed from uncommitted state; PLAN.md does not define that notion.

**Correction.** Evidence directories are created with `exist_ok=False` and then made
append-only; a stopped run gets a `STOPPED` marker; the final report is only produced from
a run with a terminal marker (`COMPLETE` or `STOPPED`). Write a sentence on what "committed"
means for a run.

**How you can verify.** After implementation, start the same run id twice; the second
must refuse.

### F17 (L) — Document defects in PLAN.md v1.0

1. **Duplicate test IDs:** T11 and T12 appear as edge tests in §3.3 and again with different
   meanings in §9.3 and §15.
2. **§4 is an empty placeholder.**
3. **STOP-AMBIGUOUS** (§5.1) refers to a worker/verifier disagreement, but the verifier
   ignores worker notes (F04), so no such comparison exists.
4. **"Retries per URL 2" and "8 retry requests per worker"** (§6.1) are different caps.
   Say which binds.
5. **Premortem commit order (T19)** requires the implementer to commit to git, and commits need
   your permission.
6. **§7.5** still says the sample size is undecided (D4 decided it); **§14** open questions are
   now answered (D1–D7).
7. `written_at_real` does not say which clock or time zone; tests need an injectable clock.

**How you can verify.** Search PLAN.md for `T11`, `T12`, `§4`, `STOP-AMBIGUOUS`.

---

## 3. What I checked and found sound (so you know what was looked at)

- **Acyclic order (§3.2).** I rechecked the levels: every listed edge goes from a lower to a
  higher level. S10 depends on S8 (level 8) and S9 (level 7) and is level 9. No cycle.
- **Scoring reuse.** `engine.py` is only imported, never modified. `test_engine.py`'s
  `test_snapshot` ties 1,332 to 252 + 776 + 304, which matches the files.
- **The numbers I quoted from my own earlier PLAN.md** (1,332 split, 0 descriptions for
  GitLab/Stripe, 304 with descriptions for Palantir, empty directories) match the files again.
- **The allow-list idea** (exact patterns rather than company names) is right, subject to C4.

## 4. What I did not check

- That the two proposed endpoints exist and behave as assumed (F03). **No network was used.**
- The behaviour of `fcntl.flock` under your exact macOS configuration, or on a synced
  folder such as iCloud Drive, where advisory locks may behave differently. Keep the project
  on a local disk.
- Whether `engine.py` produces the counts expected from `FILTER.md`. It was not executed.
- Other Palantir fields (`opening`, `descriptionBodyPlain`) for sponsorship wording.
- Anything about how the course's rubric grades Chapters 10–12.

## 5. Suggested order for v1.1 (for the owner to decide)

1. Fix C1 (record locators), C2 (decide a or b), C3 (remote vocabulary), C4 (allow-list spec), F03 (endpoint step).
2. Fix F04–F08 (memory purpose, starvation, deterministic trigger, independent checker, fixtures).
3. Fold in F09–F17.
4. Re-confirm budgets (D2) after C2 and F03 change the request counts.
5. You, not the agent, commit the v1.1 approval.

## 6. Reviewer sign-off

Reviewed by: Claude (`claude-sonnet-5-5`), 2026-12-03, not independent of the PLAN.md drafter.
Project owner decision on this review: `____` (to be written by the owner)
