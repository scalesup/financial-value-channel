"""
One-Time YouTube Authentication Setup
======================================
Run this locally to get a refresh token for automated YouTube uploads.

Usage:
    pip install google-auth-oauthlib
    python setup_youtube_auth.py

This will:
1. Open your browser for Google login
2. Ask you to authorize YouTube upload access
3. Print out your refresh token

Save the refresh token as a GitHub Secret (YOUTUBE_REFRESH_TOKEN).
"""

import json
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube"
]

def main():
    print("=" * 60)
    print("  YouTube Authentication Setup")
    print("=" * 60)
    print()

    # Get credentials from user
    client_id = input("Enter your OAuth Client ID: ").strip()
    client_secret = input("Enter your OAuth Client Secret: ").strip()

    if not client_id or not client_secret:
        print("Error: Both Client ID and Client Secret are required.")
        print("Get them from: https://console.cloud.google.com/apis/credentials")
        return

    # Create client config
    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"]
        }
    }

    print("\nOpening browser for Google authorization...")
    print("Please log in and grant access.\n")

    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    credentials = flow.run_local_server(port=8080)

    print("\n" + "=" * 60)
    print("  SUCCESS! Save these as GitHub Secrets:")
    print("=" * 60)
    print()
    print(f"YOUTUBE_CLIENT_ID = {client_id}")
    print(f"YOUTUBE_CLIENT_SECRET = {client_secret}")
    print(f"YOUTUBE_REFRESH_TOKEN = {credentials.refresh_token}")
    print()
    print("Add these at: https://github.com/YOUR_REPO/settings/secrets/actions")
    print("=" * 60)


if __name__ == "__main__":
    main()
