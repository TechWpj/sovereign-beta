from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
import secrets
import threading
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan.security.types import (
    ClearanceLevel,
    PreAuthorizationPolicy,
    SecuritySession,
)
from sovereign_titan.security.exceptions import AuthorizationDenied
from sovereign_titan.security.audit import ImmutableAuditTrail

SECURITY_VERSION = "1.0.0"


class PolicyManager:
    """
    Manages pre-authorization policies for latency-optimized execution.

    Flow:
    1. SYS_ADMIN defines policy (human judgment)
    2. Policy is cryptographically signed
    3. Execution Agent checks requests against policies
    4. Matching requests execute immediately
    5. Non-matching requests go to ReviewQueue
    """

    def __init__(self, audit: ImmutableAuditTrail):
        self.audit = audit
        self.logger = logging.getLogger("PolicyManager")

        # Policy storage
        self._policies: Dict[str, PreAuthorizationPolicy] = {}
        self._policies_by_action: Dict[str, List[str]] = {}  # action_type -> [policy_ids]
        self._lock = threading.Lock()

        # Signing key (in production: HSM)
        self._signing_key = secrets.token_bytes(32)

        # Load persisted policies
        self._policy_file = Path("./security_audit/policies.json")
        self._load_policies()

    def _load_policies(self) -> None:
        """Load policies from disk."""
        if not self._policy_file.exists():
            return

        try:
            with open(self._policy_file, "r") as f:
                data = json.load(f)

            for policy_data in data.get("policies", []):
                policy = PreAuthorizationPolicy(**policy_data)

                # Verify signature
                if self._verify_policy_signature(policy):
                    self._policies[policy.id] = policy

                    if policy.action_type not in self._policies_by_action:
                        self._policies_by_action[policy.action_type] = []
                    self._policies_by_action[policy.action_type].append(policy.id)
                else:
                    self.logger.warning(f"Policy {policy.id} has invalid signature, skipping")

        except Exception as e:
            self.logger.error(f"Failed to load policies: {e}")

    def _save_policies(self) -> None:
        """Persist policies to disk."""
        self._policy_file.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "version": SECURITY_VERSION,
            "saved_at": time.time(),
            "policies": [asdict(p) for p in self._policies.values()]
        }

        with open(self._policy_file, "w") as f:
            json.dump(data, f, indent=2)

    def create_policy(self, session: SecuritySession,
                     name: str, action_type: str,
                     constraints: Dict[str, Any],
                     expires_in: Optional[float] = None) -> PreAuthorizationPolicy:
        """
        Create a new pre-authorization policy.

        Only SYS_ADMIN can create policies.

        Args:
            session: Authenticated admin session
            name: Human-readable policy name
            action_type: Type of action this policy covers
            constraints: Dictionary of constraints
            expires_in: Seconds until expiry (None = no expiry)

        Returns:
            Created policy
        """
        # Verify admin clearance
        if session.clearance < ClearanceLevel.SYS_ADMIN:
            self.audit.log(
                action_type="policy_create",
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details={"name": name},
                result="denied",
                reason="Insufficient clearance"
            )
            raise AuthorizationDenied("SYS_ADMIN clearance required to create policies")

        with self._lock:
            # Generate policy ID
            policy_id = f"POL-{int(time.time())}-{secrets.token_urlsafe(8)}"

            # Calculate expiry
            expires_at = None
            if expires_in:
                expires_at = time.time() + expires_in

            # Create policy
            policy = PreAuthorizationPolicy(
                id=policy_id,
                name=name,
                created_by=session.actor_id,
                created_at=time.time(),
                expires_at=expires_at,
                action_type=action_type,
                constraints=constraints,
                signature=""  # Will be set below
            )

            # Sign policy
            policy.signature = self._sign_policy(policy)

            # Store
            self._policies[policy_id] = policy

            if action_type not in self._policies_by_action:
                self._policies_by_action[action_type] = []
            self._policies_by_action[action_type].append(policy_id)

            # Persist
            self._save_policies()

            # Audit log
            self.audit.log(
                action_type="policy_create",
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details={
                    "policy_id": policy_id,
                    "name": name,
                    "action_type": action_type,
                    "constraints": constraints,
                    "expires_at": expires_at
                },
                result="success",
                policy_id=policy_id
            )

            self.logger.info(f"Policy created: {policy_id} ({name})")
            return policy

    def _sign_policy(self, policy: PreAuthorizationPolicy) -> str:
        """Create cryptographic signature for policy."""
        data = json.dumps({
            "id": policy.id,
            "name": policy.name,
            "created_by": policy.created_by,
            "created_at": policy.created_at,
            "action_type": policy.action_type,
            "constraints": policy.constraints
        }, sort_keys=True)

        return hmac.new(self._signing_key, data.encode(), hashlib.sha256).hexdigest()

    def _verify_policy_signature(self, policy: PreAuthorizationPolicy) -> bool:
        """Verify policy signature."""
        expected = self._sign_policy(policy)
        return hmac.compare_digest(policy.signature, expected)

    def check_authorization(self, action_type: str,
                           action_params: Dict[str, Any]) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if an action is pre-authorized.

        Args:
            action_type: Type of action
            action_params: Action parameters to check against constraints

        Returns:
            (is_authorized, policy_id, reason)
        """
        with self._lock:
            policy_ids = self._policies_by_action.get(action_type, [])

            for policy_id in policy_ids:
                policy = self._policies.get(policy_id)

                if not policy or not policy.is_valid:
                    continue

                # Verify signature (integrity check)
                if not self._verify_policy_signature(policy):
                    self.logger.error(f"Policy {policy_id} signature verification failed")
                    continue

                # Check constraints
                if self._matches_constraints(policy.constraints, action_params):
                    # Update execution count
                    policy.execution_count += 1
                    policy.last_executed = time.time()

                    return True, policy_id, f"Matched policy: {policy.name}"

            return False, None, "No matching pre-authorization policy"

    def _matches_constraints(self, constraints: Dict[str, Any],
                            params: Dict[str, Any]) -> bool:
        """Check if action parameters match policy constraints."""
        for key, constraint in constraints.items():
            if key not in params:
                # Constraint requires a parameter that wasn't provided
                return False

            value = params[key]

            # Handle different constraint types
            if isinstance(constraint, list):
                # Value must be in list
                if value not in constraint:
                    return False

            elif isinstance(constraint, dict):
                # Range or complex constraint
                if "min" in constraint and value < constraint["min"]:
                    return False
                if "max" in constraint and value > constraint["max"]:
                    return False
                if "pattern" in constraint:
                    if not re.match(constraint["pattern"], str(value)):
                        return False

            else:
                # Exact match
                if value != constraint:
                    return False

        return True

    def revoke_policy(self, session: SecuritySession, policy_id: str,
                     reason: str = "") -> bool:
        """Revoke a policy."""
        if session.clearance < ClearanceLevel.SYS_ADMIN:
            raise AuthorizationDenied("SYS_ADMIN clearance required")

        with self._lock:
            if policy_id not in self._policies:
                return False

            policy = self._policies[policy_id]
            policy.active = False

            self._save_policies()

            self.audit.log(
                action_type="policy_revoke",
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details={"policy_id": policy_id, "reason": reason},
                result="success",
                policy_id=policy_id
            )

            self.logger.info(f"Policy revoked: {policy_id}")
            return True

    def get_active_policies(self) -> List[PreAuthorizationPolicy]:
        """Get all active policies."""
        return [p for p in self._policies.values() if p.is_valid]

    def get_policy(self, policy_id: str) -> Optional[PreAuthorizationPolicy]:
        """Get policy by ID."""
        return self._policies.get(policy_id)

    def get_stats(self) -> Dict[str, Any]:
        """Get policy manager statistics."""
        active = [p for p in self._policies.values() if p.is_valid]
        return {
            "total_policies": len(self._policies),
            "active_policies": len(active),
            "by_action_type": {
                at: len(pids) for at, pids in self._policies_by_action.items()
            }
        }
