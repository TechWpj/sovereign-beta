from __future__ import annotations

import random
import time
from enum import Enum
from typing import Any, Dict, Optional


class AgentRole(Enum):
    """Predefined agent roles with specialized capabilities."""
    RESEARCHER = "researcher"
    CODER = "coder"
    ANALYST = "analyst"
    WRITER = "writer"
    CRITIC = "critic"
    PLANNER = "planner"
    EXECUTOR = "executor"


class AgentMessage:
    """Message passed between agents."""

    def __init__(self, sender: str, recipient: str, content: Any,
                 msg_type: str = "task", metadata: Optional[Dict] = None):
        self.id = f"msg_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        self.sender = sender
        self.recipient = recipient
        self.content = content
        self.msg_type = msg_type  # task, result, feedback, query
        self.metadata = metadata or {}
        self.timestamp = time.time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "sender": self.sender,
            "recipient": self.recipient,
            "content": self.content,
            "type": self.msg_type,
            "metadata": self.metadata,
            "timestamp": self.timestamp
        }
