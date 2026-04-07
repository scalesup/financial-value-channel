"""
Video Builder - Creates YouTube-ready podcast videos using FFmpeg.
Combines host images + audio + waveform visualization.
Completely free, no paid tools needed.
"""

import subprocess
import os
import sys
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS,
    SHORTS_WIDTH, SHORTS_HEIGHT, SHORT_MAX_SECONDS,
    WAVEFORM_COLOR, OUTPUT_DIR, ASSETS_DIR,
    PODCAST_NAME
)


def check_ffmpeg():
    """Verify FFmpeg is installed."""
    try:
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
        if result.returncode == 0:
            print("[VideoBuilder] FFmpeg found")
            return True
    except FileNotFoundError:
        pass
    raise RuntimeError("FFmpeg not found! Install it: brew install ffmpeg (Mac) or apt install ffmpeg (Linux)")


def create_host_screen(output_path: str, host_a_image: str = None, host_b_image: str = None):
    """
    Create the podcast host screen image using FFmpeg/ImageMagick.
    If host images don't exist, creates a styled text-only background.
    """
    host_a_img = host_a_image or str(ASSETS_DIR / "host_a.png")
    host_b_img = host_b_image or str(ASSETS_DIR / "host_b.png")

    has_host_images = os.path.exists(host_a_img) and os.path.exists(host_b_img)

    if has_host_images:
        # Complex layout: gradient bg + two host photos + podcast name
        filter_complex = (
            # Create gradient background
            f"color=c=#0d1117:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:d=1[bg];"
            # Scale host images
            f"[1:v]scale=480:640:force_original_aspect_ratio=decrease,pad=480:640:(ow-iw)/2:(oh-ih)/2:color=#0d1117[ha];"
            f"[2:v]scale=480:640:force_original_aspect_ratio=decrease,pad=480:640:(ow-iw)/2:(oh-ih)/2:color=#0d1117[hb];"
            # Add rounded border effect to hosts
            f"[ha]pad=500:660:10:10:color=#00d4ff[ha_border];"
            f"[hb]pad=500:660:10:10:color=#00d4ff[hb_border];"
            # Overlay hosts on background
            f"[bg][ha_border]overlay=250:180[tmp1];"
            f"[tmp1][hb_border]overlay=1170:180[tmp2];"
            # Add podcast name text
            f"[tmp2]drawtext=text='{PODCAST_NAME}'"
            f":fontsize=64:fontcolor=white"
            f":x=(w-text_w)/2:y=80"
            f":borderw=2:bordercolor=#00d4ff[final]"
        )

        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=#0d1117:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:d=1",
            "-i", host_a_img,
            "-i", host_b_img,
            "-filter_complex", filter_complex,
            "-map", "[final]",
            "-frames:v", "1",
            output_path
        ]
    else:
        # Simple but professional text-based screen
        filter_complex = (
            f"color=c=#0d1117:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:d=1,"
            f"drawtext=text='{PODCAST_NAME}'"
            f":fontsize=80:fontcolor=white"
            f":x=(w-text_w)/2:y=(h-text_h)/2-60"
            f":borderw=3:bordercolor=#00d4ff,"
            f"drawtext=text='AI News . Business . Future'"
            f":fontsize=36:fontcolor=#888888"
            f":x=(w-text_w)/2:y=(h-text_h)/2+60"
        )

        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", filter_complex,
            "-frames:v", "1",
            output_path
        ]

    print(f"[VideoBuilder] Creating host screen...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        # Fallback: create simple solid color background
        print(f"[VideoBuilder] Complex screen failed, creating simple background")
        cmd_simple = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i",
            f"color=c=#0d1117:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:d=1",
            "-frames:v", "1",
            output_path
        ]
        subprocess.run(cmd_simple, capture_output=True, text=True, check=True)

    print(f"[VideoBuilder] Host screen saved: {output_path}")
    return output_path


