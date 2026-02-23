from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, List, Tuple


class TaskClassifier:
    """Classifies tasks to determine best model.

    Uses weighted pattern matching with negative patterns to avoid
    false-positive routing to tool_use for conversational queries.
    """

    # (pattern, weight) — higher weight = stronger signal for that category.
    # Patterns are matched against the lowercased query.
    TASK_PATTERNS: Dict[str, List[Tuple[str, int]]] = {
        "code": [
            (r'\b(code|program|function|script|debug|implement|api)\b', 1),
            (r'\b(python|javascript|java|c\+\+|typescript|rust|golang)\b', 1),
            (r'\b(algorithm|class|method|variable|syntax|compile|runtime)\b', 1),
        ],
        "math": [
            (r'\b(calculate|compute|solve|equation|formula|math|algebra|calculus)\b', 1),
            (r'\b(derivative|integral|probability|statistics)\b', 1),
            (r'[\d\+\-\*/\=\(\)]{3,}', 1),
        ],
        "creative": [
            (r'\b(write|story|poem|creative|imagine|describe|narrative)\b', 1),
            (r'\b(fiction|character|plot|scene|dialogue)\b', 1),
        ],
        "analysis": [
            (r'\b(analyze|analysis|compare|evaluate|assess|review)\b', 1),
            (r'\b(pros|cons|advantages|disadvantages|implications)\b', 1),
        ],
        "simple": [
            # Short factual questions
            (r'^(what|who|when|where|why|how) (is|are|was|were|did|do|does|can|could|should|would) ', 1),
            (r'\b(define|meaning|explain|tell me about|what does)\b', 1),
            (r'^(hi|hello|hey|thanks|thank you|good morning|good night|bye)\b', 2),
        ],
        "tool_use": [
            # Explicit program/process control verbs with a target (2 words minimum context)
            (r'\b(open|launch|start)\b.+\b(app|program|calculator|notepad|chrome|firefox|'
             r'edge|explorer|cmd|powershell|spotify|discord|steam|vlc|obs|blender|'
             r'word|excel|outlook|settings|browser|paint|terminal)\b', 2),
            (r'\b(kill|terminate|end)\b.+\b(process|task|app)\b', 2),
            (r'\b(open|go\s*to|visit|navigate)\b.+\b(http|www|\.com|\.org|\.net|website|url)\b', 2),
            # Volume / audio hardware
            (r'\b(volume|mute|unmute|set volume|speak|say aloud)\b', 2),
            # Screenshot
            (r'\b(screenshot|screen\s*capture|take a screenshot)\b', 2),
            # File operations with explicit file/path context
            (r'\b(read|write|delete|create)\b.+\b(file|folder|directory|document)\b', 2),
            # Software management
            (r'\b(install|uninstall)\b.+\b(software|package|program|app)\b', 2),
            # Docker / WSL / services
            (r'\b(docker|container|wsl)\b', 1),
            (r'\b(start|stop|restart)\b.+\bservice\b', 2),
            # System power
            (r'\b(shut\s*down|restart|reboot|sleep|lock|hibernate)\b.+\b(computer|system|pc|machine)\b', 2),
            # Fetch / download
            (r'\b(fetch|download|scrape)\b.+\b(page|url|website|content)\b', 2),
            # Play media
            (r'\b(play|stream)\b.+\b(song|video|music|youtube|spotify)\b', 2),
            # Search the web (with explicit intent)
            (r'\b(search|look\s*up|google|bing)\b.+\b(for|about|on)\b', 1),
        ],
    }

    # Negative patterns — if these match, REDUCE tool_use score.
    # Prevents conversational uses of "open", "run", "start", etc.
    _NEGATIVE_TOOL_PATTERNS: List[Tuple[str, int]] = [
        # Questions about concepts, not commands
        (r'^(what|who|when|where|why|how|can|could|should|would|is|are|do|does)\b', 1),
        # Explicit negation
        (r"\b(don'?t|do not|never|can'?t|cannot|shouldn'?t|won'?t)\b", 2),
        # Asking about capabilities / opinions / explanations
        (r'\b(explain|tell me|describe|what do you think|your opinion|can you)\b', 1),
    ]

    @classmethod
    def classify(cls, query: str) -> str:
        """Classify a query into task type."""
        query_lower = query.lower().strip()

        scores: Dict[str, float] = defaultdict(float)

        for task_type, patterns in cls.TASK_PATTERNS.items():
            for pattern, weight in patterns:
                if re.search(pattern, query_lower):
                    scores[task_type] += weight

        # Apply negative patterns to reduce tool_use false positives
        if scores.get("tool_use", 0) > 0:
            for pattern, penalty in cls._NEGATIVE_TOOL_PATTERNS:
                if re.search(pattern, query_lower):
                    scores["tool_use"] -= penalty
            # Floor at 0
            if scores["tool_use"] <= 0:
                del scores["tool_use"]

        if not scores:
            return "general"

        return max(scores, key=scores.get)  # type: ignore[arg-type]
