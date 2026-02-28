"""Claude Code CLI tool — delegate coding tasks to Claude Code (claude -p)."""
from __future__ import annotations

import json
import logging
import os
import subprocess
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult

logger = logging.getLogger("ClaudeCodeTool")

# Environment variable used as a recursion guard
_RECURSION_ENV_VAR = "SOVEREIGN_TITAN_CLAUDE_CODE_ACTIVE"

# Default CLI path (WinGet-installed location)
_DEFAULT_CLI_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", ""),
    "Microsoft", "WinGet", "Links", "claude.exe",
)

_VALID_MODELS = {"sonnet", "opus", "haiku"}

_BUDGET_MIN = 0.01
_BUDGET_MAX = 25.0

_TIMEOUT = 600  # 10 minutes
_MAX_OUTPUT_CHARS = 50_000


class ClaudeCodeTool(BaseTool):
    """Delegate coding tasks to the Claude Code CLI (claude -p).

    Runs ``claude -p`` as a subprocess, passing the prompt via stdin.
    Returns the JSON-formatted output from the CLI.
    """

    name = "claude_code"
    description = (
        "Delegate a coding task to Claude Code CLI. It can write, edit, "
        "debug, refactor, and test code autonomously. Provide a clear "
        "prompt describing what you want done. Optionally set working_dir "
        "to the project directory."
    )
    parameters: Dict[str, Any] = {
        "prompt": {
            "type": "string",
            "description": "Coding task description to send to Claude Code",
            "required": True,
        },
        "working_dir": {
            "type": "string",
            "description": "Working directory for the task (default: current dir)",
        },
        "model": {
            "type": "string",
            "enum": ["sonnet", "opus", "haiku"],
            "description": "Claude model to use (default: sonnet)",
        },
        "max_budget": {
            "type": "number",
            "description": "Max spend in USD for this task (default: 1.00, range 0.01–25.00)",
        },
        "allowed_tools": {
            "type": "string",
            "description": "Comma-separated list of allowed tools (optional)",
        },
    }

    def __init__(self, cli_path: str = ""):
        super().__init__()
        self.cli_path = cli_path or _DEFAULT_CLI_PATH

    def execute(
        self,
        prompt: str = "",
        working_dir: str = "",
        model: str = "sonnet",
        max_budget: float = 1.0,
        allowed_tools: str = "",
    ) -> ToolResult:
        # 1. Validate prompt
        if not prompt or not prompt.strip():
            return ToolResult(False, None, "No prompt provided for Claude Code.")

        # 2. Recursion guard
        if os.environ.get(_RECURSION_ENV_VAR):
            return ToolResult(
                False, None,
                "Recursion detected: Claude Code is already running in this "
                "process tree. Cannot nest Claude Code invocations.",
            )

        # 3. Validate model
        if model not in _VALID_MODELS:
            return ToolResult(
                False, None,
                f"Invalid model '{model}'. Choose from: {', '.join(sorted(_VALID_MODELS))}",
            )

        # 4. Validate and clamp budget
        max_budget = max(_BUDGET_MIN, min(_BUDGET_MAX, max_budget))

        # 5. Resolve working directory
        if working_dir:
            working_dir = os.path.expanduser(working_dir)
            if not os.path.isdir(working_dir):
                return ToolResult(
                    False, None,
                    f"Working directory does not exist: {working_dir}",
                )
        else:
            working_dir = os.getcwd()

        # 6. Resolve CLI path
        cli = self.cli_path
        if not os.path.isfile(cli):
            # Try bare "claude" on PATH
            cli = "claude"

        # 7. Build command
        cmd = [
            cli, "-p",
            "--output-format", "json",
            "--model", model,
            "--max-turns", "50",
        ]
        if allowed_tools:
            cmd.extend(["--allowedTools", allowed_tools])

        # 8. Prepare child environment with recursion guard
        child_env = os.environ.copy()
        child_env[_RECURSION_ENV_VAR] = "1"

        # 9. Execute
        logger.info(
            "Invoking Claude Code: model=%s budget=$%.2f cwd=%s",
            model, max_budget, working_dir,
        )
        try:
            proc = subprocess.run(
                cmd,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=_TIMEOUT,
                cwd=working_dir,
                env=child_env,
            )
        except FileNotFoundError:
            return ToolResult(
                False, None,
                "Claude Code CLI not found. Ensure 'claude' is installed and on PATH.",
            )
        except subprocess.TimeoutExpired:
            return ToolResult(
                False, None,
                f"Claude Code timed out after {_TIMEOUT}s.",
            )
        except Exception as exc:
            return ToolResult(False, None, f"Claude Code invocation failed: {exc}")

        # 10. Parse output
        raw_output = proc.stdout or ""
        stderr = proc.stderr or ""

        if proc.returncode != 0 and not raw_output:
            error_msg = stderr[:2000] if stderr else f"Exit code {proc.returncode}"
            return ToolResult(False, None, f"Claude Code failed: {error_msg}")

        # Try to parse JSON output
        result_text = ""
        cost_usd = 0.0
        duration_ms = 0
        try:
            data = json.loads(raw_output)
            result_text = data.get("result", raw_output)
            cost_usd = data.get("cost_usd", 0.0)
            duration_ms = data.get("duration_ms", 0)
        except (json.JSONDecodeError, TypeError):
            # Fall back to raw text output
            result_text = raw_output

        # Truncate if too long
        if len(result_text) > _MAX_OUTPUT_CHARS:
            result_text = result_text[:_MAX_OUTPUT_CHARS] + \
                f"\n... [truncated at {_MAX_OUTPUT_CHARS} chars]"

        return ToolResult(
            success=True,
            output=result_text,
            metadata={
                "provider": "claude_code_cli",
                "model": model,
                "cost_usd": cost_usd,
                "duration_ms": duration_ms,
                "working_dir": working_dir,
                "exit_code": proc.returncode,
            },
        )
