from __future__ import annotations

from sovereign_titan.security.types import (
    ClearanceLevel,
    SystemRole,
    ROLE_CLEARANCE,
    ActionCategory,
    ACTION_CLEARANCE,
    AuditEntry,
    SecuritySession,
    PreAuthorizationPolicy,
)
from sovereign_titan.security.exceptions import (
    SecurityError,
    AuthorizationDenied,
    PolicyViolation,
)
from sovereign_titan.security.audit import ImmutableAuditTrail
from sovereign_titan.security.identity import IdentityProvider
from sovereign_titan.security.policy import PolicyManager
from sovereign_titan.security.kernel import SecurityKernel
from sovereign_titan.security.decorators import requires_clearance, pre_authorized
from sovereign_titan.security.trade import TradeRequest, SecureTradeExecutor
from sovereign_titan.security.bridge import SecuredLegacyBridge
from sovereign_titan.security.warden import AutonomousWarden

__all__ = [
    # Types / enums
    "ClearanceLevel",
    "SystemRole",
    "ROLE_CLEARANCE",
    "ActionCategory",
    "ACTION_CLEARANCE",
    # Dataclasses
    "AuditEntry",
    "SecuritySession",
    "PreAuthorizationPolicy",
    "TradeRequest",
    # Exceptions
    "SecurityError",
    "AuthorizationDenied",
    "PolicyViolation",
    # Core classes
    "ImmutableAuditTrail",
    "IdentityProvider",
    "PolicyManager",
    "SecurityKernel",
    # Decorators
    "requires_clearance",
    "pre_authorized",
    # Trade execution
    "SecureTradeExecutor",
    # Bridge
    "SecuredLegacyBridge",
    # Warden
    "AutonomousWarden",
]
