"""Generate cohesive 30-45s USA 2-Character Comedy Banter Scripts (Gemini Primary -> Groq Auto-Fallback)."""

from __future__ import annotations

import os
import random
import re
from pathlib import Path
from typing import Any

from src.llm_router import call_llm_json
from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("comedy_script")

COMEDY_PILLARS = {
    "circular_logic_trap": (
        "ABSURD LOGIC TRAP: Speaker A lures Speaker B into an everyday dilemma (NEVER use Money vs Friends, Money vs Pizza, or Cash vs Wi-Fi!), "
        "then traps B with hilarious backwards math or loophole logic until B gives up."
    ),
    "unhinged_ai_therapist": (
        "CLUELESS LIFE COACH / ADVICE GIVER: Speaker B shares an everyday awkward disaster (late rent, gym fail, bad haircut, awkward text, burnt dinner), "
        "and Speaker A gives hilariously terrible overly-corporate or dramatic advice (NEVER mention fire as growth opportunity!)."
    ),
    "petty_bestie_argument": (
        "PETTY ROOMMATE / BESTIE DRAMA: Speaker A confronts Speaker B over a ridiculous everyday habit (stealing fries, leaving 1% milk, 47 alarms, "
        "spoiling a show, ghosting group chat) and B defends it with shameless confidence (NEVER use a 3-second countdown!)."
    ),
    "savage_bad_jokes": (
        "TERRIBLE ROAST & PUN BATTLE: Speaker A and B trade painfully bad puns or savage roasts about adulting, sleep schedules, or dating "
        "while judging each other brutally."
    ),
    "petty_revenge_twist": (
        "UNEXPECTED PLOT TWIST CONFESSION: Speaker A starts sounding super sweet, helpful, or innocent, "
        "then casually drops a petty dark-humor confession that shocks Speaker B (NEVER use 'I forgive you'!)."
    ),
}

FRESH_SCENARIO_SEEDS = [
    "Why did you set 19 morning alarms and still wake up at 2 PM?",
    "You ate my leftover fries AND left the empty box in the fridge",
    "Splitting a $120 dinner bill evenly when you ordered lobster and I had water",
    "Accidentally liking your crush's 2019 photo at 3 AM",
    "Borrowing a hoodie and claiming it belongs to you now",
    "Saying 'I'm 5 minutes away' while still in the shower",
    "Buying a $7 iced coffee while complaining about having $4 in the bank",
    "Joining a gym in January and only going once to take a mirror selfie",
    "Leaving 42 unread group chat messages and replying 'lol'",
    "Reading someone's 3-paragraph text and replying with just a thumbs-up emoji",
    "Checking your bank account after saying 'treat yourself' all weekend",
    "Promising to go to bed at 10 PM and watching random conspiracy videos at 4 AM",
    "Asking 'are you mad at me?' 15 times until they actually get mad",
    "Putting 2 drops of milk back in the fridge so you don't have to throw the carton",
    "Driving with the check-engine light on and turning up the music to fix it",
    "Bringing a friend to a silent library who whispers at 90 decibels",
    "Ordering extra spicy food to look cool and immediately crying on bite one",
    "Returning a borrowed charger 6 months later with tape holding it together",
    "Saying 'I don't want any fries' then eating half of yours",
    "Opening the fridge 6 times expecting new food to magically appear",
    "Paying for next-day shipping and tracking the package every 4 minutes",
    "Telling a waiter 'you too' when they say 'enjoy your meal'",
    "Pretending to be asleep when someone asks you to help carry groceries",
    "Downloading a productivity app and spending 3 hours customizing the colors instead of working",
]

ALLOWED_EMOTIONS = {"smug", "confused", "shocked", "angry", "crying", "deadpan"}


def load_used_topics(path: Path) -> list[str]:
    return list(safe_read_json(path, {"topics": []}).get("topics", []))


def save_used_topic(path: Path, topic: str) -> None:
    topics = load_used_topics(path)
    if topic and topic not in topics:
        topics.append(topic)
    atomic_write_json(path, {"topics": topics})



def get_ceo_radar_hint() -> str:
    """Reads Master Empire CEO v6.0 directives & 8-Niche Competitor Radar angle (crash-safe)."""
    try:
        import json as _json
        from pathlib import Path as _Path
        p = _Path("config/ceo_directives.json")
        if not p.exists():
            return ""
        d = _json.loads(p.read_text(encoding="utf-8"))
        parts: list[str] = []
        angle = str((d.get("radar_opportunity") or {}).get("recommended_angle") or "").strip()
        if angle:
            parts.append(f"TRENDING NICHE DEMAND (100% original dog comedy banter, NEVER copy): {angle}")
        winners = [str(w) for w in (d.get("winner_hooks") or [])[-3:] if w]
        if winners:
            parts.append("PROVEN WINNER HOOKS TO EMULATE: " + " | ".join(winners))
        avoids = [str(a) for a in (d.get("avoid_lessons") or [])[-3:] if a]
        if avoids:
            parts.append("AVOID: " + " | ".join(avoids))
        return ("\n" + "\n".join(parts)) if parts else ""
    except Exception:
        return ""


