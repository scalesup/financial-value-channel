"""
Script Generator - Uses Google Gemini (free tier) to generate natural podcast scripts.
Creates conversational, engaging dialogue between two hosts.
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
    TARGET_WORD_COUNT, CONTENT_NICHE, TARGET_AUDIENCE
)

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)

SCRIPT_PROMPT = """You are a world-class podcast scriptwriter. Write a FULL podcast script for "{podcast_name}" — a conversational AI podcast about {niche}.

TOPIC: {topic_title}
CONTEXT: {topic_summary}
SOURCE: {topic_link}

HOSTS:
- {host_a_name}: {host_a_personality}
- {host_b_name}: {host_b_personality}

TARGET LENGTH: {word_count} words (this creates a ~{minutes}-minute episode)

CRITICAL RULES:
1. Write EXACTLY in this format for every line:
   {host_a_name}: [dialogue]
   {host_b_name}: [dialogue]

2. Make it sound like a REAL conversation, not a lecture:
   - Hosts interrupt each other naturally ("Wait, hold on—")
   - Use filler words sparingly but naturally ("like", "you know", "honestly")
   - Include reactions ("No way!", "That's wild", "Okay so...")
   - Hosts ask each other genuine questions
   - Include moments of humor and surprise
   - Reference SPECIFIC current events, companies, people, and data from TODAY's news
   - Include "umm" and "hmm" occasionally for realism

3. STRUCTURE (all sections must be present):
   - COLD OPEN: Start with a provocative stat or breaking economic fact (30 seconds)
   - INTRO: Brief intro of the show, today's date context, and the topic (1 minute)
   - THE ECONOMY RIGHT NOW: Set the stage — what's happening in today's economy that connects to this topic (5 minutes)
   - DEEP DIVE: How AI is driving/disrupting/reshaping this part of the economy (8 minutes)
   - WINNERS & LOSERS: Who's getting rich, who's getting hurt, real examples (5 minutes)
   - DEBATE/DISCUSSION: Hosts disagree on predictions or what people should do (5 minutes)
   - YOUR MONEY: Concrete advice — what should regular people actually DO about this (3 minutes)
   - OUTRO: Wrap up, tease next episode, call to action (1 minute)

4. ENGAGEMENT HOOKS (include all of these):
   - Open with a shocking stat about the economy or jobs
   - At least 2 moments where hosts genuinely disagree
   - At least 1 bold prediction about the economy or jobs
   - Reference SPECIFIC dollar amounts, company names, job numbers, market data
   - End with a cliffhanger or thought-provoking question about the future

5. TODAY'S ECONOMY ANGLE (this is THE CORE of every episode):
   - ALWAYS ground the topic in what is happening RIGHT NOW in the economy
   - Talk about real economic indicators: jobs numbers, inflation data, stock moves, layoffs, hiring trends
   - Mention specific companies making moves (layoffs, AI adoption, earnings)
   - Tie everything back to: "what does this mean for YOUR paycheck, your job, your savings?"
   - Include at least one actionable takeaway people can use TODAY
   - Reference the current economic climate: interest rates, tariffs, housing, cost of living
   - Make it feel like the hosts are talking about what JUST happened, not abstract theory

6. SEO-FRIENDLY: Naturally include keywords like "AI", "economy", "jobs",
   "inflation", "stock market", "making money", "layoffs", "wages", "business",
   the specific topic name, and "today" or "this week"

DO NOT include stage directions, sound effects, or anything in brackets.
DO NOT include segment labels in the output.
ONLY output the dialogue, alternating between hosts.
The script must be at least {word_count} words. COUNT CAREFULLY.

