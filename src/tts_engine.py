"""
TTS Engine - Converts script lines to realistic speech using Edge-TTS (100% free).
Handles multi-speaker audio generation with natural pacing and pauses.
"""

import edge_tts
import asyncio
import os
import sys
import random
from pathlib import Path
from pydub import AudioSegment

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    HOST_A, HOST_B, OUTPUT_DIR,
    TTS_RATE, TTS_VOLUME,
    PAUSE_BETWEEN_SPEAKERS, OVERLAP_PROBABILITY
)


async def generate_line_audio(text: str, voice: str, output_path: str,
                                rate: str = TTS_RATE, volume: str = TTS_VOLUME):
    """Generate audio for a single line of dialogue."""
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        volume=volume,
    )
    await communicate.save(output_path)
    return output_path


async def generate_all_lines(lines: list, episode_id: str) -> list:
    """
    Generate audio files for all script lines.
    Returns list of dicts with audio file paths and metadata.
    """
    audio_dir = OUTPUT_DIR / "audio" / episode_id
    audio_dir.mkdir(parents=True, exist_ok=True)

    audio_files = []

    for i, line in enumerate(lines):
        speaker = line["speaker"]
        text = line["text"]

        # Map speaker to voice
        if speaker == HOST_A["name"]:
            voice = HOST_A["voice"]
        elif speaker == HOST_B["name"]:
            voice = HOST_B["voice"]
        else:
            print(f"[TTS] Unknown speaker '{speaker}', defaulting to Host A")
            voice = HOST_A["voice"]

        # Vary rate slightly for naturalness (+/- 3%)
        rate_variation = random.randint(-3, 3)
        rate = f"{'+' if rate_variation >= 0 else ''}{rate_variation}%"

        output_path = str(audio_dir / f"line_{i:04d}_{speaker}.mp3")

        print(f"[TTS] Generating line {i+1}/{len(lines)}: {speaker} ({len(text)} chars)")

        try:
            await generate_line_audio(text, voice, output_path, rate=rate)
            audio_files.append({
                "index": i,
                "speaker": speaker,
                "text": text,
                "audio_path": output_path,
                "voice": voice,
            })
        except Exception as e:
            print(f"[TTS] Error on line {i}: {e}")
            # Retry once with default settings
            try:
                await generate_line_audio(text, voice, output_path)
                audio_files.append({
                    "index": i,
                    "speaker": speaker,
                    "text": text,
                    "audio_path": output_path,
                    "voice": voice,
                })
            except Exception as e2:
                print(f"[TTS] Retry failed on line {i}: {e2}")
                continue

    print(f"[TTS] Generated {len(audio_files)}/{len(lines)} audio files")
    return audio_files


def mix_audio(audio_files: list, episode_id: str) -> str:
    """
    Mix all individual line audio files into a single podcast audio track.
    Adds natural pauses between speakers and occasional slight overlaps.
    """
    print(f"[AudioMix] Mixing {len(audio_files)} audio segments...")

    combined = AudioSegment.silent(duration=500)  # 0.5s intro silence

    prev_speaker = None

    for i, af in enumerate(audio_files):
        try:
            segment = AudioSegment.from_mp3(af["audio_path"])
        except Exception as e:
            print(f"[AudioMix] Error loading {af['audio_path']}: {e}")
            continue

        current_speaker = af["speaker"]

        if prev_speaker is not None:
            if current_speaker != prev_speaker:
                # Speaker change - add pause
                pause_ms = int(PAUSE_BETWEEN_SPEAKERS * 1000)
                # Vary pause naturally (200-600ms)
                pause_ms = random.randint(200, 600)

                # Small chance of overlap (makes it sound more natural)
                if random.random() < OVERLAP_PROBABILITY and len(combined) > 300:
                    # Overlap by trimming pause
                    overlap_ms = random.randint(50, 150)
                    combined = combined[:-overlap_ms]
                else:
                    combined += AudioSegment.silent(duration=pause_ms)
            else:
                # Same speaker continuing - shorter pause
                pause_ms = random.randint(100, 300)
                combined += AudioSegment.silent(duration=pause_ms)

        combined += segment
        prev_speaker = current_speaker

    # Add outro silence
    combined += AudioSegment.silent(duration=1000)

    # Normalize audio levels
    combined = normalize_audio(combined)

    # Export final mix
    output_path = str(OUTPUT_DIR / "audio" / f"{episode_id}_final.mp3")
    combined.export(output_path, format="mp3", bitrate="192k")

    duration_seconds = len(combined) / 1000
    print(f"[AudioMix] Final audio: {duration_seconds:.1f}s ({duration_seconds/60:.1f} min)")
    print(f"[AudioMix] Saved to: {output_path}")

    return output_path


def normalize_audio(audio: AudioSegment, target_dbfs: float = -16.0) -> AudioSegment:
    """Normalize audio to target volume level."""
    change_in_dbfs = target_dbfs - audio.dBFS
    return audio.apply_gain(change_in_dbfs)


def get_audio_duration(audio_path: str) -> float:
    """Get duration of audio file in seconds."""
    audio = AudioSegment.from_mp3(audio_path)
    return len(audio) / 1000.0


async def process_episode_audio(lines: list, episode_id: str) -> dict:
    """
    Full audio pipeline: generate all lines, then mix into final track.
    Returns dict with audio path and metadata.
    """
    # Generate individual line audio
    audio_files = await generate_all_lines(lines, episode_id)

    if not audio_files:
        raise RuntimeError("No audio files generated!")

    # Mix into final podcast audio
    final_audio_path = mix_audio(audio_files, episode_id)
    duration = get_audio_duration(final_audio_path)

    # Clean up individual line files to save space
    for af in audio_files:
        try:
            os.remove(af["audio_path"])
        except Exception:
            pass

    return {
        "audio_path": final_audio_path,
        "duration_seconds": duration,
        "duration_minutes": duration / 60,
        "line_count": len(audio_files),
    }


if __name__ == "__main__":
    # Quick test
    test_lines = [
        {"speaker": HOST_A["name"], "text": "Welcome back to The Financial Value! I'm Alex, and today we're diving into something wild.", "index": 0},
        {"speaker": HOST_B["name"], "text": "I'm Maya, and honestly, when I first saw this story, I couldn't believe it.", "index": 1},
        {"speaker": HOST_A["name"], "text": "Right? So basically, OpenAI just dropped a bombshell that nobody saw coming.", "index": 2},
    ]

    result = asyncio.run(process_episode_audio(test_lines, "test_001"))
    print(f"\nResult: {result}")
