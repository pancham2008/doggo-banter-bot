"""Generate viral 30-50s USA/Global 2-Character Comedy Banter Scripts (Side-Eye Shiba vs Confused Pug)."""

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
        "CIRCULAR LOGIC TRAP (like 'Money vs Friends'): Character A (Sassy Side-Eye Shiba) asks Character B (Innocent Confused Pug) "
        "a simple either-or question, then relentlessly traps B with absurd circular logic until B contradicts themselves and begs to go home."
    ),
    "unhinged_ai_therapist": (
        "OVERLY POSITIVE AI / ADVICE GIVER: Character B confesses increasingly chaotic/unhinged daily disasters, "
        "and Character A responds with ridiculously toxic-positive corporate therapy-speak ('That shows accountability! Be constructive!')."
    ),
    "petty_bestie_argument": (
        "PETTY STUBBORN ARGUMENT (like 'Say 3-2-1 to start arguing'): Character A insists on starting a tiny dumb rule/countdown, "
        "Character B deliberately messes it up (1-2-3, 1-3-2, 2-1-3) until A loses their mind — then B reveals the twist that they ARE arguing."
    ),
    "savage_bad_jokes": (
        "TERRIBLE DAD-JOKE ROAST BATTLE: Character A and B take turns telling progressively worse, hilariously dumb 2-line jokes "
        "while ruthlessly roasting each other's humor ('Predictable. Trash. Watch a master work.')."
    ),
    "petty_revenge_twist": (
        "SWEET-TO-SAVAGE PLOT TWIST (like 'I will serve her tea... with a little poison'): Character A starts sounding like a saintly, "
        "mature, forgiving person while B praises them — then A drops one casual dark-sarcastic line that terrifies B."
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
                            "You are a viral USA YouTube Shorts comedy writer specializing in rapid-fire 2-character absurd banter "
                            "between a Sassy Side-Eye Shiba Inu (Speaker A) and an Innocent Confused Pug (Speaker B). "
                            "Return ONLY strictly valid JSON."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.9,
                "max_tokens": 5000,
            }
            if "gpt-oss" in model:
                body["reasoning_effort"] = "low"
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "doggo-banter-bot/1.0",
                },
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

    prompt = f"""Write ONE viral, laugh-out-loud 30-48 second USA/Global YouTube Short comedy dialogue!

COMEDY STYLE PILLAR:
{chosen_pillar}: {pillar_desc}

PREVIOUSLY COVERED (NEVER REPEAT):
{avoid}

{feedback}

MANDATORY VIRAL COMEDY RULES:
1. INSTANT 1-SECOND HOOK: Line 1 drops straight into a hilarious question or absurd confession (NO "Hey guys", NO setup narration).
2. RAPID-FIRE PING-PONG BANTER: Write 16 to 22 ultra-snappy back-and-forth dialogue lines between Speaker "A" (Sassy Troll Shiba) and Speaker "B" (Confused Innocent Pug). Most lines should be 2 to 10 words!
3. ESCALATING ABSURDITY & SAVAGE PUNCHLINE: Build a tight comedy trap or twist that makes viewers replay and send to their best friend.
4. HUMAN-RELATABLE BEST-FRIEND BANTER ONLY (CRITICAL!): Even though the visuals are funny dogs, NEVER mention dog treats, bones, barking, mailmen, or being dogs! Talk 100% like two hilarious Gen-Z/Millennial HUMAN best friends (broke friends, money vs friendship, petty arguments, fake apologies, unhinged AI advice, texting drama, bad dad jokes). Keep it YouTube monetization-safe (PG-13 dark sarcasm is great, NO slurs, NO real violence).
5. EMOTIONS & EMOJIS: Tag each line with emotion from ["smug", "confused", "shocked", "angry", "crying", "deadpan"] and 1-2 expressive emojis (e.g. "😏", "😭", "😑", "💀").
6. TOTAL WORD COUNT: 95 to 145 words total (30 to 48 seconds — high replay sweet spot!).

Return ONLY valid JSON:
{{
  "pillar": "{chosen_pillar}",
  "topic": "short unique topic slug",
  "title": "short hilarious curiosity title with emoji + #Shorts (max 65 chars)",
  "description": "1 funny relatable line + tag your friend CTA + 10 hashtags (#Shorts #FunnyShorts #DogMemes #Comedy ...)",
  "tags": ["funny shorts", "dog memes", "comedy banter", "... 12-15 USA tags"],
  "lines": [
    {{"speaker": "A", "text": "Quick question, you want money or friends?", "emotion": "smug", "emoji": "😏"}},
    {{"speaker": "B", "text": "Huh?", "emotion": "confused", "emoji": "🤨"}}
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
        clean_lines.append({"speaker": sp, "text": txt, "emotion": emo, "emoji": emoji})

    data["lines"] = clean_lines
    data["pillar"] = chosen_pillar
    if "#shorts" not in str(data.get("title", "")).lower():
        data["title"] = f"{str(data.get('title', 'Wait for the end 😂'))[:62].strip()} #Shorts"
    return data
