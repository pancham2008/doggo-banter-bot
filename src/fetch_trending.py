"""USA Viral Trends & Comedy SEO Tags/Hashtags Agent (100% ₹0)."""

from __future__ import annotations

import html
import json
import os
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.utils import atomic_write_json, get_logger

logger = get_logger("usa_comedy_seo")

USA_TRENDS_RSS = "https://trends.google.com/trending/rss?geo=US"


def fetch_usa_comedy_trends(ideas_save_path: Path | None = None, limit: int = 8) -> str:
    """Fetch live USA Google Trends search pulse (free RSS, zero API key) to inspire relatable comedy references."""
    terms: list[str] = []
    try:
        req = urllib.request.Request(USA_TRENDS_RSS, headers={"User-Agent": "Mozilla/5.0 (compatible; DoggoLogicBot/2.0)"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            root = ET.fromstring(resp.read())
        for item in root.findall(".//item"):
            t = item.find("title")
            if t is not None and t.text:
                clean = html.unescape(t.text).strip()
                if clean and clean not in terms:
                    terms.append(clean)
            if len(terms) >= limit:
                break
    except Exception as exc:
        logger.warning("USA Trends RSS skipped: %s", exc)

    if ideas_save_path is not None:
        atomic_write_json(
            ideas_save_path,
            {"updated_at": datetime.now(timezone.utc).isoformat(), "usa_google_trends_now": terms},
            create_backup=False,
        )

    if not terms:
        return ""
    return f"LIVE USA SEARCH PULSE TODAY (optional light pop-culture flavor if naturally funny): {', '.join(terms[:6])}"


def optimize_comedy_seo(meta: dict[str, Any], trending_context: str = "") -> dict[str, Any]:
    """Dedicated USA Comedy SEO Agent: optimizes viral Title, 15 USA Tags & 12 Targeted Hashtags (Groq TPM-safe)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key.startswith("gsk_"):
        return meta

    time.sleep(5.0)
    dialogue_preview = "\n".join(f"{l['speaker']}: {l['text']}" for l in meta.get("lines", [])[:10])
    prompt = f"""Optimize this USA/Global 2-dog comedy Short for maximum Shorts feed virality & shares!

CURRENT TITLE: {meta.get('title', '')}
PILLAR: {meta.get('pillar', '')}
DIALOGUE SAMPLE:
{dialogue_preview}
{trending_context}

RULES:
1. "title": Super relatable, shareable curiosity title with 1-2 emojis + " #Shorts" (max 64 chars, e.g. "Send this to your broke bestie 😭🐕 #Shorts").
2. "tags": Exactly 15 high-search USA comedy/dog-meme YouTube tags (NO # symbol).
3. "hashtags": Exactly 12 targeted hashtags starting with # (include #Shorts #FunnyShorts #DogMemes #ShibaInu #Pug #Comedy #Relatable #ViralShorts).
4. "hook_description": 1 hilarious relatable sentence + "Tag your friend who acts like this 😂" CTA.

Return ONLY valid JSON:
{{"title": "...", "tags": ["..."], "hashtags": ["#Shorts", "..."], "hook_description": "..."}}"""

    for model in ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"):
        body: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a USA Viral YouTube Shorts Comedy SEO Specialist. Return ONLY valid JSON."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.45,
            "max_tokens": 2000,
        }
        if "gpt-oss" in model:
            body["reasoning_effort"] = "low"
        try:
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"].get("content") or ""
                s, e = raw.find("{"), raw.rfind("}")
                if s != -1 and e > s:
                    seo = json.loads(re.sub(r",\s*([}\]])", r"\1", raw[s : e + 1]), strict=False)
                    new_t = str(seo.get("title", "")).strip()
                    if len(new_t) >= 10:
                        meta["title"] = new_t if "#shorts" in new_t.lower() else f"{new_t[:62].strip()} #Shorts"
                    tags = [str(t).strip().lstrip("#") for t in (seo.get("tags") or []) if str(t).strip()]
                    if len(tags) >= 8:
                        meta["tags"] = list(dict.fromkeys(tags))[:15]
                    hashes = [(h if h.startswith("#") else f"#{h}").replace(" ", "") for h in (seo.get("hashtags") or []) if str(h).strip()]
                    core = ["#Shorts", "#FunnyShorts", "#DogMemes", "#Comedy", "#Relatable", "#ViralShorts"]
                    merged_h = list(dict.fromkeys(hashes + core))[:12]
                    desc = str(seo.get("hook_description", "")).strip() or "Send this to your best friend 😂"
                    meta["description"] = f"{desc}\n\n{' '.join(merged_h)}"
                    logger.info("[USA-Comedy-SEO] Title='%s' | %d tags | %d hashtags", meta["title"], len(meta.get("tags", [])), len(merged_h))
                    return meta
        except urllib.error.HTTPError as err:
            if err.code == 429:
                time.sleep(15.0)
            continue
        except Exception:
            continue
    return meta
