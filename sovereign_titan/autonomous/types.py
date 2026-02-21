from __future__ import annotations

import time
from enum import Enum
from typing import Any, Dict, List, Optional


class TaskStatus(Enum):
    """Status of an autonomous task."""
    PENDING = "pending"
    PLANNING = "planning"
    RUNNING = "running"
    PAUSED = "paused"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskCheckpoint:
    """Checkpoint for task recovery."""

    def __init__(self, task_id: str, step: int, state: Dict[str, Any]):
        self.id = f"ckpt_{task_id}_{step}_{int(time.time())}"
        self.task_id = task_id
        self.step = step
        self.state = state
        self.timestamp = time.time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "step": self.step,
            "state": self.state,
            "timestamp": self.timestamp
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'TaskCheckpoint':
        ckpt = cls(data["task_id"], data["step"], data["state"])
        ckpt.id = data["id"]
        ckpt.timestamp = data["timestamp"]
        return ckpt


class ApprovalRequest:
    """Request for human approval."""

    def __init__(self, task_id: str, step: int, action: str,
                 risk_level: float, details: Dict[str, Any]):
        self.id = f"approval_{task_id}_{step}"
        self.task_id = task_id
        self.step = step
        self.action = action
        self.risk_level = risk_level
        self.details = details
        self.created_at = time.time()
        self.resolved = False
        self.approved: Optional[bool] = None
        self.resolved_at: Optional[float] = None
        self.resolved_by: Optional[str] = None

    def approve(self, by: str = "user"):
        self.resolved = True
        self.approved = True
        self.resolved_at = time.time()
        self.resolved_by = by

    def reject(self, by: str = "user"):
        self.resolved = True
        self.approved = False
        self.resolved_at = time.time()
        self.resolved_by = by

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "step": self.step,
            "action": self.action,
            "risk_level": self.risk_level,
            "details": self.details,
            "created_at": self.created_at,
            "resolved": self.resolved,
            "approved": self.approved
        }


class AutonomousTask:
    """
    Representation of an autonomous task.
    """

    def __init__(self, task_id: str, description: str, config: Optional[Dict] = None):
        self.id = task_id
        self.description = description
        self.config = config or {}

        # Execution state
        self.status = TaskStatus.PENDING
        self.current_step = 0
        self.total_steps = 0
        self.plan: Optional[List[Dict]] = None
        self.results: Dict[int, Dict] = {}
        self.errors: List[Dict] = []

        # Checkpoints
        self.checkpoints: List[TaskCheckpoint] = []
        self.last_checkpoint: Optional[TaskCheckpoint] = None

        # Approval tracking
        self.pending_approval: Optional[ApprovalRequest] = None
        self.approval_history: List[ApprovalRequest] = []

        # Timing
        self.created_at = time.time()
        self.started_at: Optional[float] = None
        self.completed_at: Optional[float] = None

        # Configuration
        self.max_steps = config.get("max_steps", 50) if config else 50
        self.auto_approve_threshold = config.get("auto_approve_threshold", 0.3) if config else 0.3
        self.checkpoint_interval = config.get("checkpoint_interval", 5) if config else 5

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "status": self.status.value,
            "current_step": self.current_step,
            "total_steps": self.total_steps,
            "progress": self.current_step / self.total_steps if self.total_steps > 0 else 0,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "errors": len(self.errors),
            "checkpoints": len(self.checkpoints)
        }
