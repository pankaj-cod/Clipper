"""
AI-powered Clip Detection Engine.
Automatically identifies engaging moments in long-form videos for Shorts/Reels/TikTok.
Uses heuristics (speech rate, hook phrases, laughter) and semantic scoring.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

import structlog

from app.services.video.subtitles import TranscriptSegment

logger = structlog.get_logger(__name__)


@dataclass
class RankedClip:
    start: float
    end: float
    score: float
    title: str
    reasoning: List[str]
    segments: List[TranscriptSegment]


class TranscriptAnalyzer:
    """Analyzes text for engagement signals: hooks, laughter, and high emotion."""

    # Common hooks that retain audience attention in short-form content
    HOOK_PHRASES = [
        r"wait until", r"the truth is", r"you won't believe", 
        r"i couldn't believe", r"here is why", r"stop doing",
        r"this is how", r"the secret to", r"watch this",
        r"let me tell you", r"number one", r"the crazy part"
    ]

    # Whisper often transcribes non-speech sounds
    LAUGHTER_PATTERNS = [r"\[laughs?\]", r"\[laughter\]", r"\bhahaha", r"\blmao"]

    # High energy / emotion lexicon
    EMOTION_WORDS = {
        "crazy", "insane", "love", "hate", "unbelievable", "amazing", 
        "wow", "omg", "shocking", "terrible", "huge", "massive", "secret"
    }

    @classmethod
    def score_hooks(cls, text: str) -> float:
        text_lower = text.lower()
        score = 0.0
        for hook in cls.HOOK_PHRASES:
            if re.search(hook, text_lower):
                score += 3.0  # Strong signal
        return score

    @classmethod
    def score_laughter(cls, text: str) -> float:
        text_lower = text.lower()
        score = 0.0
        for laugh in cls.LAUGHTER_PATTERNS:
            if re.search(laugh, text_lower):
                score += 2.0  # Medium signal
        return score

    @classmethod
    def score_emotion(cls, text: str) -> float:
        words = set(re.findall(r'\b\w+\b', text.lower()))
        matches = words.intersection(cls.EMOTION_WORDS)
        return float(len(matches)) * 1.5


class ClipDetector:
    """
    Scoring engine that evaluates sliding windows of the transcript
    and extracts top-ranked, non-overlapping clips.
    """

    def __init__(
        self,
        min_length: float = 15.0,
        max_length: float = 60.0,
        target_length: float = 30.0,
        window_step: float = 5.0
    ):
        self.min_length = min_length
        self.max_length = max_length
        self.target_length = target_length
        self.window_step = window_step

    def _calculate_speech_rate(self, segments: List[TranscriptSegment]) -> float:
        """Words per second. Fast speech is generally more engaging for shorts."""
        if not segments:
            return 0.0
        total_words = sum(len(seg.words) if seg.words else len(seg.text.split()) for seg in segments)
        duration = segments[-1].end - segments[0].start
        if duration <= 0:
            return 0.0
        return total_words / duration

    def _score_window(self, window_segments: List[TranscriptSegment]) -> RankedClip:
        """Evaluates a specific time window and returns a scored clip."""
        start_time = window_segments[0].start
        end_time = window_segments[-1].end
        duration = end_time - start_time
        
        full_text = " ".join(seg.text for seg in window_segments)
        
        reasons = []
        total_score = 0.0
        
        # 1. Hook Detection
        hook_score = TranscriptAnalyzer.score_hooks(full_text)
        if hook_score > 0:
            total_score += hook_score
            reasons.append("Contains strong hook phrases.")

        # 2. Emotion / Sentiment Spikes
        emotion_score = TranscriptAnalyzer.score_emotion(full_text)
        if emotion_score > 0:
            total_score += emotion_score
            reasons.append("High emotional vocabulary.")

        # 3. Laughter / Entertainment
        laughter_score = TranscriptAnalyzer.score_laughter(full_text)
        if laughter_score > 0:
            total_score += laughter_score
            reasons.append("Laughter detected.")

        # 4. Fast Speech Rate (WPS)
        wps = self._calculate_speech_rate(window_segments)
        if wps > 2.5:  # Arbitrary threshold for fast, engaging speech
            total_score += 2.0
            reasons.append(f"Fast, energetic pacing ({wps:.1f} wps).")

        # 5. Length Penalty (Penalize if too far from target_length)
        length_diff = abs(duration - self.target_length)
        penalty = (length_diff / self.target_length) * 2.0
        total_score -= penalty

        # Generate a mock title based on first few words
        title = " ".join(full_text.split()[:5]) + "..." if full_text else "Engaging Moment"

        return RankedClip(
            start=start_time,
            end=end_time,
            score=max(0.0, total_score),
            title=title.title(),
            reasoning=reasons,
            segments=window_segments
        )

    def _non_maximum_suppression(self, clips: List[RankedClip], iou_threshold: float = 0.3) -> List[RankedClip]:
        """Prevents overlapping clips by keeping only the highest scored clip in an overlap cluster."""
        # Sort by score descending
        sorted_clips = sorted(clips, key=lambda c: c.score, reverse=True)
        keep = []

        for current in sorted_clips:
            overlap = False
            for kept_clip in keep:
                # Calculate Intersection over Union (IoU) in 1D time
                intersection = max(0, min(current.end, kept_clip.end) - max(current.start, kept_clip.start))
                union = max(current.end, kept_clip.end) - min(current.start, kept_clip.start)
                iou = intersection / union if union > 0 else 0
                
                if iou > iou_threshold:
                    overlap = True
                    break
                    
            if not overlap:
                keep.append(current)

        return keep

    def detect(self, transcript: List[TranscriptSegment], top_k: int = 5) -> List[RankedClip]:
        """
        Main pipeline: slides over the transcript, scores windows,
        applies NMS, and returns the top K most engaging clips.
        """
        if not transcript:
            return []

        scored_windows = []
        n = len(transcript)
        
        # Sliding window over the transcript
        for i in range(n):
            current_window = []
            duration = 0.0
            
            for j in range(i, n):
                current_window.append(transcript[j])
                duration = transcript[j].end - transcript[i].start
                
                # If window is within our acceptable length, score it
                if self.min_length <= duration <= self.max_length:
                    scored_clip = self._score_window(current_window)
                    # Only keep windows with actual engagement signals
                    if scored_clip.score > 0:
                        scored_windows.append(scored_clip)
                
                # Break if we exceed max length to start next window
                if duration > self.max_length:
                    break

        logger.info("clip_detector.windows_scored", total=len(scored_windows))

        # Filter overlapping clips to provide distinct moments
        distinct_clips = self._non_maximum_suppression(scored_windows)
        
        # Return top K clips
        top_clips = distinct_clips[:top_k]
        logger.info("clip_detector.done", found=len(top_clips))
        
        return top_clips
