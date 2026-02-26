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
        assert tracker.get_reroute("web_search") is None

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
