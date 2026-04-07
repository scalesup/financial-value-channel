# The Financial Value Channel — AI Podcast Autopilot

**Fully automated YouTube finance & AI podcast channel that generates, produces, and uploads episodes daily — completely free.**

Produces 2 long-form episodes (25-30 min) + 6 YouTube Shorts per day on autopilot using GitHub Actions. Covers how AI is reshaping today's economy, markets, jobs, and money.

## How It Works

```
[Trending Topics] → [AI Script Writer] → [QA Agent Review] → [Edge-TTS Voices]
                                                                       ↓
[YouTube Upload] ← [QA Final Check] ← [FFmpeg Video] ← [Audio Mixer]
       ↓
[Shorts Extraction] → [Vertical Reformat] → [YouTube Shorts Upload]
```

### Pipeline Steps
1. **Topic Finder** — Scans RSS feeds + Hacker News for trending AI stories
2. **Script Generator** — Gemini (free tier) writes a natural 2-host podcast script
3. **QA Agent (Script)** — Validates word count, speaker balance, engagement hooks, content safety
4. **TTS Engine** — Edge-TTS generates realistic male + female voices (100% free)
5. **Audio Mixer** — Combines voices with natural pauses and occasional overlaps
6. **Video Builder** — FFmpeg creates YouTube video with host image + audio waveform
7. **Shorts Creator** — AI identifies best clips, FFmpeg creates vertical Shorts
8. **QA Agent (Final)** — Reviews audio duration, video quality, overall score
9. **YouTube Uploader** — Uploads via YouTube Data API with proper AI disclosure

### Niche: AI News + Business/Finance
Based on deep research of top-performing channels:
- **AI + Finance niche = $15-35 CPM** (highest paying)
- **AI content growing +340% YoY** (fastest on YouTube)
- **Podcast format = high watch time** (algorithm loves it)

## Free Tool Stack (Zero Cost)

| Component | Tool | Cost |
|-----------|------|------|
| Script Writing | Google Gemini API (free tier) | $0 — 15 RPM, 1M tokens/day |
| Voice Generation | Microsoft Edge-TTS | $0 — unlimited, no API key |
| Video Creation | FFmpeg | $0 — open source |
| Image Generation | Leonardo AI / Gemini | $0 — free tier |
| Automation | GitHub Actions | $0 — 2,000 min/month free |
| YouTube Upload | YouTube Data API v3 | $0 — generous quotas |

**Total recurring cost: $0/month**

## One-Time Setup (30 minutes)

