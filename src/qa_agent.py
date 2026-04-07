"""
QA Agent - Quality Assurance validation for all generated content.
Acts as a second AI "editor" that reviews scripts, audio, and videos
before they get uploaded to YouTube.

This is the gatekeeper — nothing gets published without passing QA.
"""

import google.generativeai as genai
import json
import re
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    GEMINI_API_KEY, HOST_A, HOST_B, PODCAST_NAME,
    QA_MIN_WORD_COUNT, QA_MAX_WORD_COUNT,
    QA_MIN_AUDIO_DURATION, QA_MAX_AUDIO_DURATION,
    QA_MIN_SPEAKER_RATIO, CONTENT_NICHE
)

genai.configure(api_key=GEMINI_API_KEY)


class QAResult:
    """Structured QA result."""
    def __init__(self):
        self.passed = True
        self.checks = []
        self.warnings = []
        self.errors = []
        self.score = 100  # Start at 100, deduct for issues

    def add_check(self, name: str, passed: bool, detail: str = ""):
        self.checks.append({"name": name, "passed": passed, "detail": detail})
        if not passed:
            self.passed = False
            self.errors.append(f"FAIL: {name} - {detail}")
            self.score -= 20

    def add_warning(self, name: str, detail: str):
        self.warnings.append(f"WARN: {name} - {detail}")
        self.score -= 5

    def summary(self) -> str:
        status = "PASSED" if self.passed else "FAILED"
        lines = [
            f"{'='*50}",
            f"QA RESULT: {status} (Score: {self.score}/100)",
            f"{'='*50}",
        ]
        for check in self.checks:
            icon = "PASS" if check["passed"] else "FAIL"
            lines.append(f"  [{icon}] {check['name']}: {check['detail']}")
        if self.warnings:
            lines.append(f"\nWarnings:")
            for w in self.warnings:
                lines.append(f"  {w}")
        if self.errors:
            lines.append(f"\nErrors:")
            for e in self.errors:
                lines.append(f"  {e}")
        return "\n".join(lines)


def qa_script(script_data: dict) -> QAResult:
    """
    QA check on the generated script.
    Validates structure, content quality, length, and speaker balance.
    """
    result = QAResult()
    script = script_data["script"]
    lines = script_data["lines"]
    metadata = script_data["metadata"]

    print("[QA] Running script quality checks...")

    # ── Check 1: Word count ──
    word_count = metadata["word_count"]
    result.add_check(
        "Word Count",
        QA_MIN_WORD_COUNT <= word_count <= QA_MAX_WORD_COUNT,
        f"{word_count} words (target: {QA_MIN_WORD_COUNT}-{QA_MAX_WORD_COUNT})"
    )

    # ── Check 2: Speaker balance ──
    total_lines = metadata["line_count"]
    if total_lines > 0:
        host_a_ratio = metadata["host_a_lines"] / total_lines
        host_b_ratio = metadata["host_b_lines"] / total_lines
        balanced = (host_a_ratio >= QA_MIN_SPEAKER_RATIO and
                   host_b_ratio >= QA_MIN_SPEAKER_RATIO)
        result.add_check(
            "Speaker Balance",
            balanced,
            f"{HOST_A['name']}: {host_a_ratio:.0%} | {HOST_B['name']}: {host_b_ratio:.0%} (min: {QA_MIN_SPEAKER_RATIO:.0%} each)"
        )
    else:
        result.add_check("Speaker Balance", False, "No lines parsed!")

    # ── Check 3: Line count ──
    result.add_check(
        "Line Count",
        total_lines >= 30,
        f"{total_lines} dialogue lines (min: 30)"
    )

    # ── Check 4: No empty/stub lines ──
    short_lines = sum(1 for l in lines if len(l["text"].split()) < 3)
    result.add_check(
        "No Stub Lines",
        short_lines < 5,
        f"{short_lines} lines with < 3 words"
    )

    # ── Check 5: Contains engagement hooks ──
    script_lower = script.lower()
    has_question = "?" in script
    has_disagreement = any(phrase in script_lower for phrase in [
        "i disagree", "i don't think", "wait", "hold on",
        "that's not", "but actually", "i'm not sure about that"
    ])
    has_numbers = any(char.isdigit() for char in script)

    result.add_check(
        "Engagement: Questions",
        has_question,
        "Script contains questions" if has_question else "No questions found"
    )

    if not has_disagreement:
        result.add_warning("Engagement", "No host disagreements detected — may feel scripted")

    if not has_numbers:
        result.add_warning("Engagement", "No specific numbers/data points found")

    # ── Check 6: AI Content Quality Review (uses Gemini) ──
    try:
        quality_score = ai_quality_review(script)
        result.add_check(
            "AI Quality Review",
            quality_score >= 6,
            f"Score: {quality_score}/10"
        )
    except Exception as e:
        result.add_warning("AI Quality Review", f"Could not run: {e}")

    # ── Check 7: No forbidden content ──
    forbidden_patterns = [
        r'(?i)\b(fuck|shit|damn|ass|bitch)\b',  # Profanity (affects monetization)
        r'(?i)(kill yourself|suicide)',             # Harmful content
        r'(?i)(financial advice|invest now|guaranteed)',  # Financial claims
        r'(?i)(cure|medical advice|diagnosis)',     # Medical claims
    ]
    for pattern in forbidden_patterns:
        if re.search(pattern, script):
            result.add_check(
                "Content Safety",
                False,
                f"Forbidden pattern found: {pattern}"
            )
            break
    else:
        result.add_check("Content Safety", True, "No forbidden patterns")

    print(result.summary())
    return result


