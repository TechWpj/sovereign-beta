"""Metacognitive Monitor -- self-monitoring for consciousness loop health.

Detects repetition, mode loops, and stagnation in the consciousness system.
Provides recommendations to the monologue loop for course correction.
"""

import collections
import logging
import time
from typing import Any, Dict, List, Optional

from sovereign_titan import settings

logger = logging.getLogger(__name__)


class MetacognitiveMonitor:
    """Lightweight self-monitor that tracks thought quality and loop health.

    No LLM calls, no IO -- purely in-memory heuristics for detecting
    repetition, stagnation, and mode loops in the consciousness system.
    """

    def __init__(self) -> None:
        self._recent_thoughts: collections.deque = collections.deque(maxlen=30)
        self._mode_sequence: collections.deque = collections.deque(maxlen=20)
        self._last_new_insight_time: float = time.time()
        self._unique_thought_hashes: set = set()
        self._repetition_count: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check_thought(self, thought_text: str) -> Dict[str, Any]:
        """Evaluate a thought for repetition, stagnation, and loop issues.

        Returns a dict with keys:
            repetitive      -- True if thought is too similar to a recent one
            stagnant        -- True if no new insights for an extended period
            loop_detected   -- True if the same mode repeats 4+ times in a row
            recommendation  -- A corrective action string, or None
        """
        now = time.time()
        repetitive = False
        stagnant = False
        loop_detected = False
        recommendation: Optional[str] = None

        # --- Repetition check (Jaccard against last 30 thoughts) ----------
        for prev_text, _ts in self._recent_thoughts:
            if self._jaccard_similarity(thought_text, prev_text) > 0.7:
                repetitive = True
                self._repetition_count += 1
                break

        if not repetitive:
            self._repetition_count = 0
            self._last_new_insight_time = now

        # --- Track unique thought hashes (bounded at 200) -----------------
        thought_hash = hash(thought_text)
        self._unique_thought_hashes.add(thought_hash)
        if len(self._unique_thought_hashes) > 200:
            # Trim by discarding roughly half (arbitrary, keeps set bounded)
            trimmed = set(list(self._unique_thought_hashes)[:100])
            self._unique_thought_hashes = trimmed

        # --- Stagnation check ---------------------------------------------
        time_since_insight = now - self._last_new_insight_time
        if time_since_insight > 300 and self._repetition_count >= 5:
            stagnant = True

        # --- Mode loop detection ------------------------------------------
        loop_detected = self._detect_mode_loop()

        # --- Recommendation logic -----------------------------------------
        if loop_detected:
            recommendation = "force_mode_change"
        elif repetitive and self._repetition_count >= 3:
            recommendation = "randomize_mode"
        elif stagnant:
            recommendation = "increase_temperature"
        else:
            recommendation = None

        # --- Record this thought ------------------------------------------
        self._recent_thoughts.append((thought_text, now))

        return {
            "repetitive": repetitive,
            "stagnant": stagnant,
            "loop_detected": loop_detected,
            "recommendation": recommendation,
        }

    def record_mode(self, mode: str) -> None:
        """Record a mode transition for loop detection."""
        self._mode_sequence.append(mode)

    def get_health(self) -> Dict[str, Any]:
        """Return a health summary of the consciousness loop.

        Returns a dict with keys:
            health_score           -- 0.0 to 1.0 (1.0 = fully healthy)
            repetition_count       -- current consecutive repetition streak
            unique_modes           -- count of distinct modes in recent sequence
            stagnant               -- whether the monitor considers the loop stagnant
            total_thoughts_checked -- number of thoughts in the recent window
        """
        now = time.time()
        unique_modes = len(set(self._mode_sequence))
        time_since_insight = now - self._last_new_insight_time
        stagnant = time_since_insight > 300 and self._repetition_count >= 5
        loop_detected = self._detect_mode_loop()

        # Compute health score: start at 1.0, subtract 0.2 per issue
        health_score = 1.0
        if self._repetition_count > 3:
            health_score -= 0.2
        if stagnant:
            health_score -= 0.2
        if loop_detected:
            health_score -= 0.2
        if unique_modes < 3:
            health_score -= 0.2

        # Clamp to [0.0, 1.0]
        health_score = max(0.0, min(1.0, health_score))

        return {
            "health_score": health_score,
            "repetition_count": self._repetition_count,
            "unique_modes": unique_modes,
            "stagnant": stagnant,
            "total_thoughts_checked": len(self._recent_thoughts),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _jaccard_similarity(self, a: str, b: str) -> float:
        """Word-level Jaccard similarity between two strings."""
        set_a = set(a.lower().split())
        set_b = set(b.lower().split())
        if not set_a and not set_b:
            return 1.0
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union)

    def _detect_mode_loop(self) -> bool:
        """Check if the same mode appears 4+ times consecutively at the tail."""
        if len(self._mode_sequence) < 4:
            return False
        tail = list(self._mode_sequence)
        last_mode = tail[-1]
        consecutive = 0
        for mode in reversed(tail):
            if mode == last_mode:
                consecutive += 1
            else:
                break
        return consecutive >= 4
