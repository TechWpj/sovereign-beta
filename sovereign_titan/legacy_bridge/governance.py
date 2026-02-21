"""GovernanceProtocol -- the "Brain" of the system.

Extracted from sovereign_titan_v101_unified.py lines 8910-9327.
"""
from __future__ import annotations

import logging
import time
from collections import deque
from typing import Any, Deque, Dict, Optional, Tuple

from sovereign_titan.legacy_bridge.types import (
    ActionRequest,
    ActionStatus,
    ActionType,
    GovernanceMode,
)
from sovereign_titan.legacy_bridge.audit import AuditLogger
from sovereign_titan.legacy_bridge.screen import ScreenReader
from sovereign_titan.legacy_bridge.controller import ActionController
from sovereign_titan.legacy_bridge.review import ReviewQueue
from sovereign_titan.legacy_bridge.decision import DecisionMatrix


class GovernanceProtocol:
    """
    Governance Protocol - The "Brain" of the system.

    Orchestrates:
    - Screen state analysis
    - Decision making via Decision Matrix
    - Action approval via Review Queue
    - Rate limiting and safety controls
    """

    def __init__(self, config: Dict[str, Any],
                 screen_reader: ScreenReader,
                 action_controller: ActionController,
                 audit_logger: AuditLogger):
        self.config = config
        self.screen_reader = screen_reader
        self.action_controller = action_controller
        self.audit = audit_logger
        self.logger = logging.getLogger("LegacyBridge.Governance")

        # Mode
        mode_str = config.get("mode", "standard")
        self.mode = GovernanceMode(mode_str)

        # Components
        self.review_queue = ReviewQueue(
            config.get("review_queue", {}),
            audit_logger,
        )
        self.decision_matrix = DecisionMatrix(
            config.get("decision_matrix", {}),
            audit_logger,
        )

        # Rate limiting
        rate_config = config.get("rate_limiting", {})
        self.rate_limit_enabled = rate_config.get("enabled", True)
        self.max_actions_per_minute = rate_config.get("max_actions_per_minute", 120)
        self.max_commits_per_minute = rate_config.get("max_commits_per_minute", 10)
        self.cooldown_on_error = rate_config.get("cooldown_on_error", 5.0)

        # Rate tracking
        self._action_times: Deque[float] = deque(maxlen=200)
        self._commit_times: Deque[float] = deque(maxlen=50)

        # Safety
        safety_config = config.get("safety", {})
        self.emergency_stop_key = safety_config.get("emergency_stop_key", "escape")
        self.pause_key = safety_config.get("pause_key", "f12")
        self.max_consecutive_errors = safety_config.get("max_consecutive_errors", 5)
        self.error_screenshot = safety_config.get("error_screenshot", True)

        self.consecutive_errors: int = 0
        self.is_paused: bool = False
        self.emergency_stop: bool = False

        # Statistics
        self.stats: Dict[str, int] = {
            "actions_processed": 0,
            "actions_approved": 0,
            "actions_rejected": 0,
            "commits_processed": 0,
            "rate_limit_hits": 0,
            "errors": 0,
        }

    # ------------------------------------------------------------------
    # Rate limiting
    # ------------------------------------------------------------------

    def _check_rate_limit(self, is_commit: bool = False) -> Tuple[bool, str]:
        """Check if action is within rate limits."""
        if not self.rate_limit_enabled:
            return True, ""

        current_time = time.time()
        minute_ago = current_time - 60

        # Clean old entries
        while self._action_times and self._action_times[0] < minute_ago:
            self._action_times.popleft()
        while self._commit_times and self._commit_times[0] < minute_ago:
            self._commit_times.popleft()

        # Check limits
        if len(self._action_times) >= self.max_actions_per_minute:
            self.stats["rate_limit_hits"] += 1
            return False, f"Action rate limit exceeded ({self.max_actions_per_minute}/min)"

        if is_commit and len(self._commit_times) >= self.max_commits_per_minute:
            self.stats["rate_limit_hits"] += 1
            return False, f"Commit rate limit exceeded ({self.max_commits_per_minute}/min)"

        return True, ""

    def _record_action(self, is_commit: bool = False) -> None:
        """Record action for rate limiting."""
        self._action_times.append(time.time())
        if is_commit:
            self._commit_times.append(time.time())

    # ------------------------------------------------------------------
    # Main pipeline
    # ------------------------------------------------------------------

    def process_action(self, action: ActionRequest,
                       context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Process an action through the full governance pipeline.

        Pipeline:
        1. Safety checks (emergency stop, pause)
        2. Rate limiting
        3. Screen state capture
        4. Decision matrix evaluation
        5. Review queue (for commit actions)
        6. Action execution
        7. Post-action verification

        Args:
            action: The action to process
            context: Additional context for evaluation

        Returns:
            Processing result with status and details
        """
        result: Dict[str, Any] = {
            "success": False,
            "action_id": action.id,
            "status": "pending",
            "decision": None,
            "executed": False,
            "error": None,
        }

        # ==============================================================
        # STAGE 1: Safety Checks
        # ==============================================================

        if self.emergency_stop:
            result["error"] = "Emergency stop activated"
            return result

        if self.is_paused:
            result["error"] = "System is paused"
            return result

        # ==============================================================
        # STAGE 2: Rate Limiting
        # ==============================================================

        is_commit = action.action_type == ActionType.COMMIT
        allowed, rate_error = self._check_rate_limit(is_commit)

        if not allowed:
            result["error"] = rate_error
            action.status = ActionStatus.REJECTED
            action.error = rate_error
            return result

        # ==============================================================
        # STAGE 3: Screen State Capture
        # ==============================================================

        try:
            screen_state = self.screen_reader.get_screen_state()
            action.pre_state = screen_state
        except Exception as e:
            self.logger.error(f"Screen capture failed: {e}")
            result["error"] = f"Screen capture failed: {e}"
            self._handle_error()
            return result

        # ==============================================================
        # STAGE 4: Decision Matrix Evaluation
        # ==============================================================

        evaluation = self.decision_matrix.evaluate(screen_state, action, context)
        result["decision"] = evaluation

        if evaluation["decision"] == "reject":
            action.status = ActionStatus.REJECTED
            action.error = evaluation["reason"]
            self.stats["actions_rejected"] += 1
            result["status"] = "rejected"
            return result

        if evaluation["decision"] == "escalate":
            # Force review for escalated actions
            action.requires_approval = True
            action.approval_reason = f"Escalated: {evaluation['reason']}"

        # ==============================================================
        # STAGE 5: Review Queue (for commit actions)
        # ==============================================================

        needs_review = (
            is_commit or
            evaluation["decision"] == "escalate" or
            (self.mode == GovernanceMode.STRICT)
        )

        if needs_review and self.mode != GovernanceMode.LOW_LATENCY:
            self.review_queue.submit(action)

            # Wait for approval (with timeout in standard mode)
            timeout = None
            if self.mode == GovernanceMode.STANDARD:
                timeout = 300  # 5 minute timeout

            final_status = self.review_queue.wait_for_approval(action.id, timeout)

            if final_status != ActionStatus.APPROVED:
                result["status"] = final_status.value
                self.stats["actions_rejected"] += 1
                return result
        else:
            action.status = ActionStatus.APPROVED
            action.approved_at = time.time()
            action.approved_by = f"system:mode_{self.mode.value}"

        # ==============================================================
        # STAGE 6: Action Execution
        # ==============================================================

        try:
            exec_result = self._execute_action(action)
            result["executed"] = exec_result["success"]
            result["execution_result"] = exec_result

            if exec_result["success"]:
                action.status = ActionStatus.EXECUTED
                action.executed_at = time.time()
                action.result = exec_result
                self.stats["actions_approved"] += 1
                self.consecutive_errors = 0
            else:
                action.status = ActionStatus.FAILED
                action.error = exec_result.get("error", "Execution failed")
                self._handle_error()

        except Exception as e:
            self.logger.error(f"Action execution failed: {e}")
            action.status = ActionStatus.FAILED
            action.error = str(e)
            result["error"] = str(e)
            self._handle_error()
            return result

        # ==============================================================
        # STAGE 7: Post-Action Verification
        # ==============================================================

        try:
            time.sleep(0.2)  # Wait for UI update
            post_state = self.screen_reader.get_screen_state(force_refresh=True)
            action.post_state = post_state

            # Detect changes
            changes = self.screen_reader.compare_states(screen_state, post_state)
            result["state_changes"] = changes

        except Exception as e:
            self.logger.warning(f"Post-action verification failed: {e}")

        # Record for rate limiting
        self._record_action(is_commit)
        self.stats["actions_processed"] += 1
        if is_commit:
            self.stats["commits_processed"] += 1

        # Audit log
        self.audit.log_action(action)

        result["success"] = action.status == ActionStatus.EXECUTED
        result["status"] = action.status.value

        return result

    # ------------------------------------------------------------------
    # Action dispatch
    # ------------------------------------------------------------------

    def _execute_action(self, action: ActionRequest) -> Dict[str, Any]:
        """Execute the actual action."""
        params = action.parameters

        if action.action_type == ActionType.CLICK:
            success = self.action_controller.click(
                params.get("x"),
                params.get("y"),
                params.get("button", "left"),
                params.get("clicks", 1),
            )
            return {"success": success}

        elif action.action_type == ActionType.DOUBLE_CLICK:
            success = self.action_controller.double_click(
                params.get("x"),
                params.get("y"),
            )
            return {"success": success}

        elif action.action_type == ActionType.RIGHT_CLICK:
            success = self.action_controller.right_click(
                params.get("x"),
                params.get("y"),
            )
            return {"success": success}

        elif action.action_type == ActionType.TYPE:
            return self.action_controller.safe_keyboard_input(
                params.get("text", ""),
                params.get("verify", True),
            )

        elif action.action_type == ActionType.KEY_PRESS:
            success = self.action_controller.press_key(
                params.get("key"),
                params.get("presses", 1),
            )
            return {"success": success}

        elif action.action_type == ActionType.KEY_COMBO:
            success = self.action_controller.hotkey(*params.get("keys", []))
            return {"success": success}

        elif action.action_type == ActionType.SCROLL:
            success = self.action_controller.scroll(
                params.get("amount", 3),
                params.get("x"),
                params.get("y"),
            )
            return {"success": success}

        elif action.action_type == ActionType.DRAG:
            success = self.action_controller.drag_to(
                params.get("end_x"),
                params.get("end_y"),
                params.get("start_x"),
                params.get("start_y"),
            )
            return {"success": success}

        elif action.action_type == ActionType.WAIT:
            time.sleep(params.get("seconds", 1.0))
            return {"success": True}

        elif action.action_type == ActionType.COMMIT:
            # Commit actions execute their nested action
            nested_action_type = ActionType(params.get("nested_action_type", "click"))
            nested_params = params.get("nested_params", {})

            nested_action = ActionRequest(
                id=f"{action.id}_nested",
                action_type=nested_action_type,
                parameters=nested_params,
            )
            return self._execute_action(nested_action)

        else:
            return {"success": False, "error": f"Unknown action type: {action.action_type}"}

    # ------------------------------------------------------------------
    # Error handling
    # ------------------------------------------------------------------

    def _handle_error(self) -> None:
        """Handle error occurrence."""
        self.consecutive_errors += 1
        self.stats["errors"] += 1

        if self.error_screenshot:
            try:
                screenshot = self.screen_reader.capture_screen()
                self.audit.save_screenshot(screenshot, "error")
            except Exception:
                pass

        if self.consecutive_errors >= self.max_consecutive_errors:
            self.logger.critical(
                "Maximum consecutive errors reached - activating emergency stop"
            )
            self.emergency_stop = True
        else:
            time.sleep(self.cooldown_on_error)

    # ------------------------------------------------------------------
    # Controls
    # ------------------------------------------------------------------

    def pause(self) -> None:
        """Pause the governance system."""
        self.is_paused = True
        self.logger.info("Governance paused")
        self.audit.log_state_change("System paused")

    def resume(self) -> None:
        """Resume the governance system."""
        self.is_paused = False
        self.logger.info("Governance resumed")
        self.audit.log_state_change("System resumed")

    def trigger_emergency_stop(self) -> None:
        """Trigger emergency stop."""
        self.emergency_stop = True
        self.logger.critical("EMERGENCY STOP TRIGGERED")
        self.audit.log_state_change("EMERGENCY STOP")

    def reset_emergency_stop(self) -> None:
        """Reset emergency stop (requires explicit call)."""
        self.emergency_stop = False
        self.consecutive_errors = 0
        self.logger.info("Emergency stop reset")
        self.audit.log_state_change("Emergency stop reset")

    def set_mode(self, mode: GovernanceMode) -> None:
        """Change governance mode."""
        old_mode = self.mode
        self.mode = mode
        self.logger.info(f"Governance mode changed: {old_mode.value} -> {mode.value}")
        self.audit.log_state_change(
            f"Mode change: {old_mode.value} -> {mode.value}",
            {"old_mode": old_mode.value},
            {"new_mode": mode.value},
        )

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive governance statistics."""
        return {
            "mode": self.mode.value,
            "is_paused": self.is_paused,
            "emergency_stop": self.emergency_stop,
            "consecutive_errors": self.consecutive_errors,
            "stats": self.stats,
            "review_queue": self.review_queue.get_stats(),
            "decision_matrix": self.decision_matrix.get_stats(),
        }
