# Frozen agent decisions against the owner's labels

Frozen file SHA-256: `ccffbfa66fe6bcb9de0ede62e59d7ebb9222547b38e384487183852840baf088`

| Agent | Owner KEEP | Owner SKIP | Total |
|---|---|---|---|
| KEEP | 3 | 0 | 3 |
| DEFER | 0 | 2 | 2 |
| SKIP | 2 | 7 | 9 |

- Agent skip rate: 9 of 14 = 64.29% (needs at least 50%: met). Deferrals are not counted as skips.
- Same decision on both sides: 10 of 14 = 71.43%. Every deferral counts as not the same.
- Owner SKIP on the shortlist (blocks release): none

| Ref | Agent | Agent reasons | Owner | Same |
|---|---|---|---|---|
| P01 | DEFER | LOCATION_UNKNOWN | SKIP | **no** |
| P02 | SKIP | CLEARANCE_HELD, NOT_TARGET | SKIP | yes |
| P03 | SKIP | SENIORITY | KEEP | **no** |
| P04 | SKIP | LOCATION, INTERNSHIP, NOT_TARGET | SKIP | yes |
| P05 | SKIP | LOCATION | SKIP | yes |
| P06 | SKIP | NOT_TARGET | SKIP | yes |
| P07 | KEEP | none | KEEP | yes |
| P08 | SKIP | LOCATION, DEAD | SKIP | yes |
| P09 | KEEP | none | KEEP | yes |
| P10 | DEFER | CLEARANCE_ELIGIBILITY | SKIP | **no** |
| P11 | SKIP | LOCATION, NOT_TARGET | SKIP | yes |
| P12 | SKIP | LOCATION, DEAD | KEEP | **no** |
| P13 | SKIP | LOCATION, NOT_TARGET, CLEARANCE_ELIGIBILITY | SKIP | yes |
| P14 | KEEP | none | KEEP | yes |
