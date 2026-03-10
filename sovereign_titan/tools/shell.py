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
        "Can run programs (e.g. 'notepad.exe file.txt', 'Start-Process chrome'), "
        "manage files (mkdir, copy, move, rename, delete), run scripts, "
        "install packages, manage processes, and anything else the OS allows. "
        "IMPORTANT: Use notepad.exe (not bare notepad) to open files. "
        "GUI programs (notepad, chrome, etc.) are auto-launched in the background. "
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

    # Block commands that could brick the machine, damage the OS, or are clearly malicious
    HARD_BLOCKED = [
        # Disk destruction
        'format c:', 'format d:',
        'diskpart',
        'mkfs',
        'dd if=/dev/zero',
        'dd if=/dev/random',
        '> /dev/sda',
        # Recursive deletion of system paths
        'rm -rf /',
        'rm -rf /*',
        'del /f /s /q c:\\windows',
        'rd /s /q c:\\windows',
        'rd /s /q c:\\users',
        'rd /s /q c:\\program files',
        'remove-item -recurse -force c:\\windows',
        'remove-item -recurse -force c:\\users',
        'remove-item -recurse -force c:\\program',
        # Fork bombs
        ':(){:|:&};:',
        # Boot and system config
        'bcdedit',
        'bcdboot',
        'bootrec',
        'reagentc',
        # Registry destruction
        'reg delete hklm',
        'reg delete hkcr',
        'reg delete hkcc',
        'remove-itemproperty -path hklm:',
        'remove-item -path hklm:',
        # System file tampering
        'sfc /scannow',
        'dism /online',
        'dism.exe /online',
        # Security overrides
        'takeown /f c:\\windows',
        'takeown /f c:\\program',
        'icacls c:\\windows',
        'icacls c:\\program',
        'attrib -s -h -r c:\\',
        # Firewall and network destruction
        'netsh advfirewall reset',
        'netsh firewall reset',
        'netsh winsock reset',
        'netsh int ip reset',
        # Data wiping
        'cipher /w:c',
        'cipher /w:d',
        # Dangerous admin tools
        'wmic os delete',
        'wmic process delete',
        'wmic useraccount delete',
        'net user administrator',
        'net localgroup administrators',
        # PowerShell equivalents
        'set-executionpolicy unrestricted',
        'disable-windowsoptionalfeature',
        'uninstall-windowsfeature',
        'clear-disk',
        'initialize-disk',
        'remove-partition',
        'format-volume',
    ]

    # Commands that start interactive REPL sessions and would hang
    INTERACTIVE_COMMANDS = {
        'powershell', 'pwsh', 'cmd', 'cmd.exe', 'bash', 'sh', 'zsh',
        'python', 'python3', 'node', 'irb', 'ruby', 'lua',
        'nslookup', 'ftp', 'telnet', 'wsl',
    }

    # GUI programs that block subprocess.run() — auto-wrap with Start-Process
    GUI_PROGRAMS = {
        'notepad', 'notepad.exe', 'wordpad', 'wordpad.exe',
        'mspaint', 'mspaint.exe', 'paint', 'calc', 'calc.exe',
        'explorer', 'explorer.exe',
        'chrome', 'chrome.exe', 'msedge', 'msedge.exe',
        'firefox', 'firefox.exe', 'brave', 'brave.exe',
        'code', 'code.exe', 'devenv', 'devenv.exe',
        'winword', 'winword.exe', 'excel', 'excel.exe',
        'powerpnt', 'powerpnt.exe', 'outlook', 'outlook.exe',
        'msteams', 'msteams.exe', 'slack', 'slack.exe',
        'spotify', 'spotify.exe', 'discord', 'discord.exe',
        'vlc', 'vlc.exe', 'wmplayer', 'wmplayer.exe',
    }

    def _wrap_gui_command(self, command: str) -> str:
        """
        If the command starts with a GUI program, wrap it with Start-Process
        so it launches in the background and doesn't block subprocess.run().
        """
        parts = command.strip().split(None, 1)
        if not parts:
            return command

        prog = parts[0].lower().strip("'\"")
        # Also check without path prefix (e.g. "C:\Windows\notepad.exe" -> "notepad.exe")
        prog_base = prog.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]

        if prog_base in self.GUI_PROGRAMS or prog in self.GUI_PROGRAMS:
            if len(parts) > 1:
                args = parts[1]
                # Quote ArgumentList properly so spaces don't break it
                return f'Start-Process -FilePath "{parts[0]}" -ArgumentList "{args}"'
            else:
                return f'Start-Process -FilePath "{parts[0]}"'

        # Also detect Start-Process already used — leave as-is
        return command

    @staticmethod
    def _unwrap_json_command(command: str) -> str:
        """If the model nested JSON inside the command string, extract the
        actual command.  E.g. '{"command": "start chrome"}' → 'start chrome'

        Falls back to regex extraction when the inner JSON is truncated
        (happens when -WindowStyle spam makes the string too long).
        """
        stripped = command.strip()
        if not stripped.startswith("{"):
            return command
        try:
            import json
            inner = json.loads(stripped)
            if isinstance(inner, dict):
                return str(
                    inner.get("command",
                    inner.get("target",
                    inner.get("program", command)))
                )
        except (ValueError, TypeError):
            # JSON truncated — extract value with regex
            import re
            for key in ("command", "target", "program"):
                m = re.search(rf'"{key}"\s*:\s*"((?:[^"\\]|\\.)+)', stripped)
                if m:
                    extracted = m.group(1)
                    extracted = extracted.replace('\\"', '"').replace('\\\\', '\\')
                    return extracted.strip()
        return command

    @staticmethod
    def _trim_bloated_flags(command: str, max_len: int = 2000) -> str:
        """Strip excessively long flag lists and repeated PowerShell params.

        The model spams -WindowStyle 'normal' hundreds of times and sometimes
        dumps hundreds of Chrome flags.  Both cause truncation and parser errors.
        """
        import re
        # Chrome flags
        command = re.sub(r'\s+--disable-features=[^\s]*', '', command)
        command = re.sub(r'\s+--enable-features=[^\s]*', '', command)
        # PowerShell flag spam
        command = re.sub(r"\s+-WindowStyle\s+'?[^'\s]*'?", '', command, flags=re.IGNORECASE)
        command = re.sub(r"\s+-ProcessName\s+'?[^'\s]*'?", '', command, flags=re.IGNORECASE)
        command = re.sub(r"\s+-NoNewCommand\b", '', command, flags=re.IGNORECASE)
        command = re.sub(r"\s+-Verb\s+'?[^'\s]*'?", '', command, flags=re.IGNORECASE)
        if len(command) > max_len:
            command = command[:max_len]
        return command

    def execute(self, command: str, timeout: int = 60) -> ToolResult:
        if not command or not command.strip():
            return ToolResult(False, None, "Empty command")

        # Unwrap JSON-in-JSON nesting (model wraps command in extra JSON layer)
        command = self._unwrap_json_command(command)

        # Trim absurdly long flag lists that break quote parsing
        command = self._trim_bloated_flags(command)

        # Only block truly destructive system-level commands.
        # Uses word-boundary prefix matching to avoid both false-positives
        # (blocking "format-table" because it contains "format") and
        # false-negatives (obfuscated commands).
        cmd_lower = command.lower().strip()
        # Also check with common obfuscation removed
        cmd_deobf = cmd_lower.replace("^", "").replace("`", "")
        for blocked in self.HARD_BLOCKED:
            for candidate in (cmd_lower, cmd_deobf):
                # Check if the blocked command appears at the start or after a
                # pipe/semicolon/ampersand (i.e. as a command, not an argument)
                if candidate.startswith(blocked) or \
                   any(candidate.startswith(pre + blocked)
                       for pre in ("; ", "& ", "| ", ";", "&", "|")):
                    return ToolResult(
                        False, None,
                        f"Blocked: '{blocked}' is a destructive system command",
                    )
                # Also check after pipe/semicolon anywhere in the command
                import re as _re
                if _re.search(r'(?:^|[;&|]\s*)' + _re.escape(blocked), candidate):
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

        # Auto-wrap GUI programs with Start-Process so they don't block
        if IS_WINDOWS:
            command = self._wrap_gui_command(command)

        try:
            if IS_WINDOWS:
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                    capture_output=True,
                    text=False,
                    timeout=timeout,
                    cwd=str(Path.home()),
                )
            else:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=False,
                    timeout=timeout,
                    cwd=str(Path.home()),
                )

            # Decode raw bytes as UTF-8 with replacement to prevent
            # charmap codec crashes on non-ASCII output (e.g. cp1252 on Windows)
            output = result.stdout.decode('utf-8', errors='replace')
            stderr = result.stderr.decode('utf-8', errors='replace')
            if stderr:
                output += f"\n[stderr]: {stderr}"

            if len(output) > 10000:
                output = output[:10000] + "\n\n[Output truncated...]"

            return ToolResult(
                result.returncode == 0,
                output if output else "(no output)",
                error=stderr if result.returncode != 0 else None,
                metadata={"command": command, "returncode": result.returncode},
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, None, f"Command timed out after {timeout}s")
        except FileNotFoundError:
            return ToolResult(False, None, f"Command not found")
        except Exception as e:
            return ToolResult(False, None, f"Shell error: {e}")
