from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

from sovereign_titan.security.types import (
    ClearanceLevel,
    SecuritySession,
    SystemRole,
)
from sovereign_titan.security.audit import ImmutableAuditTrail


class IdentityProvider:
    """
    Manages security identities and sessions.

    For single-tenant HFT: The owner authenticates once,
    and the session persists for the trading day.
    """

    def __init__(self, audit: ImmutableAuditTrail):
        self.audit = audit
        self.logger = logging.getLogger("IdentityProvider")

        # Session storage
        self._sessions: Dict[str, SecuritySession] = {}
        self._lock = threading.Lock()

        # Service accounts (for automated agents)
        self._service_accounts: Dict[str, Dict] = {
            "EXECUTION_AGENT": {
                "role": SystemRole.EXECUTION_AGENT,
                "clearance": ClearanceLevel.OPERATOR,
                "description": "Automated trade execution service"
            }
        }

        # Session configuration
        self.session_duration = 8 * 3600  # 8 hours (trading day)
        self.max_sessions = 10

    def authenticate_admin(self, credentials: Dict[str, Any]) -> Optional[SecuritySession]:
        """
        Authenticate as SYS_ADMIN.

        For single-tenant: Uses cryptographic key verification.
        The key should be stored securely (HSM in production).

        Args:
            credentials: Must contain 'admin_key' or 'key_file'

        Returns:
            SecuritySession if authenticated, None otherwise
        """
        with self._lock:
            # Verify credentials
            if not self._verify_admin_credentials(credentials):
                self.audit.log(
                    action_type="authentication",
                    actor_id="unknown",
                    actor_role="unknown",
                    clearance_level=0,
                    action_details={"method": "admin_auth"},
                    result="denied",
                    reason="Invalid credentials"
                )
                return None

            # Create session
            session_id = secrets.token_urlsafe(32)
            actor_id = credentials.get("actor_id", "admin")

            session = SecuritySession(
                session_id=session_id,
                actor_id=actor_id,
                role=SystemRole.SYS_ADMIN,
                clearance=ClearanceLevel.SYS_ADMIN,
                created_at=time.time(),
                expires_at=time.time() + self.session_duration,
                metadata={
                    "auth_method": "admin_key",
                    "ip": credentials.get("ip", "local")
                }
            )

            self._sessions[session_id] = session

            # Audit log
            self.audit.log(
                action_type="authentication",
                actor_id=actor_id,
                actor_role=SystemRole.SYS_ADMIN.value,
                clearance_level=ClearanceLevel.SYS_ADMIN,
                action_details={"session_id": session_id[:8] + "..."},
                result="success"
            )

            self.logger.info(f"Admin authenticated: {actor_id}")
            return session

    def _verify_admin_credentials(self, credentials: Dict) -> bool:
        """Verify admin credentials."""
        # Check for admin key
        if "admin_key" in credentials:
            # In production: Verify against HSM or secure key store
            # For single-tenant: Verify against stored hash
            key = credentials["admin_key"]
            return self._verify_key(key)

        if "key_file" in credentials:
            try:
                with open(credentials["key_file"], "r") as f:
                    key = f.read().strip()
                return self._verify_key(key)
            except Exception:
                return False

        return False

    def _verify_key(self, key: str) -> bool:
        """Verify an admin key."""
        # Load stored key hash
        key_hash_file = Path("./security_audit/.admin_key_hash")

        if not key_hash_file.exists():
            # First run: Store the key hash
            key_hash = hashlib.sha256(key.encode()).hexdigest()
            key_hash_file.parent.mkdir(parents=True, exist_ok=True)
            with open(key_hash_file, "w") as f:
                f.write(key_hash)
            os.chmod(key_hash_file, 0o600)
            return True

        # Verify against stored hash
        with open(key_hash_file, "r") as f:
            stored_hash = f.read().strip()

        provided_hash = hashlib.sha256(key.encode()).hexdigest()
        return hmac.compare_digest(stored_hash, provided_hash)

    def get_service_account_session(self, account_name: str) -> Optional[SecuritySession]:
        """Get session for a service account (automated agents)."""
        if account_name not in self._service_accounts:
            return None

        account = self._service_accounts[account_name]

        # Service accounts get short-lived sessions
        session_id = f"SVC-{account_name}-{secrets.token_urlsafe(16)}"

        session = SecuritySession(
            session_id=session_id,
            actor_id=f"svc:{account_name}",
            role=account["role"],
            clearance=account["clearance"],
            created_at=time.time(),
            expires_at=time.time() + 3600,  # 1 hour
            metadata={"type": "service_account"}
        )

        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[SecuritySession]:
        """Get session by ID."""
        session = self._sessions.get(session_id)
        if session and session.is_valid:
            return session
        return None

    def invalidate_session(self, session_id: str) -> bool:
        """Invalidate a session."""
        if session_id in self._sessions:
            session = self._sessions[session_id]
            self.audit.log(
                action_type="session_invalidate",
                actor_id=session.actor_id,
                actor_role=session.role.value,
                clearance_level=session.clearance,
                action_details={"session_id": session_id[:8] + "..."},
                result="success"
            )
            del self._sessions[session_id]
            return True
        return False
