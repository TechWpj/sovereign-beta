"""Embedded training data loader for Holographic Memory."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional


class EmbeddedDataLoader:
    """Loads embedded training data into Holographic Memory."""

    def __init__(self, holographic_memory, persona_engine=None):
        self.memory = holographic_memory
        self.persona = persona_engine
        self.logger = logging.getLogger("EmbeddedDataLoader")
        self.loaded_count = 0
        self.calibration_data: List[Dict[str, Any]] = []

    def load_embedded_data(self, embedded_training_data: Optional[List[str]] = None) -> int:
        """Load embedded training data.

        Args:
            embedded_training_data: List of JSON-encoded training example strings.
                If None or empty, returns 0 (no data to load).

        Returns:
            Number of examples successfully loaded.
        """
        if not embedded_training_data:
            self.logger.info("No embedded training data provided; skipping.")
            return 0
        self.logger.info("Loading embedded training data...")
        self._embedded_training_data = embedded_training_data

        for i, json_str in enumerate(embedded_training_data):
            try:
                example = json.loads(json_str)
                self._process_example(example, i)
                self.loaded_count += 1
            except json.JSONDecodeError as e:
                self.logger.warning(f"Parse error at {i}: {e}")

        self.logger.info(f"Loaded {self.loaded_count} examples")
        return self.loaded_count

    def _process_example(self, example: Dict[str, Any], index: int) -> None:
        """Process a training example."""
        user_query = example.get('user', '')
        thought_process = example.get('thought_process', '')
        response = example.get('response', '')

        composite_text = f"{user_query} {thought_process[:200]} {response[:200]}"

        try:
            self.memory.store(
                key=f"training_{index}",
                content=composite_text,
                metadata={"type": "training_example", "query": user_query[:100]}
            )
        except Exception:
            pass

        if len(self.calibration_data) < 50:
            self.calibration_data.append({
                "query": user_query,
                "thought_process": thought_process,
                "response": response
            })

    def get_stats(self) -> Dict[str, Any]:
        embedded_count = len(getattr(self, '_embedded_training_data', []))
        return {
            "loaded_count": self.loaded_count,
            "calibration_examples": len(self.calibration_data),
            "embedded_count": embedded_count
        }
