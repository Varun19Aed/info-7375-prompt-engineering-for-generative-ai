# Friction Log

**Student:** Varun Tadimeti  
**Course:** INFO 7375  
**Assignment:** Final Project Pitch Film  
**Project:** API Contract Detective

This records the friction met while building the pitch film on 2026-10-13, and what was done about
each point. The build was carried out in a Claude Code session working from my instructions (plan →
revised plan → build). Every item below happened in that session; logs are in this folder and earlier
failing passes are kept locally in `_superseded/`.

## 1. Setup stops before its readiness table

**Friction:** `./setup --install` installed the Python dependencies (Manim 0.20.1, faster-whisper and
others), Remotion's node packages, fonts and the Kokoro model (≈310 MB + 27 MB), then exited 1 at its
"ElevenLabs reference found" guard. The 10 flagged files are the toolkit's own example films under
`youtube/brutalist/`. The live readiness table never printed. npm also reported 7 audit
vulnerabilities (2 moderate, 5 high) in Remotion's dependency tree, and its install re-synced
`runtime/remotion/package-lock.json`.

**Response:** The shared toolkit was not edited to get past the guard. The same checks were run by
hand: Python imports (manim, kokoro_onnx, numpy, PIL, scipy), `ffmpeg`/`ffprobe` 9.0.2, the toolkit's
`setup_smoke_kokoro.py` (Kokoro synthesis OK, mean volume −21.8 dB), the Remotion CLI, and LaTeX.
The npm audit warnings were left alone (not changed by this project).

**Lesson:** As in Week 1, a setup warning can describe the repository's example files, not the
pipeline being used. Verifying each dependency directly was faster than working around the script.

## 2. Instructor branding is built into the toolkit's bookends

**Friction:** The show-tell skill defaults to the "Liam, in for Bear" persona, and its outro component
`ClaudeTitleOutro` hard-codes the `@NikBearBrown` handle with no way to turn it off.
`bookend_check.py` requires that component.

**Response:** I replaced it with a student end card drawn in Manim, used `am_michael`, and set the terms
card's folder label to `INFO 7375`. The bookend check was run anyway; it fails (`bookend-check.log`),
and the failure is recorded in `CONFLICTS.md` rather than hidden.

**Lesson:** "Free and local" isn't the same as "neutral". Course requirements had to be applied
deliberately, one default at a time.

## 3. The toolkit does not apply the bookend silences or carry audio paths

**Friction:** The skill asks for 0.8 s of lead silence on the opening beat and a 1.0 s tail on the
outro, but no toolkit script applies either. Re-running `make_sheet.py` also drops the `audio_file`
and measured durations that `art run` needs.

**Response:** `finish_audio.py` pads the two beats (keeping the unpadded takes), restores
`audio_file`, re-measures every beat with ffprobe, and is safe to run repeatedly (it gave 222.05 s
twice in a row on the first audio).

**Lesson:** Audio-first only works if the measured clock is rewritten every time the script changes.

## 4. Pronunciation checks needed two attempts and two rewrites

**Friction:** faster-whisper's own audio decoder failed with the installed `av` 19
(`open() got an unexpected keyword argument 'metadata_errors'`). Once transcription worked, three
spots were ambiguous: "Pact" was heard as "Pack" and, in the full film, "React"; "Out of scope" was
heard as "Our scope" / "Of scope"; "cited" was heard as "sighted".

**Response:** Audio was decoded with ffmpeg and passed to Whisper as an array. Variants were
synthesised and transcribed. B04 now says "Contract testing with Pact catches it…" (heard as "PACT" by
`small.en`, "packed" by `base.en`, with the on-screen label `Pact` alongside), and B07 says
"Not in scope". "Cited" was left as it is (a homophone that context makes clear). Only B04 and B07 were
re-voiced (`--only B04 B07`). The film went from 222.05 s to 223.37 s of audio.

**Lesson:** Transcribing my own narration caught claims that read correctly on paper but could be
misheard.

## 5. First previews showed layout problems

**Friction:** The low-resolution stills showed the `CONSTRUCTED — PROPOSED` tag running off the left
edge, "unverified" labels touching their shelves (B02, B09), crowded skill labels in B10, and the
end-card dot sitting on the title.

**Response:** Positions were fixed in `scene_body.py` and the stills re-rendered and checked before any
4K render. Gate A (isolated), B and W then passed on all 12 scenes.

**Lesson:** Looking at frames before the 4K render was cheap compared with a full render cycle.

## 6. GATE T blocked the first final: 40 px is not 41 px

**Friction:** The first `art final` failed GATE T on five beats (BDEFS, B00, B01, B03, B09):
"smallest text run 40px < floor 41px". My first guess, the tag's font size and the terms card's
`INFO 7375` label, was wrong: after changing both, the same five beats failed again.

**Response:** I reproduced the measurement with the gate's own functions on the clips' midpoint
frames. The 40 px "text runs" were the shortest handwriting scribble on each large page, and the
lone lowercase "w" in "what" in the terms card. The fix went into my scene and sheet: scribble
amplitude 0.07 → 0.085, and the definition reworded to "the documented contract for each endpoint's
responses". The tag stayed at 38, and the `INFO 7375` label was restored after a 4K test showed it
passes. The checker was not changed. GATE T then passed.

**Lesson:** When a gate fails, measure what it actually measured before changing anything.

## 7. Four render passes

**Friction:** Each fix meant moving stale clips and the Manim cache aside (`art run` only renders
missing clips) and running review and final again.

**Response:** Pass 1: review clean, final blocked by GATE T. Pass 2: review clean, final still
blocked. Pass 3: review clean, GATE T PASS, master 222.3 s. Pass 4, after the B04/B07 re-voice:
review clean, GATE T PASS, master 223.6 s (its audio was later normalised, #9; that normalised file is the submitted film). Each pass's reports are in
`_superseded/pass1…pass3/`.

**Lesson:** Small, verified changes and keeping every superseded report made it clear which change
fixed which failure.

## 8. Known weaknesses left in the film

- The hesitant-writer correction ("find bugs" → "flag real contract mismatches") lands before the
  narration reaches "the better question".
- B04 opens on a nearly empty stage (tag only) for about 3 s until the magnifier appears.
- `am_michael` is a preset Kokoro voice, not my voice; the narration is my first-person script.
- Remotion bookend clips run 0.03 s longer than their audio, and Manim clips up to 0.04 s shorter
  (frame rounding). No beat was centre-cut by more than that.

## 9. Loudness normalisation after review (added after the build)

**Friction:** The toolkit master measured −23.9 LUFS, quiet for online viewing. I asked for about
−16 LUFS with a −1.5 dBTP ceiling, without changing narration, scenes or duration. A plain gain of
+7.9 dB would have pushed the true peak to about +4 dBTP.

**Response:** `normalize_audio.sh` applies a fixed +8.2 dB gain and an oversampled true-peak limiter,
stream-copying the video. The first build delayed the audio by 1.00 ms (the limiter's look-ahead,
found by cross-correlating against the original). It was rebuilt with latency compensation. Result:
−16.03 LUFS, −1.78 dBTP, same 223.625 s duration, bit-identical video, 0-sample offset. The
original master is kept in `backup/`. The toolkit's export receipt still describes only that
original file. Details: `LOUDNESS.md`.

**Lesson:** Even a small audio-only change produces a different file. Its verification has to be
redone and recorded separately, not inherited from the toolkit's receipt.
