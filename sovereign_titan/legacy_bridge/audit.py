"""AuditLogger -- comprehensive audit logging for compliance and debugging.

Extracted from sovereign_titan_v101_unified.py lines 7015-7249.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from sovereign_titan.legacy_bridge.types import (
    ActionRequest,
    AuditLogEntry,
    OCRResult,
)


class AuditLogger:
    """
    Comprehensive audit logging for compliance and debugging.

    Logs all actions, decisions, and state changes with optional
    screenshot and OCR data preservation.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enabled = config.get("enabled", True)
        self.log_screenshots = config.get("log_screenshots", True)
        self.log_ocr = config.get("log_ocr_results", True)
        self.log_all_actions = config.get("log_all_actions", True)
        self.retention_days = config.get("retention_days", 90)
        self.log_directory = Path(config.get("log_directory", "./audit_logs"))

        # Create log directory structure
        if self.enabled:
            self.log_directory.mkdir(parents=True, exist_ok=True)
            (self.log_directory / "screenshots").mkdir(exist_ok=True)
            (self.log_directory / "ocr_data").mkdir(exist_ok=True)
            (self.log_directory / "entries").mkdir(exist_ok=True)

        # Session tracking
        self.session_id = str(uuid.uuid4())[:8]
        self.session_start = time.time()
        self.entry_count = 0

        # In-memory buffer for batch writing
        self.buffer: List[AuditLogEntry] = []
        self.buffer_size = 100
        self.lock = threading.Lock()

        # Setup Python logger
        self.logger = logging.getLogger("LegacyBridge.Audit")
        self.logger.setLevel(logging.DEBUG if self.enabled else logging.WARNING)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

            if self.enabled:
                file_handler = logging.FileHandler(
                    self.log_directory / f"session_{self.session_id}.log"
                )
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log_action(self, action: ActionRequest,
                   screenshot_path: Optional[str] = None,
                   ocr_data: Optional[Dict] = None) -> str:
        """Log an action to the audit trail."""
        if not self.enabled:
            return ""

        with self.lock:
            self.entry_count += 1
            entry_id = f"{self.session_id}-{self.entry_count:06d}"

            entry = AuditLogEntry(
                id=entry_id,
                timestamp=time.time(),
                action_type=action.action_type.value,
                action_id=action.id,
                status=action.status.value,
                details={
                    "parameters": action.parameters,
                    "requires_approval": action.requires_approval,
                    "approval_reason": action.approval_reason,
                    "result": action.result,
                    "error": action.error,
                    "elapsed_time": action.elapsed_time,
                },
                screenshot_path=screenshot_path,
                ocr_data=ocr_data,
                session_id=self.session_id,
            )

            self.buffer.append(entry)

            # Log to console/file
            log_msg = (f"[{entry_id}] {action.action_type.value} | "
                       f"Status: {action.status.value}")
            if action.error:
                self.logger.error(log_msg + f" | Error: {action.error}")
            else:
                self.logger.info(log_msg)

            # Flush buffer if full
            if len(self.buffer) >= self.buffer_size:
                self._flush_buffer()

            return entry_id

    def log_decision(self, rule_id: str, rule_name: str,
                     result: str, context: Dict[str, Any]) -> str:
        """Log a governance decision."""
        if not self.enabled:
            return ""

        with self.lock:
            self.entry_count += 1
            entry_id = f"{self.session_id}-{self.entry_count:06d}"

            entry = AuditLogEntry(
                id=entry_id,
                timestamp=time.time(),
                action_type="decision",
                action_id=None,
                status=result,
                details={
                    "rule_id": rule_id,
                    "rule_name": rule_name,
                    "context": context,
                },
                session_id=self.session_id,
            )

            self.buffer.append(entry)
            self.logger.info(f"[{entry_id}] Decision: {rule_name} -> {result}")

            return entry_id

    def log_state_change(self, description: str,
                         old_state: Optional[Dict] = None,
                         new_state: Optional[Dict] = None) -> str:
        """Log a state change event."""
        if not self.enabled:
            return ""

        with self.lock:
            self.entry_count += 1
            entry_id = f"{self.session_id}-{self.entry_count:06d}"

            entry = AuditLogEntry(
                id=entry_id,
                timestamp=time.time(),
                action_type="state_change",
                action_id=None,
                status="recorded",
                details={
                    "description": description,
                    "old_state": old_state,
                    "new_state": new_state,
                },
                session_id=self.session_id,
            )

            self.buffer.append(entry)
            self.logger.debug(f"[{entry_id}] State change: {description}")

            return entry_id

    def save_screenshot(self, screenshot_data: bytes,
                        prefix: str = "screen") -> str:
        """Save screenshot for audit purposes."""
        if not self.enabled or not self.log_screenshots:
            return ""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{prefix}_{self.session_id}_{timestamp}.png"
        filepath = self.log_directory / "screenshots" / filename

        with open(filepath, "wb") as f:
            f.write(screenshot_data)

        return str(filepath)

    def save_ocr_data(self, ocr_results: List[OCRResult],
                      context: str = "") -> str:
        """Save OCR data for audit purposes."""
        if not self.enabled or not self.log_ocr:
            return ""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"ocr_{self.session_id}_{timestamp}.json"
        filepath = self.log_directory / "ocr_data" / filename

        data = {
            "timestamp": time.time(),
            "context": context,
            "results": [
                {
                    "text": r.text,
                    "confidence": r.confidence,
                    "region": {
                        "x": r.region.x,
                        "y": r.region.y,
                        "width": r.region.width,
                        "height": r.region.height,
                    },
                }
                for r in ocr_results
            ],
        }

        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

        return str(filepath)

    # ------------------------------------------------------------------
    # Flush / stats
    # ------------------------------------------------------------------

    def _flush_buffer(self) -> None:
        """Write buffer to disk."""
        if not self.buffer:
            return

        date_str = datetime.now().strftime("%Y%m%d")
        filepath = self.log_directory / "entries" / f"audit_{date_str}.jsonl"

        with open(filepath, "a") as f:
            for entry in self.buffer:
                f.write(json.dumps(asdict(entry), default=str) + "\n")

        self.buffer.clear()

    def flush(self) -> None:
        """Force flush the buffer."""
        with self.lock:
            self._flush_buffer()

    def get_session_stats(self) -> Dict[str, Any]:
        """Get statistics for current session."""
        return {
            "session_id": self.session_id,
            "session_start": self.session_start,
            "duration_seconds": time.time() - self.session_start,
            "total_entries": self.entry_count,
            "buffered_entries": len(self.buffer),
        }
