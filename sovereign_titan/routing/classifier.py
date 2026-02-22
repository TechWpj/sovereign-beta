from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, List


class TaskClassifier:
    """Classifies tasks to determine best model."""

    TASK_PATTERNS: Dict[str, List[str]] = {
        "code": [
            r'\b(code|program|function|script|debug|implement|api|python|javascript|java|c\+\+)\b',
            r'\b(algorithm|class|method|variable|syntax|compile|runtime)\b'
        ],
        "math": [
            r'\b(calculate|compute|solve|equation|formula|math|algebra|calculus)\b',
            r'\b(derivative|integral|probability|statistics|number)\b',
            r'[\d\+\-\*/\=\(\)]{3,}'
        ],
        "creative": [
            r'\b(write|story|poem|creative|imagine|describe|narrative)\b',
            r'\b(fiction|character|plot|scene|dialogue)\b'
        ],
        "analysis": [
            r'\b(analyze|analysis|compare|evaluate|assess|review)\b',
            r'\b(pros|cons|advantages|disadvantages|implications)\b'
        ],
        "simple": [
            r'^(what|who|when|where|why|how) (is|are|was|were) \w+\?*$',
            r'\b(define|meaning|explain briefly)\b'
        ],
        "tool_use": [
            r'\b(open|launch|start|run|kill|stop|restart|execute)\b',
            r'\b(search|fetch|download|install|uninstall)\b',
            r'\b(read file|write file|delete file|list files)\b',
            r'\b(screenshot|screen capture|volume|mute|unmute)\b',
            r'\b(docker|container|wsl|service)\b',
        ]
    }

    @classmethod
    def classify(cls, query: str) -> str:
        """Classify a query into task type."""
        query_lower = query.lower()

        scores: Dict[str, int] = defaultdict(int)

        for task_type, patterns in cls.TASK_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    scores[task_type] += 1

        if not scores:
            return "general"

        return max(scores, key=scores.get)  # type: ignore[arg-type]
