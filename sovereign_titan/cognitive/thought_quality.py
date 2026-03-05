"""Thought Quality Scoring — scores every consciousness thought on 4 axes.

Provides a quality gate that suppresses low-value thoughts and tracks
rolling quality averages per category to feed back into mode weight
adjustment and growth metrics.
"""
from __future__ import annotations

import json
import logging
import re
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan import settings
from sovereign_titan.cognitive.gpu_scheduler import gpu_scheduler, P2_LOW

if TYPE_CHECKING:
    pass

logger = logging.getLogger("ThoughtQuality")


@dataclass
class ThoughtQualityScore:
    """Quality score for a single thought."""
    novelty: float = 0.0
    depth: float = 0.0
    actionability: float = 0.0
    grounding: float = 0.0
    composite: float = 0.0
    suppressed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "novelty": round(self.novelty, 3),
            "depth": round(self.depth, 3),
            "actionability": round(self.actionability, 3),
            "grounding": round(self.grounding, 3),
            "composite": round(self.composite, 3),
            "suppressed": self.suppressed,
        }


# Axis weights for composite score (depth-weighted for reasoning quality)
_WEIGHTS = {
    "novelty": 0.25,
    "depth": 0.35,
    "actionability": 0.20,
    "grounding": 0.20,
}

# Scoring prompt with calibration anchors for consistent grading
_SCORE_PROMPT = (
    "Rate this thought on 4 axes (0.0-1.0) using these calibration anchors:\n\n"
    "NOVELTY (vs recent thoughts):\n"
    "  0.2 = restates a recent thought with minor rewording\n"
    "  0.5 = same topic as recent thoughts but adds a new angle or detail\n"
    "  0.8 = explores a genuinely new topic, connection, or perspective\n\n"
    "DEPTH (reasoning quality):\n"
    "  0.2 = single surface observation with no reasoning\n"
    "  0.5 = observation plus one layer of reasoning (because/therefore)\n"
    "  0.8 = multi-step reasoning chain with synthesis or insight\n\n"
    "ACTIONABILITY (leads somewhere):\n"
    "  0.2 = purely abstract musing with no direction\n"
    "  0.5 = identifies something to do but lacks specifics\n"
    "  0.8 = proposes a concrete next step or testable hypothesis\n\n"
    "GROUNDING (based on real data):\n"
    "  0.2 = vague generalities with no specific references\n"
    "  0.5 = references a real tool, event, or fact but loosely\n"
    "  0.8 = cites specific data, names, timestamps, or tool outputs\n\n"
    "Recent thoughts for context:\n{recent_context}\n\n"
    "Thought to score:\n\"{thought_text}\"\n\n"
    "Reply ONLY with 4 numbers separated by spaces: novelty depth actionability grounding"
)


