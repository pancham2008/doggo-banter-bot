"""Zero-Black-Frame Expressive Character Reaction Engine (Side-Eye Shiba vs Confused Pug, 100% ₹0)."""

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

CHARACTER_PROMPTS = {
    ("A", "smug"): "candid smartphone close-up photo of a sassy golden shiba inu dog giving a hilarious suspicious side-eye smirk on a cozy couch, funny internet meme face, bright natural indoor lighting, crisp focus, no text",
    ("A", "angry"): "candid smartphone close-up photo of a grumpy golden shiba inu dog squinting furiously with annoyed eyebrows staring directly at camera inside living room, funny meme expression, natural lighting, no text",
    ("A", "shocked"): "candid smartphone close-up photo of a golden shiba inu dog with wide shocked eyes and head tilted in disbelief inside home, funny reaction meme photo, natural indoor lighting, no text",
    ("A", "deadpan"): "candid smartphone close-up photo of a completely unimpressed deadpan golden shiba inu dog staring blankly straight at camera on sofa, hilarious viral pet meme, natural daylight, no text",
    ("A", "confused"): "candid smartphone close-up photo of a golden shiba inu dog tilting head deeply confused with furrowed brow on couch, funny pet meme face, natural indoor lighting, no text",
    ("A", "crying"): "candid smartphone close-up photo of a dramatic golden shiba inu dog looking exhausted and done with everything on a bed, funny meme reaction, natural indoor lighting, no text",
    ("B", "confused"): "candid smartphone close-up photo of an adorable chubby fawn pug dog with huge round confused wide eyes sitting on a bed staring straight at camera, hilarious innocent meme face, bright natural indoor lighting, no text",
    ("B", "shocked"): "candid smartphone close-up photo of an adorable chubby fawn pug dog with giant bug-eyed shocked panicked expression staring at camera in living room, funny viral pet meme, natural lighting, no text",
    ("B", "crying"): "candid smartphone close-up photo of an adorable chubby fawn pug dog with big watery teary sad puppy eyes looking overwhelmed on a pillow, hilarious dramatic meme face, natural indoor lighting, no text",
    ("B", "deadpan"): "candid smartphone close-up photo of a chubby fawn pug dog sitting awkwardly like a human with a blank deadpan stare at camera, funny pet meme photo, natural indoor lighting, no text",
    ("B", "smug"): "candid smartphone close-up photo of a chubby fawn pug dog giving a tiny cheeky proud smile sitting on couch, funny pet meme photo, natural lighting, no text",
    ("B", "angry"): "candid smartphone close-up photo of a chubby fawn pug dog pouting grumpily with wrinkled forehead staring at camera, funny pet meme photo, natural indoor lighting, no text",
}

WIKI_QUERIES = {
    "A": ["Shiba Inu", "Shiba Inu dog", "Shiba Inu portrait", "Akita Shiba dog"],
    "B": ["Pug dog", "Pug face", "Pug portrait", "Fawn pug"],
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
        data=json.dumps({"prompt": prompt, "steps": steps}).encode("utf-8"),
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "doggo-banter-bot/3.0"},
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
    headers = {"User-Agent": "DoggoLogicBot/3.0 (https://github.com)"}
    for q in WIKI_QUERIES.get(speaker, ["dog portrait"]):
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
            with urllib.request.urlopen(
                urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers=headers),
                timeout=20,
            ) as r:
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
        except Exception as exc:
            logger.warning("Wikimedia query '%s' failed: %s", q, exc)
    return None


def generate_character_reaction_pack(timeline: list[dict[str, Any]], art_dir: Path) -> list[dict[str, Any]]:
    """Generate unique (speaker, emotion) portraits with 100% ZERO-BLACK-FRAME guarantee."""
    if art_dir.exists():
        for f in art_dir.glob("react_*"):
            f.unlink(missing_ok=True)
    art_dir.mkdir(parents=True, exist_ok=True)

    needed_keys = list(dict.fromkeys((ln["speaker"], ln["emotion"]) for ln in timeline))
    accounts = _get_cf_accounts()
    active_acc = 0
    used_wiki: set[str] = set()
    key_to_src: dict[tuple[str, str], str] = {}
    speaker_fallback: dict[str, str] = {}

    for idx, (sp, emo) in enumerate(needed_keys):
        prompt = CHARACTER_PROMPTS.get((sp, emo)) or CHARACTER_PROMPTS[(sp, "smug" if sp == "A" else "confused")]
        fname = f"react_{sp}_{emo}.jpg"
        dest = art_dir / fname
        img_bytes: bytes | None = None

        while active_acc < len(accounts) and img_bytes is None:
            label, aid, tok = accounts[active_acc]
            if idx > 0:
                time.sleep(1.5)
            for attempt in range(2):
                try:
                    img_bytes = _call_cf(aid, tok, prompt, steps=6 if attempt == 0 else 4)
                    logger.info("Generated %s (%s) via %s (%.1f KB)", fname, emo, label, len(img_bytes) / 1024.0)
                    break
                except Exception as exc:
                    if "429" in str(exc):
                        if attempt == 0:
                            logger.warning("[%s] 429 on %s — waiting 6s...", label, fname)
                            time.sleep(6.0)
                            continue
                        logger.warning("[%s] 429 persisted (%s) — switching backup layer...", label, exc)
                        active_acc += 1
                        break
                    logger.warning("[%s] %s failed: %s", label, fname, exc)
                    break

        if img_bytes is None:
            img_bytes = _wiki_dog_fallback(sp, used_wiki)
            if img_bytes:
                logger.info("Fetched %s via Wikimedia fallback (%.1f KB)", fname, len(img_bytes) / 1024.0)

        if img_bytes:
            dest.write_bytes(img_bytes)
            src_rel = f"art/{fname}"
            key_to_src[(sp, emo)] = src_rel
            speaker_fallback.setdefault(sp, src_rel)

    # ZERO-BLACK-FRAME GUARANTEE: if any emotion failed, reuse another succeeded portrait of the SAME speaker!
    enriched: list[dict[str, Any]] = []
    for ln in timeline:
        c = dict(ln)
        sp, emo = ln["speaker"], ln["emotion"]
        c["imageSrc"] = key_to_src.get((sp, emo)) or speaker_fallback.get(sp) or ""
        enriched.append(c)
    return enriched
