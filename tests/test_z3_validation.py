"""Tests for Z3 plan validation and state-gate assertions (Phase 6)."""
from __future__ import annotations

import os
from unittest.mock import MagicMock

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.cognitive.truth_engine import TruthEngine
from sovereign_titan.tools.base import ToolResult


@pytest.fixture
def engine():
    return TruthEngine({"z3_timeout": 5})


# ---------------------------------------------------------------------------
# Plan validation tests
# ---------------------------------------------------------------------------

class TestPlanValidation:

    def test_valid_plan_passes(self, engine):
        steps = [
            {"tool": "web_search", "params": {"query": "test"}},
            {"tool": "system_control", "params": {"action": "start_program", "target": "chrome"}},
        ]
        available = ["web_search", "system_control", "file_read"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is True
        assert result["errors"] == []
        assert result["execution_order"] == [0, 1]

    def test_nonexistent_tool_rejected(self, engine):
        steps = [
            {"tool": "magic_tool", "params": {}},
        ]
        available = ["web_search", "system_control"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is False
        assert any("magic_tool" in e for e in result["errors"])

    def test_circular_dependency_rejected(self, engine):
        steps = [
            {"tool": "web_search", "params": {}, "depends_on": [1]},
            {"tool": "system_control", "params": {}, "depends_on": [0]},
        ]
        available = ["web_search", "system_control"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is False
        assert any("ircular" in e for e in result["errors"])

    def test_empty_plan_rejected(self, engine):
        result = engine.validate_plan([], ["web_search"])
        assert result["valid"] is False
        assert any("no steps" in e.lower() for e in result["errors"])

    def test_topological_sort_correct(self, engine):
        steps = [
            {"tool": "web_search", "params": {}},
            {"tool": "file_write", "params": {}, "depends_on": [0]},
            {"tool": "file_read", "params": {}, "depends_on": [1]},
        ]
        available = ["web_search", "file_write", "file_read"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is True
        assert result["execution_order"] == [0, 1, 2]

    def test_invalid_param_types_rejected(self, engine):
        steps = [
            {"tool": "web_search", "params": "not a dict"},
        ]
        available = ["web_search"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is False

    def test_self_dependency_rejected(self, engine):
        steps = [
            {"tool": "web_search", "params": {}, "depends_on": [0]},
        ]
        available = ["web_search"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is False

    def test_out_of_range_dependency(self, engine):
        steps = [
            {"tool": "web_search", "params": {}, "depends_on": [5]},
        ]
        available = ["web_search"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is False

    def test_parallel_plan(self, engine):
        """Steps with no dependencies can all run."""
        steps = [
            {"tool": "web_search", "params": {}},
            {"tool": "file_read", "params": {}},
            {"tool": "system_control", "params": {}},
        ]
        available = ["web_search", "file_read", "system_control"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is True
        assert len(result["execution_order"]) == 3

    def test_diamond_dependency(self, engine):
        """Diamond shape: 0 -> 1, 0 -> 2, 1 -> 3, 2 -> 3."""
        steps = [
            {"tool": "web_search", "params": {}},
            {"tool": "file_read", "params": {}, "depends_on": [0]},
            {"tool": "file_write", "params": {}, "depends_on": [0]},
            {"tool": "system_control", "params": {}, "depends_on": [1, 2]},
        ]
        available = ["web_search", "file_read", "file_write", "system_control"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is True
        # Step 0 must come first, step 3 must come last
        assert result["execution_order"][0] == 0
        assert result["execution_order"][-1] == 3

    def test_multiple_errors_collected(self, engine):
        """Multiple validation errors should all be reported."""
        steps = [
            {"tool": "fake_tool", "params": "not_dict", "depends_on": [0]},
        ]
        available = ["web_search"]
        result = engine.validate_plan(steps, available)
        assert result["valid"] is False
        assert len(result["errors"]) >= 2  # tool not found + bad params + self-dep


# ---------------------------------------------------------------------------
# State-gate assertion tests
# ---------------------------------------------------------------------------

class TestStateGates:

    def test_web_search_gate_with_results(self, engine):
        result = ToolResult(True, "Some search results here", None)
        passed, msg = engine.check_state_gate("web_search", None, {}, result)
        assert passed is True

    def test_web_search_gate_empty(self, engine):
        result = ToolResult(True, "", None)
        passed, msg = engine.check_state_gate("web_search", None, {}, result)
        assert passed is False
        assert "FAILED" in msg

    def test_web_search_gate_none(self, engine):
        passed, msg = engine.check_state_gate("web_search", None, {}, None)
        assert passed is False

    def test_file_write_gate_checks_file(self, engine, tmp_path):
        test_file = tmp_path / "output.txt"
        test_file.write_text("content")
        result = ToolResult(True, "Written", None)
        passed, msg = engine.check_state_gate(
            "file_write", None, {"path": str(test_file)}, result
        )
        assert passed is True

    def test_file_write_gate_missing_file(self, engine):
        result = ToolResult(True, "Written", None)
        passed, msg = engine.check_state_gate(
            "file_write", None, {"path": "/nonexistent/file.txt"}, result
        )
        assert passed is False
        assert "FAILED" in msg

    def test_file_read_gate_with_content(self, engine):
        result = ToolResult(True, "file content here", None)
        passed, msg = engine.check_state_gate("file_read", None, {}, result)
        assert passed is True

    def test_file_read_gate_empty(self, engine):
        result = ToolResult(True, "", None)
        passed, msg = engine.check_state_gate("file_read", None, {}, result)
        assert passed is False

    def test_no_gate_returns_true(self, engine):
        """Tools without gates should pass automatically."""
        result = ToolResult(True, "output", None)
        passed, msg = engine.check_state_gate("calculator", None, {}, result)
        assert passed is True
        assert msg == ""

    def test_gate_with_action(self, engine):
        """State gates should match on tool_name.action."""
        result = ToolResult(True, "Search results here", None)
        passed, msg = engine.check_state_gate(
            "web_search", None, {"query": "test"}, result
        )
        assert passed is True

    def test_all_registered_gates(self, engine):
        """Verify all expected gates are registered."""
        expected_keys = {
            "system_control.start_program",
            "system_control.kill_process",
            "web_search",
            "file_write",
            "file_read",
        }
        assert set(engine.STATE_GATES.keys()) == expected_keys

    def test_gate_action_lookup(self, engine):
        """tool_name.action key should be checked before tool_name key."""
        result = ToolResult(True, "output", None)
        # system_control with action "start_program" should hit
        # "system_control.start_program" gate
        passed, msg = engine.check_state_gate(
            "system_control", "start_program", {"target": ""}, result
        )
        # With empty target, gate returns True ("No program to verify")
        assert passed is True

    def test_file_write_gate_no_path(self, engine):
        """file_write gate with no path should pass (nothing to verify)."""
        result = ToolResult(True, "Written", None)
        passed, msg = engine.check_state_gate("file_write", None, {}, result)
        assert passed is True

    def test_file_read_gate_none_result(self, engine):
        """file_read gate with None result should fail."""
        passed, msg = engine.check_state_gate("file_read", None, {}, None)
        assert passed is False


# ---------------------------------------------------------------------------
# TruthEngine basics
# ---------------------------------------------------------------------------

class TestTruthEngineBasics:

    def test_init(self, engine):
        assert engine.timeout == 5
        assert engine.verifications == 0

    def test_stats(self, engine):
        stats = engine.get_stats()
        assert "z3_available" in stats
        assert "verifications" in stats

    def test_cache(self, engine):
        # Run same verification twice
        result1 = engine.verify_constraints(["x > 0"], {"x": "int"})
        result2 = engine.verify_constraints(["x > 0"], {"x": "int"})
        # Second should be cached
        assert engine.cache_hits >= 1 or result1["status"] == "unavailable"

    def test_cache_eviction(self, engine):
        """Cache should evict oldest entries when full."""
        engine.cache_size = 2
        engine.verify_constraints(["x > 0"], {"x": "int"})
        engine.verify_constraints(["x > 1"], {"x": "int"})
        engine.verify_constraints(["x > 2"], {"x": "int"})
        # Cache should have at most cache_size entries
        assert len(engine.cache) <= 2

    def test_shutdown(self, engine):
        """Shutdown should clean up executor."""
        engine.shutdown()
        assert engine.executor is None

    def test_verify_code_no_z3(self, engine):
        """verify_code_property uses AST only, works without Z3."""
        result = engine.verify_code_property("x = 1 / y", "no_division_by_zero")
        # AST check doesn't need Z3, should always return a real result
        assert result["status"] == "warning"
        assert len(result["details"]) >= 1


# ---------------------------------------------------------------------------
# Code property verification tests
# ---------------------------------------------------------------------------

class TestCodePropertyVerification:

    def test_terminates_while_true_warns(self, engine):
        """while True loop should produce 'warning' status."""
        result = engine.verify_code_property("while True:\n    pass", "terminates")
        assert result["status"] == "warning"
        assert any(d["type"] == "while_true" for d in result["details"])

    def test_terminates_safe_code(self, engine):
        """Code without infinite loops should be 'likely_terminates'."""
        result = engine.verify_code_property("x = 1\ny = x + 2", "terminates")
        assert result["status"] == "likely_terminates"
        assert result["details"] == []

    def test_syntax_error_handled(self, engine):
        """Invalid Python code should return 'syntax_error'."""
        result = engine.verify_code_property("def :", "no_division_by_zero")
        assert result["status"] == "syntax_error"
        assert "error" in result

    def test_no_division_safe_code(self, engine):
        """Code without division should return 'safe'."""
        result = engine.verify_code_property("x = 1 + 2\ny = x * 3", "no_division_by_zero")
        assert result["status"] == "safe"
        assert result["details"] == []

    def test_unknown_property_returns_unknown(self, engine):
        """Unrecognized property name should return 'unknown' status."""
        result = engine.verify_code_property("x = 1", "some_future_property")
        assert result["status"] == "unknown"
        assert result["property"] == "some_future_property"


# ---------------------------------------------------------------------------
# Extended state-gate tests
# ---------------------------------------------------------------------------

class TestStateGatesExtended:

    def test_kill_process_gate_verified(self, engine):
        """kill_process gate should pass when target is NOT in tasklist."""
        from unittest.mock import patch, MagicMock
        mock_result = MagicMock()
        mock_result.stdout = "INFO: No tasks are running which match the specified criteria."
        with patch("subprocess.run", return_value=mock_result):
            passed, msg = engine.check_state_gate(
                "system_control", "kill_process", {"target": "notepad.exe"}, None
            )
            assert passed is True
            assert "not running" in msg.lower() or "Verified" in msg

    def test_kill_process_gate_still_running(self, engine):
        """kill_process gate should fail when target IS still in tasklist."""
        from unittest.mock import patch, MagicMock
        mock_result = MagicMock()
        mock_result.stdout = "notepad.exe                  12345 Console                    1     10,000 K"
        with patch("subprocess.run", return_value=mock_result):
            passed, msg = engine.check_state_gate(
                "system_control", "kill_process", {"target": "notepad.exe"}, None
            )
            assert passed is False
            assert "FAILED" in msg

    def test_gate_exception_nonfatal(self, engine):
        """If a gate function raises, check_state_gate returns (True, error msg)."""
        from unittest.mock import patch
        # Patch subprocess.run to raise inside the start_program gate
        with patch("subprocess.run", side_effect=OSError("tasklist not found")):
            passed, msg = engine.check_state_gate(
                "system_control", "start_program", {"target": "chrome"}, None
            )
            assert passed is True
            assert "skipped" in msg.lower() or "error" in msg.lower()

    def test_file_write_gate_empty_file(self, engine, tmp_path):
        """file_write gate should fail when the file exists but is empty."""
        empty_file = tmp_path / "empty.txt"
        empty_file.write_text("")
        result = ToolResult(True, "Written", None)
        passed, msg = engine.check_state_gate(
            "file_write", None, {"path": str(empty_file)}, result
        )
        assert passed is False
        assert "empty" in msg.lower()

    def test_start_program_gate_running(self, engine):
        """start_program gate should pass when target IS in tasklist."""
        from unittest.mock import patch, MagicMock
        mock_result = MagicMock()
        mock_result.stdout = "chrome.exe                   12345 Console                    1     50,000 K"
        with patch("subprocess.run", return_value=mock_result):
            passed, msg = engine.check_state_gate(
                "system_control", "start_program", {"target": "chrome"}, None
            )
            assert passed is True
            assert "Verified" in msg


# ---------------------------------------------------------------------------
# Extended engine basics tests
# ---------------------------------------------------------------------------

class TestTruthEngineExtended:

    def test_stats_hit_rate(self, engine):
        """hit_rate should reflect cache hits / total verifications."""
        # Run same constraints twice — second should be a cache hit
        engine.verify_constraints(["x > 0"], {"x": "int"})
        engine.verify_constraints(["x > 0"], {"x": "int"})
        stats = engine.get_stats()
        assert stats["verifications"] == 2
        if engine.z3_available:
            assert stats["cache_hits"] == 1
            assert abs(stats["hit_rate"] - 0.5) < 0.01
        else:
            # Without Z3, result is "unavailable" (not cached)
            assert stats["hit_rate"] >= 0.0

    def test_executor_lazy_init(self, engine):
        """Executor should be None initially, created lazily."""
        assert engine.executor is None
        executor = engine._get_executor()
        assert executor is not None
        assert engine.executor is executor
        engine.shutdown()

    def test_verify_constraints_no_z3(self, engine):
        """When Z3 is unavailable, verify_constraints returns 'unavailable'."""
        original = engine.z3_available
        engine.z3_available = False
        result = engine.verify_constraints(["x > 0"], {"x": "int"})
        assert result["status"] == "unavailable"
        assert "not installed" in result["error"].lower()
        engine.z3_available = original


# ---------------------------------------------------------------------------
# Extended plan validation tests
# ---------------------------------------------------------------------------

class TestPlanValidationExtended:

    def test_single_step_valid(self, engine):
        """A minimal valid plan with one step and no deps should pass."""
        steps = [{"tool": "web_search", "params": {"query": "hello"}}]
        result = engine.validate_plan(steps, ["web_search"])
        assert result["valid"] is True
        assert result["execution_order"] == [0]

    def test_negative_dependency_rejected(self, engine):
        """depends_on with negative index should be rejected."""
        steps = [{"tool": "web_search", "params": {}, "depends_on": [-1]}]
        result = engine.validate_plan(steps, ["web_search"])
        assert result["valid"] is False
        assert any("out of range" in e for e in result["errors"])
