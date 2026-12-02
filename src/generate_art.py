"""Clean Real Cute Dog Photo Engine v7 for @DoggoLogic (All-5-NO Q3 Photo Rotation — 0 Cloudflare Neurons!).
Fetches a randomized pool of 5 distinct real Shiba Inu (Speaker A) & 5 distinct real Pug (Speaker B) portraits
per episode so thumbnails and reactions vary naturally across the last 20 videos while preserving the #1 winning format.
"""

from __future__ import annotations

import json
import random
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from src.utils import get_logger

logger = get_logger("doggo_art")

SPEAKER_BASE = {
    "A": "real cute golden Shiba Inu dog portrait",
    "B": "real cute fawn Pug dog portrait",
}
EMOTION_BOOST = {
    "smug": "close up",
    "angry": "close up",
    "shocked": "close up",
    "crying": "close up",
    "confused": "close up",
    "deadpan": "close up",
}
CHARACTER_PROMPTS = {(sp, emo): f"{base} {eb}" for sp, base in SPEAKER_BASE.items() for emo, eb in EMOTION_BOOST.items()}

# Expanded clean real-dog queries (shuffled every episode so opening thumbnails & faces always rotate!)
WIKI_QUERIES = {
    "A": [
        "Shiba Inu portrait",
        "Shiba Inu face close up",
        "Shiba Inu smiling",
        "Shiba Inu sitting",
        "Shiba Inu puppy",
        "Shiba Inu dog",
    ],
    "B": [
        "Pug dog face close up",
        "Pug portrait",
        "Fawn pug dog",
        "Pug sitting",
        "Pug puppy",
        "Pug head",
    ],
}


def _fetch_real_dog_photos(speaker: str, count: int = 5) -> list[bytes]:
    headers = {"User-Agent": "DoggoLogicBot/7.0 (https://github.com)"}
    queries = list(WIKI_QUERIES.get(speaker, ["cute dog portrait"]))
    random.shuffle(queries)

    candidate_urls: list[str] = []
    seen_urls: set[str] = set()

    for q in queries:
        if len(candidate_urls) >= count * 3:
            break
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": f"{q} filetype:bitmap",
                "gsrnamespace": "6",
                "gsrlimit": "15",
                "prop": "imageinfo",
                "iiprop": "url|mime|size",
                "iiurlwidth": "1000",
                "format": "json",
            }
        )
        try:
            with urllib.request.urlopen(
                urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers=headers),
                timeout=20,
            ) as r:
                pages = (json.loads(r.read().decode("utf-8")).get("query") or {}).get("pages") or {}
        except Exception as exc:
            logger.warning("Wikimedia query '%s' failed: %s", q, exc)
            continue

        for p in pages.values():
            info = (p.get("imageinfo") or [{}])[0]
            mime = str(info.get("mime", "")).lower()
            w = int(info.get("width") or 0)
            h = int(info.get("height") or 0)
            if mime not in ("image/jpeg", "image/png"):
                continue
            if w > 0 and h > 0 and (w / float(h)) > 1.45:
                continue
            u = info.get("thumburl") or info.get("url")
            if u and u not in seen_urls:
                seen_urls.add(u)
                candidate_urls.append(u)

    random.shuffle(candidate_urls)
    results: list[bytes] = []
    for u in candidate_urls:
        if len(results) >= count:
            break
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=headers), timeout=20) as ir:
                raw = ir.read()
                if len(raw) >= 15_000:
                    results.append(raw)
        except Exception:
            continue
    return results


def generate_character_reaction_pack(timeline: list[dict[str, Any]], art_dir: Path) -> list[dict[str, Any]]:
    """Assign 5 randomized clean real Shiba Inu (A) & Pug (B) photos per episode (Q3 = NO, 0 Neurons)."""
    if art_dir.exists():
        for f in art_dir.glob("*.jpg"):
            f.unlink(missing_ok=True)
    art_dir.mkdir(parents=True, exist_ok=True)

    speaker_pool: dict[str, list[str]] = {"A": [], "B": []}
    for sp in ("A", "B"):
        photos = _fetch_real_dog_photos(sp, count=5)
        for i, raw in enumerate(photos):
            fname = f"real_{sp}_{i:02d}.jpg"
            (art_dir / fname).write_bytes(raw)
            speaker_pool[sp].append(f"art/{fname}")
        logger.info(
            "Loaded %d randomized real %s photos (Q3 variety ON, 0 Cloudflare Neurons).",
            len(speaker_pool[sp]),
            "Shiba" if sp == "A" else "Pug",
        )

    enriched: list[dict[str, Any]] = []
    for idx, ln in enumerate(timeline):
        c = dict(ln)
        sp = ln["speaker"]
        pool = speaker_pool.get(sp) or []
        c["imageSrc"] = pool[idx % len(pool)] if pool else ""
        enriched.append(c)
    return enriched
