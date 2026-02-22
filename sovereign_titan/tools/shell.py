from __future__ import annotations

import platform
import subprocess
from pathlib import Path
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult

IS_WINDOWS = platform.system() == "Windows"


class ShellTool(BaseTool):
    """Execute shell commands — full access."""

    name = "shell"
    description = (
        "Execute any shell command. On Windows commands run via PowerShell. "
        "Can run programs (e.g. 'notepad file.txt', 'Start-Process chrome'), "
        "manage files (mkdir, copy, move, rename, delete), run scripts, "
        "install packages, manage processes, and anything else the OS allows. "
        "Put the full command including paths in the 'command' parameter."
    )
    parameters = {
        "command": {
            "type": "string",
            "description": (
                "Full shell command to execute "
                "(e.g. 'Get-ChildItem ~/Desktop', 'Start-Process notepad', "
                "'python script.py', 'npm install')"
            ),
            "required": True,
        },
        "timeout": {
            "type": "integer",
            "description": "Timeout in seconds (default 60)",
            "required": False,
        },
    }

    # Only block commands that could brick the machine or are clearly malicious
    HARD_BLOCKED = [
        'format c:', 'format d:',
        'diskpart',
        ':(){:|:&};:',           # fork bomb
        'mkfs',
        'dd if=/dev/zero',
        'dd if=/dev/random',
        '> /dev/sda',
        'rm -rf /',
        'rm -rf /*',
        'del /f /s /q c:\\windows',
        'rd /s /q c:\\windows',
        'remove-item -recurse -force c:\\windows',
        'bcdedit',
        'cipher /w:c',
    ]

    # Commands that start interactive REPL sessions and would hang
    INTERACTIVE_COMMANDS = {
        'powershell', 'pwsh', 'cmd', 'cmd.exe', 'bash', 'sh', 'zsh',
        'python', 'python3', 'node', 'irb', 'ruby', 'lua',
        'nslookup', 'ftp', 'telnet', 'wsl',
    }

    def execute(self, command: str, timeout: int = 60) -> ToolResult:
        if not command or not command.strip():
            return ToolResult(False, None, "Empty command")

        # Only block truly destructive system-level commands
        cmd_lower = command.lower().strip()
        for blocked in self.HARD_BLOCKED:
            if blocked in cmd_lower:
                return ToolResult(
                    False, None,
                    f"Blocked: '{blocked}' is a destructive system command",
                )

        # Block bare interactive commands that would hang
        # e.g. "powershell" alone, but allow "powershell -Command ..."
        first_token = cmd_lower.split()[0] if cmd_lower.split() else ""
        # Strip .exe suffix for matching
        first_token_base = first_token.replace('.exe', '')
        if first_token_base in self.INTERACTIVE_COMMANDS and len(cmd_lower.split()) == 1:
            return ToolResult(
                False, None,
                f"Cannot run '{command}' without arguments (it starts an interactive session that would hang). "
                f"Add a command to execute, e.g.: '{first_token} -c \"your command\"' or "
                f"'{first_token} script.py'",
            )

        try:
            if IS_WINDOWS:
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=str(Path.home()),
                )
            else:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=str(Path.home()),
                )

            output = result.stdout
            if result.stderr:
                output += f"\n[stderr]: {result.stderr}"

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
            return ToolResult(False, None, f"Command not found")
        except Exception as e:
            return ToolResult(False, None, f"Shell error: {e}")
