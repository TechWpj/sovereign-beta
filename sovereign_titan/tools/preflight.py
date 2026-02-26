"""Pre-flight checks and resource bounds for tool execution.

Before executing a tool, run hardcoded state checks to prevent
impossible operations. The LLM's claim that a target exists is
ignored — the system verifies.
"""
from __future__ import annotations

import logging
import os
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from sovereign_titan.tools.base import ToolResult

logger = logging.getLogger("PreFlight")


# ---------------------------------------------------------------------------
# Pre-flight check functions
# ---------------------------------------------------------------------------

def check_process_exists(params: Dict[str, Any]) -> Optional[str]:
    """Check that the target process is actually running."""
    target = params.get("target", "")
    if not target:
        return "FATAL_ERROR: No process target specified."
    # On Windows, check tasklist
    try:
        import subprocess
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {target}*"],
            capture_output=True, text=True, timeout=5,
        )
        if target.lower() not in result.stdout.lower():
            # Also try by window title
            result2 = subprocess.run(
                ["tasklist", "/FI", f"WINDOWTITLE eq *{target}*"],
                capture_output=True, text=True, timeout=5,
            )
            if target.lower() not in result2.stdout.lower():
                return f"FATAL_ERROR: Process '{target}' not found running."
    except Exception as exc:
        logger.warning("Process check failed (non-fatal): %s", exc)
    return None  # Check passed


def check_file_exists(params: Dict[str, Any]) -> Optional[str]:
    """Check that the target file exists."""
    path = params.get("path", "")
    if not path:
        return "FATAL_ERROR: No file path specified."
    if not os.path.exists(path):
        return f"FATAL_ERROR: File not found: {path}"
    return None


def check_file_parent_exists(params: Dict[str, Any]) -> Optional[str]:
    """Check that the parent directory for a file write exists."""
    path = params.get("path", "")
    if not path:
        return "FATAL_ERROR: No file path specified."
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        return f"FATAL_ERROR: Parent directory does not exist: {parent}"
    return None


def check_docker_running(params: Dict[str, Any]) -> Optional[str]:
    """Check that Docker daemon is running."""
    try:
        import subprocess
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return "FATAL_ERROR: Docker daemon is not running."
    except FileNotFoundError:
        return "FATAL_ERROR: Docker is not installed."
    except Exception as exc:
        return f"FATAL_ERROR: Cannot reach Docker: {exc}"
    return None


def check_playwright_available(params: Dict[str, Any]) -> Optional[str]:
    """Check that Playwright is installed and usable."""
    try:
        import importlib
        importlib.import_module("playwright")
    except ImportError:
        return "FATAL_ERROR: Playwright is not installed. Run: pip install playwright && playwright install"
    return None


# ---------------------------------------------------------------------------
# Pre-flight registry
# ---------------------------------------------------------------------------

# Key: (tool_name, action_or_None) -> check function
# If action is None, the check applies to ALL actions for that tool.
PREFLIGHT_CHECKS: Dict[Tuple[str, Optional[str]], Callable] = {
    ("system_control", "kill_process"): check_process_exists,
    ("file_read", None): check_file_exists,
    ("file_delete", None): check_file_exists,
    ("file_write", None): check_file_parent_exists,
    ("browser_interact", None): check_playwright_available,
    ("container_control", None): check_docker_running,
}


def run_preflight(tool_name: str, params: Dict[str, Any]) -> Optional[str]:
    """Run pre-flight checks for a tool call.

    Returns None if all checks pass, or a FATAL_ERROR string if
    a precondition is not met.
    """
    action = params.get("action")

    # Check tool+action specific
    check_fn = PREFLIGHT_CHECKS.get((tool_name, action))
    if check_fn:
        error = check_fn(params)
        if error:
            logger.warning("Preflight FAILED for %s(%s): %s", tool_name, action, error)
            return error

    # Check tool-level (action=None)
    check_fn = PREFLIGHT_CHECKS.get((tool_name, None))
    if check_fn:
        error = check_fn(params)
        if error:
            logger.warning("Preflight FAILED for %s: %s", tool_name, error)
            return error

    return None


# ---------------------------------------------------------------------------
# Resource bounds
# ---------------------------------------------------------------------------

RESOURCE_BOUNDS: Dict[str, Dict[str, Any]] = {
    "code_execute": {"timeout": 30, "max_output_chars": 10000},
    "shell": {"timeout": 30, "max_output_chars": 10000},
    "web_fetch": {"timeout": 15, "max_response_bytes": 1_000_000},
    "web_search": {"rate_limit_per_minute": 10},
}

# Rate limiting state
_rate_limit_state: Dict[str, List[float]] = {}


def check_rate_limit(tool_name: str) -> Optional[str]:
    """Check if a tool is being called too frequently.

    Returns a FATAL_ERROR string if rate limit exceeded, None otherwise.
    """
    bounds = RESOURCE_BOUNDS.get(tool_name, {})
    limit = bounds.get("rate_limit_per_minute")
    if limit is None:
        return None

    now = time.time()
    if tool_name not in _rate_limit_state:
        _rate_limit_state[tool_name] = []

    # Clean old entries (older than 60s)
    _rate_limit_state[tool_name] = [
        t for t in _rate_limit_state[tool_name] if now - t < 60
    ]

    if len(_rate_limit_state[tool_name]) >= limit:
        return f"FATAL_ERROR: Rate limit exceeded for {tool_name} ({limit}/minute)."

    _rate_limit_state[tool_name].append(now)
    return None


def get_timeout(tool_name: str) -> Optional[int]:
    """Get the timeout bound for a tool, or None if no bound."""
    bounds = RESOURCE_BOUNDS.get(tool_name, {})
    return bounds.get("timeout")


def get_max_output(tool_name: str) -> Optional[int]:
    """Get the max output chars bound for a tool, or None if no bound."""
    bounds = RESOURCE_BOUNDS.get(tool_name, {})
    return bounds.get("max_output_chars")
