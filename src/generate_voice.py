"""Synthesize snappy 2-character comedy banter audio (Speaker A vs Speaker B) with exact line timings."""

from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import edge_tts

from src.utils import atomic_write_json, get_logger

logger = get_logger("dual_voice")


def _probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return max(0.35, float(out))


async def _synth_line(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def generate_dual_voiceover(
    lines: list[dict[str, Any]],
    mp3_path: Path,
    timeline_json_path: Path,
    voice_a: str = "en-US-AvaMultilingualNeural",
    voice_a_rate: str = "+10%",
    voice_a_pitch: str = "+8Hz",
    voice_b: str = "en-US-BrianMultilingualNeural",
    voice_b_rate: str = "+8%",
    voice_b_pitch: str = "+4Hz",
    gap_sec: float = 0.08,
) -> list[dict[str, Any]]:
    """Generate per-line MP3s for Speaker A & B, trim trailing silence, stitch with snappy 0.14s comedy beats."""
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    timeline: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="banter_tts_") as td:
        tmp = Path(td)
        wav_clips: list[Path] = []
        gap_wav = tmp / "gap.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono", "-t", str(gap_sec), str(gap_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        cursor = 0.0
        for idx, ln in enumerate(lines):
            sp = ln["speaker"]
            txt = str(ln["text"]).strip()
            raw_mp3 = tmp / f"raw_{idx:02d}.mp3"
            trim_wav = tmp / f"trim_{idx:02d}.wav"

            v = voice_a if sp == "A" else voice_b
            r = voice_a_rate if sp == "A" else voice_b_rate
            p = voice_a_pitch if sp == "A" else voice_b_pitch

            asyncio.run(_synth_line(txt, v, r, p, raw_mp3))
            # Trim dead leading/trailing silence so banter cuts feel ultra-snappy like @Undefined_Girl!
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(raw_mp3),
                    "-af", "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse",
                    "-ar", "24000", "-ac", "1", str(trim_wav),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            dur = _probe_duration(trim_wav)
            if dur < 0.25:
                subprocess.run(["ffmpeg", "-y", "-i", str(raw_mp3), "-ar", "24000", "-ac", "1", str(trim_wav)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                dur = _probe_duration(trim_wav)

            timeline.append(
                {
                    "index": idx,
                    "speaker": sp,
                    "text": txt,
                    "emotion": ln.get("emotion", "smug" if sp == "A" else "confused"),
                    "emoji": ln.get("emoji", ""),
                    "startSec": round(cursor, 3),
                    "endSec": round(cursor + dur, 3),
                }
            )
            wav_clips.append(trim_wav)
            cursor += dur
            if idx < len(lines) - 1:
                wav_clips.append(gap_wav)
                cursor += gap_sec

        concat_file = tmp / "concat.txt"
        concat_file.write_text("\n".join(f"file '{c.as_posix()}'" for c in wav_clips), encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    atomic_write_json(timeline_json_path, timeline, create_backup=False)
    logger.info("Synthesized %d-line dual-voice comedy banter (%.1fs total)", len(timeline), cursor)
    return timeline
