"""System control tool — interact with processes, services, display, network, bluetooth, printers, firewall."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class SystemControlTool(BaseTool):
    """Control system hardware and services: manage processes, services, display, network, Bluetooth, printers, firewall, and power."""

    name = "system_control"

    # Critical Windows processes that must NEVER be killed — doing so causes BSOD or system hang
    CRITICAL_PROCESSES = {
        "csrss", "csrss.exe",
        "wininit", "wininit.exe",
        "winlogon", "winlogon.exe",
        "smss", "smss.exe",
        "services", "services.exe",
        "lsass", "lsass.exe",
        "lsaiso", "lsaiso.exe",
        "svchost", "svchost.exe",
        "system",
        "system idle process",
        "dwm", "dwm.exe",
        "ntoskrnl", "ntoskrnl.exe",
        "wudfhost", "wudfhost.exe",
        "memory compression",
        "registry",
        "secure system",
    }

    # Important processes — warn but allow (explorer can be restarted safely)
    PROTECTED_PROCESSES = {
        "explorer", "explorer.exe",
        "taskmgr", "taskmgr.exe",
        "searchui", "searchui.exe",
        "shellexperiencehost", "shellexperiencehost.exe",
        "startmenuexperiencehost", "startmenuexperiencehost.exe",
        "runtimebroker", "runtimebroker.exe",
        "sihost", "sihost.exe",
        "fontdrvhost", "fontdrvhost.exe",
        "ctfmon", "ctfmon.exe",
    }

    # Programs that should NEVER be launched by the AI
    BLOCKED_PROGRAMS = {
        "diskpart", "diskpart.exe",
        "format", "format.exe", "format.com",
        "bcdedit", "bcdedit.exe",
        "cipher", "cipher.exe",
        "sfc", "sfc.exe",
        "dism", "dism.exe",
        "reagentc", "reagentc.exe",
        "bootrec", "bootrec.exe",
        "bcdboot", "bcdboot.exe",
        "wbadmin", "wbadmin.exe",
    }

    # Critical Windows services that must not be stopped
    CRITICAL_SERVICES = {
        "rpcss",              # Remote Procedure Call
        "dcomlaunch",         # DCOM Server Process Launcher
        "lsm",               # Local Session Manager
        "samss",              # Security Accounts Manager
        "eventlog",           # Windows Event Log
        "plugplay",           # Plug and Play
        "windefend",          # Windows Defender
        "mpssvc",             # Windows Firewall
        "bfe",                # Base Filtering Engine
        "power",              # Power service
        "cryptsvc",           # Cryptographic Services
        "wuauserv",           # Windows Update
        "bits",               # Background Intelligent Transfer
        "trustedinstaller",   # Windows Modules Installer
        "schedule",           # Task Scheduler
        "profiling",          # Windows Profiling
        "w32time",            # Windows Time
    }
    description = (
        "Control system hardware and services: kill/start processes, list running processes, "
        "start/stop/restart/list Windows services, change display resolution, "
        "connect/disconnect WiFi, connect/disconnect Bluetooth devices, "
        "print files, manage firewall rules, "
        "and control power (lock, sleep, shutdown, restart)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action to perform. One of: "
                "'kill_process' (target=process name or PID), "
                "'start_program' (target=program name or path, optional arguments in params), "
                "'start_service'/'stop_service'/'restart_service' (target=service name), "
                "'set_resolution' (target=WIDTHxHEIGHT like '1920x1080'), "
                "'connect_wifi' (target=SSID, params={\"password\":\"...\"}), "
                "'disconnect_wifi' (target=adapter name), "
                "'enable_adapter'/'disable_adapter' (target=adapter name), "
                "'connect_bluetooth'/'disconnect_bluetooth' (target=device name), "
                "'print_file' (target=file path), "
                "'add_firewall_rule'/'remove_firewall_rule' (target=rule name, params={\"direction\":\"Inbound\",\"action\":\"Allow\",\"port\":\"8080\",\"protocol\":\"TCP\"}), "
                "'list_processes' (target=optional filter name, shows top 30 by memory), "
                "'list_services' (target=optional filter name, shows services and status), "
                "'lock'/'sleep'/'shutdown'/'restart_computer' (no target needed)"
            ),
            "required": True,
        },
        "target": {
            "type": "string",
            "description": (
                "Target of the action. For start_program: the program name (e.g. 'chrome', 'notepad') "
                "optionally followed by arguments (e.g. 'chrome https://google.com'). "
                "For kill_process: process name or PID. For services: service name. "
                "Not needed for power actions (lock, sleep, shutdown, restart_computer)."
            ),
            "required": False,
        },
        "params": {
            "type": "string",
            "description": (
                "Optional extra parameters as JSON string. "
                "For start_program: '{\"arguments\": \"--incognito https://google.com\"}'. "
                "For connect_wifi: '{\"password\": \"...\"}'. "
                "For firewall: '{\"direction\":\"Inbound\",\"action\":\"Allow\",\"port\":\"8080\",\"protocol\":\"TCP\"}'"
            ),
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("SystemControl")
        self._app_discovery = None

    def set_app_discovery(self, discovery) -> None:
        """Late-bind the AppDiscovery service (called from entry.py)."""
        self._app_discovery = discovery

    @staticmethod
    def _escape_ps(value: str) -> str:
        """Escape a string for safe use inside PowerShell double-quoted strings.

        Neutralises backtick (`) command substitution, dollar-sign ($)
        variable expansion, double-quote (") string termination,
        and semicolons (;) that could chain additional commands.
        """
        # Escape backticks first, then dollars, then double-quotes.
        value = value.replace("`", "``").replace("$", "`$").replace('"', '`"')
        # Semicolons can chain commands in PowerShell — escape them
        value = value.replace(";", "`;")
        return value

    def _ps(self, command: str, timeout: int = 15) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=timeout,
        )

    def _parse_params(self, params: str) -> Dict[str, Any]:
        if not params:
            return {}
        try:
            return json.loads(params)
        except (json.JSONDecodeError, TypeError):
            return {}

    def execute(self, action: str, target: str = "", params: str = "") -> ToolResult:
        action = action.strip()

        # Fix double-JSON wrapping: model sometimes passes the full JSON dict as
        # the action string, e.g. action='{"action": "start_program", "target": "..."}'
        if action.startswith("{"):
            try:
                inner = json.loads(action)
                if isinstance(inner, dict) and "action" in inner:
                    action = str(inner["action"]).strip()
                    target = target or str(inner.get("target", "")).strip()
                    params = params or str(inner.get("params", "")).strip()
            except (json.JSONDecodeError, TypeError):
                # JSON truncated (flag spam made it too long) — regex extraction
                action_m = re.search(r'"action"\s*:\s*"([^"]+)"', action)
                if action_m:
                    target_m = re.search(
                        r'"target"\s*:\s*"((?:[^"\\]|\\.)+)', action,
                    )
                    if target_m and not target:
                        extracted = target_m.group(1)
                        extracted = extracted.replace('\\"', '"').replace('\\\\', '\\')
                        target = extracted.strip()
                    action = action_m.group(1).strip()

        action = action.lower().strip()

        # Normalize common model-generated aliases
        _ACTION_ALIASES = {
            "start_process": "start_program",
            "launch": "start_program",
            "launch_program": "start_program",
            "open": "start_program",
            "open_program": "start_program",
            "run": "start_program",
            "run_program": "start_program",
            "stop_process": "kill_process",
            "end_process": "kill_process",
            "terminate": "kill_process",
            "kill": "kill_process",
            "reboot": "restart_computer",
            "hibernate": "sleep",
            "processes": "list_processes",
            "get_processes": "list_processes",
            "services": "list_services",
            "get_services": "list_services",
        }
        action = _ACTION_ALIASES.get(action, action)

        extra = self._parse_params(params)

        try:
            dispatch = {
                "kill_process": self._kill_process,
                "start_program": self._start_program,
                "list_processes": self._list_processes,
                "list_services": self._list_services,
                "start_service": self._start_service,
                "stop_service": self._stop_service,
                "restart_service": self._restart_service,
                "set_resolution": self._set_resolution,
                "connect_wifi": self._connect_wifi,
                "disconnect_wifi": self._disconnect_wifi,
                "enable_adapter": self._enable_adapter,
                "disable_adapter": self._disable_adapter,
                "connect_bluetooth": self._connect_bluetooth,
                "disconnect_bluetooth": self._disconnect_bluetooth,
                "print_file": self._print_file,
                "add_firewall_rule": self._add_firewall_rule,
                "remove_firewall_rule": self._remove_firewall_rule,
                "lock": lambda t, e: self._power_action("lock"),
                "sleep": lambda t, e: self._power_action("sleep"),
                "shutdown": lambda t, e: self._power_action("shutdown"),
                "restart_computer": lambda t, e: self._power_action("restart"),
            }

            handler = dispatch.get(action)
            if handler:
                return handler(target, extra)

            return ToolResult(
                False, None,
                f"Unknown action: {action}. Available: {', '.join(dispatch.keys())}"
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, None, f"Action '{action}' timed out")
        except Exception as exc:
            return ToolResult(False, None, f"System control error: {exc}")

    # -- Processes --

    def _kill_process(self, target: str, extra: Dict) -> ToolResult:
        if not target:
            return ToolResult(False, None, "No process name or PID provided")

        target_lower = target.lower().strip()

        # Block critical system processes — killing these causes BSOD or system hang
        if target_lower in self.CRITICAL_PROCESSES:
            return ToolResult(
                False, None,
                f"BLOCKED: '{target}' is a critical Windows system process. "
                f"Killing it would cause a system crash or BSOD."
            )

        # Warn about protected processes (allow but log warning)
        if target_lower in self.PROTECTED_PROCESSES:
            self.logger.warning("Killing protected process: %s", target)

        # Try as PID first
        try:
            pid = int(target)
            # Check if PID belongs to a critical process
            check = self._ps(f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).ProcessName")
            proc_name = (check.stdout or "").strip().lower()
            if proc_name in self.CRITICAL_PROCESSES or f"{proc_name}.exe" in self.CRITICAL_PROCESSES:
                return ToolResult(
                    False, None,
                    f"BLOCKED: PID {pid} is '{proc_name}', a critical system process."
                )
            r = self._ps(f"Stop-Process -Id {pid} -Force -ErrorAction Stop")
            if r.returncode == 0:
                return ToolResult(True, f"Killed process with PID {pid}")
            return ToolResult(False, None, f"Failed to kill PID {pid}: {r.stderr[:200]}")
        except ValueError:
            pass

        # By name
        r = self._ps(f'Stop-Process -Name "{self._escape_ps(target)}" -Force -ErrorAction Stop')
        if r.returncode == 0 or "Cannot find" not in r.stderr:
            return ToolResult(True, f"Killed process: {target}")
        return ToolResult(False, None, f"Failed to kill '{target}': {r.stderr[:200]}")

    def _list_processes(self, target: str, extra: Dict) -> ToolResult:
        """List running processes, sorted by memory usage (top 30)."""
        cmd = (
            "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 30 "
            "| Format-Table -AutoSize Name, Id, "
            "@{N='Memory(MB)';E={[math]::Round($_.WorkingSet64/1MB,1)}}"
        )
        if target:
            safe = self._escape_ps(target)
            cmd = (
                f"Get-Process | Where-Object {{ $_.ProcessName -match '{safe}' }} "
                "| Sort-Object WorkingSet64 -Descending | Select-Object -First 30 "
                "| Format-Table -AutoSize Name, Id, "
                "@{N='Memory(MB)';E={[math]::Round($_.WorkingSet64/1MB,1)}}"
            )
        r = self._ps(cmd, timeout=10)
        output = (r.stdout or "").strip()
        if not output:
            if target:
                return ToolResult(True, f"No processes found matching '{target}'")
            return ToolResult(False, None, f"Failed to list processes: {r.stderr[:200]}")
        return ToolResult(True, f"Running processes:\n{output}")

    def _list_services(self, target: str, extra: Dict) -> ToolResult:
        """List Windows services with status."""
        cmd = (
            "Get-Service | Select-Object -First 50 "
            "| Format-Table -AutoSize Name, DisplayName, Status"
        )
        if target:
            safe = self._escape_ps(target)
            cmd = (
                f"Get-Service | Where-Object {{ $_.Name -match '{safe}' -or $_.DisplayName -match '{safe}' }} "
                "| Select-Object -First 50 "
                "| Format-Table -AutoSize Name, DisplayName, Status"
            )
        r = self._ps(cmd, timeout=10)
        output = (r.stdout or "").strip()
        if not output:
            if target:
                return ToolResult(True, f"No services found matching '{target}'")
            return ToolResult(False, None, f"Failed to list services: {r.stderr[:200]}")
        return ToolResult(True, f"Windows services:\n{output}")

    # Known browser names → possible install paths on Windows
    _BROWSER_PATHS: Dict[str, list] = {
        "chrome": [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        ],
        "msedge": [
            os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        ],
        "firefox": [
            os.path.expandvars(r"%ProgramFiles%\Mozilla Firefox\firefox.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe"),
        ],
        "brave": [
            os.path.expandvars(r"%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.expandvars(r"%LocalAppData%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        ],
    }

    _URL_RE = re.compile(r'https?://\S+', re.IGNORECASE)

    def _resolve_program(self, name: str) -> str:
        """Resolve a short program name to its full path if needed.

        Resolution order:
        0. shell: URI passthrough (already resolved)
        1. KNOWN_APPS config (instant, no I/O)
        2. Browser path table (known install locations)
        3. Already a full path? return as-is
        4. AppDiscovery (dynamic, fuzzy matching)
        5. _find_program() (walks Program Files, slower)
        """
        # 0. shell: URIs are already resolved — pass through immediately
        if name.startswith("shell:"):
            return name

        from sovereign_titan.config import KNOWN_APPS

        name_lower = name.lower().strip('"\'').removesuffix(".exe")

        # 1. Check KNOWN_APPS aliases first (fastest — no disk I/O)
        # Try exact, then with underscores→spaces, then spaces→underscores
        known_path = (
            KNOWN_APPS.get(name_lower)
            or KNOWN_APPS.get(name_lower.replace("_", " "))
            or KNOWN_APPS.get(name_lower.replace(" ", "_"))
        )
        if known_path and os.path.isfile(known_path):
            self.logger.info("Resolved '%s' via KNOWN_APPS to '%s'", name, known_path)
            return known_path

        # 2. Browser path table
        candidates = self._BROWSER_PATHS.get(name_lower, [])
        for path in candidates:
            if os.path.isfile(path):
                return path

        # 3. If it already looks like a full path, return as-is
        if os.path.isfile(name) or "\\" in name or "/" in name:
            return name

        # 4. AppDiscovery (dynamic, supports fuzzy matching + UWP shell: URIs)
        if self._app_discovery:
            discovered = self._app_discovery.resolve(name_lower)
            if discovered:
                # UWP apps return shell:AppsFolder\... URIs (not file paths)
                if discovered.startswith("shell:"):
                    self.logger.info("Resolved '%s' via AppDiscovery to UWP URI '%s'", name, discovered)
                    return discovered
                if os.path.isfile(discovered):
                    self.logger.info("Resolved '%s' via AppDiscovery to '%s'", name, discovered)
                    return discovered

        # 5. Search Program Files for the .exe
        found = self._find_program(name_lower)
        if found:
            self.logger.info("Resolved '%s' to '%s'", name, found)
            return found

        # Nothing resolved — return None so caller can produce a helpful error
        self.logger.warning("Could not resolve program: '%s'", name)
        return None

    def _find_program(self, name: str) -> Optional[str]:
        """Search common install locations for a program .exe."""
        name = name.lower().strip().removesuffix(".exe")
        search_dirs = [
            os.path.expandvars(r"%ProgramFiles%"),
            os.path.expandvars(r"%ProgramFiles(x86)%"),
            os.path.expandvars(r"%LocalAppData%"),
        ]
        for base in search_dirs:
            if not os.path.isdir(base):
                continue
            try:
                for root, dirs, files in os.walk(base):
                    depth = root.replace(base, "").count(os.sep)
                    if depth > 3:
                        dirs.clear()
                        continue
                    for f in files:
                        if f.lower().endswith(".exe"):
                            f_bare = f.lower().removesuffix(".exe")
                            # Exact: filename matches query
                            if f_bare == name or f_bare == name.replace(" ", ""):
                                return os.path.join(root, f)
                            # Multi-word: check words against filename + parent
                            # dir only (NOT full path — avoids "Program Files"
                            # false positives)
                            words = name.split()
                            if len(words) > 1:
                                parent = os.path.basename(root).lower()
                                check_str = f"{parent} {f_bare}"
                                if all(w in check_str for w in words):
                                    return os.path.join(root, f)
            except PermissionError:
                continue
        return None

    @staticmethod
    def _strip_bloated_flags(text: str) -> str:
        """Remove excessively long flag lists and repeated PowerShell params.

        The model spams -WindowStyle 'normal' hundreds of times and sometimes
        dumps hundreds of Chrome flags.  Both cause truncation and parser errors.
        """
        # Chrome flags
        text = re.sub(r'\s+--disable-features=[^\s]*', '', text)
        text = re.sub(r'\s+--enable-features=[^\s]*', '', text)
        # PowerShell flag spam
        text = re.sub(r"\s+-WindowStyle\s+'?[^'\s]*'?", '', text, flags=re.IGNORECASE)
        text = re.sub(r"\s+-ProcessName\s+'?[^'\s]*'?", '', text, flags=re.IGNORECASE)
        text = re.sub(r"\s+-NoNewCommand\b", '', text, flags=re.IGNORECASE)
        text = re.sub(r"\s+-Verb\s+'?[^'\s]*'?", '', text, flags=re.IGNORECASE)
        return text

    # Characters/patterns that should never appear in a program target
    # (indicates command injection attempt)
    _INJECTION_PATTERNS = re.compile(
        r'[;&|]{2}|'           # ;; && || (command chaining)
        r'\$\([^)]*\)|'        # $(command substitution)
        r'`[^`]+`|'            # `backtick execution`
        r'>\s*/dev/|'          # redirect to /dev/
        r'>\s*[A-Z]:\\',       # redirect to Windows drive
        re.IGNORECASE,
    )

    def _start_program(self, target: str, extra: Dict) -> ToolResult:
        if not target:
            return ToolResult(False, None, "No program path provided")

        # Reject targets with obvious command injection patterns
        if self._INJECTION_PATTERNS.search(target):
            return ToolResult(
                False, None,
                f"BLOCKED: target contains suspicious command injection patterns: {target[:100]}"
            )

        # Unwrap JSON-in-JSON: target might be '{"command":"chrome", ...}'
        stripped = target.strip()
        if stripped.startswith("{"):
            try:
                inner = json.loads(stripped)
                if isinstance(inner, dict):
                    target = str(inner.get("target",
                                 inner.get("command",
                                 inner.get("program", target))))
                    if "arguments" in inner and not extra.get("arguments"):
                        extra = dict(extra)
                        extra["arguments"] = inner["arguments"]
            except (json.JSONDecodeError, TypeError):
                # JSON truncated — extract with regex
                for key in ("target", "command", "program"):
                    m = re.search(rf'"{key}"\s*:\s*"((?:[^"\\]|\\.)+)', stripped)
                    if m:
                        target = m.group(1).replace('\\"', '"').replace('\\\\', '\\').strip()
                        break

        # Strip wrapping quotes from the whole target
        target = target.strip().strip('"\'')

        # Strip bloated flag lists before anything else
        target = self._strip_bloated_flags(target)

        # Extract the base program name for safety checks
        target_base = target.split()[0]  # first token (program name)
        target_base = target_base.rsplit("\\", 1)[-1].rsplit("/", 1)[-1].lower().strip('"\'')

        # Block dangerous system tools
        if target_base.removesuffix(".exe") in {b.removesuffix(".exe") for b in self.BLOCKED_PROGRAMS}:
            return ToolResult(
                False, None,
                f"BLOCKED: '{target_base}' is a dangerous system tool that could damage the OS. "
                f"This program cannot be launched."
            )

        # --- Split target into program + arguments ---
        # The model often passes "chrome https://youtube.com/watch?v=abc" as a single
        # target string. Start-Process needs them separated.
        args = extra.get("arguments", "")

        # shell: URIs are pre-resolved — skip splitting entirely so spaces
        # in paths like "shell:AppsFolder\{GUID}\path with spaces\app.exe"
        # don't get mangled.
        if target.startswith("shell:"):
            program = target
        elif not args:
            # Check if target contains a URL after the program name
            url_match = self._URL_RE.search(target)
            if url_match and url_match.start() > 0:
                # Split: everything before the URL is the program, the URL is the argument
                program = target[:url_match.start()].strip().strip('"\'')
                args = url_match.group(0).rstrip("'\")")
            elif " " in target:
                # Before splitting, try to resolve the FULL target as a program name.
                # Multi-word programs like "RSI Launcher" get destroyed by naive splitting
                # (program="RSI", args="Launcher" → Start-Process -FilePath "RSI" fails).
                full_resolved = self._resolve_program(target)
                if full_resolved is not None:
                    # Full target resolved to a real path — use it whole
                    program = full_resolved
                else:
                    # Generic split: first token is program, rest are arguments
                    parts = target.split(None, 1)
                    program = parts[0].strip('"\'')
                    args = parts[1].strip('"\'') if len(parts) > 1 else ""
            else:
                program = target
        else:
            program = target

        # Strip bloated flags from args too
        args = self._strip_bloated_flags(args)

        # Cap argument length to prevent PowerShell "missing terminator" errors
        if len(args) > 2000:
            self.logger.warning("Truncating oversized arguments (%d chars)", len(args))
            args = args[:2000]

        # Resolve short browser names to full paths (chrome → C:\...\chrome.exe)
        # Skip if already resolved to a valid path (e.g. multi-word target matched above)
        if not os.path.isfile(program):
            resolved = self._resolve_program(program)
            if resolved is None:
                # Program not found — produce a helpful error with suggestions
                msg = f"Program '{program}' not found."
                if self._app_discovery:
                    suggestions = self._app_discovery.suggest_similar(program)
                    if suggestions:
                        msg += f" Did you mean: {', '.join(suggestions)}?"
                return ToolResult(False, None, msg)
            program = resolved

        # --- UWP shell: URI launch ---
        # UWP apps use shell:AppsFolder\ URIs. We launch via Shell.Application
        # COM object which correctly handles the URI (Start-Process and
        # explorer.exe CLI both mangle the '!' in the App ID).
        # NOTE: The PowerShell command MUST use newlines (not semicolons) —
        # single-line semicolon-separated commands silently fail on Windows
        # due to command-line parsing differences.
        if program.startswith("shell:"):
            safe_uri = self._escape_ps(program)
            cmd = (
                f'$uri = "{safe_uri}"\n'
                f'$shell = New-Object -ComObject "Shell.Application"\n'
                f'$shell.ShellExecute("explorer.exe", $uri)'
            )
            self.logger.debug("start_program UWP cmd: %s", cmd)
            r = self._ps(cmd)
            if r.returncode == 0:
                return ToolResult(True, f"Started UWP app: {target}")
            return ToolResult(False, None, f"Failed to start UWP app '{target}': {r.stderr[:200]}")

        # --- Browser profile handling ---
        # Auto-add --profile-directory=Default for Chrome/Edge to skip profile picker
        prog_lower = program.lower().rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
        is_browser = prog_lower.removesuffix(".exe") in ("chrome", "msedge", "brave", "firefox")
        has_url = bool(self._URL_RE.search(args)) if args else False

        if is_browser and "--profile-directory" not in (args or ""):
            profile_flag = "--profile-directory=Default"
            if args:
                args = f"{profile_flag} {args}"
            else:
                args = profile_flag

        # Build the PowerShell command
        cmd = f'Start-Process -FilePath "{self._escape_ps(program)}"'
        if args:
            cmd += f' -ArgumentList "{self._escape_ps(args)}"'

        self.logger.debug("start_program cmd: %s", cmd)
        r = self._ps(cmd)
        if r.returncode == 0:
            # Explicit success message so the agent knows what actually happened
            if is_browser and has_url:
                url = self._URL_RE.search(args).group(0) if args else ""
                return ToolResult(True, f"Started {prog_lower} and navigated to {url}")
            elif is_browser:
                return ToolResult(
                    True,
                    f"Started {prog_lower} but NO URL was provided — "
                    f"the browser opened to a blank/home page. "
                    f"If the user wanted a specific website, you need another "
                    f"tool call with the URL included in the target."
                )
            return ToolResult(True, f"Started: {program}" + (f" with {args}" if args else ""))
        return ToolResult(False, None, f"Failed to start '{program}': {r.stderr[:200]}")

    # -- Services --

    def _start_service(self, target: str, extra: Dict) -> ToolResult:
        r = self._ps(f'Start-Service -Name "{self._escape_ps(target)}" -ErrorAction Stop')
        if r.returncode == 0:
            return ToolResult(True, f"Service '{target}' started")
        return ToolResult(False, None, f"Failed to start service '{target}': {r.stderr[:200]}")

    def _stop_service(self, target: str, extra: Dict) -> ToolResult:
        if target.lower().strip() in self.CRITICAL_SERVICES:
            return ToolResult(
                False, None,
                f"BLOCKED: '{target}' is a critical Windows service. "
                f"Stopping it could cause system instability or security issues."
            )
        r = self._ps(f'Stop-Service -Name "{self._escape_ps(target)}" -Force -ErrorAction Stop')
        if r.returncode == 0:
            return ToolResult(True, f"Service '{target}' stopped")
        return ToolResult(False, None, f"Failed to stop service '{target}': {r.stderr[:200]}")

    def _restart_service(self, target: str, extra: Dict) -> ToolResult:
        if target.lower().strip() in self.CRITICAL_SERVICES:
            return ToolResult(
                False, None,
                f"BLOCKED: '{target}' is a critical Windows service. "
                f"Restarting it could cause system instability."
            )
        r = self._ps(f'Restart-Service -Name "{self._escape_ps(target)}" -Force -ErrorAction Stop')
        if r.returncode == 0:
            return ToolResult(True, f"Service '{target}' restarted")
        return ToolResult(False, None, f"Failed to restart service '{target}': {r.stderr[:200]}")

    # -- Display --

    def _set_resolution(self, target: str, extra: Dict) -> ToolResult:
        if not target or "x" not in target.lower():
            return ToolResult(False, None, "Provide resolution as 'WIDTHxHEIGHT' (e.g., '1920x1080')")

        parts = target.lower().split("x")
        try:
            width, height = int(parts[0]), int(parts[1])
        except (ValueError, IndexError):
            return ToolResult(False, None, f"Invalid resolution format: {target}")

        # Use QRes or PowerShell display settings
        cmd = (
            f'Add-Type @"\n'
            f'using System;\n'
            f'using System.Runtime.InteropServices;\n'
            f'[StructLayout(LayoutKind.Sequential)]\n'
            f'public struct DEVMODE {{\n'
            f'  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string dmDeviceName;\n'
            f'  public short dmSpecVersion; public short dmDriverVersion;\n'
            f'  public short dmSize; public short dmDriverExtra;\n'
            f'  public int dmFields;\n'
            f'  public int dmPositionX; public int dmPositionY;\n'
            f'  public int dmDisplayOrientation; public int dmDisplayFixedOutput;\n'
            f'  public short dmColor; public short dmDuplex; public short dmYResolution;\n'
            f'  public short dmTTOption; public short dmCollate;\n'
            f'  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string dmFormName;\n'
            f'  public short dmLogPixels; public int dmBitsPerPel;\n'
            f'  public int dmPelsWidth; public int dmPelsHeight;\n'
            f'  public int dmDisplayFlags; public int dmDisplayFrequency;\n'
            f'}}\n'
            f'public class Display {{\n'
            f'  [DllImport("user32.dll")] public static extern int ChangeDisplaySettings(ref DEVMODE dm, int flags);\n'
            f'  [DllImport("user32.dll")] public static extern bool EnumDisplaySettings(string dev, int mode, ref DEVMODE dm);\n'
            f'}}\n'
            f'"@\n'
            f'$dm = New-Object DEVMODE; $dm.dmSize = [System.Runtime.InteropServices.Marshal]::SizeOf($dm);\n'
            f'[Display]::EnumDisplaySettings($null, -1, [ref]$dm);\n'
            f'$dm.dmPelsWidth = {width}; $dm.dmPelsHeight = {height};\n'
            f'$dm.dmFields = 0x80000 -bor 0x100000;\n'
            f'$result = [Display]::ChangeDisplaySettings([ref]$dm, 0);\n'
            f'if ($result -eq 0) {{ "OK" }} else {{ "FAILED: $result" }}'
        )
        r = self._ps(cmd, timeout=10)
        output = (r.stdout or "").strip()
        if "OK" in output:
            return ToolResult(True, f"Resolution changed to {width}x{height}")
        return ToolResult(False, None, f"Resolution change failed: {output} {r.stderr[:200]}")

    # -- Network --

    def _connect_wifi(self, target: str, extra: Dict) -> ToolResult:
        if not target:
            return ToolResult(False, None, "No WiFi SSID provided")

        password = extra.get("password", "")

        # Check if profile already exists
        r = self._ps(f'netsh wlan show profile name="{self._escape_ps(target)}"')
        if r.returncode != 0 and password:
            # Create a profile with the password
            xml = (
                f'<?xml version="1.0"?>\n'
                f'<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">\n'
                f'  <name>{target}</name><SSIDConfig><SSID><name>{target}</name></SSID></SSIDConfig>\n'
                f'  <connectionType>ESS</connectionType><connectionMode>auto</connectionMode>\n'
                f'  <MSM><security><authEncryption><authentication>WPA2PSK</authentication>\n'
                f'  <encryption>AES</encryption></authEncryption>\n'
                f'  <sharedKey><keyType>passPhrase</keyType><protected>false</protected>\n'
                f'  <keyMaterial>{password}</keyMaterial></sharedKey></security></MSM>\n'
                f'</WLANProfile>'
            )
            import tempfile, os
            tmp = tempfile.mktemp(suffix=".xml")
            with open(tmp, "w") as f:
                f.write(xml)
            self._ps(f'netsh wlan add profile filename="{tmp}"')
            os.unlink(tmp)

        r = self._ps(f'netsh wlan connect name="{self._escape_ps(target)}"')
        if r.returncode == 0:
            return ToolResult(True, f"Connecting to WiFi: {target}")
        return ToolResult(False, None, f"WiFi connect failed: {r.stderr[:200]} {r.stdout[:200]}")

    def _disconnect_wifi(self, target: str, extra: Dict) -> ToolResult:
        r = self._ps("netsh wlan disconnect")
        return ToolResult(True, "WiFi disconnected")

    def _enable_adapter(self, target: str, extra: Dict) -> ToolResult:
        r = self._ps(f'Enable-NetAdapter -Name "{self._escape_ps(target)}" -Confirm:$false')
        if r.returncode == 0:
            return ToolResult(True, f"Adapter '{target}' enabled")
        return ToolResult(False, None, f"Failed: {r.stderr[:200]}")

    def _disable_adapter(self, target: str, extra: Dict) -> ToolResult:
        r = self._ps(f'Disable-NetAdapter -Name "{self._escape_ps(target)}" -Confirm:$false')
        if r.returncode == 0:
            return ToolResult(True, f"Adapter '{target}' disabled")
        return ToolResult(False, None, f"Failed: {r.stderr[:200]}")

    # -- Bluetooth --

    def _connect_bluetooth(self, target: str, extra: Dict) -> ToolResult:
        if not target:
            return ToolResult(False, None, "No Bluetooth device name provided")

        # Use PowerShell to invoke Bluetooth connection via DeviceCenter
        safe_target = self._escape_ps(target)
        cmd = (
            f'$device = Get-PnpDevice -Class Bluetooth | '
            f'Where-Object {{ $_.FriendlyName -match "{safe_target}" }} | Select-Object -First 1; '
            f'if ($device) {{ Enable-PnpDevice -InstanceId $device.InstanceId -Confirm:$false; "Connected" }} '
            f'else {{ "Device not found" }}'
        )
        r = self._ps(cmd)
        output = (r.stdout or "").strip()
        if "Connected" in output:
            return ToolResult(True, f"Bluetooth device '{target}' enabled/connected")
        return ToolResult(False, None, f"Bluetooth connect failed: {output} {r.stderr[:200]}")

    def _disconnect_bluetooth(self, target: str, extra: Dict) -> ToolResult:
        safe_target = self._escape_ps(target)
        cmd = (
            f'$device = Get-PnpDevice -Class Bluetooth | '
            f'Where-Object {{ $_.FriendlyName -match "{safe_target}" }} | Select-Object -First 1; '
            f'if ($device) {{ Disable-PnpDevice -InstanceId $device.InstanceId -Confirm:$false; "Disconnected" }} '
            f'else {{ "Device not found" }}'
        )
        r = self._ps(cmd)
        output = (r.stdout or "").strip()
        if "Disconnected" in output:
            return ToolResult(True, f"Bluetooth device '{target}' disconnected")
        return ToolResult(False, None, f"Bluetooth disconnect failed: {output} {r.stderr[:200]}")

    # -- Printer --

    def _print_file(self, target: str, extra: Dict) -> ToolResult:
        if not target:
            return ToolResult(False, None, "No file path provided")

        printer = extra.get("printer", "")
        safe_target = self._escape_ps(target)
        if printer:
            cmd = f'Start-Process -FilePath "{safe_target}" -Verb PrintTo -ArgumentList "{self._escape_ps(printer)}"'
        else:
            cmd = f'Start-Process -FilePath "{safe_target}" -Verb Print'

        r = self._ps(cmd)
        if r.returncode == 0:
            return ToolResult(True, f"Sent to printer: {target}")
        return ToolResult(False, None, f"Print failed: {r.stderr[:200]}")

    # -- Firewall --

    # Allowed values for firewall parameters — reject anything else
    _VALID_FW_DIRECTIONS = {"Inbound", "Outbound"}
    _VALID_FW_ACTIONS = {"Allow", "Block"}
    _VALID_FW_PROTOCOLS = {"TCP", "UDP", "ICMPv4", "ICMPv6", "Any"}

    def _add_firewall_rule(self, target: str, extra: Dict) -> ToolResult:
        if not target:
            return ToolResult(False, None, "No firewall rule name provided")

        direction = extra.get("direction", "Inbound")
        fw_action = extra.get("action", "Allow")
        port = extra.get("port", "")
        protocol = extra.get("protocol", "TCP")
        program = extra.get("program", "")

        # Validate enum parameters to prevent injection via unquoted values
        if direction not in self._VALID_FW_DIRECTIONS:
            return ToolResult(False, None, f"Invalid direction: {direction}. Use: {self._VALID_FW_DIRECTIONS}")
        if fw_action not in self._VALID_FW_ACTIONS:
            return ToolResult(False, None, f"Invalid action: {fw_action}. Use: {self._VALID_FW_ACTIONS}")
        if protocol not in self._VALID_FW_PROTOCOLS:
            return ToolResult(False, None, f"Invalid protocol: {protocol}. Use: {self._VALID_FW_PROTOCOLS}")
        if port and not re.match(r'^[\d,\-]+$', str(port)):
            return ToolResult(False, None, f"Invalid port: {port}. Use digits, commas, or ranges (e.g. 80,443 or 8000-9000)")

        cmd = (
            f'New-NetFirewallRule -DisplayName "{self._escape_ps(target)}" '
            f'-Direction {direction} -Action {fw_action}'
        )
        if port:
            cmd += f' -LocalPort {port} -Protocol {protocol}'
        if program:
            cmd += f' -Program "{self._escape_ps(program)}"'

        r = self._ps(cmd)
        if r.returncode == 0 or r.stdout:
            return ToolResult(True, f"Firewall rule '{target}' created")
        return ToolResult(False, None, f"Failed to add rule: {r.stderr[:200]}")

    def _remove_firewall_rule(self, target: str, extra: Dict) -> ToolResult:
        r = self._ps(f'Remove-NetFirewallRule -DisplayName "{self._escape_ps(target)}" -ErrorAction Stop')
        if r.returncode == 0:
            return ToolResult(True, f"Firewall rule '{target}' removed")
        return ToolResult(False, None, f"Failed to remove rule: {r.stderr[:200]}")

    # -- Power --

    def _power_action(self, action: str) -> ToolResult:
        cmds = {
            "lock": "rundll32.exe user32.dll,LockWorkStation",
            "sleep": "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)",
            "shutdown": "Stop-Computer -Force",
            "restart": "Restart-Computer -Force",
        }
        cmd = cmds.get(action)
        if not cmd:
            return ToolResult(False, None, f"Unknown power action: {action}")

        r = self._ps(cmd)
        return ToolResult(True, f"Power action '{action}' executed")
