"""Tests for Pydantic schemas and pre-flight checks (Phase 2)."""
from __future__ import annotations

import os
import time

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")


# ---------------------------------------------------------------------------
# Pydantic schema tests
# ---------------------------------------------------------------------------

class TestPydanticSchemas:

    def test_system_control_valid_params(self):
        from sovereign_titan.tools.schemas import SystemControlParams
        p = SystemControlParams(action="start_program", target="chrome")
        assert p.action == "start_program"
        assert p.target == "chrome"

    def test_system_control_invalid_action(self):
        from sovereign_titan.tools.schemas import SystemControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SystemControlParams(action="invalid_action", target="chrome")

    def test_system_control_missing_target(self):
        from sovereign_titan.tools.schemas import SystemControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SystemControlParams(action="start_program")

    def test_web_search_empty_query(self):
        from sovereign_titan.tools.schemas import WebSearchParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            WebSearchParams(query="")

    def test_web_search_query_too_long(self):
        from sovereign_titan.tools.schemas import WebSearchParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            WebSearchParams(query="x" * 501)

    def test_web_search_valid(self):
        from sovereign_titan.tools.schemas import WebSearchParams
        p = WebSearchParams(query="test query")
        assert p.query == "test query"
        assert p.max_results == 5

    def test_screen_interact_coordinates_bounds(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ScreenInteractParams(action="click", x=-1, y=100)
        with pytest.raises(ValidationError):
            ScreenInteractParams(action="click", x=5000, y=100)

    def test_screen_interact_valid_actions(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        valid_actions = ["look", "click", "type", "scroll", "drag",
                         "double_click", "right_click", "hotkey", "find_text", "wait"]
        for action in valid_actions:
            p = ScreenInteractParams(action=action)
            assert p.action == action

    def test_code_execute_valid(self):
        from sovereign_titan.tools.schemas import CodeExecuteParams
        p = CodeExecuteParams(code="print('hello')")
        assert p.code == "print('hello')"

    def test_file_read_valid_path(self):
        from sovereign_titan.tools.schemas import FileReadParams
        p = FileReadParams(path="C:/test/file.txt")
        assert p.path == "C:/test/file.txt"

    def test_all_19_tools_have_schema(self):
        from sovereign_titan.tools.schemas import TOOL_SCHEMAS
        from sovereign_titan.tools.registry import ToolRegistry
        registry = ToolRegistry()
        tool_names = set(registry.list_tools())
        schema_names = set(TOOL_SCHEMAS.keys())
        # Every registered tool should have a schema
        missing = tool_names - schema_names
        assert not missing, f"Tools without schemas: {missing}"

    def test_schema_rejects_extra_fields(self):
        from sovereign_titan.tools.schemas import SystemControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SystemControlParams(
                action="start_program", target="chrome",
                hallucinated_param="should fail"
            )

    def test_validate_tool_params_function(self):
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("web_search", {"query": "test"})
        assert result["query"] == "test"

    def test_validate_unknown_tool_passthrough(self):
        from sovereign_titan.tools.schemas import validate_tool_params
        params = {"foo": "bar"}
        result = validate_tool_params("nonexistent_tool", params)
        assert result == params

    def test_web_fetch_invalid_url(self):
        from sovereign_titan.tools.schemas import WebFetchParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            WebFetchParams(url="not-a-url")

    def test_web_fetch_valid_url(self):
        from sovereign_titan.tools.schemas import WebFetchParams
        p = WebFetchParams(url="https://example.com")
        assert p.url == "https://example.com"

    def test_window_control_valid_actions(self):
        from sovereign_titan.tools.schemas import WindowControlParams
        for action in ["list", "focus", "minimize", "maximize", "close"]:
            p = WindowControlParams(action=action)
            assert p.action == action

    def test_clock_empty_params(self):
        from sovereign_titan.tools.schemas import ClockParams
        p = ClockParams()
        assert p is not None


# ---------------------------------------------------------------------------
# Pre-flight checks tests
# ---------------------------------------------------------------------------

class TestPreflightChecks:

    def test_file_read_nonexistent_path(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("file_read", {"path": "/tmp/nonexistent_xyz_12345"})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_file_read_existing_path_passes(self, tmp_path):
        from sovereign_titan.tools.preflight import run_preflight
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")
        result = run_preflight("file_read", {"path": str(test_file)})
        assert result is None  # passed

    def test_file_read_empty_path(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("file_read", {"path": ""})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_preflight_bypass_when_no_check(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("calculator", {"expression": "1+1"})
        assert result is None

    def test_file_write_parent_exists(self, tmp_path):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("file_write", {"path": str(tmp_path / "out.txt")})
        assert result is None

    def test_file_write_parent_missing(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("file_write", {"path": "/nonexistent_dir_xyz/file.txt"})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_file_delete_nonexistent(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("file_delete", {"path": "/tmp/nonexistent_xyz_99999"})
        assert result is not None
        assert "FATAL_ERROR" in result


# ---------------------------------------------------------------------------
# Resource bounds tests
# ---------------------------------------------------------------------------

class TestResourceBounds:

    def test_rate_limit_enforcement(self):
        from sovereign_titan.tools.preflight import check_rate_limit, _rate_limit_state, RESOURCE_BOUNDS
        # Clear state
        _rate_limit_state.clear()
        limit = RESOURCE_BOUNDS["web_search"]["rate_limit_per_minute"]
        # Should allow up to the limit
        for i in range(limit):
            result = check_rate_limit("web_search")
            assert result is None, f"Failed on attempt {i+1}"
        # Next should be rate limited
        result = check_rate_limit("web_search")
        assert result is not None
        assert "Rate limit" in result
        # Cleanup
        _rate_limit_state.clear()

    def test_no_rate_limit_for_unbound_tool(self):
        from sovereign_titan.tools.preflight import check_rate_limit
        result = check_rate_limit("calculator")
        assert result is None

    def test_get_timeout(self):
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("code_execute") == 30
        assert get_timeout("shell") == 30
        assert get_timeout("calculator") is None

    def test_get_max_output(self):
        from sovereign_titan.tools.preflight import get_max_output
        assert get_max_output("code_execute") == 10000
        assert get_max_output("shell") == 10000
        assert get_max_output("calculator") is None


# ---------------------------------------------------------------------------
# Registry integration tests
# ---------------------------------------------------------------------------

class TestRegistryValidation:

    def test_registry_rejects_bad_params(self):
        from sovereign_titan.tools.registry import ToolRegistry
        reg = ToolRegistry()
        result = reg.execute("system_control", action="invalid_xyz", target="test")
        assert not result.success
        assert "validation" in result.error.lower() or "validation" in str(result.error).lower()

    def test_registry_valid_execution(self):
        from sovereign_titan.tools.registry import ToolRegistry
        reg = ToolRegistry()
        # Clock has no required params
        result = reg.execute("clock")
        assert result.success
