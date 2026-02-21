from __future__ import annotations

import inspect
from functools import wraps
from typing import Callable

from sovereign_titan.security.types import ActionCategory, ClearanceLevel
from sovereign_titan.security.exceptions import AuthorizationDenied, SecurityError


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
