"""Thompson Sampling for consciousness mode selection.

Each mode maintains a Beta(alpha, beta) distribution. On each selection,
we sample from each eligible mode's Beta and pick the highest. On outcome,
we update alpha (success) or beta (failure). Periodic decay keeps the
sampler responsive to changing conditions.
"""
from __future__ import annotations

import json
import logging
import os
import random
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from sovereign_titan import settings

logger = logging.getLogger("ThompsonSampler")

# Default prior — weak uniform (lets data dominate quickly)
_DEFAULT_ALPHA = 2.0
_DEFAULT_BETA = 2.0


class ThompsonSampler:
    """Thompson Sampling bandit for consciousness mode selection."""

    def __init__(self, persist_path: str = None) -> None:
        self._path: str = persist_path or settings.TITAN_THOMPSON_PERSIST_PATH
        # mode_name -> {"alpha": float, "beta": float}
        self._distributions: Dict[str, Dict[str, float]] = {}
        self._total_selections: int = 0
        self._decay_interval: int = 50

        # Homeostatic balancing: tracks cycles since each mode last fired
        self._cycles_since_last: Dict[str, int] = {}

        # Bootstrap from disk if available
        self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def select(self, eligible_modes: List[str]) -> str:
        """Draw from each eligible mode's Beta and return the winner.

        Applies a homeostatic starvation boost: modes that haven't fired
        in > 5 cycles get their sample multiplied by 1.5^(cycles - 5),
        capped at 1.5^5 ≈ 7.59. This prevents THINK/LEARN dominance.
        """
        if not eligible_modes:
            raise ValueError("eligible_modes must be non-empty")

        # Ensure every eligible mode has a distribution entry
        self.ensure_modes(eligible_modes)

        best_mode: Optional[str] = None
        best_sample: float = -1.0

        for mode in eligible_modes:
            dist = self._distributions[mode]
            sample = random.betavariate(dist["alpha"], dist["beta"])

            # Homeostatic starvation boost
            cycles_idle = self._cycles_since_last.get(mode, 0)
            if cycles_idle > 5:
                boost = min(1.5 ** (cycles_idle - 5), 1.5 ** 5)  # cap ~7.59
                sample *= boost

            if sample > best_sample:
                best_sample = sample
                best_mode = mode

        self._total_selections += 1
        self._maybe_decay()
        return best_mode  # type: ignore[return-value]

    def update(self, mode: str, success: bool) -> None:
        """Record an outcome for *mode* and persist."""
        self.ensure_modes([mode])
        dist = self._distributions[mode]
        if success:
            dist["alpha"] += 1.0
        else:
            dist["beta"] += 1.0
        self._persist()

    def record_selection(self, mode: str) -> None:
        """Record that *mode* was selected this cycle.

        Resets its starvation counter to 0 and increments all others.
        Called from inner_monologue after each consciousness cycle.
        """
        for m in self._cycles_since_last:
            self._cycles_since_last[m] += 1
        self._cycles_since_last[mode] = 0

    def get_stats(self) -> Dict[str, Any]:
        """Return a snapshot of all mode distributions."""
        stats: Dict[str, Any] = {
            "total_selections": self._total_selections,
            "modes": {},
        }
        for mode, dist in self._distributions.items():
            a, b = dist["alpha"], dist["beta"]
            stats["modes"][mode] = {
                "alpha": round(a, 4),
                "beta": round(b, 4),
                "expected": round(a / (a + b), 4) if (a + b) > 0 else 0.0,
            }
        return stats

    def ensure_modes(self, mode_names: List[str]) -> None:
        """Add any new modes not already tracked, using the default prior."""
        for name in mode_names:
            if name not in self._distributions:
                self._distributions[name] = {
                    "alpha": _DEFAULT_ALPHA,
                    "beta": _DEFAULT_BETA,
                }
            if name not in self._cycles_since_last:
                self._cycles_since_last[name] = 0

    # ------------------------------------------------------------------
    # Decay
    # ------------------------------------------------------------------

    def _maybe_decay(self) -> None:
        """Apply multiplicative decay every *_decay_interval* selections."""
        if self._total_selections % self._decay_interval != 0:
            return
        for dist in self._distributions.values():
            dist["alpha"] = max(1.0, dist["alpha"] * 0.95)
            dist["beta"] = max(1.0, dist["beta"] * 0.95)
        self._persist()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _persist(self) -> None:
        """Atomic JSON write (temp + rename) to prevent corruption."""
        try:
            payload = {
                "distributions": self._distributions,
                "total_selections": self._total_selections,
            }
            target_dir = os.path.dirname(self._path) or "."
            os.makedirs(target_dir, exist_ok=True)

            fd, tmp_path = tempfile.mkstemp(
                dir=target_dir, suffix=".tmp", prefix=".thompson_",
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(payload, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, self._path)
            except Exception:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except Exception as exc:
            logger.warning("Failed to persist Thompson state to %s: %s",
                           self._path, exc)

    def _load(self) -> None:
        """Read state from JSON, handling missing or corrupt files gracefully."""
        try:
            if not os.path.isfile(self._path):
                return
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data.get("distributions"), dict):
                self._distributions = data["distributions"]
            if isinstance(data.get("total_selections"), int):
                self._total_selections = data["total_selections"]
            logger.info("Loaded Thompson state from %s (%d modes)",
                        self._path, len(self._distributions))
        except Exception as exc:
            logger.warning("Failed to load Thompson state from %s: %s — "
                           "starting fresh", self._path, exc)
