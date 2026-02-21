from __future__ import annotations

import json
import logging
import os
import secrets
import threading
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan.security.types import AuditEntry
from sovereign_titan.security.exceptions import SecurityError


class ImmutableAuditTrail:
    """
    Append-only audit trail with cryptographic chain integrity.

    Features:
    - Hash chain prevents tampering
    - Cannot delete or modify entries
    - Periodic persistence to disk
    - Chain verification
    """

    def __init__(self, log_directory: str = "./security_audit"):
        self.log_directory = Path(log_directory)
        self.log_directory.mkdir(parents=True, exist_ok=True)

        # Generate or load signing key
        self.key_file = self.log_directory / ".audit_key"
        self._secret_key = self._load_or_generate_key()

        # Audit chain
        self._entries: List[AuditEntry] = []
        self._sequence = 0
        self._last_hash = "GENESIS"
        self._lock = threading.Lock()

        # Logger
        self.logger = logging.getLogger("SecurityAudit")

        # Persistence
        self._buffer: List[AuditEntry] = []
        self._buffer_size = 50

        # Load existing entries
        self._load_existing_entries()

    def _load_or_generate_key(self) -> bytes:
        """Load existing key or generate new one."""
        if self.key_file.exists():
            with open(self.key_file, "rb") as f:
                return f.read()
        else:
            key = secrets.token_bytes(32)
            with open(self.key_file, "wb") as f:
                f.write(key)
            os.chmod(self.key_file, 0o600)  # Owner read/write only
            return key

    def _load_existing_entries(self) -> None:
        """Load and verify existing audit entries."""
        audit_file = self.log_directory / "audit_chain.jsonl"
        if not audit_file.exists():
            return

        try:
            with open(audit_file, "r") as f:
                for line in f:
                    data = json.loads(line.strip())
                    entry = AuditEntry(**data)

                    # Verify hash chain
                    expected_hash = entry.compute_hash(self._secret_key)
                    if entry.entry_hash != expected_hash:
                        self.logger.error(f"Audit chain integrity violation at sequence {entry.sequence}")
                        raise SecurityError("Audit chain has been tampered with")

                    self._entries.append(entry)
                    self._sequence = entry.sequence + 1
                    self._last_hash = entry.entry_hash

        except Exception as e:
            self.logger.error(f"Failed to load audit trail: {e}")

    def log(self, action_type: str, actor_id: str, actor_role: str,
            clearance_level: int, action_details: Dict[str, Any],
            result: str, reason: Optional[str] = None,
            policy_id: Optional[str] = None) -> str:
        """
        Log an action to the immutable audit trail.

        Returns:
            Entry ID
        """
        with self._lock:
            entry_id = f"AUD-{int(time.time()*1000)}-{self._sequence:08d}"

            entry = AuditEntry(
                id=entry_id,
                timestamp=time.time(),
                sequence=self._sequence,
                action_type=action_type,
                actor_id=actor_id,
                actor_role=actor_role,
                clearance_level=clearance_level,
                action_details=action_details,
                result=result,
                reason=reason,
                policy_id=policy_id,
                previous_hash=self._last_hash
            )

            # Compute hash
            entry.entry_hash = entry.compute_hash(self._secret_key)

            # Append to chain
            self._entries.append(entry)
            self._buffer.append(entry)
            self._sequence += 1
            self._last_hash = entry.entry_hash

            # Persist if buffer full
            if len(self._buffer) >= self._buffer_size:
                self._flush()

            return entry_id

    def _flush(self) -> None:
        """Persist buffer to disk."""
        if not self._buffer:
            return

        audit_file = self.log_directory / "audit_chain.jsonl"
        with open(audit_file, "a") as f:
            for entry in self._buffer:
                f.write(json.dumps(asdict(entry)) + "\n")

        self._buffer.clear()

    def verify_chain(self) -> Tuple[bool, Optional[str]]:
        """
        Verify the integrity of the entire audit chain.

        Returns:
            (is_valid, error_message)
        """
        if not self._entries:
            return True, None

        expected_prev = "GENESIS"

        for entry in self._entries:
            # Check previous hash
            if entry.previous_hash != expected_prev:
                return False, f"Chain break at sequence {entry.sequence}"

            # Verify entry hash
            computed = entry.compute_hash(self._secret_key)
            if entry.entry_hash != computed:
                return False, f"Hash mismatch at sequence {entry.sequence}"

            expected_prev = entry.entry_hash

        return True, None

    def get_entries(self, start_time: Optional[float] = None,
                   end_time: Optional[float] = None,
                   actor_id: Optional[str] = None,
                   action_type: Optional[str] = None) -> List[AuditEntry]:
        """Query audit entries with filters."""
        results = []

        for entry in self._entries:
            if start_time and entry.timestamp < start_time:
                continue
            if end_time and entry.timestamp > end_time:
                continue
            if actor_id and entry.actor_id != actor_id:
                continue
            if action_type and entry.action_type != action_type:
                continue
            results.append(entry)

        return results

    def force_flush(self) -> None:
        """Force flush buffer to disk."""
        with self._lock:
            self._flush()

    def get_stats(self) -> Dict[str, Any]:
        """Get audit trail statistics."""
        return {
            "total_entries": len(self._entries),
            "sequence": self._sequence,
            "buffered": len(self._buffer),
            "chain_valid": self.verify_chain()[0]
        }