def generate_comedy_dialogue(
    used_topics: list[str],
    pillar: str | None = None,
    feedback: str = "",
) -> dict[str, Any]:
    if not (os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GROQ_API_KEY", "").strip()):
        raise RuntimeError("Both GEMINI_API_KEY and GROQ_API_KEY are missing.")

    chosen_pillar = pillar if pillar in COMEDY_PILLARS else random.choice(list(COMEDY_PILLARS.keys()))
    pillar_desc = COMEDY_PILLARS[chosen_pillar]
    avoid = "\n".join(f"- {t}" for t in used_topics[-60:]) if used_topics else "None yet."
    fresh_seed = random.choice(FRESH_SCENARIO_SEEDS)

    prompt = f"""Write ONE cohesive, laugh-out-loud 30-45 second USA/Global YouTube Short comedy dialogue!

MANDATORY FRESH SCENARIO INSPIRATION FOR TODAY (use this or invent a completely NEW everyday situation — STRICTLY BANNED: 'Money vs Friends', 'Money vs Pizza', 'Cash vs Wi-Fi', '3-second countdown', 'AI Therapist fire', 'I forgive you'):
{fresh_seed}

COMEDY PILLAR:
{chosen_pillar}: {pillar_desc}

PREVIOUSLY COVERED (NEVER REPEAT):
{avoid}

{feedback}

MANDATORY VIRAL COMEDY RULES:
1. KALLAWAY COMEDY STRUCTURE (ZERO FLUFF):
   - Line 1 (FOUR S's HOOK — Subject, Stakes, Simple, Superclear): Drop straight into an absurdly relatable trap or rule in 1 punchy sentence!
   - Lines 2-3 (LOCK-IN ZONE): Speaker B tries to escape the logic, and Speaker A doubles down with even pettier proof.
   - Lines 8-9 (MID-VIDEO REHOOK — Attention Reset): Drop an unexpected mid-banter plot twist or counter-trap ("Wait, it gets worse—I already texted your mom about it.") so viewers stay glued!
   - Every single line MUST directly answer the previous line (tight logic flow, simple everyday words).
2. HUMAN-RELATABLE BEST-FRIEND BANTER ONLY: NEVER mention dog treats, bones, barking, or being dogs! Talk 100% like two hilarious Gen-Z/Millennial human best friends.
3. RAPID-FIRE PING-PONG: Write 14 to 18 snappy lines between Speaker "A" (Sassy Troll Shiba) and Speaker "B" (Confused Victim Pug). Total 90 to 135 spoken words.
4. FUNNY VISUAL GAG PER LINE ("visual_gag"): For EVERY line, write a vivid 6-12 word hilarious visual scene (e.g. "wearing tiny black sunglasses smirking evil in neon room", "panicking with paws on head beside smoking coffee laptop").
5. EMOTION & EMOJI: emotion in ["smug", "confused", "shocked", "angry", "crying", "deadpan"] and 1-2 expressive emojis.
6. HILARIOUS PLAYFUL ENDING CTA (LAST 1-2 LINES): The final line MUST be Speaker A breaking the fourth wall with a super funny, light-hearted meme comment/subscribe line — either a hilarious "what would you do if this happened to you? comment below" OR a silly, harmless viral meme mini-curse (e.g. "Comment what you would do and subscribe right now, or your phone charger will only work at a weird angle tonight!", "Hit subscribe right now or you will step in a wet spot wearing fresh socks tomorrow!", "Subscribe before I steal your Wi-Fi password, and comment who is right!"). Keep it 100% playful, absurd, and harmless — NEVER serious!

Return ONLY valid JSON:
{{
  "pillar": "{chosen_pillar}",
  "topic": "short unique topic slug",
  "title": "short funny curiosity title + emoji + #Shorts (max 64 chars)",
  "description": "1 hilarious extra punchline/context not said in video + tag your best friend CTA + 10 hashtags",
  "pinned_comment": "1 funny side-picking question with 1 emoji (e.g. Whose side are you on — Shiba or Pug? 😂👇)",
  "tags": ["funny shorts", "dog memes", "comedy", "... 12-15 USA tags"],
  "lines": [
    {{"speaker": "A", "text": "...", "emotion": "smug", "emoji": "😏", "visual_gag": "wearing tiny sunglasses smirking evil in cozy glowing room"}}
  ]
}}"""

    data = call_llm_json(
        system_prompt="You are a viral USA YouTube Shorts comedy writer. Return ONLY valid JSON.",
        user_prompt=prompt + get_ceo_radar_hint(),
        temperature=0.9,
        max_tokens=4500,
        tag="DoggoComedyScript",
    )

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
        gag = str(ln.get("visual_gag", "")).strip()[:110]
        clean_lines.append({"speaker": sp, "text": txt, "emotion": emo, "emoji": emoji, "visual_gag": gag})

    data["lines"] = clean_lines
    data["pillar"] = chosen_pillar
    if "#shorts" not in str(data.get("title", "")).lower():
        data["title"] = f"{str(data.get('title', 'Wait for the end 😂'))[:62].strip()} #Shorts"
    return data
