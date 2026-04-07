"""
Topic Finder - Discovers trending AI + Economy topics from RSS feeds and news.
Prioritizes stories that sit at the intersection of AI and today's economy:
jobs, markets, wages, inflation, industries being disrupted, side hustles.
"""

import feedparser
import requests
import google.generativeai as genai
from datetime import datetime, timedelta
import json
import re
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    RSS_FEEDS, NEWS_SOURCES, CONTENT_NICHE,
    ECONOMY_KEYWORDS, GEMINI_API_KEY
)

genai.configure(api_key=GEMINI_API_KEY)

# Evergreen topics: AI + Economy crossover (fallback if feeds fail)
EVERGREEN_TOPICS = [
    "How AI layoffs are quietly reshaping the middle class in 2026",
    "The AI side hustles that are actually paying people's rent right now",
    "Why the Fed is watching AI more closely than inflation data",
    "AI just made these 10 college degrees worthless — and created 5 new ones",
    "How Amazon, Walmart, and McDonald's are replacing workers with AI this quarter",
    "The real cost of AI: why your grocery bill and AI stocks are connected",
    "AI freelancers are earning more than doctors — here's the data",
    "Why AI is making the rich richer and what economists are saying about it",
    "The AI jobs boom nobody is talking about: who's actually hiring",
    "How AI is changing the housing market and what it means for your mortgage",
    "Small businesses using AI are crushing their competition — the numbers are wild",
    "AI and the gig economy: Uber, DoorDash, and the automation cliff",
    "Why Wall Street is betting billions on AI while Main Street loses jobs",
    "The AI trade war: how tariffs on chips are reshaping the global economy",
    "How AI is affecting your 401k whether you know it or not",
    "The industries AI will destroy by 2028 — and where the new jobs are",
    "Why AI is the biggest threat to entry-level jobs since outsourcing",
    "How teachers, nurses, and truckers are using AI to double their income",
    "The AI stock bubble vs the dot-com crash: economists weigh in",
    "How AI is changing what a good salary looks like in every industry",
    "Why your boss is quietly using AI to decide your raise",
    "The real winners and losers of the AI economy so far",
    "AI and inflation: is automation finally going to bring prices down?",
    "How Gen Z is using AI to skip the corporate ladder entirely",
]


def fetch_rss_topics():
    """Fetch recent topics from RSS feeds (both AI and economy sources)."""
    topics = []
    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:10]:
                published = entry.get("published_parsed")
                if published:
                    pub_date = datetime(*published[:6])
                    if pub_date > datetime.now() - timedelta(hours=48):
                        topics.append({
                            "title": entry.title,
                            "summary": entry.get("summary", "")[:500],
                            "link": entry.link,
                            "source": feed_url,
                            "date": pub_date.isoformat()
                        })
                else:
                    topics.append({
                        "title": entry.title,
                        "summary": entry.get("summary", "")[:500],
                        "link": entry.link,
                        "source": feed_url,
                        "date": datetime.now().isoformat()
                    })
        except Exception as e:
            print(f"[TopicFinder] Error fetching {feed_url}: {e}")
            continue
    return topics


def fetch_hn_top_stories():
    """Fetch top AI + Economy stories from Hacker News."""
    topics = []
    try:
        resp = requests.get("https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10)
        story_ids = resp.json()[:50]

        ai_keywords = [
            "ai", "gpt", "llm", "openai", "google", "anthropic",
            "machine learning", "neural", "chatbot", "gemini",
            "claude", "model", "artificial", "deep learning",
            "transformer", "robot", "automat"
        ]
        econ_keywords = [
            "jobs", "layoff", "hiring", "economy", "inflation",
            "recession", "market", "stock", "wage", "salary",
            "fed", "interest", "tariff", "trade", "startup",
            "funding", "ipo", "workforce", "unemploy"
        ]
        all_keywords = ai_keywords + econ_keywords

        for story_id in story_ids:
            try:
                story = requests.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                    timeout=5
                ).json()
                title = story.get("title", "").lower()
                if any(kw in title for kw in all_keywords):
                    topics.append({
                        "title": story.get("title", ""),
                        "summary": f"HN discussion: {story.get('score', 0)} points, {story.get('descendants', 0)} comments",
                        "link": story.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
                        "source": "hackernews",
                        "date": datetime.now().isoformat(),
                        "score": story.get("score", 0)
                    })
            except Exception:
                continue
    except Exception as e:
        print(f"[TopicFinder] Error fetching HN: {e}")

    topics.sort(key=lambda x: x.get("score", 0), reverse=True)
    return topics[:15]


