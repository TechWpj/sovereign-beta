from __future__ import annotations

import shlex
import subprocess
from pathlib import Path
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult


class ShellTool(BaseTool):
    """Execute shell commands (with restrictions)."""

    name = "shell"
    description = "Execute shell commands. Limited to safe, read-only operations like ls, cat, grep, find, wc, head, tail, etc."
    parameters = {
        "command": {"type": "string", "description": "Shell command to execute", "required": True},
        "timeout": {"type": "integer", "description": "Timeout in seconds (default 30)", "required": False}
    }

    # Allowed commands — read-only utilities only
    ALLOWED_COMMANDS = {
        'ls', 'dir', 'cat', 'head', 'tail', 'grep', 'find', 'wc', 'sort', 'uniq',
        'echo', 'pwd', 'date', 'whoami', 'which', 'where', 'file', 'stat',
        'diff', 'md5sum', 'sha256sum', 'base64', 'tr', 'cut',
        'ps', 'df', 'du', 'free', 'uname', 'type',
        'ping', 'host', 'dig', 'nslookup',
    }

    # Characters that enable shell injection
    BLOCKED_CHARS = set(';|&`$><')

    def execute(self, command: str, timeout: int = 30) -> ToolResult:
        # Block shell metacharacters
        for ch in self.BLOCKED_CHARS:
            if ch in command:
                return ToolResult(False, None, f"Shell metacharacter '{ch}' not allowed")

        # Parse with shlex to get argv (also rejects unclosed quotes etc.)
        try:
            parts = shlex.split(command)
        except ValueError as e:
            return ToolResult(False, None, f"Invalid command syntax: {e}")

        if not parts:
            return ToolResult(False, None, "Empty command")

        base_cmd = parts[0].split('/')[-1].split('\\')[-1]  # Handle full paths

        if base_cmd not in self.ALLOWED_COMMANDS:
            return ToolResult(
                False, None,
                f"Command '{base_cmd}' not allowed. Allowed: {', '.join(sorted(self.ALLOWED_COMMANDS))}",
            )

        # Block dangerous flag patterns
        dangerous_patterns = ['rm -rf', 'mkfs', 'dd if=', '> /dev', 'chmod 777']
        for pattern in dangerous_patterns:
            if pattern in command:
                return ToolResult(False, None, f"Dangerous pattern detected: {pattern}")

        try:
            result = subprocess.run(
                parts,
                shell=False,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(Path.cwd()),
            )

            output = result.stdout
            if result.stderr:
                output += f"\n[stderr]: {result.stderr}"

            # Truncate long output
            if len(output) > 10000:
                output = output[:10000] + "\n\n[Output truncated...]"

            return ToolResult(
                result.returncode == 0,
                output if output else "(no output)",
                error=result.stderr if result.returncode != 0 else None,
                metadata={"command": command, "returncode": result.returncode},
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, None, f"Command timed out after {timeout}s")
        except FileNotFoundError:
            return ToolResult(False, None, f"Command not found: {base_cmd}")
        except Exception as e:
            return ToolResult(False, None, f"Shell error: {e}")
