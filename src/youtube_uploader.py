"""
YouTube Uploader - Automated video upload to YouTube via Data API v3.
Handles OAuth refresh, metadata, thumbnails, and disclosure.
Free to use (YouTube API has generous quotas for uploads).
"""

import os
import sys
import json
import time
import httplib2
from datetime import datetime, timedelta

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN,
    YOUTUBE_CATEGORY_ID, YOUTUBE_PRIVACY, YOUTUBE_TAGS, PODCAST_NAME
)

# YouTube API scopes
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube"]

# Maximum retries for upload
MAX_RETRIES = 3
RETRY_DELAY = 5


def get_youtube_service():
    """Build authenticated YouTube API service using refresh token."""
    if not all([YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN]):
        raise RuntimeError(
            "YouTube API credentials not configured!\n"
            "Set YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN "
            "as environment variables or GitHub Secrets.\n"
            "See README.md for setup instructions."
        )

    credentials = Credentials(
        token=None,
        refresh_token=YOUTUBE_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YOUTUBE_CLIENT_ID,
        client_secret=YOUTUBE_CLIENT_SECRET,
        scopes=SCOPES,
    )

    # Refresh the access token
    credentials.refresh(Request())

    return build("youtube", "v3", credentials=credentials)


def upload_video(video_path: str, title: str, description: str,
                 tags: list = None, category_id: str = None,
                 privacy: str = None, is_short: bool = False) -> dict:
    """
    Upload a video to YouTube.

    Returns dict with video ID and URL on success.
    """
    youtube = get_youtube_service()

    # AI content disclosure notice (required by YouTube 2026 policy)
    ai_disclosure = (
        "\n\n---\n"
        "This podcast is AI-generated using text-to-speech technology. "
        "Content is researched and scripted with AI assistance. "
        "All opinions expressed are generated and do not constitute professional advice."
    )

    full_description = description + ai_disclosure

    body = {
        "snippet": {
            "title": title[:100],  # YouTube max 100 chars
            "description": full_description[:5000],  # YouTube max 5000 chars
            "tags": (tags or YOUTUBE_TAGS)[:500],
            "categoryId": category_id or YOUTUBE_CATEGORY_ID,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": privacy or YOUTUBE_PRIVACY,
            "selfDeclaredMadeForKids": False,
            # AI content disclosure flag
            "containsSyntheticMedia": True,
        },
    }

    # If it's a Short, add to Shorts shelf
    if is_short:
        body["snippet"]["title"] = title[:100]
        if "#Shorts" not in title:
            body["snippet"]["title"] = f"{title[:90]} #Shorts"

    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        resumable=True,
        chunksize=10 * 1024 * 1024,  # 10MB chunks
    )

    print(f"[YouTube] Uploading: {title}")
    print(f"[YouTube] File: {video_path}")

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    # Execute upload with retry logic
    response = None
    for attempt in range(MAX_RETRIES):
        try:
            status, response = request.next_chunk()
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    print(f"[YouTube] Upload progress: {progress}%")

            video_id = response["id"]
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            print(f"[YouTube] Upload complete! {video_url}")

            return {
                "video_id": video_id,
                "url": video_url,
                "title": title,
                "uploaded_at": datetime.now().isoformat(),
            }

        except Exception as e:
            print(f"[YouTube] Upload attempt {attempt + 1} failed: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))
            else:
                raise RuntimeError(f"Upload failed after {MAX_RETRIES} attempts: {e}")


def schedule_video(video_path: str, title: str, description: str,
                   publish_at: datetime, **kwargs) -> dict:
    """Upload video as private and schedule it for future publication."""
    result = upload_video(
        video_path=video_path,
        title=title,
        description=description,
        privacy="private",
        **kwargs
    )

    # Set scheduled publish time
    youtube = get_youtube_service()
    youtube.videos().update(
        part="status",
        body={
            "id": result["video_id"],
            "status": {
                "privacyStatus": "private",
                "publishAt": publish_at.isoformat() + "Z",
            }
        }
    ).execute()

    result["scheduled_for"] = publish_at.isoformat()
    print(f"[YouTube] Scheduled for: {publish_at}")
    return result


def upload_episode_with_shorts(episode_video: str, episode_title: str,
                                episode_description: str,
                                shorts: list) -> dict:
    """
    Upload a full episode and its associated shorts.
    Spaces out uploads to avoid rate limits.
    """
    results = {"episode": None, "shorts": []}

    # Upload main episode
    try:
        results["episode"] = upload_video(
            video_path=episode_video,
            title=episode_title,
            description=episode_description,
            is_short=False,
        )
    except Exception as e:
        print(f"[YouTube] Episode upload failed: {e}")
        results["episode_error"] = str(e)

    # Space out shorts uploads (avoid rate limits)
    for i, short in enumerate(shorts):
        time.sleep(30)  # Wait 30s between uploads
        try:
            short_result = upload_video(
                video_path=short["video_path"],
                title=short.get("title", f"{PODCAST_NAME} Clip #{i+1}"),
                description=short.get("description", f"Clip from {episode_title}"),
                is_short=True,
            )
            results["shorts"].append(short_result)
        except Exception as e:
            print(f"[YouTube] Short {i+1} upload failed: {e}")
            results["shorts"].append({"error": str(e)})

    return results


if __name__ == "__main__":
    print("[YouTube Uploader] Module loaded")
    print("[YouTube Uploader] Checking credentials...")
    try:
        service = get_youtube_service()
        print("[YouTube Uploader] Authentication successful!")
    except Exception as e:
        print(f"[YouTube Uploader] Auth check: {e}")
        print("[YouTube Uploader] Set up credentials to enable uploads.")
