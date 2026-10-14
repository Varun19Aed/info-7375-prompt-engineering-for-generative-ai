#!/usr/bin/env python3
"""finish_audio.py — pad the two bookends and write the measured audio clock back.

BIDEA gets 0.8 s of lead silence (show-tell `lead_silence_s`), BOUT a 1.0 s silent tail
(`tail_silence_s`). Neither is applied by generate_audio_kokoro.py, so this does it.
Idempotent: the unpadded take is kept as beat-<ID>-unpad.mp3; a fresh Kokoro take
(newer than the saved one) replaces it. Then every beat is measured with ffprobe and
actual_duration_s / BDEFS durationSeconds / mp3/timings.json are rewritten.
"""
import json
import subprocess
from pathlib import Path

R = Path(__file__).resolve().parent
PAD = {"BIDEA": "adelay=800:all=1", "BOUT": "apad=pad_dur=1"}

sheet = json.loads((R / "beat_sheet.json").read_text())
for b in sheet["beats"]:
    b.setdefault("audio_file", f"mp3/beat-{b['beat_id']}.mp3")   # make_sheet.py does not carry it
    path = R / b["audio_file"]
    if b["beat_id"] in PAD:
        raw = path.with_name(path.stem + "-unpad.mp3")
        if not raw.exists() or path.stat().st_mtime > raw.stat().st_mtime:   # fresh Kokoro take
            path.replace(raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", PAD[b["beat_id"]],
                        "-c:a", "libmp3lame", "-b:a", "192k", str(path)], check=True)
        raw.touch()
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "default=nw=1:nk=1", str(path)]))
    b["actual_duration_s"] = round(d, 3)
    if b["beat_id"] == "BDEFS":
        b["shot"]["remotion"]["props"]["durationSeconds"] = round(d, 3)

(R / "beat_sheet.json").write_text(json.dumps(sheet, indent=2, ensure_ascii=False) + "\n")
(R / "mp3" / "timings.json").write_text(json.dumps({b["beat_id"]: b["actual_duration_s"] for b in sheet["beats"]}, indent=2) + "\n")
print("Measured runtime: %.2f s" % sum(b["actual_duration_s"] for b in sheet["beats"]))
