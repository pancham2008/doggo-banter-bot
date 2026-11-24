"""YouTube Performance Analytics + 80/20 Comedy Pillar Optimizer + Viral Part-2 Trigger."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.upload_youtube import get_authenticated_service
from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("comedy_analytics")

COMEDY_TYPES = [
    "circular_logic_trap",
    "unhinged_ai_therapist",
    "petty_bestie_argument",
    "savage_bad_jokes",
    "petty_revenge_twist",
]

COMEDY_HOOKS = [
    "absurd_either_or",
    "chaotic_confession",
    "petty_rule_challenge",
    "fake_sweet_setup",
    "instant_roast",
]


def load_history(path: Path) -> list[dict[str, Any]]:
    data = safe_read_json(path, [])
    return data if isinstance(data, list) else []


def save_history(path: Path, history: list[dict[str, Any]]) -> None:
    atomic_write_json(path, history)


def _refresh_youtube_metrics(history: list[dict[str, Any]]) -> None:
    vids = [str(v.get("video_id", "")).strip() for v in history if v.get("video_id")]
    if not vids:
        return
    try:
        yt = get_authenticated_service()
        stats_map: dict[str, dict[str, int]] = {}
        for i in range(0, len(vids), 50):
            resp = yt.videos().list(part="statistics", id=",".join(vids[i : i + 50])).execute()
            for item in resp.get("items", []):
                st = item.get("statistics", {})
                stats_map[item["id"]] = {
                    "views": int(st.get("viewCount", 0) or 0),
                    "likes": int(st.get("likeCount", 0) or 0),
                    "comments": int(st.get("commentCount", 0) or 0),
                }
        for v in history:
            vid = v.get("video_id", "")
            if vid in stats_map:
                v.update(stats_map[vid])
                v["metrics_status"] = "live"
                v["score"] = v["views"] + v["likes"] * 12 + v["comments"] * 25
    except Exception as exc:
        logger.warning("YouTube metrics refresh skipped: %s", exc)


def analyze_channel_performance(
    history_path: Path,
    report_path: Path,
    strategy_path: Path,
    viewer_questions: list[str] | None = None,
) -> dict[str, Any]:
    history = load_history(history_path)
    _refresh_youtube_metrics(history)
    if history:
        save_history(history_path, history)

    totals = {
        "total_videos": len(history),
        "total_views": sum(int(v.get("views") or 0) for v in history),
        "total_likes": sum(int(v.get("likes") or 0) for v in history),
        "total_comments": sum(int(v.get("comments") or 0) for v in history),
    }

    pillar_scores: dict[str, list[float]] = {p: [] for p in COMEDY_TYPES}
    for v in history:
        p = v.get("pillar") or v.get("video_type")
        if p in pillar_scores and v.get("views") is not None:
            pillar_scores[p].append(float(v.get("score") or 0))

    avg_by_pillar = {
        p: (sum(vals) / len(vals) if vals else 0.0) for p, vals in pillar_scores.items()
    }
    best_pillar = max(avg_by_pillar, key=lambda k: avg_by_pillar[k]) if any(avg_by_pillar.values()) else COMEDY_TYPES[0]

    # Never repeat the exact same comedy pillar twice on the same day (guarantees 2 fresh Shorts/day!)
    today_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    used_today = {
        str(v.get("pillar") or v.get("video_type") or "")
        for v in history[-5:]
        if str(v.get("uploaded_at", "")).startswith(today_utc)
    }
    fresh_pillars = [p for p in COMEDY_TYPES if p not in used_today] or COMEDY_TYPES

    if any(avg_by_pillar.values()) and best_pillar in fresh_pillars and random.random() < 0.75:
        chosen_pillar = best_pillar
    else:
        chosen_pillar = random.choice(fresh_pillars)
    chosen_hook = random.choice(COMEDY_HOOKS)

    # Viral Part-2 detector (>= 2x average views and >= 200 views)
    part2_target = None
    live_views = [int(v.get("views") or 0) for v in history if v.get("views") is not None]
    avg_views = (sum(live_views) / len(live_views)) if live_views else 0.0
    if avg_views >= 100:
        for v in reversed(history[-15:]):
            if int(v.get("views") or 0) >= max(200, avg_views * 2.0) and not v.get("part2_done"):
                part2_target = v
                break

    vq_block = ""
    if viewer_questions:
        vq_block = "\nVIEWER COMMENT IDEAS TO INSPIRE A FUNNY SKIT:\n" + "\n".join(f"- {q}" for q in viewer_questions[:4])

    part2_block = ""
    if part2_target:
        part2_block = f"\nVIRAL PART-2 REQUEST: Create a hilarious Part-2 sequel to our viral Short '{part2_target.get('title')}' (topic: {part2_target.get('topic')})!"

    feedback_text = (
        f"CHANNEL ANALYTICS STRATEGY (80/20 Growth Engine):\n"
        f"- Target Comedy Pillar: {chosen_pillar} (Current Top Winner: {best_pillar})\n"
        f"- Target Hook Style: {chosen_hook}{part2_block}{vq_block}"
    )

    report = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "totals": totals,
        "best_pillar": best_pillar,
        "avg_by_pillar": avg_by_pillar,
    }
    atomic_write_json(report_path, report, create_backup=False)
    atomic_write_json(
        strategy_path,
        {
            "updated_at": report["updated_at"],
            "best_pillar": best_pillar,
            "chosen_pillar": chosen_pillar,
            "chosen_hook": chosen_hook,
            "active_pillars": COMEDY_TYPES,
        },
        create_backup=False,
    )

    return {
        "chosen_type": chosen_pillar,
        "chosen_hook": chosen_hook,
        "best_type": best_pillar,
        "best_hook": chosen_hook,
        "part2_target": part2_target,
        "totals": totals,
        "feedback_text": feedback_text,
    }