### Step 1: Create YouTube Channel
1. Go to [YouTube Studio](https://studio.youtube.com)
2. Create a new channel named "The Financial Value Channel" (or your preferred name)
3. Add channel art, description, and branding

### Step 2: Get Google/Gemini API Key (Free)
1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click "Create API Key"
3. Copy the key — this is your `GEMINI_API_KEY`

### Step 3: Set Up YouTube API Credentials
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project (or select existing)
3. Enable "YouTube Data API v3"
4. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
5. Application type: **Desktop app**
6. Download the client secret JSON
7. Note the `client_id` and `client_secret`

### Step 4: Get YouTube Refresh Token
Run this one-time script to authorize YouTube uploads:

```bash
pip install google-auth-oauthlib
python setup_youtube_auth.py
```

This opens a browser for Google login. After authorizing, you'll get a `refresh_token`. Save it.

### Step 5: Fork & Configure GitHub Repository
1. Fork this repo to your GitHub account
2. Go to **Settings** → **Secrets and variables** → **Actions**
3. Add these secrets:

| Secret Name | Value |
|-------------|-------|
| `GEMINI_API_KEY` | Your Gemini API key |
| `YOUTUBE_CLIENT_ID` | OAuth client ID |
| `YOUTUBE_CLIENT_SECRET` | OAuth client secret |
| `YOUTUBE_REFRESH_TOKEN` | Refresh token from Step 4 |

### Step 6: Generate Host Images (One-Time)
Use any free AI image generator to create your podcast host photos:
- [Leonardo AI](https://leonardo.ai) (free tier)
- ChatGPT/DALL-E (if you have access)
- [Playground AI](https://playground.ai)

Prompt example:
> "Professional headshot of a friendly 30-year-old tech journalist, warm lighting, studio background, looking at camera, photorealistic"

Save as `assets/host_a.png` and `assets/host_b.png` and commit to the repo.

### Step 7: Enable GitHub Actions
1. Go to the **Actions** tab in your forked repo
2. Click "I understand my workflows, go ahead and enable them"
3. The pipeline will automatically run twice daily

That's it! The system runs on autopilot from here.

## Running Locally (Optional)

```bash
# Install dependencies
pip install -r requirements.txt
brew install ffmpeg  # Mac (or: sudo apt install ffmpeg)

# Set environment variables
export GEMINI_API_KEY="your-key"
export YOUTUBE_CLIENT_ID="your-id"
export YOUTUBE_CLIENT_SECRET="your-secret"
export YOUTUBE_REFRESH_TOKEN="your-token"

# Run pipeline (no upload, for testing)
python -m src.pipeline --no-upload --episodes 1

# Run with upload
python -m src.pipeline --episodes 1
```

## YouTube Monetization Compliance (2026)

This system is designed to comply with YouTube's 2026 AI content policies:

1. **AI Disclosure** — Every upload includes `containsSyntheticMedia: true` flag and text disclosure in the description
2. **Original Value** — Scripts are unique, researched, and provide genuine analysis
3. **Human Narrative** — Two-host conversational format with natural flow
4. **Not Mass-Produced** — QA agent ensures quality standards before upload
5. **Proper Categorization** — All content properly tagged and categorized

### Monetization Requirements
- 1,000 subscribers
- 4,000 watch hours (long-form) OR 10M Shorts views (90 days)
- Must comply with YouTube Partner Program policies

## QA Agent Details

The QA Agent acts as a second AI reviewing everything before it goes live:

**Script Checks:**
- Word count within 3,500-5,500 range
- Speaker balance (each host has 35%+ of lines)
- Minimum 30 dialogue lines
- No stub/empty lines
- Engagement hooks (questions, disagreements, data points)
- Content safety (no profanity, harmful content, false claims)
- AI quality score (Gemini reviews and scores 1-10)

**Audio Checks:**
- Duration within 23-35 minutes
- File exists and has reasonable size
- All lines processed successfully

**Video Checks:**
- File exists and is playable
- Reasonable file size (>10MB for long-form)

If QA fails, the script is regenerated. If it fails twice, that episode is skipped.

## Customization

### Change the Niche
Edit `config.py`:
```python
CONTENT_NICHE = "your niche here"
TARGET_AUDIENCE = "your target audience"
```

### Change Host Voices
Browse Edge-TTS voices:
```bash
edge-tts --list-voices
```
Update in `config.py`:
```python
HOST_A = {"name": "Alex", "voice": "en-US-AndrewMultilingualNeural", ...}
HOST_B = {"name": "Maya", "voice": "en-US-AvaMultilingualNeural", ...}
```

### Change Episode Length
```python
EPISODE_LENGTH_MINUTES = 27  # Adjust this
```

### Change Upload Schedule
Edit `.github/workflows/daily-podcast.yml`:
```yaml
schedule:
  - cron: '0 8 * * *'   # Change times here
  - cron: '0 16 * * *'
```

## Project Structure

```
ai-podcast-autopilot/
├── .github/workflows/
│   └── daily-podcast.yml    # GitHub Actions automation
├── assets/
│   ├── host_a.png           # AI host image (you generate)
│   ├── host_b.png           # AI host image (you generate)
│   └── host_screen.png      # Auto-generated podcast screen
├── src/
│   ├── topic_finder.py      # Trending topic discovery
│   ├── script_generator.py  # AI podcast script writer
│   ├── tts_engine.py        # Edge-TTS voice generation
│   ├── video_builder.py     # FFmpeg video creation
│   ├── shorts_creator.py    # YouTube Shorts extraction
│   ├── youtube_uploader.py  # YouTube API upload
│   ├── qa_agent.py          # Quality assurance validation
│   └── pipeline.py          # Master orchestration
├── config.py                # All settings in one place
├── requirements.txt         # Python dependencies
├── setup_youtube_auth.py    # One-time YouTube auth setup
└── README.md
```

## Revenue Projections

Based on research of similar channels:
- Month 1-3: Building content library, growing audience
- Month 3-6: Apply for monetization (1K subs + 4K watch hours)
- Month 6-12: $500-$5,000/month (depending on niche CPM and growth)
- Year 2+: $5,000-$15,000/month (comparable channels in this niche)

The AI + Finance/Business niche has CPMs of $15-35, making it one of the highest-paying niches on YouTube.

## License

MIT — Use it, fork it, make money with it.
