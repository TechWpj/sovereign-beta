from __future__ import annotations

import json
import logging
import time
from queue import Queue
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sovereign_titan.agents.types import AgentMessage, AgentRole

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry


class BaseAgent:
    """Base class for all specialized agents."""

    def __init__(self, name: str, role: AgentRole, model_nexus: ModelNexus,
                 tools: Optional[ToolRegistry] = None):
        self.name = name
        self.role = role
        self.model = model_nexus
        self.tools = tools
        self.logger = logging.getLogger(f"Agent.{name}")

        # Agent state
        self.inbox: Queue = Queue()
        self.outbox: Queue = Queue()
        self.memory: List[Dict] = []
        self.working = False

        # Statistics
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.total_time = 0.0

    @property
    def system_prompt(self) -> str:
        """Override in subclasses to define agent personality."""
        return f"You are {self.name}, a helpful AI assistant specializing in {self.role.value}."

    def receive(self, message: AgentMessage):
        """Receive a message."""
        self.inbox.put(message)
        self.logger.debug(f"Received message from {message.sender}")

    def send(self, recipient: str, content: Any, msg_type: str = "result"):
        """Send a message to another agent or orchestrator."""
        msg = AgentMessage(self.name, recipient, content, msg_type)
        self.outbox.put(msg)
        return msg

    def process_task(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Process a task. Override in subclasses for specialized behavior."""
        start_time = time.time()
        self.working = True

        try:
            # Build prompt with context
            prompt_parts = [f"Task: {task}"]
            if context:
                prompt_parts.insert(0, f"Context: {json.dumps(context, indent=2)}")

            # Generate response
            response = self.model.generate(
                prompt="\n\n".join(prompt_parts),
                system=self.system_prompt,
                temperature=0.7,
                max_tokens=2048
            )

            self.tasks_completed += 1
            self.total_time += time.time() - start_time

            return {
                "success": True,
                "result": response,
                "agent": self.name,
                "role": self.role.value,
                "time": time.time() - start_time
            }

        except Exception as e:
            self.tasks_failed += 1
            self.logger.error(f"Task failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "agent": self.name,
                "role": self.role.value
            }
        finally:
            self.working = False

    def get_stats(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "role": self.role.value,
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
            "total_time": self.total_time,
            "avg_time": self.total_time / self.tasks_completed if self.tasks_completed > 0 else 0,
            "working": self.working
        }
