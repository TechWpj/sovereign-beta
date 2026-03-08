"""Security Event Log — structured event tracking for NDR and firewall actions.

Records anomaly detections, killed connections, firewall blocks, and other
security-relevant events. Events are persisted to JSON with atomic writes
and bounded to prevent unbounded growth.
"""
from __future__ import annotations

import json
import logging
import os
import tempfile
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("SecurityEvents")


@dataclass
class SecurityEvent:
    """A single security event record."""

    id: str = ""
    timestamp: float = 0.0
    level: str = "notable"          # "notable" | "concerning" | "critical"
    event_type: str = "anomaly_detected"  # "anomaly_detected" | "connection_killed" | "firewall_blocked"
    process: str = ""
    remote: str = ""
    port: int = 0
    anomaly_score: float = 0.0
    action_taken: str = ""
    details: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            self.id = uuid.uuid4().hex
        if self.timestamp == 0.0:
            self.timestamp = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a plain dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "level": self.level,
            "event_type": self.event_type,
            "process": self.process,
            "remote": self.remote,
            "port": self.port,
            "anomaly_score": round(self.anomaly_score, 4),
            "action_taken": self.action_taken,
            "details": self.details,
        }

    def to_frontend_format(self) -> Dict[str, Any]:
        """Return a UI-friendly dict matching frontend field expectations."""
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "level": self.level,
            "event_type": self.event_type,
            "process_name": self.process,
            "remote_ip": self.remote,
            "remote_port": self.port,
            "anomaly_score": round(self.anomaly_score, 4),
            "action": self.action_taken,
            "details": self.details,
        }


_MAX_EVENTS = 500


class SecurityEventLog:
    """Bounded, persisted log of security events."""

    def __init__(self, persist_path: str) -> None:
        self._persist_path: str = persist_path
        self._events: List[SecurityEvent] = []
        self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log_event(self, event: SecurityEvent) -> SecurityEvent:
        """Append an event, persist, and return it.

        Skips duplicate events (same process, remote, port) within
        the TITAN_SECURITY_ALERT_COOLDOWN window.
        """
        from sovereign_titan import settings
        cooldown = getattr(settings, "TITAN_SECURITY_ALERT_COOLDOWN", 600)
        cutoff = time.time() - cooldown

        # Scan recent events for duplicates
        for existing in reversed(self._events):
            if existing.timestamp < cutoff:
                break
            if (existing.process == event.process
                    and existing.remote == event.remote
                    and existing.port == event.port):
                logger.debug(
                    "Suppressed duplicate security event: %s -> %s:%s",
                    event.process, event.remote, event.port,
                )
                return existing  # Return the earlier event, don't append

        self._events.append(event)
        # Enforce bound — keep the most recent events
        if len(self._events) > _MAX_EVENTS:
            self._events = self._events[-_MAX_EVENTS:]
        self._persist()
        return event

    def get_events(
        self,
        level: Optional[str] = None,
        since: Optional[float] = None,
        limit: int = 50,
    ) -> List[SecurityEvent]:
        """Return events filtered by level and/or timestamp, newest first."""
        results = self._events
        if level is not None:
            results = [e for e in results if e.level == level]
        if since is not None:
            results = [e for e in results if e.timestamp >= since]
        # Newest first, then apply limit
        return list(reversed(results))[:limit]

    def get_recent_critical(self, limit: int = 10) -> List[SecurityEvent]:
        """Shortcut for the most recent critical events."""
        return self.get_events(level="critical", limit=limit)

    # ------------------------------------------------------------------
    # Persistence (atomic write — same pattern as ndr_baseline.py)
    # ------------------------------------------------------------------

    def _persist(self) -> None:
        """Atomic JSON write using temp file + rename."""
        try:
            data = [e.to_dict() for e in self._events]
            target = Path(self._persist_path)
            target.parent.mkdir(parents=True, exist_ok=True)

            fd, tmp = tempfile.mkstemp(
                dir=str(target.parent),
                suffix=".tmp",
                prefix=".secevt_",
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, str(target))
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except Exception as exc:
            logger.debug("Failed to persist security events: %s", exc)

    def _load(self) -> None:
        """Read events from JSON, handle corruption gracefully."""
        try:
            p = Path(self._persist_path)
            if not p.exists():
                return
            raw = p.read_text(encoding="utf-8")
            data = json.loads(raw)
            if not isinstance(data, list):
                logger.debug("Security event log is not a list — resetting")
                return
            for entry in data:
                try:
                    self._events.append(SecurityEvent(**entry))
                except (TypeError, KeyError) as exc:
                    logger.debug("Skipping malformed event entry: %s", exc)
            # Enforce bound on load
            if len(self._events) > _MAX_EVENTS:
                self._events = self._events[-_MAX_EVENTS:]
            logger.info("Loaded %d security events from %s",
                        len(self._events), self._persist_path)
        except (json.JSONDecodeError, OSError) as exc:
            logger.debug("Failed to load security events (file corrupt?): %s", exc)
        except Exception as exc:
            logger.debug("Unexpected error loading security events: %s", exc)
