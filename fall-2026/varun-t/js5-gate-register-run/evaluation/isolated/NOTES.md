# Notes on screen.py

Run the tests with `python3 -B dev_test.py`. It also screens all 40 dev records: 2 KEEP (D17, D18),
3 DEFER (D12, D15, D25) and 35 SKIP. The dev records have no expected answers, so these results were
checked by reading them against POLICY.md, not against a key.

## Decisions for the owner

These readings change results in the dev set.

1. **What "names frontend or full-stack work" means (`NOT_TARGET`).** I took it literally. The title, or a
   mandatory sentence about experience or skills, must contain frontend/front-end or full-stack.
   "Familiarity with ... front-end frameworks" in a list of tools does not count, and neither does React alone.
   - If any frontend wording in a "Require" section counted, D24 and D28 would become KEEP and D26 DEFER.
   - If React in a "Require" section counted, D19 would become DEFER.
2. **Clearance under "What We Value" (D21, D23, D24, D28).** The policy makes only "Require" wording mandatory,
   and these lines do not say "beneficial". They are recorded as `unclear`. No policy rule covers `unclear`,
   so it adds no reason. All four are SKIP for `NOT_TARGET` anyway. If decision 1 is loosened, D24 and D28
   become KEEP with an `unclear` clearance.

## Other ambiguities and how each was resolved

- **Require section:** headings containing require, qualification, must have or need count. Preferred, nice to
  have and bonus headings do not. "Must" or "required" in a sentence also counts anywhere.
- **"Active Top Secret with eligibility to obtain SCI" (D22):** existing clearance required. Only "or" offers an
  alternative to holding one.
- **"No clearance required":** recorded as `beneficial only`, the closest of the five values that never rejects.
- **Stated minimum:** "2-5 years" is 2 and "3+" is 3, so neither is above 3. "More than 3 years" is above 3.
  "5 years, or 3 with a Master's" is 3. With several separate minimums, any one above 3 fires the rule.
- **Seniority words:** "Sr." is read as senior. "Lead" must be a whole word, so "Leadership" does not match.
- **"Authorized to work without sponsorship":** fires both `SPONSORSHIP_REFUSED` and `AUTHORIZATION`.
- **Citizen, US person or permanent resident required:** fires `AUTHORIZATION`, because someone who needs future
  sponsorship is taken to be none of these. It does not fire if a work visa is accepted as an alternative.
  Required work rights in another country also fire it.
- **Hedged sponsorship** ("cannot guarantee", "not for every role"): `unknown`. If a posting both offers and
  refuses, the refusal wins.
- **404 plus absence from an incomplete list:** `ONE_SIGNAL`, because `DEAD` needs a complete list. 410 is
  treated like 404. Other error statuses are not a sign.
- **Locations:** one US location is enough to avoid `LOCATION`. "Remote" alone, or a foreign place listed with an
  unrecognised one, is `LOCATION_UNKNOWN`. Worldwide and North America include the US.
- **One reason per code:** if both halves of `NOT_TARGET` apply, they share one entry and its note gives both.
- **Persona:** only `experience_years` is read from the persona. The other persona facts are built into the rules,
  as they are in the policy.
- **Single pay figures** ("$150,000 per year") are quoted as stated pay when no range is found.

## Known weaknesses

- `screen.py` is 272 lines, over the target of about 230. Place names take roughly 30 of them, and I kept the
  phrasing checks instead of cutting further.
- The place list is finite. An unlisted city with no country or state is `LOCATION_UNKNOWN`, but an unlisted
  foreign city with a code that is also a US state ("Leipzig, DE") is read as US. "Ontario, CA" is read as
  Canada, and "Cambridge" alone as the UK.
- Only the location field is used. A place mentioned only in the title or description is ignored.
- The language rules are patterns, so unusual wording can be missed or misread. Sentences that mix several
  requirements are the most likely to go wrong.
- If pay appears in several sentences, only the first is reported.
- JS3 matches "react" as a verb (its code must not change), which can add one point to a score.
