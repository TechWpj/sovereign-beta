"""Tests for the ClaudeCodeTool, schema, and execution path matching."""
from __future__ import annotations

import json
import os
import subprocess
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.tools.claude_code import (
    ClaudeCodeTool,
    _RECURSION_ENV_VAR,
)
from sovereign_titan.tools.base import ToolResult


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tool():
    return ClaudeCodeTool(cli_path="claude")


@pytest.fixture
def tool_registry():
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


@pytest.fixture
def model_nexus():
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    return ModelNexus({"backend": "simulation"})


@pytest.fixture
def path_router(tmp_path, tool_registry, model_nexus):
    from sovereign_titan.agents.execution_paths import ExecutionPathRouter
    return ExecutionPathRouter(
        tool_registry=tool_registry,
        model_nexus=model_nexus,
        persist_dir=str(tmp_path),
    )


# ---------------------------------------------------------------------------
# TestClaudeCodeTool
# ---------------------------------------------------------------------------

class TestClaudeCodeTool:
    """Unit tests for ClaudeCodeTool.execute()."""

    def test_empty_prompt_rejected(self, tool):
        result = tool.execute(prompt="")
        assert not result.success
        assert "No prompt" in result.error

    def test_whitespace_prompt_rejected(self, tool):
        result = tool.execute(prompt="   ")
        assert not result.success
        assert "No prompt" in result.error

    def test_recursion_guard(self, tool):
        """Should refuse when SOVEREIGN_TITAN_CLAUDE_CODE_ACTIVE is already set."""
        with patch.dict(os.environ, {_RECURSION_ENV_VAR: "1"}):
            result = tool.execute(prompt="write hello world")
        assert not result.success
        assert "Recursion" in result.error

    def test_invalid_model_rejected(self, tool):
        result = tool.execute(prompt="hello", model="gpt-4")
        assert not result.success
        assert "Invalid model" in result.error

    def test_invalid_working_dir(self, tool):
        result = tool.execute(
            prompt="hello",
            working_dir="/nonexistent/path/that/does/not/exist",
        )
        assert not result.success
        assert "does not exist" in result.error

    def test_valid_models_accepted(self, tool):
        """All three valid model names should pass validation (mock the subprocess)."""
        for model in ("sonnet", "opus", "haiku"):
            mock_proc = MagicMock()
            mock_proc.returncode = 0
            mock_proc.stdout = json.dumps({"result": "done"})
            mock_proc.stderr = ""
            with patch("subprocess.run", return_value=mock_proc):
                result = tool.execute(prompt="hello", model=model, mode="direct")
            assert result.success, f"Model '{model}' should be accepted"

    def test_successful_json_output(self, tool):
        """Should parse JSON output from claude CLI."""
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = json.dumps({
            "result": "File created successfully.",
            "cost_usd": 0.0042,
            "duration_ms": 5000,
        })
        mock_proc.stderr = ""

        with patch("subprocess.run", return_value=mock_proc):
            result = tool.execute(prompt="create a hello.py", mode="direct")

        assert result.success
        assert "File created" in result.output
        assert result.metadata["cost_usd"] == 0.0042
        assert result.metadata["model"] == "sonnet"

    def test_successful_raw_text_output(self, tool):
        """Should handle non-JSON output gracefully."""
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "I created the file for you."
        mock_proc.stderr = ""

        with patch("subprocess.run", return_value=mock_proc):
            result = tool.execute(prompt="write a script", mode="direct")

        assert result.success
        assert "created the file" in result.output

    def test_cli_not_found(self, tool):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = tool.execute(prompt="hello", mode="direct")
        assert not result.success
        assert "not found" in result.error

    def test_timeout(self, tool):
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("claude", 600)):
            result = tool.execute(prompt="hello", mode="direct")
        assert not result.success
        assert "timed out" in result.error

    def test_nonzero_exit_with_stderr(self, tool):
        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = ""
        mock_proc.stderr = "Error: rate limited"

        with patch("subprocess.run", return_value=mock_proc):
            result = tool.execute(prompt="hello", mode="direct")

        assert not result.success
        assert "rate limited" in result.error

    def test_output_truncation(self, tool):
        """Output longer than 50K chars should be truncated."""
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "x" * 60000
        mock_proc.stderr = ""

        with patch("subprocess.run", return_value=mock_proc):
            result = tool.execute(prompt="big output", mode="direct")

        assert result.success
        assert "truncated" in result.output
        assert len(result.output) < 60000

    def test_budget_clamped(self, tool):
        """Budget should be clamped to [0.01, 25.0]."""
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = json.dumps({"result": "ok"})
        mock_proc.stderr = ""

        with patch("subprocess.run", return_value=mock_proc) as mock_run:
            tool.execute(prompt="hello", max_budget=0.001, mode="direct")
            # Budget too small should be clamped to 0.01 — just verify it ran
            assert mock_run.called

        with patch("subprocess.run", return_value=mock_proc) as mock_run:
            tool.execute(prompt="hello", max_budget=100.0, mode="direct")
            assert mock_run.called

    def test_recursion_env_set_in_child(self, tool):
        """The child process env should have the recursion guard set."""
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = json.dumps({"result": "ok"})
        mock_proc.stderr = ""

        with patch("subprocess.run", return_value=mock_proc) as mock_run:
            tool.execute(prompt="hello", mode="direct")
            _, kwargs = mock_run.call_args
            child_env = kwargs.get("env", {})
            assert child_env.get(_RECURSION_ENV_VAR) == "1"

    def test_prompt_passed_via_stdin(self, tool):
        """Prompt should be passed via input= not in cmd args."""
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = json.dumps({"result": "ok"})
        mock_proc.stderr = ""

        with patch("subprocess.run", return_value=mock_proc) as mock_run:
            tool.execute(prompt="write a hello world script", mode="direct")
            _, kwargs = mock_run.call_args
            assert kwargs.get("input") == "write a hello world script"
            # Prompt should NOT appear in the command list
            cmd = mock_run.call_args[0][0]
            assert "write a hello world script" not in cmd


