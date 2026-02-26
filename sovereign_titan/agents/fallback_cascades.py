"""Deterministic Fallback Cascade Engine.

Replaces LLM error handling with hardcoded recovery trees. When a tool
fails, the system follows a predefined recovery macro — not an
LLM-generated plan.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from sovereign_titan.tools.base import ToolResult

logger = logging.getLogger("FallbackCascades")


# ---------------------------------------------------------------------------
# Null-state alert messages
# ---------------------------------------------------------------------------

NULL_STATE_ALERTS: Dict[str, str] = {
    "system_map": "SYSTEM_ALERT: No matching services found. Verify target name.",
    "web_search": "SYSTEM_ALERT: No search results. Refine query or try alternative terms.",
    "file_read": "SYSTEM_ALERT: File exists but is empty (0 bytes).",
    "window_control": "SYSTEM_ALERT: No matching windows found.",
    "system_control": "SYSTEM_ALERT: Process/program not found on system.",
    "rag_query": "SYSTEM_ALERT: No matching documents found. Try broader search terms.",
    "software_control": "SYSTEM_ALERT: No matching packages found. Try 'search' with different terms.",
    "clipboard": "SYSTEM_ALERT: Clipboard is empty.",
}


def check_null_state(tool_name: str, result: ToolResult) -> Optional[str]:
    """Check if a tool result is a null-state that should be flagged.

    Returns a SYSTEM_ALERT string if the result is empty/null,
    or None if the result has meaningful content.
    """
    if not result.success:
        return None  # Actual errors are handled by recovery trees

    output = result.output
    if output is None:
        return NULL_STATE_ALERTS.get(tool_name)

    output_str = str(output).strip()
    if not output_str or output_str in ("None", "null", "[]", "{}", ""):
        return NULL_STATE_ALERTS.get(tool_name)

    # web_search: check for "0 results" pattern
    if tool_name == "web_search" and "no results" in output_str.lower():
        return NULL_STATE_ALERTS["web_search"]

    return None


# ---------------------------------------------------------------------------
# Tool offline tracking
# ---------------------------------------------------------------------------

class ToolHealthTracker:
    """Tracks tool failure counts and marks tools as offline.

    After N consecutive failures of the same tool in the same session,
    the tool is marked OFFLINE and removed from available tools.
    """

    OFFLINE_THRESHOLD = 3

    def __init__(self) -> None:
        self._failure_counts: Dict[str, int] = {}
        self._offline_tools: set = set()
        self._reroute_map: Dict[str, str] = {
            "browser_interact": "screen_interact",
            "screen_interact": "browser_interact",
            "web_fetch": "web_search",
            "web_search": "web_fetch",
        }

    def record_failure(self, tool_name: str) -> None:
        """Record a tool failure."""
        self._failure_counts[tool_name] = self._failure_counts.get(tool_name, 0) + 1
        if self._failure_counts[tool_name] >= self.OFFLINE_THRESHOLD:
            self.mark_offline(tool_name)

    def record_success(self, tool_name: str) -> None:
        """Record a tool success — resets failure count."""
        self._failure_counts[tool_name] = 0

    def mark_offline(self, tool_name: str) -> None:
        """Mark a tool as offline for this session."""
        self._offline_tools.add(tool_name)
        logger.warning("SYSTEM_ALERT: %s is offline. Routing around.", tool_name)

    def is_offline(self, tool_name: str) -> bool:
        return tool_name in self._offline_tools

    def get_reroute(self, tool_name: str) -> Optional[str]:
        """Get an alternative tool to reroute to when a tool is offline."""
        alt = self._reroute_map.get(tool_name)
        if alt and alt not in self._offline_tools:
            return alt
        return None

    def get_failure_count(self, tool_name: str) -> int:
        return self._failure_counts.get(tool_name, 0)

    def get_offline_tools(self) -> set:
        return set(self._offline_tools)

    def reset(self) -> None:
        """Reset all counters (new session)."""
        self._failure_counts.clear()
        self._offline_tools.clear()


# ---------------------------------------------------------------------------
# Recovery action implementations
# ---------------------------------------------------------------------------

def _action_suggest_similar_apps(tool_name: str, error: str,
                                  params: Dict[str, Any],
                                  **kwargs: Any) -> Optional[ToolResult]:
    """Try fuzzy matching for app names."""
    target = params.get("target", "")
    if not target:
        return None
    # Common misspellings / aliases
    _FUZZY_MAP = {
        "gogle": "google chrome", "chorme": "chrome", "goole": "google chrome",
        "firefx": "firefox", "edg": "microsoft edge", "notepa": "notepad",
        "calcu": "calculator", "explor": "explorer",
    }
    target_lower = target.lower()
    for typo, correct in _FUZZY_MAP.items():
        if typo in target_lower:
            return ToolResult(
                False, None,
                f"SYSTEM_ALERT: '{target}' not found. Did you mean '{correct}'?"
            )
    return None


def _action_return_security_error(tool_name: str, error: str,
                                   params: Dict[str, Any],
                                   **kwargs: Any) -> Optional[ToolResult]:
    """Return a security error — no retry."""
    return ToolResult(
        False, None,
        f"SECURITY_ERROR: Blocked operation in {tool_name}. {error}. "
        f"This cannot be retried."
    )


def _action_classify_shell_redirect(tool_name: str, error: str,
                                     params: Dict[str, Any],
                                     **kwargs: Any) -> Optional[ToolResult]:
    """Redirect shell commands to dedicated tools when possible."""
    command = params.get("command", "")
    cmd_lower = command.lower().strip()

    # Known patterns that should use dedicated tools
    redirects = {
        "taskkill": ("system_control", "kill_process"),
        "start ": ("system_control", "start_program"),
        "type ": ("file_read", None),
        "dir ": ("shell", None),  # keep in shell
        "python ": ("code_execute", None),
    }

    for pattern, (tool, action) in redirects.items():
        if cmd_lower.startswith(pattern):
            return ToolResult(
                False, None,
                f"SYSTEM_ALERT: Shell command '{command[:50]}' should use "
                f"the dedicated '{tool}' tool instead."
            )
    return None


# ---------------------------------------------------------------------------
# Fallback Cascade Engine
# ---------------------------------------------------------------------------

class FallbackCascadeEngine:
    """Central engine for deterministic error recovery.

    When a tool fails, look up its recovery tree and execute recovery
    actions in order. If no recovery tree exists, return None to let
    the caller handle it (e.g., fall through to LLM).
    """

    def __init__(self) -> None:
        self.health = ToolHealthTracker()
        self._recovery_trees: Dict[Tuple[str, str], List[Callable]] = {}
        self._register_default_trees()

    def _register_default_trees(self) -> None:
        """Register built-in recovery trees."""

        # browser_interact + TimeoutError → network check + reroute
        self._recovery_trees[("browser_interact", "timeouterror")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: Browser timed out. Check network connection. "
                "Retrying may help, or use screen_interact as visual fallback."
            ),
        ]

        # browser_interact + playwright not installed → mark offline, reroute
        self._recovery_trees[("browser_interact", "playwright")] = [
            lambda tn, err, params, **kw: (
                self.health.mark_offline("browser_interact") or
                ToolResult(
                    False, None,
                    "SYSTEM_ALERT: Playwright not available. browser_interact is "
                    "now OFFLINE. Routing to screen_interact for visual fallback."
                )
            ),
        ]

        # system_control + not found → fuzzy match
        self._recovery_trees[("system_control", "not found")] = [
            _action_suggest_similar_apps,
        ]

        # shell + any error → classify and redirect
        self._recovery_trees[("shell", "*")] = [
            _action_classify_shell_redirect,
        ]

        # code_execute + blocked import → security error, no retry
        self._recovery_trees[("code_execute", "blocked")] = [
            _action_return_security_error,
        ]

        # code_execute + security → security error, no retry
        self._recovery_trees[("code_execute", "security")] = [
            _action_return_security_error,
        ]

        # web_fetch + timeout → suggest retry or web_search fallback
        self._recovery_trees[("web_fetch", "timeout")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: URL timed out. Retry with shorter timeout or use web_search.",
            ),
        ]

        # web_fetch + connection → DNS/connection errors
        self._recovery_trees[("web_fetch", "connection")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: Connection failed. Check URL is correct. Use web_search as fallback.",
            ),
        ]

        # file_read + permission → locked/protected files
        self._recovery_trees[("file_read", "permission")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: Permission denied. File may be locked by another process.",
            ),
        ]

        # file_delete + permission → locked/protected files
        self._recovery_trees[("file_delete", "permission")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: Permission denied. File may be in use or protected.",
            ),
        ]

        # container_control + not found → suggest docker_ps
        self._recovery_trees[("container_control", "not found")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: Container not found. Use docker_ps to list running containers.",
            ),
        ]

        # screen_interact + pyautogui → mark offline, reroute
        self._recovery_trees[("screen_interact", "pyautogui")] = [
            lambda tn, err, params, **kw: (
                self.health.mark_offline("screen_interact") or
                ToolResult(
                    False, None,
                    "SYSTEM_ALERT: pyautogui not available. Use browser_interact for web tasks.",
                )
            ),
        ]

        # audio_control + device → wrong device name
        self._recovery_trees[("audio_control", "device")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: Audio device not found. Use list_devices to see available devices.",
            ),
        ]

        # software_control + winget → winget failures
        self._recovery_trees[("software_control", "winget")] = [
            lambda tn, err, params, **kw: ToolResult(
                False, None,
                "SYSTEM_ALERT: winget not available or package not found. Try 'search' action first.",
            ),
        ]

    def get_recovery(
        self,
        tool_name: str,
        error: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Optional[ToolResult]:
        """Attempt deterministic recovery for a tool failure.

        Returns a ToolResult with recovery guidance, or None if no
        recovery tree exists for this error.
        """
        params = params or {}

        # Check if tool is already offline → reroute
        if self.health.is_offline(tool_name):
            alt = self.health.get_reroute(tool_name)
            if alt:
                return ToolResult(
                    False, None,
                    f"SYSTEM_ALERT: {tool_name} is OFFLINE. "
                    f"Use '{alt}' instead."
                )
            return ToolResult(
                False, None,
                f"SYSTEM_ALERT: {tool_name} is OFFLINE and no alternative available."
            )

        # Record failure
        self.health.record_failure(tool_name)

        # Check if tool just went offline from this failure
        if self.health.is_offline(tool_name):
            alt = self.health.get_reroute(tool_name)
            msg = f"SYSTEM_ALERT: {tool_name} has failed {self.health.OFFLINE_THRESHOLD} times and is now OFFLINE."
            if alt:
                msg += f" Routing to '{alt}' as fallback."
            return ToolResult(False, None, msg)

        # Find matching recovery tree
        error_lower = error.lower() if error else ""

        # Try exact match first
        actions = self._recovery_trees.get((tool_name, error_lower))

        # Try pattern match (check if error contains the key pattern)
        if not actions:
            for (tn, pattern), acts in self._recovery_trees.items():
                if tn == tool_name:
                    if pattern == "*" or pattern in error_lower:
                        actions = acts
                        break

        if not actions:
            return None  # No recovery tree — fall through to LLM

        # Execute recovery actions in order
        for action_fn in actions:
            try:
                result = action_fn(tool_name, error, params)
                if result is not None:
                    return result
            except Exception as exc:
                logger.warning("Recovery action failed: %s", exc)

        return None  # All recovery actions returned None

    def check_null_result(self, tool_name: str, result: ToolResult) -> Optional[str]:
        """Check for null-state results and return alert if needed."""
        return check_null_state(tool_name, result)

    def reset_session(self) -> None:
        """Reset all session state (counters, offline tools)."""
        self.health.reset()
