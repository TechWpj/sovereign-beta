from __future__ import annotations

import inspect
import logging
import threading
import time
from functools import wraps
from typing import Any, Callable, Dict, Optional

from sovereign_titan.security.types import ActionCategory, ClearanceLevel
from sovereign_titan.security.exceptions import AuthorizationDenied, SecurityError

logger = logging.getLogger("SecurityDecorators")


def requires_clearance(level: ClearanceLevel, action_category: ActionCategory):
    """
    Decorator to enforce clearance requirements on functions.

    Usage:
        @requires_clearance(ClearanceLevel.OPERATOR, ActionCategory.EXECUTE_TRADE)
        def execute_trade(self, trade_params):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            # Get security kernel and session
            kernel = getattr(self, '_security_kernel', None)
            if not kernel:
                raise SecurityError("No security kernel configured")

            session = kernel.get_current_session()
            if not session:
                raise AuthorizationDenied("No active session")

            # Build action params from function arguments
            action_params = {"function": func.__name__, "args": str(args)[:100]}
            if kwargs:
                action_params["kwargs"] = {k: str(v)[:50] for k, v in kwargs.items()}

            # Authorize
            authorized, decision_type, policy_id = kernel.authorize_action(
                session, action_category, action_params
            )

            if not authorized:
                raise AuthorizationDenied(
                    f"Action {action_category.value} denied for clearance {session.clearance}"
                )

            # Store policy ID for reference
            if policy_id:
                kwargs['_policy_id'] = policy_id
            kwargs['_decision_type'] = decision_type

            return func(self, *args, **kwargs)

        return wrapper
    return decorator


def pre_authorized(action_type: str):
    """
    Decorator for actions that support pre-authorization.

    Checks if action matches a pre-authorization policy for immediate execution,
    otherwise falls through to standard review process.

    Usage:
        @pre_authorized("trade")
        def execute_trade(self, symbol, quantity, side, price):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            kernel = getattr(self, '_security_kernel', None)
            if not kernel:
                raise SecurityError("No security kernel configured")

            session = kernel.get_current_session()
            if not session:
                raise AuthorizationDenied("No active session")

            # Build params dict from function signature
            sig = inspect.signature(func)
            params = sig.bind(self, *args, **kwargs)
            params.apply_defaults()

            action_params = {
                k: v for k, v in params.arguments.items()
                if k != 'self'
            }

            # Check pre-authorization
            is_preauth, policy_id, reason = kernel.policy_manager.check_authorization(
                action_type, action_params
            )

            if is_preauth:
                # Pre-authorized: Execute immediately
                kernel.audit.log(
                    action_type=f"execute_{action_type}",
                    actor_id=session.actor_id,
                    actor_role=session.role.value,
                    clearance_level=session.clearance,
                    action_details=action_params,
                    result="success",
                    reason="Pre-authorized execution",
                    policy_id=policy_id
                )

                kwargs['_pre_authorized'] = True
                kwargs['_policy_id'] = policy_id
                return func(self, *args, **kwargs)
            else:
                # Not pre-authorized: Mark for review
                kwargs['_pre_authorized'] = False
                kwargs['_requires_review'] = True
                return func(self, *args, **kwargs)

        return wrapper
    return decorator


# ---------------------------------------------------------------------------
# Global approval queue — shared between the decorator and the UI/API layer.
# ---------------------------------------------------------------------------

class ApprovalQueue:
    """Thread-safe queue for Human-In-The-Loop approval requests.

    The @requires_approval decorator pushes requests here; the API/CLI
    layer polls or subscribes for pending approvals and pushes responses.
    """

    _instance: Optional["ApprovalQueue"] = None
    _lock_cls = threading.Lock()

    def __init__(self) -> None:
        self._pending: Dict[str, Dict[str, Any]] = {}
        self._responses: Dict[str, bool] = {}
        self._lock = threading.Lock()
        self._events: Dict[str, threading.Event] = {}

    @classmethod
    def get_instance(cls) -> "ApprovalQueue":
        with cls._lock_cls:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def request_approval(
        self,
        request_id: str,
        action_description: str,
        action_params: Dict[str, Any],
        timeout: float = 120.0,
    ) -> bool:
        """Block until the user approves/denies, or timeout (default 2 min).

        Returns True if approved, False if denied or timed out.
        """
        event = threading.Event()
        with self._lock:
            self._pending[request_id] = {
                "description": action_description,
                "params": action_params,
                "timestamp": time.time(),
            }
            self._events[request_id] = event

        logger.info(
            "Approval requested [%s]: %s — params=%s",
            request_id, action_description, action_params,
        )

        # Block until response or timeout
        event.wait(timeout=timeout)

        with self._lock:
            self._pending.pop(request_id, None)
            self._events.pop(request_id, None)
            approved = self._responses.pop(request_id, False)

        logger.info("Approval [%s]: %s", request_id, "APPROVED" if approved else "DENIED/TIMEOUT")
        return approved

    def respond(self, request_id: str, approved: bool) -> bool:
        """Submit an approval/denial for a pending request.

        Returns True if the request was found, False otherwise.
        """
        with self._lock:
            if request_id not in self._events:
                return False
            self._responses[request_id] = approved
            self._events[request_id].set()
        return True

    def get_pending(self) -> Dict[str, Dict[str, Any]]:
        """Return all pending approval requests (for UI polling)."""
        with self._lock:
            return dict(self._pending)


def requires_approval(action_description: str, timeout: float = 120.0):
    """Decorator that pauses execution until the user explicitly approves.

    When the DAG executor or ReAct agent reaches a step decorated with
    @requires_approval, it pushes a confirmation prompt to the Web UI / CLI
    and blocks until the human responds.

    Usage:
        @requires_approval("Titan is about to spend $45.99 on Amazon")
        def purchase_item(self, item, price, **kwargs):
            ...

        @requires_approval("Delete directory permanently")
        def delete_directory(self, path, **kwargs):
            ...

    The decorator generates a unique request ID, sends a human-readable
    description (with interpolated parameters) to the ApprovalQueue, and
    blocks the calling thread.  If the user denies or the request times
    out, AuthorizationDenied is raised.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            import uuid

            # Build action params from signature
            sig = inspect.signature(func)
            bound = sig.bind(self, *args, **kwargs)
            bound.apply_defaults()
            action_params = {
                k: v for k, v in bound.arguments.items()
                if k != 'self' and not k.startswith('_')
            }

            # Interpolate params into the description
            try:
                desc = action_description.format(**action_params)
            except (KeyError, IndexError):
                desc = action_description

            request_id = str(uuid.uuid4())[:8]
            queue = ApprovalQueue.get_instance()

            approved = queue.request_approval(
                request_id=request_id,
                action_description=desc,
                action_params=action_params,
                timeout=timeout,
            )

            if not approved:
                raise AuthorizationDenied(
                    f"Human denied or timed out: {desc}"
                )

            return func(self, *args, **kwargs)

        # Mark function as requiring approval (inspectable)
        wrapper._requires_approval = True
        wrapper._approval_description = action_description
        return wrapper
    return decorator
