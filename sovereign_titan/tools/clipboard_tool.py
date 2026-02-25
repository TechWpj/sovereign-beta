"""Clipboard tool — get, set, copy, and paste clipboard contents."""
from __future__ import annotations

import logging
import subprocess
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class ClipboardTool(BaseTool):
    """Read and write the system clipboard, and trigger copy/paste keyboard shortcuts."""

    name = "clipboard"
    description = (
        "Interact with the system clipboard. "
        "Actions: 'get' (read clipboard contents), 'set' (write text to clipboard), "
        "'copy' (press Ctrl+C then return clipboard), 'paste' (press Ctrl+V)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action to perform: 'get', 'set', 'copy', 'paste'",
            "required": True,
        },
        "text": {
            "type": "string",
            "description": "Text to set on clipboard (for 'set' action)",
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("Clipboard")

    @staticmethod
    def _ps(command: str, timeout: int = 10) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=timeout,
        )

    def execute(self, action: str, text: str = "") -> ToolResult:
        action = action.lower().strip()

        dispatch = {
            "get": lambda: self._get_clipboard(),
            "set": lambda: self._set_clipboard(text),
            "copy": lambda: self._copy(),
            "paste": lambda: self._paste(),
        }

        handler = dispatch.get(action)
        if handler:
            try:
                return handler()
            except subprocess.TimeoutExpired:
                return ToolResult(False, None, f"Clipboard action '{action}' timed out")
            except Exception as exc:
                return ToolResult(False, None, f"Clipboard error: {exc}")

        valid = ", ".join(sorted(dispatch.keys()))
        return ToolResult(False, None, f"Unknown action '{action}'. Use: {valid}")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _get_clipboard(self) -> ToolResult:
        """Read the current clipboard contents."""
        r = self._ps("Get-Clipboard")
        if r.returncode == 0:
            content = (r.stdout or "").strip()
            if content:
                # Truncate very large clipboard contents
                if len(content) > 5000:
                    content = content[:5000] + "\n... (truncated)"
                return ToolResult(True, f"Clipboard contents:\n{content}")
            return ToolResult(True, "Clipboard is empty.")
        return ToolResult(False, None, f"Failed to read clipboard: {r.stderr[:200]}")

    def _set_clipboard(self, text: str) -> ToolResult:
        """Write text to the clipboard."""
        if not text:
            return ToolResult(False, None, "No text provided to set on clipboard")

        # Use Set-Clipboard with piped input to handle special characters safely
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Set-Clipboard -Value $input"],
            input=text, capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0:
            preview = text[:100] + ("..." if len(text) > 100 else "")
            return ToolResult(True, f"Clipboard set to: {preview}")
        return ToolResult(False, None, f"Failed to set clipboard: {r.stderr[:200]}")

    def _copy(self) -> ToolResult:
        """Press Ctrl+C, then return the clipboard contents."""
        try:
            import pyautogui
            pyautogui.hotkey("ctrl", "c")
            import time
            time.sleep(0.3)  # Brief pause for clipboard to update
        except ImportError:
            return ToolResult(False, None, "pyautogui not available for keyboard shortcuts")

        return self._get_clipboard()

    def _paste(self) -> ToolResult:
        """Press Ctrl+V to paste clipboard contents."""
        try:
            import pyautogui
            pyautogui.hotkey("ctrl", "v")
            return ToolResult(True, "Pasted clipboard contents (Ctrl+V)")
        except ImportError:
            return ToolResult(False, None, "pyautogui not available for keyboard shortcuts")
