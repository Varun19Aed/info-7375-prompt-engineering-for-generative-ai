# CONFLICTS — course requirements vs. brutalist.art toolkit defaults

The INFO 7375 assignment overrides instructor-specific toolkit defaults. Each override below is
deliberate. No toolkit file, quality gate or checker was modified to make this film pass; where a
toolkit check fails because of an override, the failure is recorded here as it actually ran.

Toolkit: `/Users/bapi/Desktop/assignment_two/brutalist.art` (git `519fcbb`; no source edited — `./setup --install`'s npm step only synced `runtime/remotion/package-lock.json` with the two dependencies `package.json` already declares). No toolkit source, skill, scene, gate or checker was edited.

## 1. Overrides of show-tell / house defaults

| # | Toolkit default | Where it is set | What this film does | Why |
|---|---|---|---|---|
| 1 | BIDEA opens "Hallo. This is Liam, in for Bear." (IN-FOR-BEAR LAW) | `skills/make/show-tell/SKILL.md` (BIDEA, law 6); `HOW-TO.md` §2 | Student first-person intro: "Hi, I'm Varun, and this is my final project pitch…" | Course: no instructor persona or credit |
| 2 | Voice `am_onyx`, persona "Liam (in for Bear)", channel `claude-liam` | SKILL law 6; example `make_sheet.py` | Kokoro `am_michael`; persona "Varun T (student)"; channel `student-info7375` | Course: narrate as the student; student chose `am_michael`. Kokoro cannot clone a voice, so this is a free preset voice reading the student's first-person script |
| 3 | Outro `ClaudeTitleOutro`: on-screen handle `@NikBearBrown` + Claude mascot; spoken "<title>. At Nik Bear Brown." | `runtime/remotion/src/scenes/ClaudeTitleOutro.tsx:19` (`const HANDLE = '@NikBearBrown'`, no prop); `OUTRO-LOCK.md` | Manim student end card `BOUT_EndCard`: "API Contract Detective", "INFO 7375 · Varun T"; spoken "That's my pitch: API Contract Detective. Thanks for watching." + 1.0 s silent tail | Course: no instructor handle, branded outro or spoken credit. The component cannot be re-labelled without editing the shared toolkit, which this film does not do |
| 4 | `ClaudeDefinitions` folder label defaults to `@NikBearBrown` | `ClaudeDefinitions.tsx:48` | `folderLabel: "INFO 7375"` | Course: no instructor handle |
| 5 | Your Turn beat (`ClaudeComposerAsk`, a Claude.ai composer mock-up) | Show-tell spine | Omitted; declared `bookend_exempt: ["cold-open","bvdt","bhtf"]` | Student instruction #7; also avoids a mocked Claude interface |
| 6 | PROFESSOR BEAR LAW: any person on screen is a Professor Bear portrait | `CLAUDE.md` rule 9 | No person appears. The "reader" is drawn as a workstation prop | Course: no instructor likeness |
| 7 | Labels: 1–3 words, at most 2–3 per beat | SKILL law 2 | Every body beat also carries `CONSTRUCTED — PROPOSED`; B10 carries four labels (React, TypeScript, Express, learning) | Assignment requires mock-ups to be labelled; B10's skill names come from PROJECT-BRIEF.md §7 |
| 8 | Workflow step 7: "Send Bear the master"; `art post` staging | SKILL workflow §7; `skills/make/post` | Not done. The master stays in this folder; nothing is staged, uploaded or published | Course: no public upload |
| 9 | Films build into `<book>/youtube/<slug>/` | `CLAUDE.md` rule 3 | Built in the student's submission folder `fall-2026/varun-t/final-project-film/` of the course repo | That is the assignment's required location; the course repo is the "book" |
| 10 | Tags / metadata name the instructor | example `make_sheet.py` | Tags: INFO 7375, OpenAPI, React, AI verification, final project pitch | Course: no instructor branding |

## 2. Toolkit checks that fail or warn because of these overrides

Results are copied from the actual runs (`run-review.log`, `run-final.log`, `bookend-check.log`).

| Check | How it runs | Result on the final build | Caused by |
|---|---|---|---|
| `runtime/scripts/bookend_check.py` | Manual (not wired into `art run` / `art final`) | **BLOCKED, exit 2** — `OUTRO handle is empty — must be '@NikBearBrown'`; `OUTRO title is missing or is the sentinel placeholder` (it reads `ClaudeTitleOutro` props, which this film does not use) | Override 3 (student end card). Left failing on purpose; not suppressed |
| `compile.py` skin lint | Automatic, advisory | `BIDEA: palette=claude but the cold open is 'BrutalistHesitantWriter' — COLD OPEN LAW wants ClaudeComposerAsk` | Show-tell's own spine (the same warning appears on the toolkit's show-tell example films) |
| `compile.py` skin lint | Automatic, advisory | `BOUT: palette=claude but the outro is 'un-annotated' — OUTRO LAW wants ClaudeTitleOutro` | Override 3 |
| `./setup` (readiness table) | Setup | Exit 1 at its "ElevenLabs reference found" guard before the readiness table prints; the hits are 10 files inside the toolkit's own `youtube/brutalist/` example folders | Toolkit issue, unrelated to this film. Dependencies were verified by hand instead (see FRICTIONAL.md) |

## 3. Gate results on the final build (none modified or bypassed)

| Gate | Result |
|---|---|
| F — paperwork (FACTCHECK, SHOTLIST, PROMPTS) | present |
| L — beat-mix lint | pass |
| A — static pre-flight (12 Manim scenes) | 12 clean · 0 warn · 0 error |
| W — WCAG / margins / overlap | pass, all scenes |
| B — layout audit (strict) | pass, all scenes slotted |
| V — frame-level visual QC | 28 frames · 0 BLOCKER · 0 MAJOR |
| T — type lock (`art final`) | **PASS** (failed twice first; fixed in the scenes and sheet, never in the checker — see FRICTIONAL.md) |
| Export receipt | `exports/landscape/api-contract-detective-pitch.verified.json`, status `ready`, sha256 `818fdba8…` = the **original** toolkit master. The submitted file was afterwards audio-normalised (`7d6e2173…`); the receipt does not cover it. Its own checks are in `LOUDNESS.md` |

Earlier failing reports are kept locally in `_superseded/pass1…pass3/` (git-ignored).
