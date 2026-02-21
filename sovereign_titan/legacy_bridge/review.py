"""ReviewQueue -- human-in-the-loop review queue.

Extracted from sovereign_titan_v101_unified.py lines 8428-8680.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from queue import PriorityQueue
from typing import Any, Callable, Dict, List, Optional

from sovereign_titan.legacy_bridge.types import ActionRequest, ActionStatus
from sovereign_titan.legacy_bridge.audit import AuditLogger


class ReviewQueue:
    """
    Review Queue for Human-in-the-Loop (HITL) architecture.

    All commit-type actions (Save, Submit, Send, etc.) must pass
    through this queue. The queue supports:

    - Manual approval workflow
    - Auto-approval with timeout (for low-latency mode)
    - Rejection with reason
    - Expiration handling
    - Priority ordering
    """

    def __init__(self, config: Dict[str, Any], audit_logger: AuditLogger):
        self.config = config
        self.audit = audit_logger
        self.logger = logging.getLogger("LegacyBridge.ReviewQueue")

        self.enabled = config.get("enabled", True)
        self.max_size = config.get("max_queue_size", 1000)
        self.auto_approve_timeout = config.get("auto_approve_timeout", None)
        self.commit_actions = set(config.get("commit_actions", [
            "submit", "send", "save", "confirm", "delete", "execute",
        ]))
        self.require_approval_patterns = config.get("require_approval_patterns", [])

        # Queue storage
        self._queue: Dict[str, ActionRequest] = {}
        self._pending_queue: PriorityQueue = PriorityQueue()
        self._lock = threading.Lock()

        # Callbacks
        self._on_approval_callbacks: List[Callable] = []
        self._on_rejection_callbacks: List[Callable] = []

        # Statistics
        self.stats: Dict[str, int] = {
            "submitted": 0,
            "approved": 0,
            "rejected": 0,
            "expired": 0,
            "auto_approved": 0,
        }

    # ------------------------------------------------------------------
    # Submission
    # ------------------------------------------------------------------

    def submit(self, action: ActionRequest, priority: int = 0) -> str:
        """
        Submit an action for review.

        Args:
            action: The action request
            priority: Lower number = higher priority

        Returns:
            Action ID
        """
        if not self.enabled:
            # Auto-approve if queue disabled
            action.status = ActionStatus.APPROVED
            action.approved_at = time.time()
            action.approved_by = "system:queue_disabled"
            return action.id

        with self._lock:
            if len(self._queue) >= self.max_size:
                # Remove oldest expired item
                self._cleanup_expired()

                if len(self._queue) >= self.max_size:
                    raise RuntimeError("Review queue is full")

            action.status = ActionStatus.PENDING
            action.requires_approval = True
            action.approval_reason = self._get_approval_reason(action)

            self._queue[action.id] = action
            self._pending_queue.put((priority, time.time(), action.id))
            self.stats["submitted"] += 1

            self.audit.log_action(action)
            self.logger.info(f"Action submitted for review: {action.id}")

            return action.id

    def _get_approval_reason(self, action: ActionRequest) -> str:
        """Determine why action requires approval."""
        # Check if it's a commit action
        action_name = action.parameters.get("action_name", "").lower()
        if any(commit in action_name for commit in self.commit_actions):
            return f"Commit action: {action_name}"

        # Check patterns
        action_str = json.dumps(action.parameters).lower()
        for pattern in self.require_approval_patterns:
            if re.search(pattern.replace("*", ".*"), action_str, re.IGNORECASE):
                return f"Matches pattern: {pattern}"

        return "Standard review required"

    # ------------------------------------------------------------------
    # Approval / rejection
    # ------------------------------------------------------------------

    def approve(self, action_id: str, approved_by: str = "human") -> bool:
        """
        Approve an action.

        Args:
            action_id: ID of action to approve
            approved_by: Identifier of approver

        Returns:
            True if approved successfully
        """
        with self._lock:
            if action_id not in self._queue:
                return False

            action = self._queue[action_id]
            if action.status != ActionStatus.PENDING:
                return False

            action.status = ActionStatus.APPROVED
            action.approved_at = time.time()
            action.approved_by = approved_by

            self.stats["approved"] += 1
            self.audit.log_action(action)
            self.logger.info(f"Action approved: {action_id} by {approved_by}")

            # Trigger callbacks
            for callback in self._on_approval_callbacks:
                try:
                    callback(action)
                except Exception as e:
                    self.logger.error(f"Approval callback error: {e}")

            return True

    def reject(self, action_id: str, rejected_by: str = "human",
               reason: str = "") -> bool:
        """
        Reject an action.

        Args:
            action_id: ID of action to reject
            rejected_by: Identifier of rejector
            reason: Rejection reason

        Returns:
            True if rejected successfully
        """
        with self._lock:
            if action_id not in self._queue:
                return False

            action = self._queue[action_id]
            if action.status != ActionStatus.PENDING:
                return False

            action.status = ActionStatus.REJECTED
            action.error = reason or "Rejected by reviewer"

            self.stats["rejected"] += 1
            self.audit.log_action(action)
            self.logger.info(f"Action rejected: {action_id} by {rejected_by}: {reason}")

            # Trigger callbacks
            for callback in self._on_rejection_callbacks:
                try:
                    callback(action)
                except Exception as e:
                    self.logger.error(f"Rejection callback error: {e}")

            return True

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get_pending(self) -> List[ActionRequest]:
        """Get all pending actions."""
        with self._lock:
            return [
                action for action in self._queue.values()
                if action.status == ActionStatus.PENDING
            ]

    def get_action(self, action_id: str) -> Optional[ActionRequest]:
        """Get action by ID."""
        return self._queue.get(action_id)

    def wait_for_approval(self, action_id: str,
                          timeout: Optional[float] = None) -> ActionStatus:
        """
        Wait for action to be approved/rejected.

        Args:
            action_id: ID of action to wait for
            timeout: Max wait time (None = auto_approve_timeout)

        Returns:
            Final action status
        """
        timeout = timeout or self.auto_approve_timeout
        start_time = time.time()

        while True:
            action = self.get_action(action_id)
            if not action:
                return ActionStatus.CANCELLED

            if action.status != ActionStatus.PENDING:
                return action.status

            # Check timeout
            if timeout and (time.time() - start_time) > timeout:
                # Auto-approve on timeout (for low-latency mode)
                self.approve(action_id, "system:auto_timeout")
                self.stats["auto_approved"] += 1
                return ActionStatus.APPROVED

            time.sleep(0.1)

    # ------------------------------------------------------------------
    # Maintenance
    # ------------------------------------------------------------------

    def _cleanup_expired(self) -> int:
        """Remove expired pending actions."""
        expired_count = 0
        current_time = time.time()
        expiry_age = 3600  # 1 hour default

        for action_id, action in list(self._queue.items()):
            if action.status == ActionStatus.PENDING:
                if current_time - action.created_at > expiry_age:
                    action.status = ActionStatus.EXPIRED
                    self.stats["expired"] += 1
                    expired_count += 1

        return expired_count

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    def on_approval(self, callback: Callable[[ActionRequest], None]) -> None:
        """Register callback for approval events."""
        self._on_approval_callbacks.append(callback)

    def on_rejection(self, callback: Callable[[ActionRequest], None]) -> None:
        """Register callback for rejection events."""
        self._on_rejection_callbacks.append(callback)

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get queue statistics."""
        with self._lock:
            pending_count = sum(
                1 for a in self._queue.values()
                if a.status == ActionStatus.PENDING
            )
            return {
                **self.stats,
                "current_pending": pending_count,
                "total_in_queue": len(self._queue),
                "max_size": self.max_size,
            }
