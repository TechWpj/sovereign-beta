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

    def test_system_control_requires_action(self):
        """target is optional, but action is always required."""
        from sovereign_titan.tools.schemas import SystemControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SystemControlParams(target="chrome")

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

    # --- PARAM_ALIASES coercion tests ---

    def test_alias_ledger_write_param1_param2(self):
        """Model sends param1/param2 instead of heading/content."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("ledger_write", {
            "param1": "My Heading", "param2": "Some content",
        })
        assert result["heading"] == "My Heading"
        assert result["content"] == "Some content"

    def test_alias_ledger_write_title(self):
        """Model sends title instead of heading."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("ledger_write", {
            "title": "Research Notes", "content": "stuff",
        })
        assert result["heading"] == "Research Notes"

    def test_alias_ledger_read_param1(self):
        """Model sends param1 instead of heading for ledger_read."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("ledger_read", {"param1": "My Section"})
        assert result["heading"] == "My Section"

    def test_alias_web_fetch_query_to_url(self):
        """Model sends query instead of url for web_fetch."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("web_fetch", {
            "query": "https://example.com/page",
        })
        assert result["url"] == "https://example.com/page"

    def test_alias_document_create_format_to_action(self):
        """Model sends format instead of action for document_create."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("document_create", {
            "format": "word", "content": "Hello world",
        })
        assert result["action"] == "word"

    def test_alias_audio_control_text_to_value(self):
        """Model sends text instead of value for audio_control."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("audio_control", {
            "action": "speak", "text": "hello",
        })
        assert result["value"] == "hello"

    def test_alias_no_overwrite_existing_canonical(self):
        """Alias should NOT overwrite when canonical key already present."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("ledger_write", {
            "heading": "Real Heading", "title": "Alias Heading",
            "content": "data",
        })
        # heading was already present — title alias should be ignored
        assert result["heading"] == "Real Heading"

    def test_alias_no_effect_on_unaliased_tool(self):
        """Tools without aliases should pass through unchanged."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("web_search", {"query": "test"})
        assert result["query"] == "test"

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

    # --- New schema tests (Phase 2 expansion) ---

    def test_code_execute_with_timeout(self):
        from sovereign_titan.tools.schemas import CodeExecuteParams
        p = CodeExecuteParams(code="x=1", timeout=120)
        assert p.timeout == 120

    def test_code_execute_timeout_bounds(self):
        from sovereign_titan.tools.schemas import CodeExecuteParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            CodeExecuteParams(code="x=1", timeout=0)
        with pytest.raises(ValidationError):
            CodeExecuteParams(code="x=1", timeout=999)

    def test_shell_with_timeout(self):
        from sovereign_titan.tools.schemas import ShellParams
        p = ShellParams(command="echo hi", timeout=300)
        assert p.timeout == 300

    def test_system_control_all_actions(self):
        from sovereign_titan.tools.schemas import SystemControlParams
        all_actions = [
            "start_program", "kill_process",
            "start_service", "stop_service", "restart_service",
            "set_resolution",
            "connect_wifi", "disconnect_wifi",
            "enable_adapter", "disable_adapter",
            "connect_bluetooth", "disconnect_bluetooth",
            "print_file",
            "add_firewall_rule", "remove_firewall_rule",
            "lock", "sleep", "shutdown", "restart_computer",
        ]
        for action in all_actions:
            p = SystemControlParams(action=action)
            assert p.action == action

    def test_system_control_target_optional_for_power(self):
        from sovereign_titan.tools.schemas import SystemControlParams
        for action in ["lock", "sleep", "shutdown", "restart_computer"]:
            p = SystemControlParams(action=action)
            assert p.target == ""

    def test_file_read_with_encoding(self):
        from sovereign_titan.tools.schemas import FileReadParams
        p = FileReadParams(path="/tmp/f.txt", encoding="latin-1")
        assert p.encoding == "latin-1"

    def test_file_write_with_mode(self):
        from sovereign_titan.tools.schemas import FileWriteParams
        p = FileWriteParams(path="/tmp/f.txt", content="data", mode="a")
        assert p.mode == "a"

    def test_file_write_rejects_bad_mode(self):
        from sovereign_titan.tools.schemas import FileWriteParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            FileWriteParams(path="/tmp/f.txt", content="data", mode="x")

    def test_file_delete_with_recursive(self):
        from sovereign_titan.tools.schemas import FileDeleteParams
        p = FileDeleteParams(path="/tmp/dir", recursive=True)
        assert p.recursive is True

    def test_screen_interact_drag_params(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        p = ScreenInteractParams(action="drag", x=100, y=200, x2=300, y2=400)
        assert p.x2 == 300
        assert p.y2 == 400

    def test_screen_interact_hotkey_uses_keys_not_key(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        from pydantic import ValidationError
        # 'keys' is valid
        p = ScreenInteractParams(action="hotkey", keys="ctrl+c")
        assert p.keys == "ctrl+c"
        # 'key' is rejected (old field name)
        with pytest.raises(ValidationError):
            ScreenInteractParams(action="hotkey", key="ctrl+c")

    def test_screen_interact_scroll_with_clicks(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        p = ScreenInteractParams(action="scroll", x=500, y=500, clicks=5)
        assert p.clicks == 5

    def test_screen_interact_wait_with_seconds(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        p = ScreenInteractParams(action="wait", seconds=3.5)
        assert p.seconds == 3.5

    def test_screen_interact_rejects_old_key_field(self):
        from sovereign_titan.tools.schemas import ScreenInteractParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ScreenInteractParams(action="hotkey", key="alt+tab")

    def test_browser_interact_with_all_params(self):
        from sovereign_titan.tools.schemas import BrowserInteractParams
        p = BrowserInteractParams(
            action="evaluate", script="document.title",
            key="Enter", timeout=5000,
        )
        assert p.script == "document.title"
        assert p.key == "Enter"
        assert p.timeout == 5000

    def test_audio_control_rejects_text_param(self):
        from sovereign_titan.tools.schemas import AudioControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            AudioControlParams(action="speak", text="hello")

    def test_audio_control_speak_uses_value(self):
        from sovereign_titan.tools.schemas import AudioControlParams
        p = AudioControlParams(action="speak", value="hello world")
        assert p.value == "hello world"

    def test_container_control_uses_target_and_command(self):
        from sovereign_titan.tools.schemas import ContainerControlParams
        p = ContainerControlParams(
            action="docker_exec", target="mycontainer", command="ls -la",
        )
        assert p.target == "mycontainer"
        assert p.command == "ls -la"

    def test_container_control_rejects_old_fields(self):
        from sovereign_titan.tools.schemas import ContainerControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ContainerControlParams(action="docker_start", container="mycontainer")
        with pytest.raises(ValidationError):
            ContainerControlParams(action="docker_run", image="nginx")

    def test_software_control_all_actions(self):
        from sovereign_titan.tools.schemas import SoftwareControlParams
        all_actions = ["search", "install", "uninstall", "list",
                       "upgrade", "upgrade_all", "show"]
        for action in all_actions:
            p = SoftwareControlParams(action=action)
            assert p.action == action

    def test_software_control_rejects_update(self):
        from sovereign_titan.tools.schemas import SoftwareControlParams
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            SoftwareControlParams(action="update")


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

    # --- New preflight tests ---

    def test_shell_blocked_command_preflight(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("shell", {"command": "rm -rf /"})
        assert result is not None
        assert "FATAL_ERROR" in result
        assert "Blocked" in result

    def test_shell_safe_command_passes(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("shell", {"command": "echo hello"})
        assert result is None

    def test_shell_empty_command(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("shell", {"command": ""})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_speak_no_value_preflight(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("audio_control", {"action": "speak", "value": ""})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_speak_with_value_passes(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("audio_control", {"action": "speak", "value": "hello"})
        assert result is None

    def test_window_focus_requires_title(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("window_control", {"action": "focus", "title": ""})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_window_list_no_title_needed(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("window_control", {"action": "list"})
        assert result is None

    def test_window_close_requires_title(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("window_control", {"action": "close"})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_start_program_empty_target(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("system_control", {"action": "start_program", "target": ""})
        assert result is not None
        assert "FATAL_ERROR" in result

    def test_start_program_nonempty_passes(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("system_control", {"action": "start_program", "target": "notepad"})
        assert result is None

    def test_kill_process_nonexistent_pid(self):
        from sovereign_titan.tools.preflight import run_preflight
        result = run_preflight("system_control", {"action": "kill_process", "target": "nonexistent_app_xyz_99999"})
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
        from sovereign_titan.tools.preflight import get_timeout, DEFAULT_TOOL_TIMEOUT
        assert get_timeout("code_execute") == 30
        # calculator has no explicit entry, so it falls back to the default
        assert get_timeout("calculator") == DEFAULT_TOOL_TIMEOUT

    def test_get_max_output(self):
        from sovereign_titan.tools.preflight import get_max_output
        assert get_max_output("code_execute") == 10000
        assert get_max_output("shell") == 10000
        assert get_max_output("calculator") is None

    # --- New resource bounds tests ---

    def test_shell_timeout_default_60(self):
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("shell") == 60

    def test_get_timeout_browser_interact(self):
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("browser_interact") == 30

    def test_get_timeout_system_control(self):
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("system_control") == 30

    def test_get_timeout_software_control(self):
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("software_control") == 300

    def test_get_timeout_screen_interact(self):
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("screen_interact") == 10

    def test_browser_interact_rate_limit(self):
        from sovereign_titan.tools.preflight import RESOURCE_BOUNDS
        assert RESOURCE_BOUNDS["browser_interact"]["rate_limit_per_minute"] == 30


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
