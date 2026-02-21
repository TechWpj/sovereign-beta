from __future__ import annotations

import logging
import threading
from typing import Any, Dict, Optional, Tuple

from sovereign_titan.security.types import (
    ACTION_CLEARANCE,
    ActionCategory,
    ClearanceLevel,
    SecuritySession,
)
from sovereign_titan.security.exceptions import AuthorizationDenied
from sovereign_titan.security.audit import ImmutableAuditTrail
from sovereign_titan.security.identity import IdentityProvider
from sovereign_titan.security.policy import PolicyManager


class SecurityKernel:
    """
    Central Security Kernel - Enforces all access control.

    All actions in the system flow through this kernel:
    1. Authentication (who are you?)
    2. Authorization (what can you do?)
    3. Pre-Authorization Check (is this action pre-approved?)
    4. Audit Logging (immutable record)
    5. Execution Gate (proceed or deny)
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger("SecurityKernel")

        # Initialize components
        self.audit = ImmutableAuditTrail(
            self.config.get("audit_directory", "./security_audit")
        )
        self.identity = IdentityProvider(self.audit)
        self.policy_manager = PolicyManager(self.audit)

        # Current session (for single-tenant mode)
        self._current_session: Optional[SecuritySession] = None

        # Emergency stop flag
        self._emergency_stop = False
        self._emergency_stop_lock = threading.Lock()

        # Execution statistics
        self._stats = {
            "authorized": 0,
            "denied": 0,
            "pre_authorized": 0,
            "queued_for_review": 0
        }

        self.logger.info("SecurityKernel initialized")

    def authenticate(self, credentials: Dict[str, Any]) -> Optional[SecuritySession]:
        """
        Authenticate and establish a session.

        For single-tenant HFT: Use admin_key for full authority.
        """
        session = self.identity.authenticate_admin(credentials)
        if session:
            self._current_session = session
        return session

    def get_current_session(self) -> Optional[SecuritySession]:
        """Get the current active session."""
        if self._current_session and self._current_session.is_valid:
            return self._current_session
        return None

    def check_clearance(self, session: SecuritySession,
                       required_level: ClearanceLevel) -> bool:
        """Check if session has required clearance level."""
        return session.clearance >= required_level

    def authorize_action(self, session: SecuritySession,
                        action_category: ActionCategory,
                        action_params: Dict[str, Any]) -> Tuple[bool, str, Optional[str]]:
        """
        Authorize an action.

        Flow:
        1. Check clearance level
        2. Check pre-authorization policies (for trades)
        3. Log decision

        Args:
            session: Authenticated session
            action_category: Category of action
            action_params: Action parameters

        Returns:
            (authorized, decision_type, policy_id)
            decision_type: "clearance", "pre_authorized", "denied"
        """
        # Emergency stop check - always first
        with self._emergency_stop_lock:
            if self._emergency_stop and action_category != ActionCategory.EMERGENCY_STOP:
                self.audit.log(
                    action_type=action_category.value,
                    actor_id=session.actor_id,
                    actor_role=session.role.value,
                    clearance_level=session.clearance,
                    action_details=action_params,
                    result="denied",
                    reason="Emergency stop active"
                )
                self._stats["denied"] += 1
                return False, "denied", None

        # Emergency stop is always allowed
        if action_category == ActionCategory.EMERGENCY_STOP:
            self.audit.log(
                action_type=action_category.value,
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details=action_params,
                result="success"
            )
            self._stats["authorized"] += 1
            return True, "clearance", None

        # Check clearance level
        required_level = ACTION_CLEARANCE.get(action_category, ClearanceLevel.SYS_ADMIN)

        if session.clearance < required_level:
            self.audit.log(
                action_type=action_category.value,
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details=action_params,
                result="denied",
                reason=f"Requires clearance level {required_level}, has {session.clearance}"
            )
            self._stats["denied"] += 1
            return False, "denied", None

        # For execution actions, check pre-authorization
        if action_category == ActionCategory.EXECUTE_TRADE:
            is_preauth, policy_id, reason = self.policy_manager.check_authorization(
                "trade", action_params
            )

            if is_preauth:
                self.audit.log(
                    action_type=action_category.value,
                    actor_id=session.actor_id,
                    actor_role=session.role.value,
                    clearance_level=session.clearance,
                    action_details=action_params,
                    result="success",
                    reason="Pre-authorized",
                    policy_id=policy_id
                )
                self._stats["pre_authorized"] += 1
                return True, "pre_authorized", policy_id
            else:
                # Not pre-authorized - needs review queue
                self._stats["queued_for_review"] += 1
                return True, "requires_review", None

        # Standard clearance-based authorization
        self.audit.log(
            action_type=action_category.value,
            actor_id=session.actor_id,
            actor_role=session.role.value,
            clearance_level=session.clearance,
            action_details=action_params,
            result="success"
        )
        self._stats["authorized"] += 1
        return True, "clearance", None

    def trigger_emergency_stop(self, session: SecuritySession,
                              reason: str = "") -> bool:
        """
        Trigger emergency stop - halts all execution.

        This is ALWAYS allowed regardless of clearance.
        """
        with self._emergency_stop_lock:
            self._emergency_stop = True

        self.audit.log(
            action_type="emergency_stop",
            actor_id=session.actor_id,
            actor_role=session.role.value,
            clearance_level=session.clearance,
            action_details={"reason": reason},
            result="success"
        )

        self.logger.critical(f"EMERGENCY STOP TRIGGERED by {session.actor_id}: {reason}")
        return True

    def reset_emergency_stop(self, session: SecuritySession) -> bool:
        """
        Reset emergency stop - requires SYS_ADMIN.
        """
        if session.clearance < ClearanceLevel.SYS_ADMIN:
            self.audit.log(
                action_type="emergency_reset",
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details={},
                result="denied",
                reason="Requires SYS_ADMIN"
            )
            raise AuthorizationDenied("SYS_ADMIN required to reset emergency stop")

        with self._emergency_stop_lock:
            self._emergency_stop = False

        self.audit.log(
            action_type="emergency_reset",
            actor_id=session.actor_id,
            actor_role=session.role.value,
            clearance_level=session.clearance,
            action_details={},
            result="success"
        )

        self.logger.info(f"Emergency stop reset by {session.actor_id}")
        return True

    @property
    def is_emergency_stopped(self) -> bool:
        """Check if emergency stop is active."""
        with self._emergency_stop_lock:
            return self._emergency_stop

    def get_stats(self) -> Dict[str, Any]:
        """Get security kernel statistics."""
        return {
            "stats": self._stats,
            "audit": self.audit.get_stats(),
            "policies": self.policy_manager.get_stats(),
            "emergency_stop": self._emergency_stop,
            "current_session": {
                "active": self._current_session is not None and self._current_session.is_valid,
                "role": self._current_session.role.value if self._current_session else None,
                "clearance": int(self._current_session.clearance) if self._current_session else None
            }
        }
