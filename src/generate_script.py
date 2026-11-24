"""Generate cohesive, hilarious 30-48s USA 2-Character Comedy Banter Scripts with sentence-matched funny visual gags."""

from __future__ import annotations

import json
import os
import random
import re
import urllib.request
from pathlib import Path
from typing import Any

from src.utils import atomic_write_json, get_logger, retry_with_backoff, safe_read_json

logger = get_logger("comedy_script")

COMEDY_PILLARS = {
    "circular_logic_trap": (
        "CIRCULAR LOGIC TRAP: Speaker A asks Speaker B a simple either-or question about life/money/friends, "
        "then traps B in hilarious circular logic until B contradicts themselves and begs to go home."
    ),
    "unhinged_ai_therapist": (
        "TOXIC-POSITIVE AI THERAPIST: Speaker B confesses escalating real-life human disasters, "
        "and Speaker A replies with absurdly cheerful corporate therapy buzzwords ('Great growth mindset!')."
    ),
    "petty_bestie_argument": (
        "PETTY STUBBORN ARGUMENT: Speaker A tries to enforce a tiny silly rule or countdown to start arguing, "
        "Speaker B deliberately messes it up every time until A loses their mind — then B reveals they ARE arguing."
    ),
    "savage_bad_jokes": (
        "TERRIBLE DAD-JOKE ROAST BATTLE: Speaker A and B trade progressively worse 2-line jokes "
        "while savagely roasting each other's terrible humor."
    ),
    "petty_revenge_twist": (
        "SWEET-TO-SAVAGE PLOT TWIST: Speaker A sounds like an angel forgiving someone while B admires them, "
        "then A drops one casual petty dark-humor twist that terrifies B."
    ),
}

ALLOWED_EMOTIONS = {"smug", "confused", "shocked", "angry", "crying", "deadpan"}


def load_used_topics(path: Path) -> list[str]:
    return list(safe_read_json(path, {"topics": []}).get("topics", []))


def save_used_topic(path: Path, topic: str) -> None:
    topics = load_used_topics(path)
    if topic and topic not in topics:
        topics.append(topic)
    atomic_write_json(path, {"topics": topics})


def _extract_json(raw: str) -> dict[str, Any]:
    txt = (raw or "").strip()
    s, e = txt.find("{"), txt.rfind("}")
    if s == -1 or e <= s:
        raise ValueError("No JSON object in LLM response")
    return json.loads(re.sub(r",\s*([}\]])", r"\1", txt[s : e + 1]), strict=False)


def _call_groq(api_key: str, prompt: str) -> dict[str, Any]:
    for model in ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"):
        def _req() -> dict[str, Any]:
            body: dict[str, Any] = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a viral USA YouTube Shorts comedy writer. Write ONE cohesive, hilarious 2-character banter "
                            "with funny visual meme gags matching every single line. Return ONLY strictly valid JSON."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.9,
                "max_tokens": 5500,
            }
            if "gpt-oss" in model:
                body["reasoning_effort"] = "low"
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "doggo-banter-bot/4.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=55) as resp:
                content = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"].get("content") or ""
                return _extract_json(content)

        try:
            return retry_with_backoff(_req, retries=2, base_delay=3.0, label=f"Groq({model})")
        except Exception as exc:
            logger.warning("Model %s skipped: %s", model, exc)
    raise RuntimeError("Groq comedy script generation failed across all models.")


def generate_comedy_dialogue(
    used_topics: list[str],
    pillar: str | None = None,
    feedback: str = "",
) -> dict[str, Any]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY (Groq key) is missing.")

    chosen_pillar = pillar if pillar in COMEDY_PILLARS else random.choice(list(COMEDY_PILLARS.keys()))
    pillar_desc = COMEDY_PILLARS[chosen_pillar]
    avoid = "\n".join(f"- {t}" for t in used_topics[-60:]) if used_topics else "None yet."

    prompt = f"""Write ONE cohesive, laugh-out-loud 30-45 second USA/Global YouTube Short comedy dialogue!

COMEDY PILLAR:
{chosen_pillar}: {pillar_desc}

PREVIOUSLY COVERED (NEVER REPEAT):
{avoid}

{feedback}

MANDATORY VIRAL COMEDY RULES:
1. ONE COHESIVE STORY FROM LINE 1 TO THE END: Every line must directly answer the previous line! Do NOT mix two unrelated jokes.
2. HUMAN-RELATABLE BEST-FRIEND BANTER ONLY: Even though the visuals are funny dogs, NEVER talk about dog treats, bones, barking, or being dogs! Talk 100% like two hilarious Gen-Z/Millennial human best friends.
3. RAPID-FIRE PING-PONG: Write 14 to 18 snappy lines between Speaker "A" (Sassy Troll) and Speaker "B" (Confused Victim). Total 90 to 135 spoken words.
4. FUNNY VISUAL GAG PER LINE ("visual_gag"): For EVERY line, write a short 5-10 word hilarious visual meme gag matching that exact sentence (e.g. "wearing tiny sunglasses smirking evil", "panicking beside a smoking coffee-soaked laptop", "fiery explosion behind unbothered face", "holding tiny phone looking horrified", "crying dramatically into pillow").
5. EMOTION & EMOJI: emotion in ["smug", "confused", "shocked", "angry", "crying", "deadpan"] and 1-2 expressive emojis.
6. COMPLETE ENDING: End on a crisp, hilarious punchline that finishes cleanly.

Return ONLY valid JSON:
{{
  "pillar": "{chosen_pillar}",
  "topic": "short unique topic slug",
  "title": "short funny curiosity title + emoji + #Shorts (max 64 chars)",
  "description": "1 relatable funny line + tag your best friend CTA + 10 hashtags",
  "tags": ["funny shorts", "dog memes", "comedy", "... 12-15 USA tags"],
  "lines": [
    {{"speaker": "A", "text": "...", "emotion": "smug", "emoji": "😏", "visual_gag": "giving intense suspicious side-eye wearing tiny sunglasses"}}
  ]
}}"""

    data = _call_groq(api_key, prompt)
    lines = data.get("lines") or []
    if len(lines) < 8:
        raise ValueError(f"Too few dialogue lines generated ({len(lines)})")

    clean_lines: list[dict[str, str]] = []
    for ln in lines:
        sp = "B" if str(ln.get("speaker", "A")).strip().upper() == "B" else "A"
        txt = re.sub(r"[—–]+", ", ", str(ln.get("text", "")).strip())
        if not txt:
            continue
        emo = str(ln.get("emotion", "smug" if sp == "A" else "confused")).strip().lower()
        if emo not in ALLOWED_EMOTIONS:
            emo = "smug" if sp == "A" else "confused"
        emoji = str(ln.get("emoji", "")).strip()[:6]
        gag = str(ln.get("visual_gag", "")).strip()[:100]
        clean_lines.append({"speaker": sp, "text": txt, "emotion": emo, "emoji": emoji, "visual_gag": gag})

    data["lines"] = clean_lines
    data["pillar"] = chosen_pillar
    if "#shorts" not in str(data.get("title", "")).lower():
        data["title"] = f"{str(data.get('title', 'Wait for the end 😂'))[:62].strip()} #Shorts"
    return data
