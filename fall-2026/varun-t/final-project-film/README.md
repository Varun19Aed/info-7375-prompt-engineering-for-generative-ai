# API Contract Detective — Final Project Pitch Film

**Student:** Varun Tadimeti  
**Course:** INFO 7375  
**Assignment:** Final Project Pitch Film  
**Runtime:** 3:43.6 (223.625 s)  
**Film:** [`api-contract-detective-pitch.mp4`](api-contract-detective-pitch.mp4) — 3840×2160, H.264, 24 fps, AAC stereo 48 kHz 192 kb/s  
**Audio:** −16.0 LUFS integrated, −1.78 dBTP true peak (normalised after export; see `LOUDNESS.md`)  
**SHA-256:** `7d6e2173e674d613ce4dc5a0d60f63071e2646065d3bb9f6aed0b0ee5ce3e6c5`

## What the film pitches

**API Contract Detective: Can AI catch frontend–backend mismatches without inventing bugs?**
A *proposed* Python-based, AI-assisted workflow that compares React code with an OpenAPI
specification and reports response fields the code expects that the documented contract does not
define. Findings are mismatches with the **documented contract**, not proof of backend bugs, and each
is labelled **verified**, **rejected** or **unverified**; deterministic checks confirm or reject only
what they can.

**Status: proposal only.** The analyzer has not been built or tested. Every page, field name, finding
and report in the film is synthetic and tagged `CONSTRUCTED — PROPOSED` on screen. The film shows no
implementation progress, test results, metrics, users or model outputs.

## The seven questions

| Question | Beat |
|---|---|
| What is it? | B00, B01 |
| Why would anyone care, and what are the real alternatives? | B03, B04 (manual review, generated TypeScript types, Pact, Spectral) |
| Who is it for, and what happens in their first 60 seconds? | B05 |
| What skills does it show, and what evidence is planned? | B02, B06 |
| What is in, out, and first? | B07, B08 (first milestone: one synthetic example, one known mismatch, a reproducible machine-readable report) |
| What could sink it, and the mitigation? | B09 |
| Why this project? (existing React/TypeScript/Express/REST skills vs. new AI verification skills) | B10 |

Full narration: `beat_sheet.json` (`narration_text` per beat). Shot list: `SHOTLIST.md`.

## How it was made

- Toolkit: brutalist.art `show-tell` skill (free, local), git `519fcbb`; no source edited — `./setup --install`'s npm step only synced `runtime/remotion/package-lock.json`.
- Narration: Kokoro-82M, voice `am_michael` (a free preset voice reading the student's first-person script).
- Visuals: 12 Manim drawings (`scene_body.py`, assembled into `scenes.py`) and two Remotion bookends.
- Cost: $0.00. No API keys, no paid generation, nothing uploaded or published.
- Course overrides of instructor-specific toolkit defaults (no instructor persona, handle, outro or
  credit; no Your Turn beat) and the toolkit checks that fail because of them: `CONFLICTS.md`.

## Reproduce

From this folder, with the toolkit at `/Users/bapi/Desktop/assignment_two/brutalist.art`
(`A` below) and its dependencies installed (`$A/setup --install`):

```bash
A=/Users/bapi/Desktop/assignment_two/brutalist.art
python3 make_sheet.py                                   # beat_sheet.json from the script
python3 $A/runtime/scripts/generate_audio_kokoro.py .   # Kokoro am_michael narration
python3 finish_audio.py                                 # 0.8 s lead on BIDEA, 1.0 s tail on BOUT, measure
python3 build_scenes.py                                 # self-contained scenes.py
$A/art run . --height 2160                              # review cut + gates A, W, B, V
$A/art final . --height 2160 --out ./exports/landscape  # GATE T + clean master
./normalize_audio.sh                                    # audio → ≈ −16 LUFS / ≤ −1.5 dBTP; video stream-copied
```

Kokoro output may differ slightly between machines, which changes the measured durations; the
scenes pace themselves from `beat_sheet.json`, so regenerate in the order above.

## Files

| File | Purpose |
|---|---|
| `api-contract-detective-pitch.mp4` | The final film (toolkit master with loudness-normalised audio) |
| `normalize_audio.sh`, `LOUDNESS.md` | The normalisation step and its before/after verification |
| `PROJECT-BRIEF.md` | The project proposal the film is based on |
| `make_sheet.py`, `beat_sheet.json` | Narration and beat plan (sheet carries measured durations and build stamps) |
| `finish_audio.py`, `mp3/timings.json` | Bookend padding and the measured audio clock |
| `scene_body.py`, `build_scenes.py`, `scenes.py` | Manim drawings (source, assembler, generated self-contained file) |
| `FACTCHECK.md`, `SOURCES.md` | Claim-by-claim verification against official docs |
| `SHOTLIST.md`, `PROMPTS.md` | Shot list; statement that no generation prompts were used |
| `CONFLICTS.md` | Course overrides and failing toolkit checks, as they ran |
| `BUILD-PROMPT.md`, `FRICTIONAL.md` | How the film was built; friction log |
| `TYPECHECK.md`, `_qc/`, `qc-sheet.png`, `layout_audit.*` | Gate reports from the final build |
| `run-review.log`, `run-final.log`, `bookend-check.log` | Raw logs of the final review, final and bookend runs |
| `exports/landscape/*.verified.json` | The toolkit's export receipt — for the **original, un-normalised** master (`818fdba8…`) only, not the final file |
| `STATUS.md`, `ToDo.md`, `todo.json`, `build-state.json` | Toolkit-generated build ledgers (in the folder only; left out of the submission ZIP) |
