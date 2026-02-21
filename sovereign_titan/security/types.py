from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Dict, Optional


# Clearance levels - higher = more authority
class ClearanceLevel(IntEnum):
    """Security clearance levels following principle of least privilege."""
    OBSERVER = 0       # Read-only: logs, market data
    ANALYST = 3        # Simulations, signals, no execution
    OPERATOR = 5       # Execute within pre-authorized bounds
    SYS_ADMIN = 7      # Full authority: define policies, deploy strategies
    EMERGENCY = 10     # Emergency override (e.g., kill switch) - audit-only


class SystemRole(Enum):
    """System roles for RBAC."""
    OBSERVER = "observer"
    ANALYST = "analyst"
    OPERATOR = "operator"
    SYS_ADMIN = "sys_admin"
    EXECUTION_AGENT = "execution_agent"  # Automated service account


# Role to clearance mapping
ROLE_CLEARANCE = {
    SystemRole.OBSERVER: ClearanceLevel.OBSERVER,
    SystemRole.ANALYST: ClearanceLevel.ANALYST,
    SystemRole.OPERATOR: ClearanceLevel.OPERATOR,
    SystemRole.SYS_ADMIN: ClearanceLevel.SYS_ADMIN,
    SystemRole.EXECUTION_AGENT: ClearanceLevel.OPERATOR,  # Agents operate within bounds
}


class ActionCategory(Enum):
    """Categories of actions with required clearance."""
    READ_DATA = "read_data"                    # Level 0+
    RUN_SIMULATION = "run_simulation"          # Level 3+
    GENERATE_SIGNAL = "generate_signal"        # Level 3+
    EXECUTE_TRADE = "execute_trade"            # Level 5+ with pre-auth
    MODIFY_STRATEGY = "modify_strategy"        # Level 7+
    MODIFY_POLICY = "modify_policy"            # Level 7+
    SYSTEM_CONFIG = "system_config"            # Level 7+
    EMERGENCY_STOP = "emergency_stop"          # Any level (always allowed)


# Required clearance for each action category
ACTION_CLEARANCE = {
    ActionCategory.READ_DATA: ClearanceLevel.OBSERVER,
    ActionCategory.RUN_SIMULATION: ClearanceLevel.ANALYST,
    ActionCategory.GENERATE_SIGNAL: ClearanceLevel.ANALYST,
    ActionCategory.EXECUTE_TRADE: ClearanceLevel.OPERATOR,
    ActionCategory.MODIFY_STRATEGY: ClearanceLevel.SYS_ADMIN,
    ActionCategory.MODIFY_POLICY: ClearanceLevel.SYS_ADMIN,
    ActionCategory.SYSTEM_CONFIG: ClearanceLevel.SYS_ADMIN,
    ActionCategory.EMERGENCY_STOP: ClearanceLevel.OBSERVER,  # Always allowed
}


@dataclass
class AuditEntry:
    """Immutable audit log entry with cryptographic integrity."""
    id: str
    timestamp: float
    sequence: int
    action_type: str
    actor_id: str
    actor_role: str
    clearance_level: int
    action_details: Dict[str, Any]
    result: str  # "success", "denied", "error"
    reason: Optional[str] = None
    policy_id: Optional[str] = None
    previous_hash: Optional[str] = None
    entry_hash: Optional[str] = None

    def compute_hash(self, secret_key: bytes) -> str:
        """Compute HMAC hash for integrity verification."""
        data = json.dumps({
            "id": self.id,
            "timestamp": self.timestamp,
            "sequence": self.sequence,
            "action_type": self.action_type,
            "actor_id": self.actor_id,
            "clearance_level": self.clearance_level,
            "action_details": self.action_details,
            "result": self.result,
            "previous_hash": self.previous_hash
        }, sort_keys=True)

        return hmac.new(secret_key, data.encode(), hashlib.sha256).hexdigest()


@dataclass
class SecuritySession:
    """Represents an authenticated security session."""
    session_id: str
    actor_id: str
    role: SystemRole
    clearance: ClearanceLevel
    created_at: float
    expires_at: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return time.time() < self.expires_at

    @property
    def is_admin(self) -> bool:
        return self.clearance >= ClearanceLevel.SYS_ADMIN


@dataclass
class PreAuthorizationPolicy:
    """
    A pre-authorization policy that allows automated execution within bounds.

    The "Solo-Quorum" Protocol: When SYS_ADMIN deploys a policy,
    that deployment constitutes the approval for actions within its bounds.
    """
    id: str
    name: str
    created_by: str
    created_at: float
    expires_at: Optional[float]

    # Scope
    action_type: str  # "trade", "click", "api_call"

    # Constraints (all must be satisfied)
    constraints: Dict[str, Any]
    # Example for trade:
    # {
    #     "symbols": ["AAPL", "GOOGL"],
    #     "max_quantity": 1000,
    #     "max_value": 50000,
    #     "direction": ["buy", "sell"],
    #     "time_window": {"start": "09:30", "end": "16:00"}
    # }

    # Cryptographic signature
    signature: str

    # Status
    active: bool = True
    execution_count: int = 0
    last_executed: Optional[float] = None

    @property
    def is_valid(self) -> bool:
        if not self.active:
            return False
        if self.expires_at and time.time() > self.expires_at:
            return False
        return True
