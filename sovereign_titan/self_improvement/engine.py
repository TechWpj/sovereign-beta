from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

from sovereign_titan import settings
from .types import FeedbackEntry, ResponsePattern


class SelfImprovementEngine:
    """
    Self-improvement system that learns from feedback.

    Features:
    - Feedback collection
    - Pattern extraction
    - Response adjustment
    - Performance tracking
    - Automatic fine-tuning triggers
    """

    def __init__(self, model: Optional[Any] = None,
                 vector_store: Optional[Any] = None):
        self.model = model
        self.vector_store = vector_store
        self.logger = logging.getLogger("SelfImprovement")

        # Feedback storage
        self.feedback: List[FeedbackEntry] = []
        self.patterns: Dict[str, ResponsePattern] = {}

        # Performance tracking
        self._stats: Dict[str, int] = {
            "total_feedback": 0,
            "positive_feedback": 0,
            "negative_feedback": 0,
            "patterns_learned": 0,
            "improvements_applied": 0
        }

        # Thresholds
        self.positive_threshold = 0.7
        self.negative_threshold = 0.3
        self.auto_learn_threshold = settings.TITAN_SELF_IMPROVE_LEARN_THRESHOLD

    def add_feedback(self, query: str, response: str,
                     rating: float, feedback_text: str = "") -> FeedbackEntry:
        """
        Add user feedback.

        Args:
            query: Original query
            response: System response
            rating: Rating 0-1 (0=bad, 1=good)
            feedback_text: Optional text feedback
        """
        entry = FeedbackEntry(query, response, rating, feedback_text)
        self.feedback.append(entry)

        self._stats["total_feedback"] += 1
        if rating >= self.positive_threshold:
            self._stats["positive_feedback"] += 1
        elif rating <= self.negative_threshold:
            self._stats["negative_feedback"] += 1

        # Store in vector memory for retrieval
        if self.vector_store:
            metadata = {
                "type": "feedback",
                "rating": rating,
                "feedback_id": entry.id
            }
            self.vector_store.add(
                f"Query: {query}\nResponse: {response[:500]}\nRating: {rating}",
                metadata=metadata,
                collection="feedback"
            )

        # Trigger learning if threshold reached
        if len(self.feedback) >= self.auto_learn_threshold:
            self._auto_learn()

        return entry

    def thumbs_up(self, query: str, response: str) -> FeedbackEntry:
        """Quick positive feedback."""
        return self.add_feedback(query, response, 1.0)

    def thumbs_down(self, query: str, response: str, reason: str = "") -> FeedbackEntry:
        """Quick negative feedback."""
        return self.add_feedback(query, response, 0.0, reason)

    @staticmethod
    def _sanitize_json(text: str) -> str:
        """Clean common LLM JSON mistakes before parsing.

        Handles: control chars, trailing commas, unquoted keys,
        single-quoted strings, and <think> tag leakage.
        """
        # Strip <think>...</think> blocks that leak into output
        text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
        # Remove control characters except \n \r \t
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        # Remove trailing commas before } or ]
        text = re.sub(r',\s*([}\]])', r'\1', text)
        # Fix single-quoted strings -> double-quoted
        # Only apply if no double quotes present (avoid mangling valid JSON)
        if '"' not in text and "'" in text:
            text = text.replace("'", '"')
        return text

    def _auto_learn(self):
        """Automatically extract patterns from accumulated feedback.

        When TITAN_SELF_IMPROVE_NEUTRAL_LEARN is enabled, also learns from
        neutral feedback (rating < positive_threshold), not just negative.
        This allows the system to learn from all non-positive interactions.
        """
        if not self.model:
            return

        # Get unprocessed feedback eligible for learning
        if settings.TITAN_SELF_IMPROVE_NEUTRAL_LEARN:
            # Learn from anything below positive threshold (includes neutral)
            learnable_feedback = [
                f for f in self.feedback
                if not f.processed and f.rating < self.positive_threshold
            ]
        else:
            # Original: only learn from negative feedback
            learnable_feedback = [
                f for f in self.feedback
                if not f.processed and f.rating <= self.negative_threshold
            ]

        min_count = settings.TITAN_SELF_IMPROVE_LEARN_THRESHOLD
        if len(learnable_feedback) < min_count:
            return

        # Analyze patterns (track exactly which items are sent for analysis)
        batch = learnable_feedback[:10]
        feedback_text = "\n\n".join([
            f"Query: {f.query}\nResponse: {f.response[:300]}\nIssue: {f.feedback_text}"
            for f in batch
        ])

        prompt = f"""Analyze these poor responses and identify patterns.

{feedback_text}

Identify common issues and suggest improvements.
Return ONLY valid JSON with no extra text:
{{
    "patterns": [
        {{
            "issue": "description of the problem",
            "trigger": "what causes this issue",
            "improvement": "how to respond better"
        }}
    ]
}}"""

        response = self.model.generate(prompt=prompt, temperature=0.3, max_tokens=500)

        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if not json_match:
                self.logger.warning("Auto-learn: no JSON object found in response")
                return

            raw_json = self._sanitize_json(json_match.group())
            try:
                data = json.loads(raw_json)
            except json.JSONDecodeError:
                # Second attempt: try to fix unquoted keys
                fixed = re.sub(
                    r'(?<=[{,])\s*(\w+)\s*:', r' "\1":', raw_json,
                )
                data = json.loads(fixed)

            for pattern_data in data.get("patterns", []):
                trigger = pattern_data.get("trigger", "")
                improvement = pattern_data.get("improvement", "")
                if not trigger or not improvement:
                    continue
                pattern = ResponsePattern(
                    pattern_type="improvement",
                    trigger=trigger,
                    preferred_response=improvement,
                    confidence=0.7
                )
                self.patterns[pattern.id] = pattern
                self._stats["patterns_learned"] += 1

            # Mark the analyzed batch as processed
            for f in batch:
                f.processed = True

        except json.JSONDecodeError as e:
            self.logger.warning("Auto-learn: JSON parse failed after cleanup: %s", e)
            # Mark batch as processed anyway to avoid retrying the same bad batch
            for f in batch:
                f.processed = True
        except Exception as e:
            self.logger.error("Auto-learn failed: %s", e)

    def get_improvement_suggestions(self, query: str) -> List[str]:
        """Get improvement suggestions for a query based on learned patterns."""
        suggestions: List[str] = []

        query_lower = query.lower()

        for pattern in self.patterns.values():
            if pattern.trigger.lower() in query_lower:
                suggestions.append(pattern.preferred_response)
                pattern.usage_count += 1

        # Also search vector store for similar past feedback
        if self.vector_store:
            results = self.vector_store.search(query, n_results=3, collection="feedback")
            for result in results:
                if result.get("metadata", {}).get("rating", 0) >= self.positive_threshold:
                    # This was a good response, suggest similar approach
                    pass

        return suggestions

    def enhance_response(self, query: str, response: str) -> str:
        """Enhance a response based on learned patterns."""
        suggestions = self.get_improvement_suggestions(query)

        if not suggestions or not self.model:
            return response

        prompt = f"""Improve this response based on past feedback:

Original query: {query}
Original response: {response}

Improvement suggestions:
{chr(10).join(f'- {s}' for s in suggestions)}

Provide an improved response that addresses these suggestions.
Output only the improved response."""

        improved = self.model.generate(prompt=prompt, temperature=0.5, max_tokens=len(response) + 200)

        self._stats["improvements_applied"] += 1

        return improved

    def get_performance_report(self) -> Dict[str, Any]:
        """Generate a performance report."""
        total = self._stats["total_feedback"]

        if total == 0:
            return {"message": "No feedback collected yet"}

        positive_rate = self._stats["positive_feedback"] / total
        negative_rate = self._stats["negative_feedback"] / total

        # Recent trend (last 20 feedback entries)
        recent = self.feedback[-20:] if len(self.feedback) >= 20 else self.feedback
        recent_avg = sum(f.rating for f in recent) / len(recent) if recent else 0

        return {
            "total_feedback": total,
            "positive_rate": positive_rate,
            "negative_rate": negative_rate,
            "neutral_rate": 1 - positive_rate - negative_rate,
            "recent_average_rating": recent_avg,
            "patterns_learned": self._stats["patterns_learned"],
            "improvements_applied": self._stats["improvements_applied"],
            "trend": "improving" if recent_avg > 0.6 else "needs_attention"
        }

    def export_training_data(self, output_path: str,
                             min_rating: float = 0.8) -> Dict[str, Any]:
        """Export high-quality feedback as training data."""
        good_feedback = [f for f in self.feedback if f.rating >= min_rating]

        training_data = []
        for f in good_feedback:
            training_data.append({
                "messages": [
                    {"role": "user", "content": f.query},
                    {"role": "assistant", "content": f.response}
                ]
            })

        with open(output_path, 'w') as file:
            for item in training_data:
                file.write(json.dumps(item) + "\n")

        return {
            "success": True,
            "examples_exported": len(training_data),
            "output_path": output_path
        }

    # ------------------------------------------------------------------
    # Closed-loop inference integration
    # ------------------------------------------------------------------

    def get_response_guidance(self, query: str) -> Optional[str]:
        """Fast pattern lookup for response guidance during inference.

        Searches learned patterns for matching triggers. Returns a guidance
        string if a high-confidence match is found, None otherwise.
        No model call — pure pattern matching for zero latency.
        """
        if not self.patterns:
            return None

        query_lower = query.lower()
        matches = []

        for pattern in self.patterns.values():
            if pattern.confidence < 0.7:
                continue
            if pattern.trigger.lower() in query_lower:
                matches.append(pattern)
                pattern.usage_count += 1

        if not matches:
            return None

        # Return the highest-confidence match
        best = max(matches, key=lambda p: p.confidence)
        return best.preferred_response

    def record_outcome(self, query: str, response: str,
                       success: bool, task_type: str = "") -> None:
        """Record an inference outcome for the self-improvement loop.

        Called after each agent response. Tracks outcomes and accumulates
        data for pattern extraction and fine-tuning triggers.
        """
        rating = 1.0 if success else 0.3
        self.add_feedback(
            query=query[:500],
            response=response[:500],
            rating=rating,
            feedback_text=f"auto:{task_type}:{'success' if success else 'failure'}",
        )

    def should_retrain(self, threshold: int = 50) -> bool:
        """Check if enough patterns have accumulated to justify retraining.

        Returns True when the number of learned patterns exceeds the threshold.
        """
        return len(self.patterns) >= threshold

    def trigger_retrain(self, bg_manager=None) -> Optional[str]:
        """Export training data and optionally submit a retrain background task.

        Args:
            bg_manager: Optional BackgroundTaskManager to submit async retrain.

        Returns:
            Path to the exported training data, or None on failure.
        """
        import os
        import time as _time

        output_dir = settings.TITAN_TRAINING_DATA_DIR
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(
            output_dir,
            f"self_improve_{int(_time.time())}.jsonl",
        )

        try:
            result = self.export_training_data(output_path, min_rating=0.7)
            if result.get("examples_exported", 0) == 0:
                return None

            self.logger.info(
                "Exported %d training examples to %s",
                result["examples_exported"], output_path,
            )

            # Submit background retrain task if manager available
            if bg_manager:
                bg_manager.submit(
                    f"Fine-tune models with {result['examples_exported']} "
                    f"self-improvement examples from {output_path}"
                )

            return output_path

        except Exception as exc:
            self.logger.error("Training data export failed: %s", exc)
            return None

    def get_improvement_summary(self) -> str:
        """Summarize recent learned patterns for consciousness reflection."""
        if not self.patterns:
            return "No patterns learned yet."
        summaries = []
        for pat in list(self.patterns.values())[-5:]:
            summaries.append(f"- Issue: {pat.trigger} -> Fix: {pat.preferred_response}")
        return "\n".join(summaries)

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "feedback_count": len(self.feedback),
            "patterns_count": len(self.patterns)
        }
