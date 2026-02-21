from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Dict, List, Optional

from .classifier import TaskClassifier
from .types import ModelProfile


class ModelRouter:
    """
    Routes requests to the most appropriate model.

    Features:
    - Task-based routing
    - Load balancing
    - Fallback chains
    - Cost optimization
    """

    def __init__(self):
        self.models: Dict[str, ModelProfile] = {}
        self.routing_rules: Dict[str, str] = {}  # task_type -> model_name
        self.fallback_chain: List[str] = []
        self.logger = logging.getLogger("ModelRouter")

        # Statistics
        self._stats: Dict[str, Any] = {
            "total_requests": 0,
            "routes": defaultdict(int)
        }

        # Default models
        self._setup_defaults()

    def _setup_defaults(self):
        """Setup default model profiles."""
        self.add_model(ModelProfile(
            name="llama-405b",
            model_id="neuralmagic/Meta-Llama-3.1-405B-Instruct-FP8",
            strengths=["general", "analysis", "creative", "complex"],
            speed=0.3,
            cost=1.0,
            max_tokens=8192
        ))

        self.add_model(ModelProfile(
            name="llama-70b",
            model_id="meta-llama/Llama-3.1-70B-Instruct",
            strengths=["general", "analysis", "code"],
            speed=0.6,
            cost=0.4,
            max_tokens=8192
        ))

        self.add_model(ModelProfile(
            name="llama-8b",
            model_id="meta-llama/Llama-3.1-8B-Instruct",
            strengths=["simple", "fast", "general"],
            speed=1.0,
            cost=0.1,
            max_tokens=8192
        ))

        self.add_model(ModelProfile(
            name="deepseek-coder",
            model_id="deepseek-ai/deepseek-coder-33b-instruct",
            strengths=["code", "technical"],
            speed=0.7,
            cost=0.3,
            max_tokens=16384
        ))

        self.add_model(ModelProfile(
            name="qwen-math",
            model_id="Qwen/Qwen2.5-Math-72B-Instruct",
            strengths=["math", "reasoning"],
            speed=0.5,
            cost=0.4,
            max_tokens=4096
        ))

        # Default routing
        self.routing_rules = {
            "code": "deepseek-coder",
            "math": "qwen-math",
            "creative": "llama-405b",
            "analysis": "llama-70b",
            "simple": "llama-8b",
            "general": "llama-70b"
        }

        self.fallback_chain = ["llama-70b", "llama-8b"]

    def add_model(self, profile: ModelProfile):
        """Add a model profile."""
        self.models[profile.name] = profile
        self.logger.info(f"Added model: {profile.name}")

    def set_route(self, task_type: str, model_name: str):
        """Set routing rule for a task type."""
        if model_name in self.models:
            self.routing_rules[task_type] = model_name

    def route(self, query: str, prefer_fast: bool = False,
              prefer_cheap: bool = False) -> ModelProfile:
        """
        Route a query to the best model.

        Args:
            query: The user query
            prefer_fast: Prioritize speed
            prefer_cheap: Prioritize cost
        """
        self._stats["total_requests"] += 1

        # Classify task
        task_type = TaskClassifier.classify(query)

        # Get default model for task
        model_name = self.routing_rules.get(task_type, "llama-70b")

        # Adjust for preferences
        if prefer_fast or prefer_cheap:
            candidates = list(self.models.values())

            if task_type != "general":
                candidates = [m for m in candidates if task_type in m.strengths]

            if prefer_fast:
                candidates.sort(key=lambda m: -m.speed)
            elif prefer_cheap:
                candidates.sort(key=lambda m: m.cost)

            if candidates:
                model_name = candidates[0].name

        self._stats["routes"][model_name] += 1

        return self.models.get(model_name, list(self.models.values())[0])

    def get_model_for_task(self, task_type: str) -> Optional[ModelProfile]:
        """Get the configured model for a task type."""
        model_name = self.routing_rules.get(task_type)
        if model_name:
            return self.models.get(model_name)
        return None

    def list_models(self) -> List[Dict[str, Any]]:
        return [m.to_dict() for m in self.models.values()]

    def get_routing_rules(self) -> Dict[str, str]:
        return self.routing_rules.copy()

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_requests": self._stats["total_requests"],
            "routes": dict(self._stats["routes"]),
            "models_count": len(self.models)
        }
