"""Tests for deterministic fallback cascades (Phase 3)."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.fallback_cascades import (
    FallbackCascadeEngine,
    ToolHealthTracker,
    check_null_state,
    NULL_STATE_ALERTS,
)
from sovereign_titan.tools.base import ToolResult


# ---------------------------------------------------------------------------
# ToolHealthTracker tests
# ---------------------------------------------------------------------------

class TestToolHealthTracker:

    def test_record_failure_increments(self):
        tracker = ToolHealthTracker()
        tracker.record_failure("browser_interact")
        assert tracker.get_failure_count("browser_interact") == 1

    def test_offline_after_threshold(self):
        tracker = ToolHealthTracker()
        for _ in range(ToolHealthTracker.OFFLINE_THRESHOLD):
            tracker.record_failure("browser_interact")
        assert tracker.is_offline("browser_interact")

    def test_not_offline_below_threshold(self):
        tracker = ToolHealthTracker()
        tracker.record_failure("browser_interact")
        tracker.record_failure("browser_interact")
        assert not tracker.is_offline("browser_interact")

    def test_success_resets_counter(self):
        tracker = ToolHealthTracker()
        tracker.record_failure("browser_interact")
        tracker.record_failure("browser_interact")
        tracker.record_success("browser_interact")
        assert tracker.get_failure_count("browser_interact") == 0

    def test_reroute_browser_to_screen(self):
        tracker = ToolHealthTracker()
        assert tracker.get_reroute("browser_interact") == "screen_interact"

    def test_reroute_no_alternative(self):
        tracker = ToolHealthTracker()
        assert tracker.get_reroute("calculator") is None

    def test_reset_clears_all(self):
        tracker = ToolHealthTracker()
        for _ in range(3):
            tracker.record_failure("browser_interact")
        assert tracker.is_offline("browser_interact")
        tracker.reset()
        assert not tracker.is_offline("browser_interact")
        assert tracker.get_failure_count("browser_interact") == 0

    def test_offline_tools_set(self):
        tracker = ToolHealthTracker()
        for _ in range(3):
            tracker.record_failure("test_tool")
        assert "test_tool" in tracker.get_offline_tools()


# ---------------------------------------------------------------------------
# Null state detection
# ---------------------------------------------------------------------------

class TestNullStateDetection:

    def test_null_state_web_search_empty(self):
        result = ToolResult(True, "", None)
        alert = check_null_state("web_search", result)
        assert alert is not None
        assert "No search results" in alert

    def test_null_state_web_search_none(self):
        result = ToolResult(True, None, None)
        alert = check_null_state("web_search", result)
        assert alert is not None

    def test_null_state_system_map(self):
        result = ToolResult(True, "[]", None)
        alert = check_null_state("system_map", result)
        assert alert is not None
        assert "No matching services" in alert

    def test_null_state_file_read_empty(self):
        result = ToolResult(True, "", None)
        alert = check_null_state("file_read", result)
        assert alert is not None
        assert "empty" in alert.lower()

    def test_no_null_state_normal_result(self):
        result = ToolResult(True, "Some valid output here", None)
        alert = check_null_state("web_search", result)
        assert alert is None

    def test_no_null_state_on_error(self):
        """Errors are handled by recovery trees, not null-state."""
        result = ToolResult(False, None, "Connection failed")
        alert = check_null_state("web_search", result)
        assert alert is None


# ---------------------------------------------------------------------------
# FallbackCascadeEngine tests
# ---------------------------------------------------------------------------

class TestFallbackCascadeEngine:

    def test_browser_timeout_triggers_recovery(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("browser_interact", "TimeoutError: page load timed out")
        assert result is not None
        assert "timed out" in str(result).lower() or "timeout" in str(result).lower()

    def test_browser_playwright_marks_offline(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("browser_interact", "playwright not installed")
        assert result is not None
        assert engine.health.is_offline("browser_interact")

    def test_offline_tool_returns_reroute(self):
        engine = FallbackCascadeEngine()
        engine.health.mark_offline("browser_interact")
        result = engine.get_recovery("browser_interact", "any error")
        assert result is not None
        assert "screen_interact" in str(result) or "OFFLINE" in str(result)

    def test_system_control_not_found_fuzzy_match(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery(
            "system_control", "program not found",
            {"target": "gogle chrome"}
        )
        assert result is not None
        assert "google chrome" in str(result).lower() or "not found" in str(result).lower()

    def test_code_execute_blocked_no_retry(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("code_execute", "blocked import: os")
        assert result is not None
        assert "SECURITY_ERROR" in str(result) or "Blocked" in str(result)

    def test_recovery_not_found_falls_through(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("calculator", "some random error")
        assert result is None  # No recovery tree, falls through

    def test_escalation_marks_offline_after_3(self):
        engine = FallbackCascadeEngine()
        # First two failures get recovery responses
        engine.get_recovery("web_search", "unknown error")
        engine.get_recovery("web_search", "unknown error")
        # Third marks offline
        result = engine.get_recovery("web_search", "unknown error")
        assert engine.health.is_offline("web_search")

    def test_reset_session(self):
        engine = FallbackCascadeEngine()
        for _ in range(3):
            engine.get_recovery("web_search", "error")
        assert engine.health.is_offline("web_search")
        engine.reset_session()
        assert not engine.health.is_offline("web_search")

    def test_shell_redirect(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery(
            "shell", "command failed",
            {"command": "taskkill /F /IM chrome.exe"}
        )
        assert result is not None
        assert "system_control" in str(result) or "dedicated" in str(result).lower()

    def test_check_null_result_delegates(self):
        engine = FallbackCascadeEngine()
        result = ToolResult(True, "", None)
        alert = engine.check_null_result("web_search", result)
        assert alert is not None
        assert "No search results" in alert

    def test_check_null_result_normal(self):
        engine = FallbackCascadeEngine()
        result = ToolResult(True, "Valid data", None)
        alert = engine.check_null_result("web_search", result)
        assert alert is None


# ---------------------------------------------------------------------------
# New recovery tree tests
# ---------------------------------------------------------------------------

class TestNewRecoveryTrees:

    def test_web_fetch_timeout_recovery(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("web_fetch", "TimeoutError: request timed out")
        assert result is not None
        assert "timed out" in str(result).lower()

    def test_web_fetch_connection_recovery(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("web_fetch", "ConnectionError: failed to connect")
        assert result is not None
        assert "connection failed" in str(result).lower()

    def test_file_read_permission_denied(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("file_read", "PermissionError: permission denied")
        assert result is not None
        assert "permission denied" in str(result).lower()

    def test_file_delete_permission_denied(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("file_delete", "PermissionError: permission denied")
        assert result is not None
        assert "permission denied" in str(result).lower()

    def test_container_not_found_recovery(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("container_control", "Error: container not found")
        assert result is not None
        assert "not found" in str(result).lower()
        assert "docker_ps" in str(result).lower()

    def test_screen_interact_pyautogui_marks_offline(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("screen_interact", "ModuleNotFoundError: pyautogui")
        assert result is not None
        assert engine.health.is_offline("screen_interact")
        assert "browser_interact" in str(result).lower()

    def test_audio_device_not_found(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("audio_control", "Audio device not found")
        assert result is not None
        assert "device" in str(result).lower()
        assert "list_devices" in str(result).lower()

    def test_software_winget_recovery(self):
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("software_control", "winget: command not found")
        assert result is not None
        assert "winget" in str(result).lower()


# ---------------------------------------------------------------------------
# Expanded reroute tests
# ---------------------------------------------------------------------------

class TestExpandedReroutes:

    def test_reroute_web_fetch_to_web_search(self):
        tracker = ToolHealthTracker()
        tracker.mark_offline("web_fetch")
        assert tracker.get_reroute("web_fetch") == "web_search"

    def test_reroute_web_search_to_web_fetch(self):
        tracker = ToolHealthTracker()
        tracker.mark_offline("web_search")
        assert tracker.get_reroute("web_search") == "web_fetch"

    def test_no_circular_reroute_both_offline(self):
        tracker = ToolHealthTracker()
        tracker.mark_offline("web_fetch")
        tracker.mark_offline("web_search")
        assert tracker.get_reroute("web_fetch") is None
        assert tracker.get_reroute("web_search") is None


# ---------------------------------------------------------------------------
# New null-state alert tests
# ---------------------------------------------------------------------------

class TestNewNullStateAlerts:

    def test_null_state_rag_query_empty(self):
        result = ToolResult(True, "", None)
        alert = check_null_state("rag_query", result)
        assert alert is not None
        assert "No matching documents" in alert

    def test_null_state_software_control(self):
        result = ToolResult(True, "[]", None)
        alert = check_null_state("software_control", result)
        assert alert is not None
        assert "No matching packages" in alert

    def test_null_state_clipboard_empty(self):
        result = ToolResult(True, None, None)
        alert = check_null_state("clipboard", result)
        assert alert is not None
        assert "empty" in alert.lower()


# ---------------------------------------------------------------------------
# Success tracking tests
# ---------------------------------------------------------------------------

class TestSuccessTracking:

    def test_success_resets_failure_in_engine(self):
        """get_recovery 2x, then record_success, then 2 more → NOT offline."""
        engine = FallbackCascadeEngine()
        engine.get_recovery("web_fetch", "timeout error")
        engine.get_recovery("web_fetch", "timeout error")
        # Success resets counter
        engine.health.record_success("web_fetch")
        # Two more failures after reset — total is 2, not 4
        engine.get_recovery("web_fetch", "timeout error")
        engine.get_recovery("web_fetch", "timeout error")
        assert not engine.health.is_offline("web_fetch")

    def test_success_after_offline_stays_offline(self):
        """Once marked offline, record_success doesn't bring it back."""
        engine = FallbackCascadeEngine()
        for _ in range(3):
            engine.get_recovery("web_fetch", "timeout error")
        assert engine.health.is_offline("web_fetch")
        engine.health.record_success("web_fetch")
        # Still offline — offline is sticky within a session
        assert engine.health.is_offline("web_fetch")

    def test_multiple_tools_independent_counters(self):
        """Tool A failures don't affect tool B."""
        engine = FallbackCascadeEngine()
        engine.get_recovery("web_fetch", "timeout error")
        engine.get_recovery("web_fetch", "timeout error")
        assert engine.health.get_failure_count("web_fetch") == 2
        assert engine.health.get_failure_count("web_search") == 0


