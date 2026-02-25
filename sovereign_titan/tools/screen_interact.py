"""Screen interaction tool — look at screen, click, type, and press hotkeys."""
from __future__ import annotations

import logging
import tempfile
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class ScreenInteractTool(BaseTool):
    """Tool for seeing the screen and interacting with visible UI elements.

    Actions:
        look   — screenshot + OCR/vision → description of what's on screen
        click  — click at (x, y) screen coordinates
        type   — type text via keyboard
        hotkey — press a key combination (e.g. ctrl+c)
    """

    name = "screen_interact"
    description = (
        "See the screen and interact with UI elements. "
        "Actions: 'look' (see what's on screen), 'click' (click x,y), "
        "'type' (type text), 'hotkey' (key combo like ctrl+c). "
        "Always 'look' first to understand the screen before clicking."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action to perform: 'look', 'click', 'type', or 'hotkey'",
            "required": True,
        },
        "x": {
            "type": "integer",
            "description": "X coordinate for click action",
            "required": False,
        },
        "y": {
            "type": "integer",
            "description": "Y coordinate for click action",
            "required": False,
        },
        "text": {
            "type": "string",
            "description": "Text to type (for 'type' action)",
            "required": False,
        },
        "keys": {
            "type": "string",
            "description": "Key combination for hotkey action (e.g. 'ctrl+c', 'alt+tab')",
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self._computer_interface = None
        self._fallback_desktop = None

    def set_computer_interface(self, computer_interface) -> None:
        """Late-bind the ComputerUseInterface (called from entry.py)."""
        self._computer_interface = computer_interface

    @property
    def _desktop(self):
        """Get the DesktopController, preferring the shared one from ComputerUseInterface."""
        if self._computer_interface is not None:
            return self._computer_interface.desktop
        # Fallback: create a bare DesktopController
        if self._fallback_desktop is None:
            from sovereign_titan.computer_use.desktop import DesktopController
            self._fallback_desktop = DesktopController()
        return self._fallback_desktop

    def execute(self, action: str, x: int = 0, y: int = 0,
                text: str = "", keys: str = "") -> ToolResult:
        action = action.lower().strip()

        if action == "look":
            return self._do_look()
        elif action == "click":
            return self._do_click(x, y)
        elif action == "type":
            return self._do_type(text)
        elif action == "hotkey":
            return self._do_hotkey(keys)
        else:
            return ToolResult(
                False, None,
                f"Unknown action '{action}'. Use: look, click, type, hotkey"
            )

    # ------------------------------------------------------------------
    # Action implementations
    # ------------------------------------------------------------------

    def _do_look(self) -> ToolResult:
        """Screenshot + vision analysis → description of screen contents."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Screen capture not available (pyautogui not installed)")

        try:
            analysis = desktop.analyze_screen()
            if not analysis.get("success"):
                return ToolResult(False, None, analysis.get("error", "Screen analysis failed"))

            screen_size = analysis.get("screen_size", (0, 0))
            vision_result = analysis.get("analysis", {})

            # Extract the text description from the vision result
            if isinstance(vision_result, dict):
                description = vision_result.get("analysis", vision_result.get("description", str(vision_result)))
            else:
                description = str(vision_result)

            output = (
                f"Screen ({screen_size[0]}x{screen_size[1]}):\n{description}"
            )
            return ToolResult(True, output)
        except Exception as exc:
            return ToolResult(False, None, f"Look failed: {exc}")

    def _do_click(self, x: int, y: int) -> ToolResult:
        """Click at the given screen coordinates."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Click not available (pyautogui not installed)")

        result = desktop.click(x, y)
        if result.get("success"):
            return ToolResult(True, f"Clicked at ({x}, {y})")
        return ToolResult(False, None, result.get("error", "Click failed"))

    def _do_type(self, text: str) -> ToolResult:
        """Type text via keyboard."""
        if not text:
            return ToolResult(False, None, "No text provided to type")

        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Typing not available (pyautogui not installed)")

        result = desktop.type_text(text)
        if result.get("success"):
            return ToolResult(True, f"Typed: {text[:100]}")
        return ToolResult(False, None, result.get("error", "Type failed"))

    def _do_hotkey(self, keys: str) -> ToolResult:
        """Press a hotkey combination like 'ctrl+c'."""
        if not keys:
            return ToolResult(False, None, "No keys provided for hotkey")

        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Hotkey not available (pyautogui not installed)")

        # Parse "ctrl+c" → ("ctrl", "c")
        key_list = [k.strip() for k in keys.split("+") if k.strip()]
        if not key_list:
            return ToolResult(False, None, f"Could not parse keys: {keys}")

        result = desktop.hotkey(*key_list)
        if result.get("success"):
            return ToolResult(True, f"Pressed: {keys}")
        return ToolResult(False, None, result.get("error", "Hotkey failed"))