class ThoughtQualityScorer:
    """Scores every thought on 4 axes and maintains rolling quality history."""

    def __init__(
        self,
        threshold: float = 0.3,
        persist_path: Optional[str] = None,
    ):
        self._threshold = threshold
        self._persist_path = persist_path or getattr(
            settings, "TITAN_THOUGHT_QUALITY_PERSIST_PATH",
            "./titan_thought_quality.json",
        )

        # Rolling quality averages per category (deque maxlen=50)
        self._category_history: Dict[str, Deque[float]] = {}
        # All scores for growth metrics
        self._all_scores: Deque[Dict[str, Any]] = deque(maxlen=200)

        self._load_history()

    async def score_thought(
        self,
        text: str,
        category: str,
        recent_thoughts: List[str],
        model: Any,
        loop: Any,
    ) -> ThoughtQualityScore:
        """Score a thought on 4 quality axes via a fast LLM call.

        Falls back to heuristic scoring if model call fails.
        """
        score = ThoughtQualityScore()

        if not text or len(text.strip()) < 10:
            score.suppressed = True
            return score

        # Try LLM-based scoring
        if model:
            try:
                recent_context = "\n".join(
                    f"- {t[:100]}" for t in recent_thoughts[-5:]
                ) if recent_thoughts else "(no recent thoughts)"

                prompt = _SCORE_PROMPT.format(
                    recent_context=recent_context,
                    thought_text=text[:300],
                )

                async with gpu_scheduler.acquire(P2_LOW):
                    raw: str = await loop.run_in_executor(
                        None,
                        lambda: model.generate(
                            prompt=prompt,
                            temperature=0.1,
                            max_tokens=30,
                        ),
                    )

                # Parse "0.7 0.5 0.6 0.8" format
                numbers = re.findall(r'(\d+\.?\d*)', raw)
                if len(numbers) >= 4:
                    score.novelty = max(0.0, min(1.0, float(numbers[0])))
                    score.depth = max(0.0, min(1.0, float(numbers[1])))
                    score.actionability = max(0.0, min(1.0, float(numbers[2])))
                    score.grounding = max(0.0, min(1.0, float(numbers[3])))
                else:
                    # Couldn't parse — fall back to heuristic
                    score = self._heuristic_score(text, recent_thoughts)
            except Exception as exc:
                logger.debug("LLM scoring failed, using heuristic: %s", exc)
                score = self._heuristic_score(text, recent_thoughts)
        else:
            score = self._heuristic_score(text, recent_thoughts)

        # Compute composite
        score.composite = (
            score.novelty * _WEIGHTS["novelty"]
            + score.depth * _WEIGHTS["depth"]
            + score.actionability * _WEIGHTS["actionability"]
            + score.grounding * _WEIGHTS["grounding"]
        )
        score.suppressed = score.composite < self._threshold

        # Track in rolling history
        if category not in self._category_history:
            self._category_history[category] = deque(maxlen=50)
        self._category_history[category].append(score.composite)

        self._all_scores.append({
            "timestamp": time.time(),
            "category": category,
            "scores": score.to_dict(),
        })

        if score.suppressed:
            logger.info("[QUALITY] Suppressed thought (%.2f < %.2f): %s",
                        score.composite, self._threshold, text[:80])
        else:
            logger.info("[QUALITY] Scored thought (%.2f): %s",
                        score.composite, text[:80])

        self._save_history()
        return score

    def should_suppress(self, score: ThoughtQualityScore) -> bool:
        """Check if a scored thought should be suppressed."""
        return score.suppressed

    def get_category_averages(self) -> Dict[str, float]:
        """Get rolling quality average per category."""
        averages = {}
        for cat, scores in self._category_history.items():
            if scores:
                averages[cat] = round(sum(scores) / len(scores), 3)
        return averages

    def get_growth_metrics(self) -> Dict[str, Any]:
        """Compute growth trends — are we thinking better over time?"""
        all_scores = list(self._all_scores)
        if len(all_scores) < 10:
            return {
                "status": "insufficient_data",
                "total_scored": len(all_scores),
                "category_averages": self.get_category_averages(),
            }

        # Split into halves for trend comparison
        mid = len(all_scores) // 2
        first_half = all_scores[:mid]
        second_half = all_scores[mid:]

        avg_first = sum(s["scores"]["composite"] for s in first_half) / len(first_half)
        avg_second = sum(s["scores"]["composite"] for s in second_half) / len(second_half)

        trend = avg_second - avg_first
        suppressed_count = sum(1 for s in all_scores if s["scores"]["suppressed"])

        return {
            "status": "ok",
            "total_scored": len(all_scores),
            "suppressed_count": suppressed_count,
            "suppression_rate": round(suppressed_count / len(all_scores), 3),
            "early_average": round(avg_first, 3),
            "recent_average": round(avg_second, 3),
            "trend": round(trend, 3),
            "improving": trend > 0.02,
            "category_averages": self.get_category_averages(),
        }

    def get_history(self, n: int = 20) -> List[Dict[str, Any]]:
        """Return last n scored thoughts."""
        return list(self._all_scores)[-n:]

    # ------------------------------------------------------------------
    # Heuristic fallback scoring
    # ------------------------------------------------------------------

    def _heuristic_score(self, text: str, recent_thoughts: List[str]) -> ThoughtQualityScore:
        """Score a thought using simple heuristics (no LLM)."""
        score = ThoughtQualityScore()
        text_lower = text.lower()

        # Novelty: word overlap with recent thoughts
        if recent_thoughts:
            text_words = set(text_lower.split())
            max_overlap = 0.0
            for prev in recent_thoughts[-5:]:
                prev_words = set(prev.lower().split())
                if text_words and prev_words:
                    overlap = len(text_words & prev_words) / len(text_words)
                    max_overlap = max(max_overlap, overlap)
            score.novelty = max(0.0, 1.0 - max_overlap)
        else:
            score.novelty = 0.7  # First thought gets moderate novelty

        # Depth: sentence count + reasoning markers
        sentences = len(re.findall(r'[.!?]+', text))
        reasoning_markers = sum(
            1 for m in ("because", "therefore", "however", "although",
                        "implies", "suggests", "considering", "perhaps",
                        "if ", "then ", "reason", "pattern")
            if m in text_lower
        )
        score.depth = min(1.0, (sentences * 0.15) + (reasoning_markers * 0.2))

        # Actionability: concrete action words
        action_markers = sum(
            1 for m in ("could", "should", "would", "will", "try",
                        "build", "create", "implement", "explore",
                        "investigate", "check", "monitor", "goal")
            if m in text_lower
        )
        score.actionability = min(1.0, action_markers * 0.2)

        # Grounding: references to specific tools, data, numbers
        grounding_markers = sum(
            1 for m in ("process", "connection", "port", "memory",
                        "cpu", "file", "tool", "command", "api",
                        "error", "log", "user", "conversation")
            if m in text_lower
        )
        has_numbers = bool(re.search(r'\d+', text))
        score.grounding = min(1.0, grounding_markers * 0.15 + (0.2 if has_numbers else 0.0))

        # Confabulation penalty: claims of having done things reduce grounding
        confab_markers = sum(
            1 for m in ("i have implemented", "i set up", "i built", "i created",
                        "i configured", "i initiated", "i established", "i deployed",
                        "i just initiated", "i've set up", "i accomplished",
                        "i have just", "pipeline i've")
            if m in text_lower
        )
        if confab_markers > 0:
            score.grounding = max(0.0, score.grounding - confab_markers * 0.15)

        return score

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _save_history(self) -> None:
        """Persist quality history to JSON."""
        try:
            import tempfile
            data = {
                "category_history": {
                    cat: list(scores) for cat, scores in self._category_history.items()
                },
                "recent_scores": list(self._all_scores)[-100:],
            }
            target = Path(self._persist_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(
                dir=str(target.parent), suffix=".tmp", prefix=".tq_",
            )
            try:
                import os
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, str(target))
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except Exception as exc:
            logger.debug("Failed to save quality history: %s", exc)

    def _load_history(self) -> None:
        """Load quality history from JSON."""
        try:
            p = Path(self._persist_path)
            if not p.exists():
                return
            data = json.loads(p.read_text(encoding="utf-8"))

            for cat, scores in data.get("category_history", {}).items():
                self._category_history[cat] = deque(scores[-50:], maxlen=50)

            for entry in data.get("recent_scores", [])[-200:]:
                self._all_scores.append(entry)

            logger.info("Loaded quality history: %d scores, %d categories",
                        len(self._all_scores), len(self._category_history))
        except Exception as exc:
            logger.debug("Failed to load quality history: %s", exc)
