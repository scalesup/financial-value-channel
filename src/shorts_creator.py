"""
Shorts Creator - Extracts the most engaging clips from long-form podcast episodes.
Uses Gemini to identify the best moments, then creates vertical YouTube Shorts.
"""

import google.generativeai as genai
import json
import re
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    GEMINI_API_KEY, HOST_A, HOST_B, PODCAST_NAME,
    SHORTS_PER_EPISODE, SHORT_MAX_SECONDS, OUTPUT_DIR
)
from src.video_builder import build_short_video
from src.tts_engine import get_audio_duration

genai.configure(api_key=GEMINI_API_KEY)


def find_best_clips(script_lines: list, audio_duration: float) -> list:
    """
    Use Gemini to analyze the script and find the best moments for Shorts.
    Returns list of clip definitions with estimated timestamps.
    """
    # Build a simplified script with estimated timestamps
    words_per_second = 2.5  # Average speaking rate
    script_with_times = []
    current_time = 0.0

    for line in script_lines:
        word_count = len(line["text"].split())
        duration = word_count / words_per_second
        script_with_times.append({
            "speaker": line["speaker"],
            "text": line["text"][:200],  # Truncate for prompt size
            "est_start": current_time,
            "est_end": current_time + duration,
            "index": line["index"]
        })
        current_time += duration + 0.4  # Add pause estimate

    # Format for Gemini
    script_text = "\n".join([
        f"[{s['est_start']:.0f}s] {s['speaker']}: {s['text']}"
        for s in script_with_times
    ])

    prompt = f"""Analyze this podcast script and find the {SHORTS_PER_EPISODE} BEST moments for YouTube Shorts (max {SHORT_MAX_SECONDS} seconds each).

SCRIPT:
{script_text}

TOTAL AUDIO DURATION: {audio_duration:.0f} seconds

Find clips that are:
1. Self-contained (make sense without context)
2. Emotionally engaging (surprising, funny, controversial)
3. Have a clear hook in the first 3 seconds
4. End with impact (punchline, revelation, question)
5. Feature back-and-forth between hosts (not monologues)

For each clip, return:
- start_seconds: when the clip starts
- duration_seconds: how long (30-{SHORT_MAX_SECONDS} seconds)
- hook: the first thing the viewer hears (must grab attention)
- title: a viral-worthy Short title (under 50 chars)

Return as JSON array:
[{{"start_seconds": 120, "duration_seconds": 45, "hook": "...", "title": "..."}}]

Return ONLY the JSON array, no other text."""

    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(prompt)

    try:
        text = response.text.strip()
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        clips = json.loads(text)

        # Validate and sanitize clips
        valid_clips = []
        for clip in clips:
            start = float(clip.get("start_seconds", 0))
            duration = float(clip.get("duration_seconds", 45))
            duration = min(duration, SHORT_MAX_SECONDS)

            # Ensure clip doesn't exceed audio duration
            if start + duration > audio_duration:
                duration = audio_duration - start
                if duration < 20:  # Too short
                    continue

            valid_clips.append({
                "start_seconds": start,
                "duration_seconds": duration,
                "hook": clip.get("hook", ""),
                "title": clip.get("title", f"Financial Value Clip")[:50],
            })

        return valid_clips[:SHORTS_PER_EPISODE]

    except (json.JSONDecodeError, Exception) as e:
        print(f"[ShortsCreator] Error parsing clips: {e}")
        # Fallback: evenly spaced clips
        return generate_fallback_clips(audio_duration)


def generate_fallback_clips(audio_duration: float) -> list:
    """Generate evenly-spaced clips as fallback."""
    clips = []
    segment_length = audio_duration / (SHORTS_PER_EPISODE + 1)

    for i in range(SHORTS_PER_EPISODE):
        start = segment_length * (i + 0.5)
        clips.append({
            "start_seconds": start,
            "duration_seconds": min(50, SHORT_MAX_SECONDS),
            "hook": "",
            "title": f"AI Insight #{i+1}",
        })

    return clips


def create_shorts(audio_path: str, script_lines: list,
                  episode_id: str, background_image: str = None) -> list:
    """
    Full shorts pipeline: find best moments, create vertical videos.
    Returns list of created short video paths with metadata.
    """
    audio_duration = get_audio_duration(audio_path)
    print(f"[ShortsCreator] Analyzing {audio_duration:.0f}s episode for best clips...")

    # Find best moments using AI
    clips = find_best_clips(script_lines, audio_duration)
    print(f"[ShortsCreator] Found {len(clips)} clips to extract")

    shorts = []
    for i, clip in enumerate(clips):
        short_id = f"{episode_id}_short_{i+1}"

        try:
            video_path = build_short_video(
                audio_path=audio_path,
                start_seconds=clip["start_seconds"],
                duration_seconds=clip["duration_seconds"],
                short_id=short_id,
                background_image=background_image,
            )

            shorts.append({
                "video_path": video_path,
                "title": clip["title"],
                "hook": clip["hook"],
                "start_seconds": clip["start_seconds"],
                "duration_seconds": clip["duration_seconds"],
                "short_id": short_id,
            })

            print(f"[ShortsCreator] Short {i+1}/{len(clips)}: '{clip['title']}' ({clip['duration_seconds']:.0f}s)")

        except Exception as e:
            print(f"[ShortsCreator] Error creating short {i+1}: {e}")
            continue

    print(f"[ShortsCreator] Created {len(shorts)} shorts from episode {episode_id}")
    return shorts


def generate_short_metadata(short: dict, episode_title: str) -> dict:
    """Generate YouTube metadata for a Short."""
    return {
        "title": f"{short['title']} | {PODCAST_NAME} #Shorts",
        "description": (
            f"Clip from {PODCAST_NAME}: {episode_title}\n\n"
            f"Watch the full episode on our channel!\n\n"
            f"#AI #ArtificialIntelligence #Shorts #TechNews #AIPodcast"
        ),
        "tags": ["AI", "Shorts", "podcast", "tech", "artificial intelligence"],
        "category_id": "28",
    }


if __name__ == "__main__":
    print("[ShortsCreator] Module loaded successfully")
    # Would test with actual audio file
