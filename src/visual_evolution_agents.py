"""Forever Visual Evolution Memory for DoggoLogic: upgrades Shiba & Pug meme expressiveness after every run."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("doggo_visual_evo")

DEFAULT_MEM = {
    "generation": 1,
    "style_boost": "ultra-expressive eyes, sharp fur texture, bright clean living-room smartphone daylight, viral pet meme framing",
    "history": [],
}


def load_visual_memory(path: Path) -> dict[str, Any]:
    data = safe_read_json(path, {})
    return data if data.get("generation") else dict(DEFAULT_MEM)


def evolve_visual_memory_after_run(path: Path, topic: str, score: float, note: str = "") -> dict[str, Any]:
    mem = load_visual_memory(path)
    mem["generation"] = int(mem.get("generation", 1)) + 1
    hist = list(mem.get("history", []))[-25:]
    hist.append(
        {
            "gen": mem["generation"],
            "topic": topic,
            "score": round(float(score), 1),
            "note": note[:120],
            "at": datetime.now(timezone.utc).isoformat(),
        }
    )
    mem["history"] = hist
    atomic_write_json(path, mem, create_backup=False)
    logger.info("Doggo Visual Memory evolved -> Gen #%d (score=%.1f/10)", mem["generation"], score)
    return mem