def ai_quality_review(script: str) -> int:
    """
    Use Gemini as a QA reviewer to score the script quality.
    Returns score 1-10.
    """
    prompt = f"""You are a podcast quality reviewer. Rate this podcast script from 1-10.

CRITERIA:
- Natural conversation flow (not robotic or lecture-like)
- Engaging hooks and interesting information
- Good pacing and structure
- Both hosts contribute meaningfully
- Would a viewer actually watch this for 25 minutes?
- Is the content accurate and not misleading?

SCRIPT (first 3000 chars):
{script[:3000]}

Return ONLY a single integer from 1 to 10. Nothing else."""

    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(prompt)

    try:
        score = int(re.search(r'\d+', response.text).group())
        return min(max(score, 1), 10)
    except Exception:
        return 5  # Default middle score


def qa_audio(audio_data: dict) -> QAResult:
    """QA check on generated audio."""
    result = QAResult()

    print("[QA] Running audio quality checks...")

    duration = audio_data.get("duration_seconds", 0)

    # ── Check 1: Duration ──
    result.add_check(
        "Audio Duration",
        QA_MIN_AUDIO_DURATION <= duration <= QA_MAX_AUDIO_DURATION,
        f"{duration:.0f}s / {duration/60:.1f}min (target: {QA_MIN_AUDIO_DURATION/60:.0f}-{QA_MAX_AUDIO_DURATION/60:.0f} min)"
    )

    # ── Check 2: File exists and has size ──
    audio_path = audio_data.get("audio_path", "")
    if os.path.exists(audio_path):
        size_mb = os.path.getsize(audio_path) / (1024 * 1024)
        result.add_check(
            "Audio File",
            size_mb > 1.0,  # At least 1MB for a 25-min episode
            f"{size_mb:.1f} MB"
        )
    else:
        result.add_check("Audio File", False, "File not found!")

    # ── Check 3: Line count ──
    line_count = audio_data.get("line_count", 0)
    result.add_check(
        "Audio Lines Processed",
        line_count >= 30,
        f"{line_count} lines"
    )

    print(result.summary())
    return result


def qa_video(video_path: str) -> QAResult:
    """QA check on the final video file."""
    result = QAResult()

    print("[QA] Running video quality checks...")

    # ── Check 1: File exists ──
    exists = os.path.exists(video_path)
    result.add_check("Video File Exists", exists, video_path)

    if exists:
        size_mb = os.path.getsize(video_path) / (1024 * 1024)
        # ── Check 2: Reasonable file size ──
        result.add_check(
            "Video Size",
            size_mb > 10,  # At least 10MB for a 25-min video
            f"{size_mb:.1f} MB"
        )

    print(result.summary())
    return result


def qa_full_episode(script_data: dict, audio_data: dict,
                    video_path: str) -> dict:
    """
    Run full QA pipeline on an episode.
    Returns pass/fail with detailed results.
    """
    print("\n" + "="*60)
    print("  QA AGENT - FULL EPISODE REVIEW")
    print("="*60 + "\n")

    script_qa = qa_script(script_data)
    audio_qa = qa_audio(audio_data)
    video_qa = qa_video(video_path)

    overall_passed = script_qa.passed and audio_qa.passed and video_qa.passed
    overall_score = (script_qa.score + audio_qa.score + video_qa.score) / 3

    print(f"\n{'='*60}")
    print(f"  OVERALL: {'APPROVED' if overall_passed else 'REJECTED'}")
    print(f"  Score: {overall_score:.0f}/100")
    print(f"{'='*60}\n")

    return {
        "passed": overall_passed,
        "overall_score": overall_score,
        "script_qa": {"passed": script_qa.passed, "score": script_qa.score},
        "audio_qa": {"passed": audio_qa.passed, "score": audio_qa.score},
        "video_qa": {"passed": video_qa.passed, "score": video_qa.score},
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    print("[QA Agent] Module loaded successfully")
    print("[QA Agent] Ready to validate content")
