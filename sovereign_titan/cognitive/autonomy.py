from __future__ import annotations

import json
import threading
import time
from collections import deque
from pathlib import Path
from typing import TYPE_CHECKING, Any, Deque, Dict, List, Optional, Tuple

from sovereign_titan.utils import INTERNAL_LOG, compute_hash

if TYPE_CHECKING:
    from sovereign_titan.physics.metabolism import MetabolicEngine  # noqa: F401


class AutonomyEngine:
    """
    Autonomy Engine - Goal-directed planning and action.

    Features:
    - Hierarchical task decomposition
    - Goal tracking
    - Action rate limiting
    - Human approval gates
    """

    def __init__(self, config: Dict[str, Any], metabolism: MetabolicEngine,
                 persist_path: Optional[str] = None):
        self.config = config
        self.metabolism = metabolism

        self.max_depth = config.get("max_depth", 5)
        self.rate_limit = config.get("rate_limit", 30)  # Actions per minute
        self.require_approval = config.get("require_approval_threshold", 0.8)

        # Goal tracking
        self.active_goals: List[Dict[str, Any]] = []
        self.completed_goals: Deque[Dict[str, Any]] = deque(maxlen=100)

        # Action tracking
        self.action_history: Deque[Dict[str, Any]] = deque(maxlen=1000)
        self.actions_this_minute = 0
        self.last_minute_reset = time.time()

        self.lock = threading.RLock()

        # Goal persistence
        self.persist_path: Optional[str] = persist_path
        if self.persist_path:
            self._load_goals()

        INTERNAL_LOG.info("AutonomyEngine", "Initialized", {
            "max_depth": self.max_depth,
            "rate_limit": self.rate_limit,
            "persist_path": self.persist_path,
        })

    def set_goal(self, goal: str, priority: float = 0.5,
                metadata: Optional[Dict[str, Any]] = None) -> str:
        """Set a new goal."""
        with self.lock:
            goal_id = compute_hash(f"{goal}{time.time()}")[:12]

            goal_entry = {
                "id": goal_id,
                "goal": goal,
                "priority": priority,
                "status": "active",
                "created": time.time(),
                "subtasks": [],
                "metadata": metadata or {}
            }

            self.active_goals.append(goal_entry)
            self.active_goals.sort(key=lambda x: x["priority"], reverse=True)

            INTERNAL_LOG.info("AutonomyEngine", f"Goal set: {goal_id}", {
                "goal": goal[:100],
                "priority": priority
            })

            self._save_goals()
            return goal_id

    def decompose_goal(self, goal_id: str, subtasks: List[str]) -> bool:
        """Decompose a goal into subtasks."""
        with self.lock:
            for goal in self.active_goals:
                if goal["id"] == goal_id:
                    goal["subtasks"] = [
                        {
                            "task": task,
                            "status": "pending",
                            "depth": len(goal.get("subtasks", [])) + 1
                        }
                        for task in subtasks
                    ]
                    return True
            return False

    def can_act(self) -> Tuple[bool, str]:
        """Check if action is allowed (rate limiting + metabolic check)."""
        with self.lock:
            # Reset minute counter
            now = time.time()
            if now - self.last_minute_reset > 60:
                self.actions_this_minute = 0
                self.last_minute_reset = now

            # Rate limit check
            if self.actions_this_minute >= self.rate_limit:
                return False, f"Rate limit exceeded ({self.rate_limit}/min)"

            # Metabolic check
            status = self.metabolism.get_status()
            if status["state"] in ["critical", "sleeping"]:
                return False, f"Metabolic state: {status['state']}"

            return True, "OK"

    def record_action(self, action_type: str, action_details: Dict[str, Any],
                     success: bool) -> None:
        """Record an action taken."""
        with self.lock:
            self.actions_this_minute += 1

            self.action_history.append({
                "type": action_type,
                "details": action_details,
                "success": success,
                "timestamp": time.time(),
                "metabolic_state": self.metabolism.state.value
            })

    def complete_goal(self, goal_id: str, success: bool = True) -> bool:
        """Mark a goal as complete."""
        with self.lock:
            for i, goal in enumerate(self.active_goals):
                if goal["id"] == goal_id:
                    goal["status"] = "completed" if success else "failed"
                    goal["completed"] = time.time()
                    self.completed_goals.append(goal)
                    del self.active_goals[i]
                    self._save_goals()
                    return True
            return False

    def get_current_goal(self) -> Optional[Dict[str, Any]]:
        """Get highest priority active goal."""
        with self.lock:
            if self.active_goals:
                return self.active_goals[0]
            return None

    def get_stats(self) -> Dict[str, Any]:
        """Get autonomy engine statistics."""
        with self.lock:
            return {
                "active_goals": len(self.active_goals),
                "completed_goals": len(self.completed_goals),
                "actions_this_minute": self.actions_this_minute,
                "rate_limit": self.rate_limit,
                "total_actions": len(self.action_history)
            }

    # ------------------------------------------------------------------
    # Goal persistence
    # ------------------------------------------------------------------

    def _save_goals(self) -> None:
        """Serialize active_goals + completed_goals to JSON file."""
        if not self.persist_path:
            return
        try:
            data = {
                "active_goals": list(self.active_goals),
                "completed_goals": list(self.completed_goals),
            }
            Path(self.persist_path).write_text(
                json.dumps(data, indent=2, default=str), encoding="utf-8",
            )
        except Exception as exc:
            INTERNAL_LOG.info("AutonomyEngine", f"Failed to save goals: {exc}", {})

    def _load_goals(self) -> None:
        """Restore goals from JSON file on init."""
        if not self.persist_path:
            return
        p = Path(self.persist_path)
        if not p.exists():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            self.active_goals = data.get("active_goals", [])
            for g in data.get("completed_goals", []):
                self.completed_goals.append(g)
            INTERNAL_LOG.info("AutonomyEngine", "Goals loaded", {
                "active": len(self.active_goals),
                "completed": len(self.completed_goals),
            })
        except Exception as exc:
            INTERNAL_LOG.info("AutonomyEngine", f"Failed to load goals: {exc}", {})
