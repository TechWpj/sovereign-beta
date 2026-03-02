"""Temporal Pattern Store -- learns user interaction patterns over time.

Tracks interaction histogram by day-of-week and hour, enabling idle
probability prediction and time-aware mode selection.
"""

import collections
import json
import logging
import os
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from sovereign_titan import settings

logger = logging.getLogger(__name__)

_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_HOURS = [str(h) for h in range(24)]
_MODE_DEQUE_MAXLEN = 20


class TemporalPatternStore:
    """Learns temporal interaction patterns and predicts idle probability."""

    def __init__(self, persist_path: str = None) -> None:
        self._persist_path: str = persist_path or settings.TITAN_TEMPORAL_PERSIST_PATH

        # day-of-week -> hour (str "0"-"23") -> interaction count
        self._histogram: Dict[str, Dict[str, int]] = {
            day: {hour: 0 for hour in _HOURS} for day in _DAYS
        }

        # time_period -> mode_name -> bounded deque of bool outcomes
        self._mode_success: Dict[str, Dict[str, collections.deque]] = {
            period: {} for period in ("morning", "afternoon", "evening", "night")
        }

        self._total_interactions: int = 0

        self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def record_interaction(self) -> None:
        """Record an interaction at the current day-of-week and hour."""
        now = datetime.now()
        day = now.strftime("%A")  # e.g. "Monday"
        hour = str(now.hour)

        self._histogram[day][hour] += 1
        self._total_interactions += 1

        if self._total_interactions % 10 == 0:
            self._persist()

    def record_mode_outcome(self, mode: str, success: bool) -> None:
        """Record whether *mode* succeeded during the current time period."""
        period = self._current_time_period()

        if mode not in self._mode_success[period]:
            self._mode_success[period][mode] = collections.deque(maxlen=_MODE_DEQUE_MAXLEN)

        self._mode_success[period][mode].append(success)

        # Persist every 10 total mode records (approximate; cheap check)
        total_records = sum(
            len(dq) for p in self._mode_success.values() for dq in p.values()
        )
        if total_records % 10 == 0:
            self._persist()

    def predict_idle_probability(self) -> float:
        """Return probability [0.0-1.0] that the user is idle right now.

        Based on the histogram count for the current day+hour slot compared
        to the overall average of non-zero slots.
        """
        if self._total_interactions == 0:
            return 0.5

        now = datetime.now()
        day = now.strftime("%A")
        hour = str(now.hour)

        current_count = self._histogram[day][hour]

        # Compute average across all slots that have data (count > 0)
        all_counts = [
            c
            for day_map in self._histogram.values()
            for c in day_map.values()
            if c > 0
        ]

        if not all_counts:
            return 0.5

        average = sum(all_counts) / len(all_counts)

        if average == 0:
            return 0.5

        if current_count < average * 0.3:
            return 0.8  # likely idle
        if current_count > average * 1.5:
            return 0.2  # likely active

        # Linear interpolation between 0.8 (at average*0.3) and 0.2 (at average*1.5)
        low = average * 0.3
        high = average * 1.5
        ratio = (current_count - low) / (high - low)
        return 0.8 - ratio * 0.6

    def get_mode_success_rate(self, mode: str) -> Optional[float]:
        """Return success rate for *mode* in the current time period.

        Returns ``None`` if fewer than 3 data points are available.
        """
        period = self._current_time_period()
        dq = self._mode_success.get(period, {}).get(mode)

        if dq is None or len(dq) < 3:
            return None

        return sum(dq) / len(dq)

    def get_stats(self) -> Dict[str, Any]:
        """Return summary statistics."""
        # Collect (count, day, hour) tuples for ranking
        slots = [
            (count, day, hour)
            for day, hour_map in self._histogram.items()
            for hour, count in hour_map.items()
            if count > 0
        ]
        slots.sort(reverse=True)
        peak_hours = [
            {"day": day, "hour": int(hour), "count": count}
            for count, day, hour in slots[:3]
        ]

        return {
            "total_interactions": self._total_interactions,
            "peak_hours": peak_hours,
            "idle_probability": self.predict_idle_probability(),
        }

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def _persist(self) -> None:
        """Atomically write state to JSON on disk."""
        data = {
            "histogram": self._histogram,
            "mode_success": {
                period: {mode: list(dq) for mode, dq in modes.items()}
                for period, modes in self._mode_success.items()
            },
            "total_interactions": self._total_interactions,
        }

        persist_path = Path(self._persist_path)
        try:
            persist_path.parent.mkdir(parents=True, exist_ok=True)

            # Write to a temp file in the same directory, then rename for atomicity.
            fd, tmp_path = tempfile.mkstemp(
                dir=str(persist_path.parent), suffix=".tmp"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                # On Windows, os.replace works atomically when possible.
                os.replace(tmp_path, str(persist_path))
            except BaseException:
                # Clean up temp file on failure.
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except Exception:
            logger.warning("Failed to persist temporal patterns", exc_info=True)

    def _load(self) -> None:
        """Load state from JSON, handling missing files and corruption."""
        persist_path = Path(self._persist_path)
        if not persist_path.exists():
            return

        try:
            with open(persist_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)

            # Restore histogram
            saved_histogram = data.get("histogram", {})
            for day in _DAYS:
                if day in saved_histogram:
                    for hour in _HOURS:
                        self._histogram[day][hour] = int(
                            saved_histogram[day].get(hour, 0)
                        )

            # Restore mode_success as bounded deques
            saved_modes = data.get("mode_success", {})
            for period in self._mode_success:
                if period in saved_modes:
                    for mode, outcomes in saved_modes[period].items():
                        dq = collections.deque(maxlen=_MODE_DEQUE_MAXLEN)
                        for val in outcomes[-_MODE_DEQUE_MAXLEN:]:
                            dq.append(bool(val))
                        self._mode_success[period][mode] = dq

            self._total_interactions = int(data.get("total_interactions", 0))

        except (json.JSONDecodeError, ValueError, TypeError, KeyError):
            logger.warning(
                "Corrupted temporal pattern file at %s — starting fresh",
                persist_path,
                exc_info=True,
            )
        except Exception:
            logger.warning(
                "Failed to load temporal patterns from %s",
                persist_path,
                exc_info=True,
            )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _current_time_period() -> str:
        """Map the current hour to a named time period."""
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "morning"
        if 12 <= hour < 17:
            return "afternoon"
        if 17 <= hour < 21:
            return "evening"
        return "night"
