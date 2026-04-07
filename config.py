"""
AI Podcast Autopilot - Configuration
=====================================
Central configuration for the entire pipeline.
All API keys are loaded from environment variables (set in GitHub Secrets).
"""

import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent
ASSETS_DIR = PROJECT_ROOT / "assets"
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
SRC_DIR = PROJECT_ROOT / "src"

# Ensure output dirs exist
OUTPUT_DIR.mkdir(exist_ok=True)
(OUTPUT_DIR / "long_form").mkdir(exist_ok=True)
(OUTPUT_DIR / "shorts").mkdir(exist_ok=True)
(OUTPUT_DIR / "audio").mkdir(exist_ok=True)
(OUTPUT_DIR / "scripts").mkdir(exist_ok=True)

# ── API Keys (from environment / GitHub Secrets) ───────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")           # Free tier: 15 RPM, 1M tokens/day
YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID", "")
YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET", "")
YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN", "")

# ── Channel Branding ──────────────────────────────────────────
CHANNEL_NAME = "The Financial Value Channel"
PODCAST_NAME = "The Financial Value"
PODCAST_TAGLINE = "Unearthing market treasures — global markets, AI, and investment insights"

# Host personas
HOST_A = {
    "name": "Alex",
    "voice": "en-US-AndrewMultilingualNeural",  # Edge-TTS male voice (natural)
    "personality": "Enthusiastic economic analyst who connects AI breakthroughs to jobs, markets, and money — makes complex macro trends simple and actionable",
    "role": "lead"
}
HOST_B = {
    "name": "Maya",
    "voice": "en-US-AvaMultilingualNeural",      # Edge-TTS female voice (natural)
    "personality": "Skeptical street-smart journalist who pushes back on hype, asks 'but what does this actually mean for regular people's paychecks and savings?', grounds everything in real-world impact",
    "role": "co-host"
}

# ── Content Settings ──────────────────────────────────────────
# Niche: AI + Today's Economy (CPM $15-35, highest engagement crossover)
CONTENT_NICHE = "How AI is reshaping today's economy — jobs, markets, inflation, wages, side hustles, and the industries getting disrupted RIGHT NOW"
TARGET_AUDIENCE = "Adults 25-55 who want to understand how AI is changing the economy, their job, and their money — not tech bros, real people"

# Episode settings
EPISODE_LENGTH_MINUTES = 27        # Target 25-30 min
WORDS_PER_MINUTE = 155             # Natural speech pace
TARGET_WORD_COUNT = EPISODE_LENGTH_MINUTES * WORDS_PER_MINUTE  # ~4,185 words
EPISODES_PER_DAY = 2               # 2 long-form videos per day
SHORTS_PER_EPISODE = 3             # 3 shorts extracted per episode

# ── Video Settings ────────────────────────────────────────────
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
SHORTS_WIDTH = 1080
SHORTS_HEIGHT = 1920
SHORT_MAX_SECONDS = 58             # YouTube Shorts max ~60s

# Waveform overlay settings
WAVEFORM_COLOR = "#00d4ff"         # Cyan accent
WAVEFORM_BG_COLOR = "#0a0a0a"     # Near black
ACCENT_COLOR = "#00d4ff"

# ── TTS Settings ──────────────────────────────────────────────
TTS_RATE = "+0%"                   # Normal speaking rate
TTS_VOLUME = "+0%"                 # Normal volume
PAUSE_BETWEEN_SPEAKERS = 0.4      # seconds of silence between speaker turns
OVERLAP_PROBABILITY = 0.15         # 15% chance of slight overlap for realism

# ── Topic Sources ─────────────────────────────────────────────
NEWS_SOURCES = [
    "https://news.ycombinator.com/",
    "https://techcrunch.com/category/artificial-intelligence/",
    "https://www.theverge.com/ai-artificial-intelligence",
    "https://arstechnica.com/ai/",
]

# RSS feeds for topic discovery (AI + Economy/Finance/Jobs)
RSS_FEEDS = [
    # AI sources
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
    "https://feeds.arstechnica.com/arstechnica/technology-lab",
    # Economy / Markets / Jobs sources
    "https://feeds.marketwatch.com/marketwatch/topstories/",
    "https://feeds.bloomberg.com/markets/news.rss",
    "https://rss.nytimes.com/services/xml/rss/nyt/Economy.xml",
    "https://feeds.reuters.com/reuters/businessNews",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",  # CNBC Top News
]

# Economy-specific keywords to boost relevance scoring
ECONOMY_KEYWORDS = [
    "jobs", "layoffs", "hiring", "unemployment", "wages", "salary",
    "inflation", "recession", "gdp", "fed", "interest rate",
    "stock", "market", "invest", "economy", "economic",
    "tariff", "trade", "startup", "funding", "ipo",
    "automation", "replaced", "workforce", "gig economy",
    "side hustle", "income", "cost of living", "housing",
    "debt", "credit", "bank", "fintech", "crypto",
]

# ── YouTube Upload Settings ───────────────────────────────────
YOUTUBE_CATEGORY_ID = "28"         # Science & Technology
YOUTUBE_PRIVACY = "public"
YOUTUBE_TAGS = [
    "AI", "artificial intelligence", "AI news", "finance podcast",
    "economy", "AI economy", "jobs", "AI jobs", "inflation",
    "stock market", "AI investing", "financial value", "investing",
    "making money with AI", "market analysis", "future of work",
    "financial podcast", "global markets", "today's economy",
    "economic news", "AI automation", "investment insights",
    "the financial value channel", "market treasures"
]

# ── QA Settings ───────────────────────────────────────────────
QA_MIN_WORD_COUNT = 3500           # Minimum words for a valid script
QA_MAX_WORD_COUNT = 5500           # Maximum words
QA_MIN_AUDIO_DURATION = 1400       # Minimum audio seconds (23 min)
QA_MAX_AUDIO_DURATION = 2100       # Maximum audio seconds (35 min)
QA_MIN_SPEAKER_RATIO = 0.35       # Each speaker must have at least 35% of lines
