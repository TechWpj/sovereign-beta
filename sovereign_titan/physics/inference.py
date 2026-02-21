from __future__ import annotations

import random
import time
import threading
from collections import deque
from typing import Any, Deque, Dict

from sovereign_titan.utils.logging import INTERNAL_LOG

from sovereign_titan.physics.metabolism import MetabolicEngine


class ActiveInferenceEngine:
    """
    Active Inference Engine implementing the Free Energy Principle.

    - Maintains predictions about expected inputs
    - Computes surprisal (prediction error)
    - Adjusts temperature (exploration vs exploitation)
    - Minimizes free energy through action and perception
    """

    def __init__(self, config: Dict[str, Any], metabolism: MetabolicEngine):
        self.config = config
        self.metabolism = metabolism

        # Temperature parameters
        self.base_temperature = config.get("base_temperature", 0.7)
        self.min_temperature = config.get("min_temperature", 0.1)
        self.max_temperature = config.get("max_temperature", 1.5)
        self.surprisal_sensitivity = config.get("surprisal_sensitivity", 0.3)
        self.entropy_weight = config.get("entropy_weight", 0.5)

        # Current state
        self.current_temperature = self.base_temperature
        self.surprisal_history: Deque[float] = deque(maxlen=100)
        self.prediction_errors: Deque[float] = deque(maxlen=50)

        # Prediction model (simple exponential smoothing)
        self.expected_complexity = 0.5
        self.expected_success_rate = 0.9
        self.smoothing_factor = 0.3

        # Statistics
        self.total_predictions = 0
        self.accurate_predictions = 0

        self.lock = threading.RLock()

        INTERNAL_LOG.info("ActiveInference", "Initialized", {
            "base_temp": self.base_temperature,
            "sensitivity": self.surprisal_sensitivity
        })

    def compute_surprisal(self, observation: Dict[str, Any]) -> float:
        """
        Compute surprisal (negative log probability) of an observation.

        Higher surprisal = more unexpected = higher prediction error
        """
        with self.lock:
            surprisal = 0.0

            # Complexity surprisal
            actual_complexity = observation.get("complexity", 0.5)
            complexity_error = abs(actual_complexity - self.expected_complexity)
            surprisal += complexity_error * 2

            # Success/failure surprisal
            if "success" in observation:
                expected_success = self.expected_success_rate
                actual_success = 1.0 if observation["success"] else 0.0
                success_error = abs(actual_success - expected_success)
                surprisal += success_error

            # Novelty surprisal (if query has low memory similarity)
            if "memory_similarity" in observation:
                novelty = 1.0 - observation["memory_similarity"]
                surprisal += novelty * 0.5

            # Normalize to [0, 1]
            surprisal = min(1.0, surprisal / 3.0)

            self.surprisal_history.append(surprisal)
            self.total_predictions += 1

            return surprisal

    def update_predictions(self, observation: Dict[str, Any]) -> None:
        """Update internal predictions based on observation."""
        with self.lock:
            # Exponential smoothing update
            if "complexity" in observation:
                self.expected_complexity = (
                    self.smoothing_factor * observation["complexity"] +
                    (1 - self.smoothing_factor) * self.expected_complexity
                )

            if "success" in observation:
                actual = 1.0 if observation["success"] else 0.0
                self.expected_success_rate = (
                    self.smoothing_factor * actual +
                    (1 - self.smoothing_factor) * self.expected_success_rate
                )

                # Track prediction accuracy
                predicted_success = self.expected_success_rate > 0.5
                if predicted_success == observation["success"]:
                    self.accurate_predictions += 1

    def get_dynamic_temperature(self) -> float:
        """
        Compute dynamic temperature based on surprisal and entropy.

        - High surprisal -> Higher temperature (more exploration)
        - High entropy -> Higher temperature (more creativity)
        - Low energy -> Lower temperature (conserve resources)
        """
        with self.lock:
            # Base temperature
            temp = self.base_temperature

            # Surprisal adjustment
            if self.surprisal_history:
                mean_surprisal = sum(self.surprisal_history) / len(self.surprisal_history)
                temp += mean_surprisal * self.surprisal_sensitivity

            # Entropy adjustment
            metabolic_status = self.metabolism.get_status()
            entropy = metabolic_status.get("entropy", 0)
            temp += entropy * self.entropy_weight

            # Energy conservation
            energy_percent = metabolic_status.get("energy_percent", 100) / 100
            if energy_percent < 0.3:
                temp *= 0.7  # Reduce temperature when low energy

            # Clamp to valid range
            self.current_temperature = max(
                self.min_temperature,
                min(self.max_temperature, temp)
            )

            return self.current_temperature

    def compute_free_energy(self) -> float:
        """
        Compute current free energy (to be minimized).

        F = E[log q(s) - log p(o,s)]
        Simplified: F ~ prediction_error + complexity_cost
        """
        with self.lock:
            # Mean surprisal
            mean_surprisal = 0.0
            if self.surprisal_history:
                mean_surprisal = sum(self.surprisal_history) / len(self.surprisal_history)

            # Entropy contribution
            metabolic_status = self.metabolism.get_status()
            entropy = metabolic_status.get("entropy", 0)

            # Free energy
            free_energy = mean_surprisal + (entropy * self.entropy_weight)

            return free_energy

    def should_explore(self) -> bool:
        """Determine if system should explore (high temp) or exploit (low temp)."""
        temp = self.get_dynamic_temperature()
        # Probabilistic based on temperature
        explore_prob = (temp - self.min_temperature) / (self.max_temperature - self.min_temperature)
        return random.random() < explore_prob

    def get_status(self) -> Dict[str, Any]:
        """Get active inference status."""
        with self.lock:
            return {
                "temperature": self.current_temperature,
                "base_temperature": self.base_temperature,
                "mean_surprisal": sum(self.surprisal_history) / len(self.surprisal_history) if self.surprisal_history else 0,
                "free_energy": self.compute_free_energy(),
                "expected_complexity": self.expected_complexity,
                "expected_success_rate": self.expected_success_rate,
                "total_predictions": self.total_predictions,
                "prediction_accuracy": self.accurate_predictions / max(1, self.total_predictions)
            }