# ---------------------------------------------------------------------------
# Integration pattern tests
# ---------------------------------------------------------------------------

class TestIntegrationPatterns:

    def test_offline_tool_reroute_message_format(self):
        """Verify SYSTEM_ALERT format for offline reroute."""
        engine = FallbackCascadeEngine()
        engine.health.mark_offline("browser_interact")
        result = engine.get_recovery("browser_interact", "any error")
        msg = str(result)
        assert "SYSTEM_ALERT" in msg
        assert "OFFLINE" in msg

    def test_recovery_returns_none_for_unknown_tool(self):
        """No tree → returns None."""
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("nonexistent_tool", "some error")
        assert result is None

    def test_pattern_matching_case_insensitive(self):
        """'TimeoutError' matches 'timeout' tree."""
        engine = FallbackCascadeEngine()
        result = engine.get_recovery("web_fetch", "TimeoutError: request failed")
        assert result is not None
        assert "timed out" in str(result).lower()

    def test_wildcard_catches_any_error(self):
        """Shell '*' tree catches any error string."""
        engine = FallbackCascadeEngine()
        result = engine.get_recovery(
            "shell", "completely novel error xyz",
            {"command": "taskkill /F /IM something.exe"}
        )
        assert result is not None


# ---------------------------------------------------------------------------
# Dataclass removal test
# ---------------------------------------------------------------------------

class TestDataclassRemoval:

    def test_recovery_action_not_importable(self):
        """RecoveryAction was removed — verify it's gone."""
        import sovereign_titan.agents.fallback_cascades as fc
        assert not hasattr(fc, "RecoveryAction")

    def test_recovery_tree_not_importable(self):
        """RecoveryTree was removed — verify it's gone."""
        import sovereign_titan.agents.fallback_cascades as fc
        assert not hasattr(fc, "RecoveryTree")
