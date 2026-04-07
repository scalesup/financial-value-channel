"""
Master Pipeline - Orchestrates the entire AI podcast production workflow.
This is the main entry point that runs everything end-to-end:

1. Find trending topics
2. Generate podcast scripts
3. QA review scripts
4. Generate audio (Edge-TTS)
5. Build videos (FFmpeg)
6. Extract Shorts
7. QA review everything
8. Upload to YouTube

Run: python -m src.pipeline
"""

import asyncio
import json
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    EPISODES_PER_DAY, SHORTS_PER_EPISODE, OUTPUT_DIR, ASSETS_DIR,
    PODCAST_NAME, HOST_A, HOST_B
)
from src.topic_finder import get_topics
from src.script_generator import generate_script, generate_title_and_description
from src.tts_engine import process_episode_audio
from src.video_builder import build_long_form_video, create_host_screen
from src.shorts_creator import create_shorts, generate_short_metadata
from src.qa_agent import qa_script, qa_audio, qa_video, qa_full_episode
from src.youtube_uploader import upload_episode_with_shorts


def ensure_assets():
    """Ensure host screen image exists."""
    host_screen = ASSETS_DIR / "host_screen.png"
    if not host_screen.exists():
        print("[Pipeline] Creating host screen image...")
        create_host_screen(str(host_screen))
    return str(host_screen)


async def produce_episode(topic: dict, episode_number: int,
                          host_screen: str, upload: bool = True) -> dict:
    """
    Produce a single podcast episode end-to-end.
    Returns result dict with paths and metadata.
    """
    episode_id = f"ep{episode_number:04d}_{datetime.now().strftime('%Y%m%d_%H%M')}"
    print(f"\n{'='*70}")
    print(f"  PRODUCING EPISODE: {episode_id}")
    print(f"  TOPIC: {topic['title']}")
    print(f"{'='*70}\n")

    result = {
        "episode_id": episode_id,
        "topic": topic["title"],
        "started_at": datetime.now().isoformat(),
        "status": "in_progress"
    }

    try:
        # ── STEP 1: Generate Script ──────────────────────────────────
        print("\n[Pipeline] STEP 1/7: Generating podcast script...")
        script_data = generate_script(topic, episode_number)

        # ── STEP 2: QA Review Script ─────────────────────────────────
        print("\n[Pipeline] STEP 2/7: QA reviewing script...")
        script_qa = qa_script(script_data)

        if not script_qa.passed:
            print("[Pipeline] Script failed QA! Regenerating...")
            # Retry once with a different temperature
            script_data = generate_script(topic, episode_number)
            script_qa = qa_script(script_data)

            if not script_qa.passed:
                result["status"] = "failed"
                result["error"] = "Script failed QA twice"
                print("[Pipeline] Script failed QA on retry. Skipping episode.")
                return result

        # Save script for reference
        script_path = OUTPUT_DIR / "scripts" / f"{episode_id}.json"
        with open(script_path, "w") as f:
            json.dump({
                "metadata": script_data["metadata"],
                "lines": script_data["lines"],
            }, f, indent=2)

        # ── STEP 3: Generate Audio ───────────────────────────────────
        print("\n[Pipeline] STEP 3/7: Generating podcast audio...")
        audio_data = await process_episode_audio(
            script_data["lines"], episode_id
        )

        # ── STEP 4: QA Review Audio ──────────────────────────────────
        print("\n[Pipeline] STEP 4/7: QA reviewing audio...")
        audio_qa = qa_audio(audio_data)

        if not audio_qa.passed:
            result["status"] = "failed"
            result["error"] = "Audio failed QA"
            print("[Pipeline] Audio failed QA. Skipping episode.")
            return result

        # ── STEP 5: Build Long-Form Video ────────────────────────────
        print("\n[Pipeline] STEP 5/7: Building long-form video...")
        video_path = build_long_form_video(
            audio_path=audio_data["audio_path"],
            episode_id=episode_id,
            background_image=host_screen,
        )

        # ── STEP 6: Create Shorts ────────────────────────────────────
        print("\n[Pipeline] STEP 6/7: Creating YouTube Shorts...")
        shorts = create_shorts(
            audio_path=audio_data["audio_path"],
            script_lines=script_data["lines"],
            episode_id=episode_id,
            background_image=host_screen,
        )

        # ── STEP 7: Final QA ────────────────────────────────────────
        print("\n[Pipeline] STEP 7/7: Running final QA...")
        final_qa = qa_full_episode(script_data, audio_data, video_path)

        if not final_qa["passed"]:
            result["status"] = "failed_qa"
            result["qa_results"] = final_qa
            print("[Pipeline] Episode failed final QA. Not uploading.")
            return result

        # ── Generate YouTube Metadata ────────────────────────────────
        yt_meta = generate_title_and_description(topic, script_data["script"])

        # ── Upload to YouTube ────────────────────────────────────────
        if upload:
            print("\n[Pipeline] Uploading to YouTube...")
            try:
                # Prepare shorts metadata
                for short in shorts:
                    short_meta = generate_short_metadata(short, yt_meta["title"])
                    short["title"] = short_meta["title"]
                    short["description"] = short_meta["description"]

                upload_results = upload_episode_with_shorts(
                    episode_video=video_path,
                    episode_title=yt_meta["title"],
                    episode_description=yt_meta["description"],
                    shorts=shorts,
                )
                result["upload_results"] = upload_results
            except Exception as e:
                print(f"[Pipeline] Upload failed: {e}")
                result["upload_error"] = str(e)
        else:
            print("[Pipeline] Upload disabled. Videos saved locally.")

        # ── Complete ─────────────────────────────────────────────────
        result.update({
            "status": "completed",
            "video_path": video_path,
            "audio_path": audio_data["audio_path"],
            "shorts_count": len(shorts),
            "script_word_count": script_data["metadata"]["word_count"],
            "audio_duration_min": audio_data["duration_minutes"],
            "qa_score": final_qa["overall_score"],
            "completed_at": datetime.now().isoformat(),
            "youtube_title": yt_meta["title"],
        })

        print(f"\n{'='*70}")
        print(f"  EPISODE COMPLETE: {episode_id}")
        print(f"  Title: {yt_meta['title']}")
        print(f"  Duration: {audio_data['duration_minutes']:.1f} min")
        print(f"  Shorts: {len(shorts)}")
        print(f"  QA Score: {final_qa['overall_score']:.0f}/100")
        print(f"{'='*70}\n")

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        result["traceback"] = traceback.format_exc()
        print(f"[Pipeline] ERROR: {e}")
        traceback.print_exc()

    return result


