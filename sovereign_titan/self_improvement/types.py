from __future__ import annotations

import random
import time
from typing import Any, Dict, Optional


class FeedbackEntry:
    """Represents user feedback on a response."""

    def __init__(self, query: str, response: str, rating: float,
                 feedback_text: str = "", context: Optional[Dict] = None):
        self.id = f"fb_{int(time.time())}_{random.randint(1000, 9999)}"
        self.query = query
        self.response = response
        self.rating = rating  # 0-1 scale
        self.feedback_text = feedback_text
        self.context = context or {}
        self.timestamp = time.time()
        self.processed = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "query": self.query,
            "response": self.response,
            "rating": self.rating,
            "feedback_text": self.feedback_text,
            "timestamp": self.timestamp,
            "processed": self.processed
        }


class ResponsePattern:
    """Learned pattern from feedback."""

    def __init__(self, pattern_type: str, trigger: str,
                 preferred_response: str, confidence: float):
        self.id = f"pat_{int(time.time())}_{random.randint(1000, 9999)}"
        self.pattern_type = pattern_type
        self.trigger = trigger
        self.preferred_response = preferred_response
        self.confidence = confidence
        self.usage_count = 0
        self.success_rate = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.pattern_type,
            "trigger": self.trigger,
            "confidence": self.confidence,
            "usage_count": self.usage_count,
            "success_rate": self.success_rate
        }
