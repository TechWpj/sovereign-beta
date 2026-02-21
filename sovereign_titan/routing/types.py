from __future__ import annotations

from typing import Any, Dict, List


class ModelProfile:
    """Profile for a model with its capabilities."""

    def __init__(self, name: str, model_id: str,
                 strengths: List[str],
                 speed: float = 1.0,
                 cost: float = 1.0,
                 max_tokens: int = 4096):
        self.name = name
        self.model_id = model_id
        self.strengths = strengths  # e.g., ["code", "math", "creative", "fast"]
        self.speed = speed  # Relative speed (1.0 = baseline)
        self.cost = cost  # Relative cost
        self.max_tokens = max_tokens

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "model_id": self.model_id,
            "strengths": self.strengths,
            "speed": self.speed,
            "cost": self.cost,
            "max_tokens": self.max_tokens
        }
