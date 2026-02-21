from __future__ import annotations

import re
import time
import threading
from collections import defaultdict, deque
from dataclasses import dataclass
from enum import Enum
from typing import Any, Deque, Dict, List, Tuple

from sovereign_titan.utils.logging import INTERNAL_LOG


class MetabolicState(Enum):
    """States of the metabolic system."""
    OPTIMAL = "optimal"
    ACTIVE = "active"
    FATIGUED = "fatigued"
    CONSERVATION = "conservation"
    SLEEPING = "sleeping"
    CRITICAL = "critical"


@dataclass
class MetabolicStatus:
    """Current metabolic status snapshot."""
    energy: float
    entropy: float
    state: MetabolicState
    last_update: float
    energy_trend: float  # Positive = gaining, negative = losing
    entropy_trend: float


class MetabolicEngine:
    """
    Metabolic Homeostasis Engine.

    Implements energy and entropy dynamics following thermodynamic principles:
    - Energy depletes with cognitive work
    - Energy regenerates over time
    - Entropy rises with errors and surprisal
    - Entropy decays naturally (order emerges)
    - High entropy triggers consolidation (sleep)
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

        # State variables
        self.energy = float(config.get("initial_energy", 850))
        self.entropy = 0.1
        self.state = MetabolicState.OPTIMAL

        # Configuration
        self.max_energy = float(config.get("max_energy", 1000))
        self.regen_rate = float(config.get("regeneration_rate", 5.0))
        self.base_consumption = float(config.get("base_consumption", 10))
        self.complexity_mult = float(config.get("complexity_multiplier", 50))
        self.entropy_decay = float(config.get("entropy_decay", 0.02))
        self.entropy_rise_error = float(config.get("entropy_rise_on_error", 0.05))
        self.conservation_threshold = float(config.get("conservation_threshold", 200))
        self.critical_threshold = float(config.get("critical_threshold", 100))
        self.sleep_entropy = float(config.get("sleep_entropy_threshold", 0.8))
        self.fatigue_threshold = float(config.get("fatigue_threshold", 0.5))

        # Tracking
        self.last_update = time.time()
        self.energy_history: Deque[Tuple[float, float]] = deque(maxlen=100)
        self.entropy_history: Deque[Tuple[float, float]] = deque(maxlen=100)
        self.tasks_completed = 0
        self.tasks_rejected = 0
        self.total_energy_consumed = 0.0

        # Calibration data from autodidactic learning
        self.complexity_calibration: Dict[str, float] = {}

        # Lock for thread safety
        self.lock = threading.RLock()

        INTERNAL_LOG.info("MetabolicEngine", "Initialized", {
            "energy": self.energy,
            "max_energy": self.max_energy,
            "regen_rate": self.regen_rate
        })

    def update(self) -> MetabolicStatus:
        """Update metabolic state based on elapsed time."""
        with self.lock:
            now = time.time()
            dt = now - self.last_update
            self.last_update = now

            # Energy regeneration
            old_energy = self.energy
            regen = self.regen_rate * dt
            self.energy = min(self.max_energy, self.energy + regen)

            # Entropy decay (natural ordering)
            old_entropy = self.entropy
            decay = self.entropy_decay * dt
            self.entropy = max(0, self.entropy - decay)

            # Update state
            self._update_state()

            # Record history
            self.energy_history.append((now, self.energy))
            self.entropy_history.append((now, self.entropy))

            # Calculate trends
            energy_trend = self.energy - old_energy
            entropy_trend = self.entropy - old_entropy

            return MetabolicStatus(
                energy=self.energy,
                entropy=self.entropy,
                state=self.state,
                last_update=now,
                energy_trend=energy_trend,
                entropy_trend=entropy_trend
            )

    def _update_state(self) -> None:
        """Update metabolic state based on current values."""
        if self.entropy >= self.sleep_entropy:
            self.state = MetabolicState.SLEEPING
        elif self.energy < self.critical_threshold:
            self.state = MetabolicState.CRITICAL
        elif self.energy < self.conservation_threshold:
            self.state = MetabolicState.CONSERVATION
        elif self.entropy >= self.fatigue_threshold:
            self.state = MetabolicState.FATIGUED
        elif self.energy < self.max_energy * 0.6:
            self.state = MetabolicState.ACTIVE
        else:
            self.state = MetabolicState.OPTIMAL

    def consume_energy(self, base_cost: float, complexity: float = 0.5) -> float:
        """
        Consume energy for a task.

        Args:
            base_cost: Base energy cost
            complexity: Task complexity (0-1)

        Returns:
            Actual energy consumed
        """
        with self.lock:
            cost = base_cost + (complexity * self.complexity_mult)
            actual_consumed = min(cost, self.energy)
            self.energy -= actual_consumed
            self.total_energy_consumed += actual_consumed
            self.tasks_completed += 1
            self._update_state()

            INTERNAL_LOG.trace("MetabolicEngine", "Energy consumed", {
                "cost": cost,
                "actual": actual_consumed,
                "remaining": self.energy
            })

            return actual_consumed

    def estimate_cost(self, task_type: str, complexity: float = 0.5) -> float:
        """Estimate energy cost for a task type."""
        # Check calibration data first
        if task_type in self.complexity_calibration:
            calibrated_mult = self.complexity_calibration[task_type]
            return self.base_consumption + (complexity * calibrated_mult)
        return self.base_consumption + (complexity * self.complexity_mult)

    def can_accept_task(self, estimated_cost: float) -> Tuple[bool, str]:
        """
        Check if a task can be accepted given current energy.

        Returns:
            (can_accept, reason)
        """
        with self.lock:
            self.update()

            if self.state == MetabolicState.SLEEPING:
                return False, "System in sleep/consolidation mode - entropy too high"

            if self.state == MetabolicState.CRITICAL:
                return False, f"Energy critical ({self.energy:.0f}/{self.max_energy:.0f})"

            if self.state == MetabolicState.CONSERVATION:
                if estimated_cost > self.energy * 0.3:
                    return False, f"Conservation mode - task too expensive ({estimated_cost:.1f}E)"

            if estimated_cost > self.energy:
                return False, f"Insufficient energy ({self.energy:.0f} < {estimated_cost:.0f})"

            return True, "OK"

    def record_error(self, severity: float = 1.0) -> None:
        """Record an error, increasing entropy."""
        with self.lock:
            increase = self.entropy_rise_error * severity
            self.entropy = min(1.0, self.entropy + increase)
            self._update_state()

            INTERNAL_LOG.debug("MetabolicEngine", "Error recorded", {
                "severity": severity,
                "entropy_increase": increase,
                "new_entropy": self.entropy
            })

    def record_success(self, magnitude: float = 1.0) -> None:
        """Record success, slightly decreasing entropy."""
        with self.lock:
            decrease = self.entropy_decay * magnitude * 0.5
            self.entropy = max(0, self.entropy - decrease)
            self._update_state()

    def force_sleep(self, duration: float = 5.0) -> None:
        """Force a sleep/consolidation cycle."""
        with self.lock:
            INTERNAL_LOG.info("MetabolicEngine", f"Entering forced sleep for {duration}s")
            old_state = self.state
            self.state = MetabolicState.SLEEPING

            # Simulate sleep - entropy drops, energy rises
            sleep_start = time.time()
            while time.time() - sleep_start < duration:
                time.sleep(0.1)
                self.entropy = max(0, self.entropy - self.entropy_decay * 0.5)
                self.energy = min(self.max_energy, self.energy + self.regen_rate * 0.5)

            self._update_state()
            INTERNAL_LOG.info("MetabolicEngine", "Sleep complete", {
                "energy": self.energy,
                "entropy": self.entropy
            })

    def calibrate_from_examples(self, examples: List[Dict[str, Any]]) -> int:
        """
        Calibrate complexity multipliers from training examples.

        Args:
            examples: List of training examples with energy cost information

        Returns:
            Number of calibrations applied
        """
        calibrations = 0
        type_costs: Dict[str, List[float]] = defaultdict(list)

        for example in examples:
            thought = example.get("thought_process", "")

            # Parse energy costs from thought process
            cost_match = re.search(r"Estimated Cost:\s*(\d+(?:\.\d+)?)\s*E", thought)
            type_match = re.search(r"type[=:]?\s*(\w+)", thought.lower())
            complexity_match = re.search(r"Complexity:\s*(\d+(?:\.\d+)?)", thought)

            if cost_match:
                cost = float(cost_match.group(1))
                complexity = float(complexity_match.group(1)) if complexity_match else 0.5
                task_type = type_match.group(1) if type_match else "general"

                # Back-calculate multiplier: cost = base + (complexity * mult)
                if complexity > 0:
                    implied_mult = (cost - self.base_consumption) / complexity
                    type_costs[task_type].append(implied_mult)

        # Average the multipliers for each type
        for task_type, multipliers in type_costs.items():
            if multipliers:
                avg_mult = sum(multipliers) / len(multipliers)
                self.complexity_calibration[task_type] = avg_mult
                calibrations += 1
                INTERNAL_LOG.info("MetabolicEngine", f"Calibrated {task_type}", {
                    "multiplier": avg_mult,
                    "samples": len(multipliers)
                })

        return calibrations

    def get_status(self) -> Dict[str, Any]:
        """Get full metabolic status."""
        with self.lock:
            self.update()
            return {
                "energy": self.energy,
                "max_energy": self.max_energy,
                "energy_percent": (self.energy / self.max_energy) * 100,
                "entropy": self.entropy,
                "state": self.state.value,
                "tasks_completed": self.tasks_completed,
                "tasks_rejected": self.tasks_rejected,
                "total_energy_consumed": self.total_energy_consumed,
                "calibrations": len(self.complexity_calibration)
            }

    def get_energy_bar(self, width: int = 10) -> str:
        """Generate ASCII energy bar."""
        with self.lock:
            percent = self.energy / self.max_energy
            filled = int(percent * width)
            empty = width - filled
            bar = "\u2588" * filled + "\u2591" * empty

            # State emoji
            emoji_map = {
                MetabolicState.OPTIMAL: "\U0001f7e2",
                MetabolicState.ACTIVE: "\U0001f535",
                MetabolicState.FATIGUED: "\U0001f7e1",
                MetabolicState.CONSERVATION: "\U0001f7e0",
                MetabolicState.CRITICAL: "\U0001f534",
                MetabolicState.SLEEPING: "\U0001f4a4"
            }
            emoji = emoji_map.get(self.state, "\u26aa")

            return f"{emoji} [{bar}] {percent*100:.0f}%"