def build_long_form_video(audio_path: str, episode_id: str,
                          background_image: str = None) -> str:
    """
    Build a full-length podcast video with:
    - Static host image background
    - Audio waveform visualization overlay
    - Proper encoding for YouTube

    Returns path to the output video file.
    """
    check_ffmpeg()

    output_path = str(OUTPUT_DIR / "long_form" / f"{episode_id}.mp4")

    # Create or use host screen
    bg_image = background_image or str(ASSETS_DIR / "host_screen.png")
    if not os.path.exists(bg_image):
        create_host_screen(bg_image)

    # Get audio duration
    probe_cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", audio_path
    ]
    probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
    duration = float(json.loads(probe_result.stdout)["format"]["duration"])

    print(f"[VideoBuilder] Building video: {duration:.0f}s ({duration/60:.1f} min)")

    # Build video with waveform overlay
    # The showwaves filter creates a real-time audio visualization
    filter_complex = (
        # Loop the background image for the duration of the audio
        f"[0:v]loop=loop=-1:size=1:start=0,trim=duration={duration},setpts=PTS-STARTPTS,fps={VIDEO_FPS}[bg];"
        # Create waveform from audio
        f"[1:a]showwaves=s={VIDEO_WIDTH}x120:mode=cline:rate={VIDEO_FPS}"
        f":colors={WAVEFORM_COLOR}:scale=sqrt[wave];"
        # Add semi-transparent dark background behind waveform
        f"color=c=#000000@0.6:s={VIDEO_WIDTH}x140[wave_bg];"
        # Overlay waveform bg at bottom
        f"[bg][wave_bg]overlay=0:{VIDEO_HEIGHT-160}[tmp1];"
        # Overlay waveform on top
        f"[tmp1][wave]overlay=0:{VIDEO_HEIGHT-150}[final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", bg_image,     # Background image
        "-i", audio_path,                   # Audio
        "-filter_complex", filter_complex,
        "-map", "[final]",                  # Video from filter
        "-map", "1:a",                      # Audio from input
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-shortest",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",          # Web optimization
        output_path
    ]

    print(f"[VideoBuilder] Encoding video (this may take a few minutes)...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[VideoBuilder] FFmpeg error: {result.stderr[:500]}")
        # Fallback: simpler encoding without waveform
        print("[VideoBuilder] Retrying with simpler encoding...")
        cmd_simple = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", bg_image,
            "-i", audio_path,
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            output_path
        ]
        subprocess.run(cmd_simple, capture_output=True, text=True, check=True)

    # Verify output exists and has reasonable size
    if os.path.exists(output_path):
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"[VideoBuilder] Video created: {output_path} ({size_mb:.1f} MB)")
    else:
        raise RuntimeError(f"Video creation failed: {output_path}")

    return output_path


def build_short_video(audio_path: str, start_seconds: float,
                      duration_seconds: float, short_id: str,
                      background_image: str = None) -> str:
    """
    Build a YouTube Short (vertical video) from a segment of the podcast.
    Crops/reformats to 1080x1920 vertical format.
    """
    check_ffmpeg()

    output_path = str(OUTPUT_DIR / "shorts" / f"{short_id}.mp4")
    duration_seconds = min(duration_seconds, SHORT_MAX_SECONDS)

    bg_image = background_image or str(ASSETS_DIR / "host_screen.png")
    if not os.path.exists(bg_image):
        create_host_screen(bg_image)

    # For shorts: crop center of landscape image and add waveform
    filter_complex = (
        # Loop and crop background to vertical
        f"[0:v]loop=loop=-1:size=1:start=0,"
        f"trim=duration={duration_seconds},setpts=PTS-STARTPTS,"
        f"fps={VIDEO_FPS},"
        f"scale={SHORTS_WIDTH}:{SHORTS_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={SHORTS_WIDTH}:{SHORTS_HEIGHT}[bg];"
        # Waveform for vertical format
        f"[1:a]showwaves=s={SHORTS_WIDTH}x100:mode=cline:rate={VIDEO_FPS}"
        f":colors={WAVEFORM_COLOR}:scale=sqrt[wave];"
        # Overlay waveform at bottom
        f"[bg][wave]overlay=0:{SHORTS_HEIGHT-120}[final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", bg_image,
        "-ss", str(start_seconds),
        "-i", audio_path,
        "-t", str(duration_seconds),
        "-filter_complex", filter_complex,
        "-map", "[final]",
        "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        output_path
    ]

    print(f"[VideoBuilder] Building Short: {start_seconds:.0f}s - {start_seconds + duration_seconds:.0f}s")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[VideoBuilder] Short encoding error: {result.stderr[:300]}")
        # Simpler fallback
        cmd_simple = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", bg_image,
            "-ss", str(start_seconds),
            "-i", audio_path,
            "-t", str(duration_seconds),
            "-vf", f"scale={SHORTS_WIDTH}:{SHORTS_HEIGHT}:force_original_aspect_ratio=increase,crop={SHORTS_WIDTH}:{SHORTS_HEIGHT}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-pix_fmt", "yuv420p",
            output_path
        ]
        subprocess.run(cmd_simple, capture_output=True, text=True, check=True)

    if os.path.exists(output_path):
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"[VideoBuilder] Short created: {output_path} ({size_mb:.1f} MB)")

    return output_path


if __name__ == "__main__":
    check_ffmpeg()
    # Create a test host screen
    test_screen = str(ASSETS_DIR / "host_screen.png")
    create_host_screen(test_screen)
    print(f"Test screen created: {test_screen}")
