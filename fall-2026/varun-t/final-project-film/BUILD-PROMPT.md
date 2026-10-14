# BUILD-PROMPT — api-contract-detective-pitch

*How this film was actually built: the instructions given to Claude Code, in order, and the build
sequence that resulted. Run from this folder. Never publishes — output stays here.*

---

## 1. The instructions (summarised from the student's three messages, 2026-10-13)

**Message 1 — plan only.** Build the INFO 7375 Final Project Pitch Film with the brutalist.art
checkout. Read README.md, HOW-TO.md, `skills/make/show-tell/SKILL.md` and the runtime instructions.
Project: *API Contract Detective — Can AI Catch Frontend–Backend Mismatches Without Inventing Bugs?*
(proposed, not built or tested). 2–4 minutes, aim ~3. Answer the seven pitch questions. The course
overrides instructor-specific toolkit defaults: no instructor name, persona, credit line, branded
outro or "Liam in for Bear" narration; narrate as the student with the free local pipeline; document
conflicts instead of inserting branding. Simple moving illustrations, minimal text, every mock-up
labelled CONSTRUCTED — PROPOSED. No fabricated progress, results, metrics, users or Claude outputs;
synthetic data only; no paid generation, API keys or public upload. Produce narration, visual plan,
file list and build commands; do not render.

**Message 2 — revisions.** First milestone = one synthetic React/OpenAPI example with one known
mismatch and a reproducible report. Findings are mismatches with the documented OpenAPI contract, not
proof of backend bugs. Do not promise deterministic checks can verify every finding; distinguish
verified / rejected / unverified. Use the existing `fall-2026/varun-t/final-project-film/` folder.
Student intro and ending, no instructor branding. Kokoro `am_michael`. No Your Turn beat. Verify the
generated-types, Pact and spec-linter claims against official docs. Record conflicts and failed
checks accurately; never modify or suppress gates to pass. Do not install or render yet.

**Message 3 — build.** Install and verify dependencies; create narration, sheet, scenes and
paperwork; generate and measure narration (film 2–4 min); inspect low-res previews first; run the
review and final renders and fix rendering issues rather than accept placeholders; preserve gate
results including bookend failures; review the master; copy it to the top of this folder; complete
README, BUILD-PROMPT, SOURCES and FRICTIONAL from the actual work; add a `.gitignore`. Do not commit,
push, zip or publish.

**Message 4 — loudness.** Normalise the 4K master's audio to about −16 LUFS with a −1.5 dBTP
true-peak ceiling, without changing narration, scenes or duration. Keep the original as a backup;
verify duration, resolution, levels and SHA-256; update the export docs; do not claim the earlier
receipt covers the changed file. Do not commit or push.

## 2. Build sequence that was run

```bash
A=/Users/bapi/Desktop/assignment_two/brutalist.art

# 0. Dependencies (setup exits at its ElevenLabs guard; deps then verified by hand — FRICTIONAL.md #1)
$A/setup --install
python3 -c "import manim, kokoro_onnx"; python3 $A/runtime/scripts/setup_smoke_kokoro.py

# 1. Sheet + audio clock
python3 make_sheet.py
python3 $A/runtime/scripts/generate_audio_kokoro.py . --dry-run
python3 $A/runtime/scripts/generate_audio_kokoro.py .
python3 finish_audio.py                 # pads BIDEA/BOUT, writes actual_duration_s + timings.json
#    pronunciation check: faster-whisper transcripts of every beat (FRICTIONAL.md #4)

# 2. Scenes + previews
python3 build_scenes.py
manim -ql -s --media_dir <scratch> scenes.py <Class>          # last-frame stills → contact sheet
npx remotion still … ClaudeDefinitions / BrutalistHesitantWriter  (from $A/runtime/remotion)

# 3. Pre-audit (Gate A in an isolated folder holding only scenes.py; Gates B and W here)
python3 $A/runtime/qc/static_scene_check.py scenes.py --class <Class> --quiet
python3 $A/runtime/qc/manim_layout_audit.py scenes.py --class <Class> --curve-strict
python3 $A/runtime/qc/wcag_margin_check.py scenes.py --class <Class> --quiet

# 4. Review + final (four passes in total; see FRICTIONAL.md #6–#8)
$A/art run . --height 2160
$A/art final . --height 2160 --out ./exports/landscape
python3 $A/runtime/scripts/bookend_check.py .   # expected FAIL, logged in bookend-check.log
cp exports/landscape/api-contract-detective-pitch.mp4 .

# 5. Audio normalisation requested after review (video stream-copied; LOUDNESS.md)
cp -p api-contract-detective-pitch.mp4 backup/api-contract-detective-pitch.original-unnormalized.mp4
./normalize_audio.sh
```

The shell variable `A` points at the toolkit checkout. No source file in it was edited; the only change there is `runtime/remotion/package-lock.json`, re-synced by setup's `npm install`.
