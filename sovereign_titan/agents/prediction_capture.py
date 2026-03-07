"""Prediction Capture — autonomous retraining data generator.

When Titan logs an [ERROR DELTA: HIGH] during execution, this module captures
the full interaction (prompt, failed prediction, delta analysis, and the eventual
correct path) and archives it as a training-ready SFT row in failed_predictions.jsonl.

This enables the "Titan Fallback" autonomous retraining loop:
1. TRIGGER — ERROR DELTA: HIGH logged during tool execution
2. CAPTURE — Wait for task completion, package the full interaction
3. ARCHIVE — Append to failed_predictions.jsonl
4. EVOLVE — Periodically retrain via LoRA on Lambda Labs
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("PredictionCapture")

# Default output path for captured failed predictions
_DEFAULT_CAPTURE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "failed_predictions.jsonl",
)


@dataclass
class PredictionEvent:
    """A single prediction attempt within a tool-calling interaction."""
    timestamp: str
    system2_ttc: str = ""          # The brainstormed options
    ttc_selection: str = ""        # Which option was selected
    prediction: str = ""           # The PREDICTIVE ANCHOR text
    action: str = ""               # Tool name
    action_input: Dict[str, Any] = field(default_factory=dict)
    observation: str = ""          # What the system actually returned
    error_delta: str = ""          # The ERROR DELTA text
    delta_is_high: bool = False    # Whether delta was HIGH


@dataclass
class CapturedInteraction:
    """A complete interaction that contained at least one HIGH delta."""
    capture_id: str
    timestamp: str
    user_prompt: str
    system_prompt_hash: str  # Don't store full prompt — just hash for dedup
    events: List[PredictionEvent] = field(default_factory=list)
    final_answer: str = ""
    task_succeeded: bool = False
    total_steps: int = 0
    high_delta_count: int = 0


class PredictionCaptureEngine:
    """Captures HIGH delta interactions for autonomous retraining.

    Thread-safe. Writes to failed_predictions.jsonl atomically.
    """

    def __init__(self, capture_path: Optional[str] = None, enabled: bool = True):
        self._capture_path = capture_path or _DEFAULT_CAPTURE_PATH
        self._enabled = enabled
        self._lock = threading.Lock()
        self._active_interactions: Dict[str, CapturedInteraction] = {}
        self._capture_count = 0

        # Stats
        self._total_high_deltas = 0
        self._total_zero_deltas = 0
        self._total_captures_written = 0

        if enabled:
            logger.info(
                "PredictionCapture initialized — writing to %s",
                self._capture_path,
            )

    @property
    def stats(self) -> Dict[str, Any]:
        return {
            "enabled": self._enabled,
            "total_high_deltas": self._total_high_deltas,
            "total_zero_deltas": self._total_zero_deltas,
            "total_captures_written": self._total_captures_written,
            "active_interactions": len(self._active_interactions),
            "capture_path": self._capture_path,
        }

    def start_interaction(
        self,
        interaction_id: str,
        user_prompt: str,
        system_prompt_hash: str = "",
    ) -> None:
        """Begin tracking a new user interaction."""
        if not self._enabled:
            return
        with self._lock:
            self._active_interactions[interaction_id] = CapturedInteraction(
                capture_id=interaction_id,
                timestamp=datetime.now().isoformat(),
                user_prompt=user_prompt,
                system_prompt_hash=system_prompt_hash,
            )

    def record_event(
        self,
        interaction_id: str,
        parsed_response: Dict[str, Any],
        observation: str = "",
    ) -> None:
        """Record a single step (prediction + observation) in an interaction."""
        if not self._enabled:
            return
        with self._lock:
            interaction = self._active_interactions.get(interaction_id)
            if not interaction:
                return

            event = PredictionEvent(
                timestamp=datetime.now().isoformat(),
                system2_ttc=parsed_response.get("system2_ttc", ""),
                ttc_selection=parsed_response.get("ttc_selection", ""),
                prediction=parsed_response.get("prediction", ""),
                action=parsed_response.get("action", ""),
                action_input=parsed_response.get("action_input", {}),
                observation=observation[:2000],  # Cap observation size
                error_delta=parsed_response.get("error_delta", ""),
                delta_is_high=parsed_response.get("delta_is_high", False),
            )
            interaction.events.append(event)
            interaction.total_steps += 1

            if event.delta_is_high:
                interaction.high_delta_count += 1
                self._total_high_deltas += 1
                logger.info(
                    "HIGH ERROR DELTA captured in %s step %d: %s",
                    interaction_id,
                    interaction.total_steps,
                    event.error_delta[:200],
                )
            else:
                self._total_zero_deltas += 1

    def end_interaction(
        self,
        interaction_id: str,
        final_answer: str = "",
        task_succeeded: bool = True,
    ) -> Optional[str]:
        """End an interaction. If it contained HIGH deltas, write to JSONL.

        Returns the capture file path if written, None otherwise.
        """
        if not self._enabled:
            return None
        with self._lock:
            interaction = self._active_interactions.pop(interaction_id, None)
            if not interaction:
                return None

            interaction.final_answer = final_answer[:2000]
            interaction.task_succeeded = task_succeeded

            # Only capture if there were HIGH deltas
            if interaction.high_delta_count == 0:
                return None

            return self._write_capture(interaction)

    def _write_capture(self, interaction: CapturedInteraction) -> str:
        """Atomically append a capture to the JSONL file."""
        record = {
            "capture_id": interaction.capture_id,
            "timestamp": interaction.timestamp,
            "user_prompt": interaction.user_prompt,
            "high_delta_count": interaction.high_delta_count,
            "total_steps": interaction.total_steps,
            "task_succeeded": interaction.task_succeeded,
            "final_answer": interaction.final_answer,
            "events": [asdict(e) for e in interaction.events],
        }

        line = json.dumps(record, ensure_ascii=False) + "\n"

        # Atomic append
        os.makedirs(os.path.dirname(self._capture_path) or ".", exist_ok=True)
        with open(self._capture_path, "a", encoding="utf-8") as f:
            f.write(line)

        self._total_captures_written += 1
        self._capture_count += 1
        logger.info(
            "Captured failed prediction #%d: %s (%d high deltas, %d steps, %s)",
            self._capture_count,
            interaction.capture_id,
            interaction.high_delta_count,
            interaction.total_steps,
            "succeeded" if interaction.task_succeeded else "FAILED",
        )
        return self._capture_path

    def get_capture_count(self) -> int:
        """Return how many interactions have been captured to disk."""
        if not os.path.exists(self._capture_path):
            return 0
        try:
            with open(self._capture_path, "r", encoding="utf-8") as f:
                return sum(1 for _ in f)
        except Exception:
            return 0
