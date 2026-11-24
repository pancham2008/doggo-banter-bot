"""@DoggoLogic — Zero-Cost USA 2-Character Comedy Banter Shorts Factory (Daily 2 Shorts)."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.channel_ceo_agent import run_ceo_channel_audit
from src.flaw_hunter_fixer_agents import run_comedy_hunter_and_fixer
from src.generate_script import generate_comedy_dialogue, load_used_topics, save_used_topic
from src.generate_voice import generate_dual_voiceover
from src.notify_telegram import send_failure_alert, send_telegram_report
from src.render_video import render_banter_video
from src.reply_comments import auto_reply_recent_comments
from src.upload_youtube import upload_short
from src.utils import atomic_write_json, cleanup_temp_outputs, get_logger, safe_read_json

logger = get_logger("main")


def main() -> None:
    parser = argparse.ArgumentParser(description="USA 2-Character Comedy Banter Shorts Factory")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    config = safe_read_json(root / args.config, {})
    used_topics_path = root / "used_topics.json"
    history_path = root / "video_history.json"
    replied_path = root / "replied_comments.json"
    ceo_log_path = root / "ceo_decisions.json"
    out_dir = root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    stage = "init"
    try:
        history = safe_read_json(history_path, [])
        stage = "comments"
        auto_reply_recent_comments(
            history,
            replied_path,
            max_replies_per_run=int(config.get("comment_moderation", {}).get("max_replies_per_run", 8)),
            enabled=bool(config.get("comment_moderation", {}).get("enabled", True)),
        )

        stage = "ceo_audit"
        ceo_res = run_ceo_channel_audit(history, ceo_log_path, config.get("ceo_agent", {}), dry_run=args.dry_run)
        if ceo_res["actions"] and not args.dry_run:
            atomic_write_json(history_path, history)

        stage = "comedy_script"
        used_topics = load_used_topics(used_topics_path)
        meta = generate_comedy_dialogue(used_topics=used_topics)
        hf = run_comedy_hunter_and_fixer(meta, min_score=float(config.get("quality_manager", {}).get("min_score", 8.6)))
        logger.info("Comedy Hunter+Fixer: %.1f/10 | %s", hf["score"], hf["verdict"])

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        mp3_path = out_dir / f"voice_{stamp}.mp3"
        tl_path = out_dir / f"timeline_{stamp}.json"
        mp4_path = out_dir / f"short_{stamp}.mp4"

        stage = "dual_voice"
        timeline = generate_dual_voiceover(
            lines=meta["lines"],
            mp3_path=mp3_path,
            timeline_json_path=tl_path,
            voice_a=config.get("voice_a", "en-US-AvaMultilingualNeural"),
            voice_a_rate=config.get("voice_a_rate", "+10%"),
            voice_a_pitch=config.get("voice_a_pitch", "+8Hz"),
            voice_b=config.get("voice_b", "en-US-BrianMultilingualNeural"),
            voice_b_rate=config.get("voice_b_rate", "+8%"),
            voice_b_pitch=config.get("voice_b_pitch", "+4Hz"),
        )

        stage = "render_video"
        vcfg = config.get("video", {})
        render_banter_video(
            audio_path=mp3_path,
            timeline=timeline,
            output_mp4=mp4_path,
            brand_tag=vcfg.get("brand_tag", config.get("channel_handle", "@DoggoLogic")),
            bgm_volume=float(vcfg.get("bgm_volume", 0.14)),
            gl_renderer=str(vcfg.get("gl_renderer", "swangle")),
        )

        if args.dry_run:
            logger.info("Dry-run complete -> %s", mp4_path.name)
            cleanup_temp_outputs(out_dir, keep_latest=2)
            return

        stage = "youtube_upload"
        wait_mins = int(os.environ.get("UNLISTED_WAIT_MINUTES", str(config.get("unlisted_wait_minutes", 12))))
        tags = list(dict.fromkeys(list(meta.get("tags", [])) + list(config.get("default_tags", []))))[:15]
        result = upload_short(
            video_path=mp4_path,
            title=meta["title"],
            description=meta["description"],
            tags=tags,
            privacy_status=config.get("privacy_status", "public"),
            category_id=str(config.get("category_id", "23")),
            made_for_kids=bool(config.get("made_for_kids", False)),
            unlisted_wait_minutes=wait_mins,
            schedule_ist_hour=config.get("publish_ist_hour", 6),
            history=history,
            topic=meta["topic"],
        )
        save_used_topic(used_topics_path, meta["topic"])
        history.append(
            {
                "video_id": result.get("video_id", ""),
                "url": result.get("url", ""),
                "topic": meta["topic"],
                "title": meta["title"],
                "pillar": meta.get("pillar", ""),
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
                "privacy_status": result.get("privacy_status", "public"),
            }
        )
        atomic_write_json(history_path, history)

        stage = "telegram_report"
        send_telegram_report(
            title=f"[COMEDY {hf['score']}/10] {meta['title']}",
            topic=f"[{meta.get('pillar')}] {meta['topic']}",
            url=result.get("url", ""),
            hook_style=meta.get("pillar", "banter"),
            is_part2=False,
            best_hook=meta.get("pillar", "banter"),
            totals={"total_videos": len(history), "total_views": 0, "total_likes": 0, "total_comments": 0},
            privacy_status=result.get("processing_status", "public"),
        )
        cleanup_temp_outputs(out_dir, keep_latest=2)
    except Exception as exc:
        logger.error("Pipeline failed at '%s': %s", stage, exc)
        send_failure_alert(stage, str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
