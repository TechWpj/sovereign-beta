from __future__ import annotations

import time
from collections import deque
from typing import TYPE_CHECKING, Any, Deque, Dict, Optional

from sovereign_titan.utils import INTERNAL_LOG

if TYPE_CHECKING:
    from sovereign_titan.physics.inference import ActiveInferenceEngine  # noqa: F401


class RealityEngine:
    """
    Reality Engine - World model and prediction.

    Features:
    - Predictive processing
    - Surprise detection
    - State tracking
    """

    def __init__(self, config: Dict[str, Any], inference: ActiveInferenceEngine):
        self.config = config
        self.inference = inference

        self.prediction_window = config.get("prediction_window", 10)
        self.surprise_threshold = config.get("surprise_threshold", 0.5)

        # World state model
        self.world_state: Dict[str, Any] = {
            "last_update": time.time(),
            "entities": {},
            "relationships": {},
            "predictions": []
        }

        # Prediction tracking
        self.predictions: Deque[Dict[str, Any]] = deque(maxlen=100)
        self.prediction_accuracy = 0.0

        INTERNAL_LOG.info("RealityEngine", "Initialized")

    def update_world_state(self, entity: str, state: Any,
                          confidence: float = 1.0) -> None:
        """Update world model with new information."""
        self.world_state["entities"][entity] = {
            "state": state,
            "confidence": confidence,
            "timestamp": time.time()
        }
        self.world_state["last_update"] = time.time()

    def predict(self, entity: str, horizon: int = 1) -> Dict[str, Any]:
        """Predict future state of entity using linear trend extrapolation."""
        current = self.world_state["entities"].get(entity)

        predicted_state = current["state"] if current else None
        confidence = (current["confidence"] * 0.9 ** horizon) if current else 0.0

        # Linear trend extrapolation from historical predictions with known outcomes
        if current and isinstance(current["state"], (int, float)):
            history = [
                p for p in self.predictions
                if p["entity"] == entity and p.get("actual_state") is not None
            ]
            if history:
                recent = [
                    h.get("actual_state", h["current_state"])
                    for h in history[-5:]
                    if isinstance(h.get("actual_state", h["current_state"]), (int, float))
                ]
                if len(recent) >= 2:
                    delta = recent[-1] - recent[0]
                    avg_delta = delta / len(recent)
                    predicted_state = current["state"] + (avg_delta * horizon)
                    confidence = min(0.8, confidence + 0.1)

        prediction = {
            "entity": entity,
            "horizon": horizon,
            "timestamp": time.time(),
            "current_state": current["state"] if current else None,
            "predicted_state": predicted_state,
            "confidence": confidence,
        }

        self.predictions.append(prediction)
        return prediction

    def check_surprise(self, entity: str, observed_state: Any) -> float:
        """Check if observed state is surprising given predictions."""
        # Find relevant prediction
        for pred in reversed(self.predictions):
            if pred["entity"] == entity:
                # Simple string comparison for surprise
                if str(pred["predicted_state"]) != str(observed_state):
                    surprise = 1.0 - pred["confidence"]
                else:
                    surprise = 0.0

                # Update inference engine
                self.inference.compute_surprisal({
                    "complexity": 0.5,
                    "success": surprise < self.surprise_threshold
                })

                return surprise

        return 0.5  # Default uncertainty

    def get_world_summary(self) -> Dict[str, Any]:
        """Get summary of world model."""
        return {
            "num_entities": len(self.world_state["entities"]),
            "last_update": self.world_state["last_update"],
            "predictions_made": len(self.predictions),
            "entities": list(self.world_state["entities"].keys())[:10]
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get reality engine statistics."""
        return {
            "entities_tracked": len(self.world_state["entities"]),
            "predictions_made": len(self.predictions),
            "surprise_threshold": self.surprise_threshold
        }
