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


def check_program_target_nonempty(params: Dict[str, Any]) -> Optional[str]:
    """Check that start_program has a non-empty target."""
    target = params.get("target", "")
    if not target or not target.strip():
        return "FATAL_ERROR: No program target specified for start_program."
    return None


def check_shell_blocked_commands(params: Dict[str, Any]) -> Optional[str]:
    """Reject destructive shell commands at preflight time."""
    command = params.get("command", "")
    if not command or not command.strip():
        return "FATAL_ERROR: No shell command specified."
    from sovereign_titan.tools.shell import ShellTool
    cmd_lower = command.lower().strip()
    for blocked in ShellTool.HARD_BLOCKED:
        if blocked in cmd_lower:
            return f"FATAL_ERROR: Blocked destructive command: {blocked}"
    return None


def check_pyautogui_available(params: Dict[str, Any]) -> Optional[str]:
    """Check that pyautogui is importable for screen interaction actions."""
    try:
        import importlib
        importlib.import_module("pyautogui")
    except ImportError:
        return "FATAL_ERROR: pyautogui is not installed. Run: pip install pyautogui"
    return None


def check_speak_has_value(params: Dict[str, Any]) -> Optional[str]:
    """Check that audio_control speak has non-empty value."""
    value = params.get("value", "")
    if not value or not value.strip():
        return "FATAL_ERROR: No text provided for speak action."
    return None


def check_winget_available(params: Dict[str, Any]) -> Optional[str]:
    """Check that winget CLI is available."""
    try:
        import subprocess
        result = subprocess.run(
            ["winget", "--version"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            return "FATAL_ERROR: winget is not functioning properly."
    except FileNotFoundError:
        return "FATAL_ERROR: winget is not installed."
    except Exception as exc:
        return f"FATAL_ERROR: Cannot reach winget: {exc}"
    return None


def check_window_title_provided(params: Dict[str, Any]) -> Optional[str]:
    """Check that window_control actions needing a title have one."""
    title = params.get("title", "")
    if not title or not title.strip():
        return "FATAL_ERROR: No window title provided."
    return None


def check_claude_cli_available(params: Dict[str, Any]) -> Optional[str]:
    """Check that Claude Code CLI is installed and reachable."""
    import subprocess as _sp
    try:
        result = _sp.run(
            ["claude", "--version"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            return "FATAL_ERROR: Claude Code CLI is not functioning properly."
    except FileNotFoundError:
        return "FATAL_ERROR: Claude Code CLI is not installed. Install with: npm install -g @anthropic-ai/claude-code"
    except Exception as exc:
        return f"FATAL_ERROR: Cannot reach Claude Code CLI: {exc}"
    return None


# ---------------------------------------------------------------------------
# Pre-flight registry
# ---------------------------------------------------------------------------

# Key: (tool_name, action_or_None) -> check function
# If action is None, the check applies to ALL actions for that tool.
PREFLIGHT_CHECKS: Dict[Tuple[str, Optional[str]], Callable] = {
    # Existing checks
    ("system_control", "kill_process"): check_process_exists,
    ("file_read", None): check_file_exists,
    ("file_delete", None): check_file_exists,
    ("file_write", None): check_file_parent_exists,
    ("browser_interact", None): check_playwright_available,
    ("container_control", None): check_docker_running,
    # New checks
    ("system_control", "start_program"): check_program_target_nonempty,
    ("shell", None): check_shell_blocked_commands,
    ("screen_interact", "click"): check_pyautogui_available,
    ("screen_interact", "type"): check_pyautogui_available,
    ("screen_interact", "scroll"): check_pyautogui_available,
    ("screen_interact", "drag"): check_pyautogui_available,
    ("screen_interact", "hotkey"): check_pyautogui_available,
    ("screen_interact", "double_click"): check_pyautogui_available,
    ("screen_interact", "right_click"): check_pyautogui_available,
    ("audio_control", "speak"): check_speak_has_value,
    ("software_control", "install"): check_winget_available,
    ("software_control", "uninstall"): check_winget_available,
    ("software_control", "upgrade"): check_winget_available,
    ("window_control", "focus"): check_window_title_provided,
    ("window_control", "minimize"): check_window_title_provided,
    ("window_control", "maximize"): check_window_title_provided,
    ("window_control", "close"): check_window_title_provided,
    ("window_control", "snap_left"): check_window_title_provided,
    ("window_control", "snap_right"): check_window_title_provided,
    ("claude_code", None): check_claude_cli_available,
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

DEFAULT_TOOL_TIMEOUT = 30  # seconds — applies to any tool without an explicit entry

RESOURCE_BOUNDS: Dict[str, Dict[str, Any]] = {
    "code_execute": {"timeout": 30, "max_output_chars": 10000},
    "shell": {"timeout": 60, "max_output_chars": 10000},
    "web_fetch": {"timeout": 15, "max_response_bytes": 1_000_000},
    "web_search": {"rate_limit_per_minute": 10},
    "browser_interact": {"timeout": 30, "rate_limit_per_minute": 30},
    "system_control": {"timeout": 30},
    "software_control": {"timeout": 300},
    "screen_interact": {"timeout": 10},
    "external_ai": {"timeout": 120, "max_output_chars": 50000},
    "claude_code": {"timeout": 600, "max_output_chars": 50000},
    "academic_search": {"timeout": 15, "rate_limit_per_minute": 20},
    "network_monitor": {"timeout": 15},
    "encrypted_traffic": {"timeout": 30},
    "dns_intel": {"timeout": 15},
    "port_scanner": {"timeout": 60},
    "ids_scan": {"timeout": 30},
    "quantum_state": {"timeout": 10},
    "advanced_research": {"timeout": 30, "max_output_chars": 50000},
    "pro_document": {"timeout": 60},
    "media_processing": {"timeout": 300},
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


def get_timeout(tool_name: str) -> int:
    """Get the timeout bound for a tool, falling back to DEFAULT_TOOL_TIMEOUT."""
    bounds = RESOURCE_BOUNDS.get(tool_name, {})
    return bounds.get("timeout", DEFAULT_TOOL_TIMEOUT)


def get_max_output(tool_name: str) -> Optional[int]:
    """Get the max output chars bound for a tool, or None if no bound."""
    bounds = RESOURCE_BOUNDS.get(tool_name, {})
    return bounds.get("max_output_chars")
