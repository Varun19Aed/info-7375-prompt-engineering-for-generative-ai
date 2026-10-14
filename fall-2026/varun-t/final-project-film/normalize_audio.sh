#!/usr/bin/env bash
# normalize_audio.sh — loudness-normalise the toolkit's 4K master without touching the picture.
#
# Input : exports/landscape/api-contract-detective-pitch.mp4   (art final output, −23.9 LUFS, −3.9 dBTP)
# Output: api-contract-detective-pitch.mp4                     (≈ −16 LUFS, true peak ≤ −1.5 dBTP)
#
# Video is stream-copied (bit-identical). Audio: one fixed gain of +8.2 dB, then a true-peak limiter
# (4× oversampled to 192 kHz, ceiling 0.79 ≈ −2.0 dB, 1 ms attack, latency compensated so the audio does
# not shift), then AAC 192 kb/s at 48 kHz. A fixed gain was chosen over loudnorm's dynamic mode so the
# narration's own level changes are kept; only short peaks are limited.
set -euo pipefail
cd "$(dirname "$0")"
SRC=exports/landscape/api-contract-detective-pitch.mp4
OUT=api-contract-detective-pitch.mp4
TMP=$(mktemp -t acd-normalized).mp4
ffmpeg -v error -y -i "$SRC" -map 0:v:0 -map 0:a:0 -c:v copy \
  -af "volume=8.2dB,aresample=192000,alimiter=limit=0.79:level=false:attack=1:release=60:latency=1,aresample=48000" \
  -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart "$TMP"
mv "$TMP" "$OUT"
ffmpeg -hide_banner -i "$OUT" -vn -af loudnorm=I=-16:TP=-1.5:print_format=summary -f null - 2>&1 \
  | grep -E "Input Integrated|Input True Peak|Input LRA"
shasum -a 256 "$OUT"
