# SHOTLIST — API Contract Detective (pitch film)

Show-tell: one drawing per beat, minimal labels, the narration explains. Every body beat (B00–B10)
carries the `CONSTRUCTED — PROPOSED` tag top-left. All pages, field names and reports are synthetic.
No `ShowTellCard` is used (no beat passed the card test: none is a real interface, real data or a
single word), so the "why a card" column is empty by design.

| Beat | Lane / component | Question answered | On screen (motion) | Labels | Why a card |
|---|---|---|---|---|---|
| BIDEA | Remotion `BrutalistHesitantWriter` | intro | types "Can AI find bugs between my React app and its API?", replaces `find bugs` with `flag real contract mismatches` | — | — |
| BDEFS | Remotion `ClaudeDefinitions` | terms | three terms land one by one; folder label `INFO 7375` | OpenAPI spec · response field · false positive | — |
| B00 | Manim `B00_TwoPages` | Q1 what it is | React page and OpenAPI page drop in; a cable draws between them; a terracotta dot lands on it | React · OpenAPI contract | — |
| B01 | Manim `B01_Gap` | Q1 example | one line on each page gets a dot; the cable splits and both ends light | fullName · full_name | — |
| B02 | Manim `B02_Outcomes` | Q4 verification | three finding cards ride through a scanner frame to three outcomes: check, bin, shelf | verified · rejected · unverified | — |
| B03 | Manim `B03_Drift` | Q2 why care | pages drift apart, cable goes slack; a small screen shows a blank slot; a magnifier crawls across | blank | — |
| B04 | Manim `B04_Alternatives` (prop: tool-block ×3) | Q2 alternatives | magnifier (manual review), then three tool blocks land and dock their cartridge | generated types · Pact · Spectral | — |
| B05 | Manim `B05_FirstMinute` (prop: agent-workstation) | Q3 reader, first 60 s | workstation (no person); hero `1 min`; the tool block slides out (run); a report with three marked rows drops in | 1 min · report | — |
| B06 | Manim `B06_Bench` (prop: experiment-bench) | Q4 skills, planned evidence | bench; three synthetic pairs; two get a planted dot; an empty log page appears | synthetic · log | — |
| B07 | Manim `B07_Scope` (prop: permission-gate) | Q5 in/out | the page pair passes the raised gate; two crates appear outside; the barrier lowers | in · out | — |
| B08 | Manim `B08_Milestone` | Q5 first milestone | ONE pair (one known mismatch) → cable → report with two pins → an identical report beside it | 1 example · report | — |
| B09 | Manim `B09_Risk` | Q6 risk + mitigation | a dot marks the wrong line, a link draws to a dashed (unconfirmed) finding; it is rejected into the bin; a second one waits on the unverified shelf; a synthetic pair appears | rejected · unverified | — |
| B10 | Manim `B10_Shelves` | Q7 why this project | existing-skill blocks drop onto one shelf; pin, scanner frame and log land on the learning shelf | React · TypeScript · Express · learning | — |
| BOUT | Manim `BOUT_EndCard` | close | title, a rule line, the course line | API Contract Detective · INFO 7375 · Varun T | — |

Label counts above the show-tell limit (2–3 per beat): B10 has four, and every body beat adds the
required provenance tag. Both are recorded in CONFLICTS.md.
