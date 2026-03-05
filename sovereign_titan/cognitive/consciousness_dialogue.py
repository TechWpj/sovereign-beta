"""ConsciousnessDialogue — persistent conversation thread between consciousness and user.

Messages are disk-backed via ContextLedger and cannot be deleted through the API.
The consciousness can post questions; the user can reply. Supports broadcast
callbacks for real-time SSE delivery.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("ConsciousnessDialogue")


class ConsciousnessDialogue:
    """Persistent conversation thread between consciousness and user.

    Messages are disk-backed and cannot be deleted through the API.
    The consciousness can post questions; the user can reply.
    """

    def __init__(self, ledger) -> None:
        self._ledger = ledger
        self._pending_question: Optional[Dict[str, Any]] = None
        self._response_event = threading.Event()
        self._latest_response: Optional[str] = None
        self._history: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        self._broadcast_callbacks: List[Callable] = []
        self._load_history()

    def ask(self, question: str, context: str = "") -> None:
        """Consciousness posts a question for the user."""
        msg: Dict[str, Any] = {
            "role": "consciousness",
            "text": question,
            "context": context,
            "timestamp": time.time(),
            "answered": False,
        }
        with self._lock:
            self._history.append(msg)
            self._pending_question = msg
        self._persist(msg)
        self._broadcast(msg)

    def reply(self, text: str) -> Dict[str, Any]:
        """User replies to the consciousness."""
        msg: Dict[str, Any] = {
            "role": "user",
            "text": text,
            "timestamp": time.time(),
        }
        with self._lock:
            self._history.append(msg)
            if self._pending_question:
                self._pending_question["answered"] = True
                self._pending_question = None
            self._latest_response = text
            self._response_event.set()
        self._persist(msg)
        return msg

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Return recent dialogue history."""
        with self._lock:
            return list(self._history[-limit:])

    def has_pending_question(self) -> bool:
        """Check if there's an unanswered consciousness question."""
        with self._lock:
            return self._pending_question is not None

    def wait_for_response(self, timeout: float = 300.0) -> Optional[str]:
        """Block until the user responds (or timeout). Used by consciousness loop."""
        self._response_event.clear()
        if self._response_event.wait(timeout):
            with self._lock:
                return self._latest_response
        return None

    def register_broadcast(self, callback: Callable) -> None:
        """Register a callback for real-time message delivery (SSE)."""
        self._broadcast_callbacks.append(callback)

    def _persist(self, msg: Dict[str, Any]) -> None:
        """Write to disk ledger (append-only, never deleted)."""
        try:
            role_tag = "CONSCIOUSNESS" if msg["role"] == "consciousness" else "USER"
            ts = datetime.fromtimestamp(msg["timestamp"]).strftime("%Y-%m-%d %H:%M")
            self._ledger.append_filtered_data(
                f"[{role_tag}] {ts}",
                msg["text"][:2000],
            )
        except Exception as exc:
            logger.debug("Dialogue persist failed: %s", exc)

    def _load_history(self) -> None:
        """Rebuild history from disk ledger on startup."""
        try:
            content = self._ledger.read()
            if not content:
                return
            # Parse ledger sections: headers like [CONSCIOUSNESS] or [USER] with timestamps
            pattern = re.compile(
                r'##\s*\[(CONSCIOUSNESS|USER)\]\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s*\n(.*?)(?=\n##\s*\[|$)',
                re.DOTALL,
            )
            for match in pattern.finditer(content):
                role_tag = match.group(1).lower()
                ts_str = match.group(2)
                text = match.group(3).strip()
                try:
                    ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M").timestamp()
                except ValueError:
                    ts = 0.0
                role = "consciousness" if role_tag == "consciousness" else "user"
                self._history.append({
                    "role": role,
                    "text": text,
                    "timestamp": ts,
                })
            if self._history:
                logger.info("Loaded %d dialogue messages from ledger", len(self._history))
        except Exception as exc:
            logger.debug("Dialogue history load failed: %s", exc)

    def _broadcast(self, msg: Dict[str, Any]) -> None:
        """Notify all registered listeners of a new message."""
        for cb in self._broadcast_callbacks:
            try:
                cb(msg)
            except Exception:
                pass
