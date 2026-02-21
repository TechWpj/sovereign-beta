from __future__ import annotations

import hashlib
import time
from typing import Any, Dict, List, Optional

from .triggers import WorkflowTrigger
from .actions import WorkflowAction


class Workflow:
    """
    Represents an automated workflow.
    """

    def __init__(self, name: str, description: str = ""):
        self.id = f"workflow_{hashlib.md5(name.encode()).hexdigest()[:8]}"
        self.name = name
        self.description = description
        self.triggers: List[WorkflowTrigger] = []
        self.actions: List[WorkflowAction] = []
        self.enabled = True
        self.created_at = time.time()
        self.last_run: Optional[float] = None
        self.run_count = 0
        self.error_count = 0

    def add_trigger(self, trigger: WorkflowTrigger):
        self.triggers.append(trigger)
        return self

    def add_action(self, action: WorkflowAction):
        self.actions.append(action)
        return self

    def should_run(self, event: Dict[str, Any]) -> bool:
        """Check if workflow should run for this event."""
        if not self.enabled:
            return False
        return any(trigger.check(event) for trigger in self.triggers)

    async def run(self, event: Dict[str, Any], titan: Any) -> Dict[str, Any]:
        """Execute the workflow."""
        context = {"event": event, "workflow_id": self.id}
        context.update(event)

        results = []

        for action in self.actions:
            result = await action.execute(context, titan)
            results.append({
                "action": action.action_type,
                **result
            })

            if not result.get("success"):
                self.error_count += 1
                break

        self.last_run = time.time()
        self.run_count += 1

        return {
            "workflow_id": self.id,
            "success": all(r.get("success") for r in results),
            "results": results,
            "context": {k: str(v)[:100] for k, v in context.items()}
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled,
            "triggers": [t.to_dict() for t in self.triggers],
            "actions": [a.to_dict() for a in self.actions],
            "run_count": self.run_count,
            "error_count": self.error_count,
            "last_run": self.last_run
        }