def score_topic_relevance(topic: dict) -> float:
    """
    Score a topic by how well it fits the AI + Economy niche.
    Higher score = better fit.
    """
    text = (topic["title"] + " " + topic.get("summary", "")).lower()
    score = 0.0

    # AI relevance
    ai_hits = sum(1 for kw in ["ai", "artificial intelligence", "gpt", "llm",
                                 "machine learning", "chatbot", "automation",
                                 "openai", "google ai", "anthropic", "robot"]
                  if kw in text)
    score += min(ai_hits * 2, 8)  # Cap at 8 points for AI

    # Economy relevance
    econ_hits = sum(1 for kw in ECONOMY_KEYWORDS if kw in text)
    score += min(econ_hits * 3, 12)  # Cap at 12 points (economy weighted higher)

    # Bonus: stories that explicitly connect AI + economy
    crossover_phrases = [
        "ai jobs", "ai layoffs", "ai economy", "ai market",
        "ai replacing", "ai hiring", "ai wages", "ai income",
        "ai business", "ai money", "ai invest", "ai stock",
        "ai startup", "ai funding", "ai workforce", "ai automat",
        "ai cost", "ai price", "ai inflation", "ai trade",
    ]
    crossover_hits = sum(1 for phrase in crossover_phrases if phrase in text)
    score += crossover_hits * 5  # Big bonus for crossover stories

    # Bonus: engagement signals
    if "?" in topic["title"]:
        score += 1  # Questions drive curiosity
    if any(w in text for w in ["shocking", "breaking", "just", "secret", "actually", "nobody"]):
        score += 2  # Power words
    if any(char.isdigit() for char in topic["title"]):
        score += 1  # Numbers in titles perform well
    if topic.get("score", 0) > 100:
        score += 3  # HN viral signal

    return score


def pick_best_topics_with_ai(topics: list, count: int) -> list:
    """
    Use Gemini to pick the most engaging AI + Economy topics from candidates.
    This is the 'editorial brain' that makes the final selection.
    """
    if len(topics) <= count:
        return topics

    topics_text = "\n".join([
        f"{i+1}. {t['title']} (source: {t.get('source', 'unknown')})"
        for i, t in enumerate(topics[:30])  # Cap at 30 for prompt size
    ])

    prompt = f"""You are the editorial director of an AI + Economy podcast.
Pick the {count} BEST topics from this list for today's episodes.

CRITERIA:
- Must connect AI/technology to TODAY'S ECONOMY (jobs, markets, money, industries)
- Must be something people would actually click and listen to for 25 minutes
- Prioritize: breaking news > surprising data > controversy > predictions
- Avoid: overly technical AI papers, vague thinkpieces, old news rehashed
- Mix: 1 should be "news of the day" and 1 should be "bigger picture/trend"

CANDIDATES:
{topics_text}

Return ONLY a JSON array of the selected topic numbers (1-indexed):
[1, 5, 12]"""

    try:
        model = genai.GenerativeModel("gemini-2.0-flash")
        response = model.generate_content(prompt)
        text = response.text.strip()
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        indices = json.loads(text)
        selected = []
        for idx in indices[:count]:
            if 1 <= idx <= len(topics):
                selected.append(topics[idx - 1])
        if selected:
            return selected
    except Exception as e:
        print(f"[TopicFinder] AI selection failed: {e}, falling back to score-based")

    # Fallback: use relevance scoring
    return topics[:count]


def get_topics(count=2):
    """
    Get the best AI + Economy topics for today's podcast episodes.
    Pipeline: fetch → score → rank → AI editorial pick → deduplicate.
    """
    all_topics = []

    # Fetch from all sources
    print("[TopicFinder] Fetching RSS feeds (AI + Economy sources)...")
    rss_topics = fetch_rss_topics()
    all_topics.extend(rss_topics)
    print(f"[TopicFinder] Found {len(rss_topics)} RSS topics")

    print("[TopicFinder] Fetching Hacker News...")
    hn_topics = fetch_hn_top_stories()
    all_topics.extend(hn_topics)
    print(f"[TopicFinder] Found {len(hn_topics)} HN topics")

    # Score and rank all topics
    for topic in all_topics:
        topic["relevance_score"] = score_topic_relevance(topic)

    all_topics.sort(key=lambda x: x["relevance_score"], reverse=True)

    print(f"[TopicFinder] Top 5 scored topics:")
    for t in all_topics[:5]:
        print(f"  [{t['relevance_score']:.0f}] {t['title'][:80]}")

    # Deduplicate
    seen_words = set()
    unique_topics = []
    for topic in all_topics:
        title_words = set(topic["title"].lower().split())
        overlap = len(title_words & seen_words) / max(len(title_words), 1)
        if overlap < 0.6:
            unique_topics.append(topic)
            seen_words.update(title_words)

    # Use AI to make final editorial pick if enough candidates
    if len(unique_topics) > count * 2:
        print("[TopicFinder] Running AI editorial selection...")
        selected = pick_best_topics_with_ai(unique_topics, count)
    else:
        selected = unique_topics[:count]

    # Fallback to evergreen if not enough
    if len(selected) < count:
        print("[TopicFinder] Not enough fresh topics, adding evergreen...")
        random.shuffle(EVERGREEN_TOPICS)
        for title in EVERGREEN_TOPICS[:count - len(selected)]:
            selected.append({
                "title": title,
                "summary": "",
                "link": "",
                "source": "evergreen",
                "date": datetime.now().isoformat(),
                "relevance_score": 0
            })

    print(f"\n[TopicFinder] FINAL SELECTION ({len(selected)} topics):")
    for i, t in enumerate(selected):
        print(f"  {i+1}. {t['title']}")

    return selected


if __name__ == "__main__":
    topics = get_topics(count=3)
    print(json.dumps(topics, indent=2, default=str))
