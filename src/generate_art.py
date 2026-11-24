"""Sentence-Matched Hilarious Meme Portrait Engine (Side-Eye Shiba vs Chaotic Pug, 100% ₹0, Zero Black Frames)."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from src.utils import get_logger

logger = get_logger("doggo_art")

SPEAKER_BASE = {
    "A": "hilarious viral internet meme close-up photo of a sassy golden Shiba Inu dog with exaggerated comedic human-like facial expression",
    "B": "hilarious viral internet meme close-up photo of a chubby wide-eyed fawn Pug dog with exaggerated comedic panicked human-like facial expression",
}

EMOTION_BOOST = {
    "smug": "giving an iconic evil suspicious side-eye smirk with raised eyebrow",
    "angry": "squinting furiously with dramatic angry eyebrows ready to roast",
    "shocked": "jaw-dropped bug-eyed horrified expression in total disbelief",
    "crying": "giant watery glossy teary puppy eyes looking dramatically defeated and overwhelmed",
    "confused": "head tilted deeply confused with giant round staring eyes",
    "deadpan": "completely blank unimpressed deadpan stare straight into the camera lens",
}


CHARACTER_PROMPTS = {(sp, emo): f"{base}, {eb}" for sp, base in SPEAKER_BASE.items() for emo, eb in EMOTION_BOOST.items()}

WIKI_QUERIES = {
    "A": ["Shiba Inu funny face", "Shiba Inu dog", "Shiba Inu portrait"],
    "B": ["Pug funny face", "Pug dog", "Pug portrait"],
}


def _get_cf_accounts() -> list[tuple[str, str, str]]:
    accs = []
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN", "").strip():
        accs.append(("CF#1", os.environ["CLOUDFLARE_ACCOUNT_ID"].strip(), os.environ["CLOUDFLARE_API_TOKEN"].strip()))
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID_2", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN_2", "").strip():
        accs.append(("CF#2", os.environ["CLOUDFLARE_ACCOUNT_ID_2"].strip(), os.environ["CLOUDFLARE_API_TOKEN_2"].strip()))
    return accs


def _call_cf(acc_id: str, tok: str, prompt: str, steps: int = 6) -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    req = urllib.request.Request(
        url,
        data=json.dumps({"prompt": prompt[:1400], "steps": steps}).encode("utf-8"),
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "doggo-banter-bot/4.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            if "image/" in resp.headers.get("Content-Type", ""):
                return raw
            data = json.loads(raw.decode("utf-8"))
            b64 = (data.get("result") or {}).get("image") or data.get("image")
            if not b64:
                raise RuntimeError(f"No image returned: {str(data)[:180]}")
            return base64.b64decode(b64)
    except urllib.error.HTTPError as err:
        body = ""
        try:
            body = err.read().decode("utf-8", errors="ignore")[:250]
        except Exception:
            pass
        raise RuntimeError(f"HTTP {err.code}: {body}") from err


def _wiki_dog_fallback(speaker: str, used: set[str]) -> bytes | None:
    headers = {"User-Agent": "DoggoLogicBot/4.0 (https://github.com)"}
    for q in WIKI_QUERIES.get(speaker, ["funny dog"]):
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": f"{q} filetype:bitmap",
                "gsrnamespace": "6",
                "gsrlimit": "12",
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": "1000",
                "format": "json",
            }
        )
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers=headers), timeout=20) as r:
                pages = (json.loads(r.read().decode("utf-8")).get("query") or {}).get("pages") or {}
            for p in pages.values():
                info = (p.get("imageinfo") or [{}])[0]
                if str(info.get("mime", "")).lower() not in ("image/jpeg", "image/png"):
                    continue
                u = info.get("thumburl") or info.get("url")
                if not u or u in used:
                    continue
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers=headers), timeout=20) as ir:
                        raw = ir.read()
                        if len(raw) >= 10_000:
                            used.add(u)
                            return raw
                except Exception:
                    continue
        except Exception:
            continue
    return None


def generate_character_reaction_pack(timeline: list[dict[str, Any]], art_dir: Path) -> list[dict[str, Any]]:
    """Generate sentence-matched funny meme images per line (capped at 12 FLUX frames for fast ₹0 runs)."""
    if art_dir.exists():
        for f in art_dir.glob("line_*"):
            f.unlink(missing_ok=True)
        for f in art_dir.glob("react_*"):
            f.unlink(missing_ok=True)
    art_dir.mkdir(parents=True, exist_ok=True)

    accounts = _get_cf_accounts()
    active_acc = 0
    used_wiki: set[str] = set()
    speaker_pool: dict[str, list[str]] = {"A": [], "B": []}
    enriched: list[dict[str, Any]] = []
    flux_budget = 12
    flux_used = 0

    for idx, ln in enumerate(timeline):
        c = dict(ln)
        sp = ln["speaker"]
        emo = ln.get("emotion", "smug" if sp == "A" else "confused")
        gag = str(ln.get("visual_gag", "")).strip()
        spoken = str(ln.get("text", "")).strip()[:80]

        # Build hilarious sentence-matched meme prompt!
        gag_part = f", {gag}" if gag else f", reacting hilariously to '{spoken}'"
        prompt = (
            f"{SPEAKER_BASE[sp]}, {EMOTION_BOOST.get(emo, EMOTION_BOOST['smug'])}{gag_part}, "
            "bright vivid smartphone meme photography, wide-angle close-up comedy framing, sharp focus, strictly no text, no watermark"
        )

        fname = f"line_{idx:02d}_{sp}.jpg"
        dest = art_dir / fname
        img_bytes: bytes | None = None

        # Generate unique sentence-matched FLUX meme for key beats (up to 12 frames)
        if flux_used < flux_budget and active_acc < len(accounts):
            while active_acc < len(accounts) and img_bytes is None:
                label, aid, tok = accounts[active_acc]
                if flux_used > 0:
                    time.sleep(1.3)
                for attempt in range(2):
                    try:
                        img_bytes = _call_cf(aid, tok, prompt, steps=6 if attempt == 0 else 4)
                        flux_used += 1
                        logger.info("Line %d/%d funny meme ready via %s -> %s (%.1f KB)", idx + 1, len(timeline), label, fname, len(img_bytes) / 1024.0)
                        break
                    except Exception as exc:
                        if "429" in str(exc):
                            if attempt == 0:
                                time.sleep(5.0)
                                continue
                            logger.warning("[%s] 429 persisted — switching backup layer...", label)
                            active_acc += 1
                            break
                        logger.warning("[%s] Line %d failed: %s", label, idx + 1, exc)
                        break

        if img_bytes:
            dest.write_bytes(img_bytes)
            src_rel = f"art/{fname}"
            speaker_pool[sp].append(src_rel)
            c["imageSrc"] = src_rel
        elif speaker_pool[sp]:
            # Reuse an already-generated funny meme of the same speaker (keeps visuals lively & 100% consistent)
            c["imageSrc"] = speaker_pool[sp][idx % len(speaker_pool[sp])]
        else:
            wiki_raw = _wiki_dog_fallback(sp, used_wiki)
            if wiki_raw:
                dest.write_bytes(wiki_raw)
                src_rel = f"art/{fname}"
                speaker_pool[sp].append(src_rel)
                c["imageSrc"] = src_rel
            else:
                c["imageSrc"] = ""

        enriched.append(c)

    return enriched