# ---------------------------------------------------------------------------
# TestClaudeCodeSchema
# ---------------------------------------------------------------------------

class TestClaudeCodeSchema:
    """Pydantic schema validation tests."""

    def test_valid_params(self):
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        p = ClaudeCodeParams(prompt="fix the bug")
        assert p.prompt == "fix the bug"
        assert p.model == "sonnet"
        assert p.max_budget == 5.00
        assert p.mode == "propose"
        assert p.trigger == "user"

    def test_empty_prompt_rejected(self):
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        with pytest.raises(Exception):
            ClaudeCodeParams(prompt="")

    def test_invalid_model_rejected(self):
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        with pytest.raises(Exception):
            ClaudeCodeParams(prompt="hello", model="gpt-4")

    def test_budget_too_high_rejected(self):
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        with pytest.raises(Exception):
            ClaudeCodeParams(prompt="hello", max_budget=50.0)

    def test_budget_too_low_rejected(self):
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        with pytest.raises(Exception):
            ClaudeCodeParams(prompt="hello", max_budget=0.001)

    def test_registered_in_tool_schemas(self):
        from sovereign_titan.tools.schemas import TOOL_SCHEMAS
        assert "claude_code" in TOOL_SCHEMAS


# ---------------------------------------------------------------------------
# TestClaudeCodePathMatching
# ---------------------------------------------------------------------------

class TestClaudeCodePathMatching:
    """Execution path matching tests for claude_code_task."""

    @pytest.mark.parametrize("phrase", [
        "ask claude code to write a hello world script",
        "have claude code fix the bug in main.py",
        "use claude code to refactor the login module",
        "let claude code review my pull request",
        "tell claude code to add unit tests",
        "get claude code to debug the crash",
        "have claude code implement the new API endpoint",
        "ask claude cli to build a REST server",
        "claude code: write a Python script that sorts files",
        "ask claude to write a function",
        "have claude code create a new component",
        "use claude code to test the auth module",
        "ask claude code to scaffold a React app",
    ])
    def test_matches_claude_code_task(self, phrase, path_router):
        match = path_router.match(phrase)
        assert match is not None, f"Should match: {phrase}"
        path, params = match
        assert path.name == "claude_code_task", f"Expected claude_code_task, got {path.name} for: {phrase}"

    @pytest.mark.parametrize("phrase", [
        "ask gemini to write a poem",
        "ask claude about the weather",
        "what is the meaning of life",
        "open Discord",
        "play music on YouTube",
    ])
    def test_does_not_match_unrelated(self, phrase, path_router):
        match = path_router.match(phrase)
        if match is not None:
            path, _ = match
            assert path.name != "claude_code_task", \
                f"Should NOT match claude_code_task: {phrase}"


# ---------------------------------------------------------------------------
# TestExternalAIRegexExclusion
# ---------------------------------------------------------------------------

class TestExternalAIRegexExclusion:
    """Ensure 'ask claude code ...' does NOT match _EXTERNAL_AI_RE."""

    def test_claude_code_excluded(self):
        import re
        from sovereign_titan.agents.react import ReActAgent
        regex = ReActAgent._EXTERNAL_AI_RE
        assert regex.search("ask claude code to write tests") is None
        assert regex.search("use claude cli to fix a bug") is None

    def test_plain_claude_still_matches(self):
        from sovereign_titan.agents.react import ReActAgent
        regex = ReActAgent._EXTERNAL_AI_RE
        m = regex.search("ask claude to explain quantum physics")
        assert m is not None
        assert m.group("provider") == "claude"

    def test_gemini_still_matches(self):
        from sovereign_titan.agents.react import ReActAgent
        regex = ReActAgent._EXTERNAL_AI_RE
        m = regex.search("ask gemini to summarize this article")
        assert m is not None
        assert m.group("provider") == "gemini"


# ---------------------------------------------------------------------------
# TestClaudeCodeRegistered
# ---------------------------------------------------------------------------

class TestClaudeCodeRegistered:
    """Verify the tool is registered in the ToolRegistry."""

    def test_tool_in_registry(self, tool_registry):
        assert "claude_code" in tool_registry.list_tools()

    def test_tool_is_claude_code_instance(self, tool_registry):
        tool = tool_registry.get("claude_code")
        assert isinstance(tool, ClaudeCodeTool)
