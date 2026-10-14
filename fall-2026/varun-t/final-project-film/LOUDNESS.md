# LOUDNESS — audio normalisation of the final master (2026-10-13)

The submitted film `api-contract-detective-pitch.mp4` is **not** the file the brutalist.art toolkit
exported. It is that export with its audio loudness-normalised by `normalize_audio.sh`. The picture is
unchanged and the narration has the same content and timing.

## Files

| File | SHA-256 | Role |
|---|---|---|
| `api-contract-detective-pitch.mp4` | `7d6e2173e674d613ce4dc5a0d60f63071e2646065d3bb9f6aed0b0ee5ce3e6c5` | **Final, submitted** (normalised) |
| `backup/api-contract-detective-pitch.original-unnormalized.mp4` | `818fdba8dbbca46e860d65dd0eda1507bac3a95dad9c6a361bab748d1a5e4f58` | Backup of the original master (git-ignored, local) |
| `exports/landscape/api-contract-detective-pitch.mp4` | `818fdba8dbbca46e860d65dd0eda1507bac3a95dad9c6a361bab748d1a5e4f58` | Toolkit export (same bytes as the backup; git-ignored) |
| `exports/landscape/api-contract-detective-pitch.verified.json` | — | Toolkit export receipt. **It applies only to the `818fdba8…` original**, not to the normalised final. No toolkit receipt exists for the final; its verification is the table below. |

## Verification of the normalised final (measured after writing it)

| Property | Original (`818fdba8…`) | Final (`7d6e2173…`) |
|---|---|---|
| Container duration | 223.625 s | 223.625 s |
| Video | H.264 3840×2160, 24 fps | same stream, bit-identical (stream MD5 `c9cbb946262e97251c2589432e85702b` for both) |
| Audio | AAC 48 kHz stereo, ≈126 kb/s | AAC 48 kHz stereo, ≈191 kb/s |
| Audio duration | 223.625 s | 223.625 s (10,734,000 samples at 48 kHz in both) |
| Integrated loudness | −23.9 LUFS | **−16.03 LUFS** (ffmpeg loudnorm measure; ebur128 summary −16.0) |
| True peak | −3.87 dBTP | **−1.78 dBTP** (ceiling requested: −1.5) |
| Loudness range | 2.7 LU | 2.6 LU |
| Silent tail (last ~0.9 s) | −91.0 dB | −91.0 dB |
| Alignment vs original audio | — | 0 samples offset; correlation 0.9956 (remainder = limiter on peaks + AAC re-encode) |
| File size | 13,575,773 bytes | 15,380,432 bytes |

## Process notes

- A plain +7.9 dB gain would have pushed the true peak to about +4 dBTP, so peaks are limited.
  loudnorm's dynamic mode was measured as an alternative (−16.2 LUFS, −1.5 dBTP) but rides the gain
  over a 3 s window. A fixed gain plus a peak limiter was chosen to keep the narration's dynamics.
- First attempt had the limiter's 1 ms look-ahead uncompensated: the audio landed 1.00 ms late
  (measured by cross-correlation). Rebuilt with `latency=1`, which brought the offset to 0.
- No narration, scene, beat timing or video frame was changed. The gate results in `CONFLICTS.md`
  (Gates A, B, V, W, T) were produced on the original render. Gates B, V, W and T are about picture and
  type, and the picture is bit-identical. No toolkit gate was re-run on the normalised file.