Write the full script now:"""


def generate_script(topic: dict, episode_number: int = 1) -> dict:
    """
    Generate a full podcast script from a topic.
    Returns dict with 'script' (full text), 'lines' (parsed), 'metadata'.
    """
    print(f"[ScriptGen] Generating script for: {topic['title']}")

    prompt = SCRIPT_PROMPT.format(
        podcast_name=PODCAST_NAME,
        niche=CONTENT_NICHE,
        topic_title=topic["title"],
        topic_summary=topic.get("summary", "No additional context available."),
        topic_link=topic.get("link", ""),
        host_a_name=HOST_A["name"],
        host_b_name=HOST_B["name"],
        host_a_personality=HOST_A["personality"],
        host_b_personality=HOST_B["personality"],
        word_count=TARGET_WORD_COUNT,
        minutes=TARGET_WORD_COUNT // 155,
    )

    model = genai.GenerativeModel("gemini-2.0-flash")  # Free tier model

    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            temperature=0.85,
            max_output_tokens=8192,
            top_p=0.95,
        )
    )

    script_text = response.text.strip()

    # Parse into structured lines
    lines = parse_script(script_text)

    # Generate episode metadata
    metadata = {
        "episode_number": episode_number,
        "topic": topic["title"],
        "source_link": topic.get("link", ""),
        "generated_at": datetime.now().isoformat(),
        "word_count": len(script_text.split()),
        "line_count": len(lines),
        "host_a_lines": sum(1 for l in lines if l["speaker"] == HOST_A["name"]),
        "host_b_lines": sum(1 for l in lines if l["speaker"] == HOST_B["name"]),
    }

    print(f"[ScriptGen] Generated {metadata['word_count']} words, {metadata['line_count']} lines")
    print(f"[ScriptGen] {HOST_A['name']}: {metadata['host_a_lines']} lines | {HOST_B['name']}: {metadata['host_b_lines']} lines")

    return {
        "script": script_text,
        "lines": lines,
        "metadata": metadata,
        "topic": topic
    }


def parse_script(script_text: str) -> list:
    """
    Parse raw script text into structured lines.
    Returns list of dicts: [{"speaker": "Alex", "text": "...", "index": 0}, ...]
    """
    lines = []
    current_speaker = None
    current_text = []

    for raw_line in script_text.split("\n"):
        raw_line = raw_line.strip()
        if not raw_line:
            continue

        # Check if line starts with a speaker name
        speaker_match = re.match(
            rf'^({re.escape(HOST_A["name"])}|{re.escape(HOST_B["name"])})\s*:\s*(.*)',
            raw_line,
            re.IGNORECASE
        )

        if speaker_match:
            # Save previous speaker's accumulated text
            if current_speaker and current_text:
                lines.append({
                    "speaker": current_speaker,
                    "text": " ".join(current_text),
                    "index": len(lines)
                })

            current_speaker = speaker_match.group(1)
            text = speaker_match.group(2).strip()
            current_text = [text] if text else []
        elif current_speaker:
            # Continuation of current speaker's text
            current_text.append(raw_line)

    # Don't forget the last line
    if current_speaker and current_text:
        lines.append({
            "speaker": current_speaker,
            "text": " ".join(current_text),
            "index": len(lines)
        })

    return lines


def generate_title_and_description(topic: dict, script_text: str) -> dict:
    """Generate SEO-optimized YouTube title and description."""
    prompt = f"""Generate a YouTube title and description for this AI podcast episode.

TOPIC: {topic['title']}
PODCAST NAME: {PODCAST_NAME}

Rules for TITLE (pick the best one):
- Must be under 70 characters
- Must create curiosity/urgency
- Include "AI" AND an economy/money word in the title
- Use power words: "shocking", "secret", "nobody", "actually", "just", "finally"
- Formats that work: "AI Just Killed 500K Jobs Nobody Saw Coming", "The AI Economy Is Here — Are You Ready?", "Why AI Stocks Just Crashed and What It Means"
- Reference today's economy: jobs, money, markets, wages, cost of living
- NO clickbait that doesn't deliver

Rules for DESCRIPTION:
- First 2 lines are most important (shown in search) — lead with the economy angle
- Include timestamps for key segments (The Economy Right Now, Deep Dive, Winners & Losers, Your Money)
- Include relevant keywords: AI, economy, jobs, money, inflation, markets
- Add a call to action (subscribe, like)
- 150-300 words total

Return as JSON:
{{"title": "...", "description": "..."}}
"""

    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(prompt)

    try:
        # Try to parse JSON from response
        text = response.text.strip()
        # Remove markdown code blocks if present
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        result = json.loads(text)
        return result
    except (json.JSONDecodeError, Exception) as e:
        print(f"[ScriptGen] Error parsing title/description: {e}")
        # Fallback
        return {
            "title": f"AI Just Changed Everything: {topic['title'][:40]}",
            "description": f"In this episode of {PODCAST_NAME}, we break down {topic['title']} and what it means for you.\n\nSubscribe for daily AI analysis!\n\n#AI #ArtificialIntelligence #TechPodcast"
        }


if __name__ == "__main__":
    # Test with a sample topic
    test_topic = {
        "title": "OpenAI launches GPT-5 with revolutionary reasoning capabilities",
        "summary": "OpenAI has released GPT-5, claiming it can reason like a PhD-level scientist across multiple domains.",
        "link": "https://example.com",
    }
    result = generate_script(test_topic, episode_number=1)
    print(f"\nScript preview (first 500 chars):\n{result['script'][:500]}")
