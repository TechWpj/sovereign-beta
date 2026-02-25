"""Window management tool — list, focus, minimize, maximize, close, and snap windows."""
from __future__ import annotations

import difflib
import json
import logging
import subprocess
from typing import Any, Dict, List, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class WindowControlTool(BaseTool):
    """Manage application windows: list open windows, focus, minimize, maximize, close, and snap."""

    name = "window_control"
    description = (
        "Manage application windows. "
        "Actions: 'list' (show open windows), 'focus' (bring window to front), "
        "'minimize'/'maximize' (resize window), 'close' (close window), "
        "'snap_left'/'snap_right' (snap window to half of screen). "
        "Use 'title' parameter with partial window title for fuzzy matching."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action to perform: 'list', 'focus', 'minimize', 'maximize', "
                "'close', 'snap_left', 'snap_right'"
            ),
            "required": True,
        },
        "title": {
            "type": "string",
            "description": "Window title to match (partial, fuzzy). Not needed for 'list'.",
            "required": False,
        },
    }

    # Processes that should never be closed via this tool
    PROTECTED_PROCESSES = {
        "explorer", "dwm", "csrss", "wininit", "winlogon", "smss",
        "services", "lsass", "svchost", "system",
    }

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("WindowControl")

    @staticmethod
    def _ps(command: str, timeout: int = 10) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=timeout,
        )

    def execute(self, action: str, title: str = "") -> ToolResult:
        action = action.lower().strip()

        dispatch = {
            "list": lambda: self._list_windows(),
            "focus": lambda: self._focus_window(title),
            "minimize": lambda: self._window_action(title, "minimize"),
            "maximize": lambda: self._window_action(title, "maximize"),
            "close": lambda: self._close_window(title),
            "snap_left": lambda: self._snap_window(title, "left"),
            "snap_right": lambda: self._snap_window(title, "right"),
        }

        handler = dispatch.get(action)
        if handler:
            try:
                return handler()
            except subprocess.TimeoutExpired:
                return ToolResult(False, None, f"Window action '{action}' timed out")
            except Exception as exc:
                return ToolResult(False, None, f"Window control error: {exc}")

        valid = ", ".join(sorted(dispatch.keys()))
        return ToolResult(False, None, f"Unknown action '{action}'. Use: {valid}")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _list_windows(self) -> ToolResult:
        """List all open windows with titles."""
        cmd = (
            "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} | "
            "Select-Object ProcessName, MainWindowTitle, Id | "
            "ConvertTo-Json -Compress"
        )
        r = self._ps(cmd)
        if r.returncode != 0:
            return ToolResult(False, None, f"Failed to list windows: {r.stderr[:200]}")

        output = r.stdout.strip()
        if not output:
            return ToolResult(True, "No windows with titles are currently open.")

        try:
            windows = json.loads(output)
            if isinstance(windows, dict):
                windows = [windows]

            lines = []
            for w in windows:
                name = w.get("ProcessName", "?")
                title = w.get("MainWindowTitle", "?")
                pid = w.get("Id", "?")
                lines.append(f"  [{name}] \"{title}\" (PID {pid})")

            return ToolResult(True, f"Open windows ({len(lines)}):\n" + "\n".join(lines))
        except json.JSONDecodeError:
            return ToolResult(True, f"Open windows:\n{output[:2000]}")

    def _find_window(self, title: str) -> Optional[Dict[str, Any]]:
        """Find a window by fuzzy title match. Returns {ProcessName, MainWindowTitle, Id}."""
        if not title:
            return None

        cmd = (
            "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} | "
            "Select-Object ProcessName, MainWindowTitle, Id | "
            "ConvertTo-Json -Compress"
        )
        r = self._ps(cmd)
        if r.returncode != 0 or not r.stdout.strip():
            return None

        try:
            windows = json.loads(r.stdout.strip())
            if isinstance(windows, dict):
                windows = [windows]
        except json.JSONDecodeError:
            return None

        # Try exact substring match first
        title_lower = title.lower()
        for w in windows:
            wt = (w.get("MainWindowTitle") or "").lower()
            if title_lower in wt:
                return w

        # Try process name match
        for w in windows:
            pn = (w.get("ProcessName") or "").lower()
            if title_lower in pn:
                return w

        # Fuzzy match on titles
        titles = [(w.get("MainWindowTitle") or "").lower() for w in windows]
        matches = difflib.get_close_matches(title_lower, titles, n=1, cutoff=0.4)
        if matches:
            idx = titles.index(matches[0])
            return windows[idx]

        return None

    def _focus_window(self, title: str) -> ToolResult:
        """Bring a window to the foreground."""
        if not title:
            return ToolResult(False, None, "No window title provided")

        window = self._find_window(title)
        if not window:
            return ToolResult(False, None, f"No window found matching '{title}'")

        pid = window["Id"]
        wt = window["MainWindowTitle"]

        cmd = (
            "Add-Type @'\n"
            "using System; using System.Runtime.InteropServices;\n"
            "public class WinAPI {\n"
            "  [DllImport(\"user32.dll\")] public static extern bool SetForegroundWindow(IntPtr hWnd);\n"
            "  [DllImport(\"user32.dll\")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);\n"
            "}\n"
            "'@\n"
            f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
            "if ($p -and $p.MainWindowHandle -ne 0) { "
            "  [WinAPI]::ShowWindow($p.MainWindowHandle, 9); "  # SW_RESTORE
            "  [WinAPI]::SetForegroundWindow($p.MainWindowHandle); "
            "  'OK' "
            "} else { 'FAIL' }"
        )
        r = self._ps(cmd)
        if "OK" in (r.stdout or ""):
            return ToolResult(True, f"Focused window: \"{wt}\"")
        return ToolResult(False, None, f"Failed to focus window '{title}'")

    def _window_action(self, title: str, action: str) -> ToolResult:
        """Minimize or maximize a window."""
        if not title:
            return ToolResult(False, None, f"No window title provided for {action}")

        window = self._find_window(title)
        if not window:
            return ToolResult(False, None, f"No window found matching '{title}'")

        pid = window["Id"]
        wt = window["MainWindowTitle"]
        sw_cmd = 6 if action == "minimize" else 3  # SW_MINIMIZE=6, SW_MAXIMIZE=3

        cmd = (
            "Add-Type @'\n"
            "using System; using System.Runtime.InteropServices;\n"
            "public class WinAPI2 {\n"
            "  [DllImport(\"user32.dll\")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);\n"
            "}\n"
            "'@\n"
            f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
            f"if ($p -and $p.MainWindowHandle -ne 0) {{ "
            f"  [WinAPI2]::ShowWindow($p.MainWindowHandle, {sw_cmd}); 'OK' "
            f"}} else {{ 'FAIL' }}"
        )
        r = self._ps(cmd)
        if "OK" in (r.stdout or ""):
            return ToolResult(True, f"Window \"{wt}\" {action}d")
        return ToolResult(False, None, f"Failed to {action} window '{title}'")

    def _close_window(self, title: str) -> ToolResult:
        """Close a window by stopping its process."""
        if not title:
            return ToolResult(False, None, "No window title provided")

        window = self._find_window(title)
        if not window:
            return ToolResult(False, None, f"No window found matching '{title}'")

        proc_name = (window.get("ProcessName") or "").lower()
        if proc_name in self.PROTECTED_PROCESSES:
            return ToolResult(
                False, None,
                f"BLOCKED: '{proc_name}' is a protected system process and cannot be closed."
            )

        pid = window["Id"]
        wt = window["MainWindowTitle"]

        # Try graceful close first via CloseMainWindow
        cmd = (
            f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
            f"if ($p) {{ $p.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 500; "
            f"if (!$p.HasExited) {{ Stop-Process -Id {pid} -Force }}; 'OK' }} "
            f"else {{ 'FAIL' }}"
        )
        r = self._ps(cmd)
        if "OK" in (r.stdout or ""):
            return ToolResult(True, f"Closed window: \"{wt}\"")
        return ToolResult(False, None, f"Failed to close window '{title}'")

    def _snap_window(self, title: str, side: str) -> ToolResult:
        """Snap a window to the left or right half of the screen."""
        if not title:
            return ToolResult(False, None, f"No window title provided for snap_{side}")

        window = self._find_window(title)
        if not window:
            return ToolResult(False, None, f"No window found matching '{title}'")

        pid = window["Id"]
        wt = window["MainWindowTitle"]

        # Get screen dimensions and move+resize window
        if side == "left":
            pos_script = "$w = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea.Width / 2; $h = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea.Height; $x = 0; $y = 0"
        else:
            pos_script = "$w = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea.Width / 2; $h = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea.Height; $x = $w; $y = 0"

        cmd = (
            "Add-Type -AssemblyName System.Windows.Forms\n"
            "Add-Type @'\n"
            "using System; using System.Runtime.InteropServices;\n"
            "public class WinSnap {\n"
            "  [DllImport(\"user32.dll\")] public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);\n"
            "  [DllImport(\"user32.dll\")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);\n"
            "}\n"
            "'@\n"
            f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
            f"if ($p -and $p.MainWindowHandle -ne 0) {{ "
            f"  [WinSnap]::ShowWindow($p.MainWindowHandle, 9); "  # SW_RESTORE first
            f"  {pos_script}; "
            f"  [WinSnap]::MoveWindow($p.MainWindowHandle, $x, $y, $w, $h, $true); 'OK' "
            f"}} else {{ 'FAIL' }}"
        )
        r = self._ps(cmd)
        if "OK" in (r.stdout or ""):
            return ToolResult(True, f"Snapped \"{wt}\" to {side} half of screen")
        return ToolResult(False, None, f"Failed to snap window '{title}' to {side}")
