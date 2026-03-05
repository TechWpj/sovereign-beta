"""Self-improvement change log — tracks all changes made by Claude Code
and the autonomous self-improvement loop.

Each entry records:
- A unique tracking code (SI-XXXX format)
- Timestamp
- Source (autonomous / user-triggered)
- Proposal ID
- Description of changes
- Files modified
- Test results
- Status (proposed / approved / rejected / applied)

This log is separate from git history and provides a quick audit trail
of all AI-initiated code changes.
"""
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from sovereign_titan import settings

logger = logging.getLogger(__name__)

_DEFAULT_LOG_PATH = os.path.join("workspace", "self_improvement_log.json")


@dataclass
class ChangeEntry:
    """A single self-improvement change record."""

    tracking_code: str  # SI-0001, SI-0002, etc.
    timestamp: float = field(default_factory=time.time)
    source: str = "autonomous"  # "autonomous" or "user"
    proposal_id: str = ""
    description: str = ""
    files_changed: List[str] = field(default_factory=list)
    test_passed: int = 0
    test_failed: int = 0
    status: str = "proposed"  # proposed / approved / rejected / applied
    idea_origin: str = ""  # The original REFLECT thought that triggered this
    model_used: str = "sonnet"
    cost_usd: float = 0.0
    verification_result: Dict[str, Any] = field(default_factory=dict)
    save_state_tag: str = ""
    merge_commit: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def summary_line(self) -> str:
        """One-line summary for display."""
        ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(self.timestamp))
        files = len(self.files_changed)
        return (
            f"[{self.tracking_code}] {ts} | {self.status:<8} | "
            f"{self.source:<11} | {files} files | "
            f"tests: {self.test_passed}P/{self.test_failed}F | "
            f"{self.description[:60]}"
        )


class SelfImprovementLog:
    """Persistent log of all self-improvement changes."""

    def __init__(self, log_path: Optional[str] = None) -> None:
        self.log_path = log_path or _DEFAULT_LOG_PATH
        self._entries: List[ChangeEntry] = []
        self._next_id: int = 1
        self._load()

    def log_change(
        self,
        proposal_id: str,
        description: str,
        source: str = "autonomous",
        files_changed: Optional[List[str]] = None,
        test_passed: int = 0,
        test_failed: int = 0,
        status: str = "proposed",
        idea_origin: str = "",
        model_used: str = "sonnet",
        cost_usd: float = 0.0,
        verification_result: Optional[Dict[str, Any]] = None,
    ) -> ChangeEntry:
        """Record a new self-improvement change and return its entry."""
        tracking_code = f"SI-{self._next_id:04d}"
        self._next_id += 1

        entry = ChangeEntry(
            tracking_code=tracking_code,
            proposal_id=proposal_id,
            description=description,
            source=source,
            files_changed=files_changed or [],
            test_passed=test_passed,
            test_failed=test_failed,
            status=status,
            idea_origin=idea_origin,
            model_used=model_used,
            cost_usd=cost_usd,
            verification_result=verification_result or {},
        )
        self._entries.append(entry)
        self._save()
        logger.info("Self-improvement log: %s", entry.summary_line())
        return entry

    def update_status(self, tracking_code: str, status: str) -> bool:
        """Update the status of an existing entry."""
        for entry in self._entries:
            if entry.tracking_code == tracking_code:
                entry.status = status
                self._save()
                return True
        return False

    def get_entries(
        self,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> List[ChangeEntry]:
        """Return entries, optionally filtered by status."""
        entries = self._entries
        if status:
            entries = [e for e in entries if e.status == status]
        return entries[-limit:]

    def get_by_proposal(self, proposal_id: str) -> Optional[ChangeEntry]:
        """Find an entry by its proposal ID."""
        for entry in self._entries:
            if entry.proposal_id == proposal_id:
                return entry
        return None

    def get_summary(self) -> Dict[str, Any]:
        """Return a summary of all changes."""
        return {
            "total": len(self._entries),
            "proposed": sum(1 for e in self._entries if e.status == "proposed"),
            "approved": sum(1 for e in self._entries if e.status == "approved"),
            "rejected": sum(1 for e in self._entries if e.status == "rejected"),
            "applied": sum(1 for e in self._entries if e.status == "applied"),
            "rolled_back": sum(1 for e in self._entries if e.status == "rolled_back"),
            "autonomous": sum(1 for e in self._entries if e.source == "autonomous"),
            "user_triggered": sum(1 for e in self._entries if e.source == "user"),
        }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _save(self) -> None:
        try:
            target_dir = os.path.dirname(self.log_path) or "."
            os.makedirs(target_dir, exist_ok=True)
            data = {
                "next_id": self._next_id,
                "entries": [e.to_dict() for e in self._entries],
            }
            tmp = self.log_path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, self.log_path)
        except Exception as exc:
            logger.error("Failed to save self-improvement log: %s", exc)

    def _load(self) -> None:
        if not os.path.exists(self.log_path):
            return
        try:
            with open(self.log_path, "r") as f:
                data = json.load(f)
            self._next_id = data.get("next_id", 1)
            for entry_data in data.get("entries", []):
                self._entries.append(ChangeEntry(**entry_data))
        except Exception as exc:
            logger.error("Failed to load self-improvement log: %s", exc)