async def run_daily_pipeline(upload: bool = True):
    """
    Run the full daily production pipeline.
    Creates EPISODES_PER_DAY episodes with shorts.
    """
    print(f"\n{'#'*70}")
    print(f"  AI PODCAST AUTOPILOT - Daily Run")
    print(f"  {PODCAST_NAME}")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Episodes to produce: {EPISODES_PER_DAY}")
    print(f"{'#'*70}\n")

    # Ensure assets exist
    host_screen = ensure_assets()

    # Find today's topics
    print("[Pipeline] Finding today's trending topics...")
    topics = get_topics(count=EPISODES_PER_DAY)

    if not topics:
        print("[Pipeline] ERROR: No topics found! Aborting.")
        return []

    # Track episode counter (would persist in production)
    episode_counter_file = OUTPUT_DIR / "episode_counter.txt"
    try:
        episode_number = int(episode_counter_file.read_text().strip())
    except Exception:
        episode_number = 1

    # Produce each episode
    results = []
    for i, topic in enumerate(topics):
        print(f"\n[Pipeline] Episode {i+1}/{len(topics)}")
        result = await produce_episode(
            topic=topic,
            episode_number=episode_number + i,
            host_screen=host_screen,
            upload=upload,
        )
        results.append(result)

    # Update counter
    episode_counter_file.write_text(str(episode_number + len(topics)))

    # Save run log
    log_path = OUTPUT_DIR / f"run_log_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
    with open(log_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    # Summary
    completed = sum(1 for r in results if r["status"] == "completed")
    failed = sum(1 for r in results if r["status"] != "completed")
    print(f"\n{'#'*70}")
    print(f"  DAILY RUN COMPLETE")
    print(f"  Completed: {completed}/{len(results)}")
    print(f"  Failed: {failed}")
    print(f"  Log: {log_path}")
    print(f"{'#'*70}\n")

    return results


def main():
    """CLI entry point."""
    import argparse
    parser = argparse.ArgumentParser(description="AI Podcast Autopilot Pipeline")
    parser.add_argument("--no-upload", action="store_true",
                       help="Skip YouTube upload (generate content only)")
    parser.add_argument("--episodes", type=int, default=None,
                       help="Override number of episodes to produce")
    args = parser.parse_args()

    if args.episodes:
        import config
        config.EPISODES_PER_DAY = args.episodes

    results = asyncio.run(run_daily_pipeline(upload=not args.no_upload))

    # Exit with error if any episodes failed
    if any(r["status"] != "completed" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
