"""Render viral @Undefined_Girl-style White-Frame 2-Character Comedy Short via Remotion + bouncy comedy BGM."""

from __future__ import annotations

import json
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

from src.generate_art import generate_character_reaction_pack
from src.utils import atomic_write_json, get_logger

logger = get_logger("render_banter")


def _probe_duration(path: Path) -> float:
    return max(
        3.0,
        float(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                text=True,
            ).strip()
        ),
    )


def build_comedy_pizzicato_bgm(duration: float, out_wav: Path, sr: int = 22050) -> Path:
    """Light, sneaky comedic pizzicato loop (100% original & copyright-free)."""
    n = int((duration + 0.8) * sr)
    buf = np.zeros(n, dtype=np.float32)
    step_sec = 0.25  # 120 BPM eighth-note bouncy plucks
    notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23]
    pluck_n = int(0.18 * sr)
    pt = np.linspace(0.0, 0.18, pluck_n, endpoint=False, dtype=np.float32)
    t_cur = 0.0
    idx = 0
    while t_cur < duration:
        f = notes[idx % len(notes)]
        pluck = (0.65 * np.sin(2.0 * np.pi * f * pt) + 0.25 * np.sin(2.0 * np.pi * (f * 2.0) * pt)) * np.exp(-16.0 * pt)
        pos = int(t_cur * sr)
        end = min(n, pos + pluck_n)
        buf[pos:end] += pluck[: end - pos] * 0.45
        t_cur += step_sec
        idx += 1

    buf = np.clip(buf, -0.9, 0.9)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((buf * 32767).astype(np.int16).tobytes())
    return out_wav


def validate_rendered_video(video_path: Path) -> dict[str, Any]:
    if not video_path.exists() or video_path.stat().st_size < 40_000:
        raise ValueError(f"Rendered video missing or too small: {video_path}")
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(video_path)],
            text=True,
        )
    )
    streams = info.get("streams", [])
    dur = float(info.get("format", {}).get("duration", 0.0))
    if not any(s.get("codec_type") == "video" for s in streams) or not any(s.get("codec_type") == "audio" for s in streams):
        raise ValueError("Missing video or audio stream")
    return {"duration": round(dur, 2), "size_bytes": video_path.stat().st_size}


def render_banter_video(
    audio_path: Path,
    timeline: list[dict[str, Any]],
    output_mp4: Path,
    brand_tag: str = "@DoggoLogic",
    bgm_volume: float = 0.14,
    gl_renderer: str = "swangle",
) -> Path:
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    repo_root = Path(__file__).resolve().parent.parent
    remotion_dir = repo_root / "remotion"
    public_dir = remotion_dir / "public"
    public_dir.mkdir(parents=True, exist_ok=True)

    duration = _probe_duration(audio_path)
    enriched_lines = generate_character_reaction_pack(timeline, public_dir / "art")

    tmp_bgm = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_bgm.close()
    mixed_audio = public_dir / "mixed_audio.mp3"
    try:
        build_comedy_pizzicato_bgm(duration, Path(tmp_bgm.name))
        fc = f"[0:a]asplit=2[vo][sc];[1:a]volume={bgm_volume}[bg];[bg][sc]sidechaincompress=threshold=0.04:ratio=5:attack=20:release=200[bgd];[vo][bgd]amix=inputs=2:duration=first[aout]"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(audio_path), "-stream_loop", "-1", "-i", tmp_bgm.name, "-filter_complex", fc, "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(mixed_audio)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        Path(tmp_bgm.name).unlink(missing_ok=True)

    props_file = remotion_dir / "render_props.json"
    atomic_write_json(
        props_file,
        {"durationSec": duration, "audioUrl": "mixed_audio.mp3", "brandTag": brand_tag, "lines": enriched_lines},
        create_backup=False,
    )

    subprocess.run(
        ["npx", "remotion", "render", "src/index.ts", "BanterShort", str(output_mp4.resolve()), f"--props={props_file.resolve()}", f"--gl={gl_renderer}"],
        cwd=str(remotion_dir),
        check=True,
    )
    meta = validate_rendered_video(output_mp4)
    logger.info("Rendered Comedy Banter Short: %.2fs (%.2f MB)", meta["duration"], meta["size_bytes"] / (1024 * 1024))
    return output_mp4
