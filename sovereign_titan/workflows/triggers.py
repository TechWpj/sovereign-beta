from __future__ import annotations

import re
import time
from typing import Any, Dict, Optional


class WorkflowTrigger:
    """Base class for workflow triggers."""

    def __init__(self, trigger_type: str, config: Dict[str, Any]):
        self.trigger_type = trigger_type
        self.config = config
        self.id = f"trigger_{trigger_type}_{int(time.time())}"

    def check(self, event: Dict[str, Any]) -> bool:
        """Check if event matches this trigger."""
        raise NotImplementedError

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.trigger_type,
            "config": self.config
        }


class ScheduleTrigger(WorkflowTrigger):
    """Time-based trigger using cron-like syntax."""

    def __init__(self, schedule: str):
        super().__init__("schedule", {"schedule": schedule})
        self.schedule = schedule
        self.last_run: Optional[float] = None

    def check(self, event: Dict[str, Any]) -> bool:
        if event.get("type") != "schedule_tick":
            return False

        # Simple interval parsing (e.g., "every 5 minutes", "every hour")
        schedule_lower = self.schedule.lower()
        current_time = time.time()

        if "every" in schedule_lower:
            if self.last_run is None:
                self.last_run = current_time
                return True

            if "minute" in schedule_lower:
                match = re.search(r'(\d+)\s*minute', schedule_lower)
                minutes = int(match.group(1)) if match else 1
                if current_time - self.last_run >= minutes * 60:
                    self.last_run = current_time
                    return True
            elif "hour" in schedule_lower:
                match = re.search(r'(\d+)\s*hour', schedule_lower)
                hours = int(match.group(1)) if match else 1
                if current_time - self.last_run >= hours * 3600:
                    self.last_run = current_time
                    return True

        return False


class EventTrigger(WorkflowTrigger):
    """Event-based trigger."""

    def __init__(self, event_type: str, conditions: Optional[Dict[str, Any]] = None):
        super().__init__("event", {"event_type": event_type, "conditions": conditions})
        self.event_type = event_type
        self.conditions = conditions or {}

    def check(self, event: Dict[str, Any]) -> bool:
        if event.get("type") != self.event_type:
            return False

        # Check conditions
        for key, expected in self.conditions.items():
            actual = event.get(key)

            if isinstance(expected, str) and expected.startswith("contains:"):
                if expected[9:] not in str(actual):
                    return False
            elif isinstance(expected, str) and expected.startswith("regex:"):
                if not re.search(expected[6:], str(actual)):
                    return False
            elif actual != expected:
                return False

        return True


class WebhookTrigger(WorkflowTrigger):
    """HTTP webhook trigger."""

    def __init__(self, path: str, method: str = "POST"):
        super().__init__("webhook", {"path": path, "method": method})
        self.path = path
        self.method = method.upper()

    def check(self, event: Dict[str, Any]) -> bool:
        if event.get("type") != "webhook":
            return False
        return (event.get("path") == self.path and
                event.get("method", "POST").upper() == self.method)
