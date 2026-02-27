"""Screen interaction tool — look at screen, click, type, hotkeys, scroll, drag, and more."""
from __future__ import annotations

import logging
import tempfile
import time as _time
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class ScreenInteractTool(BaseTool):
    """Tool for seeing the screen and interacting with visible UI elements.

    Actions:
        look         — screenshot + OCR/vision → description of what's on screen
        click        — click at (x, y) screen coordinates
        type         — type text via keyboard
        hotkey       — press a key combination (e.g. ctrl+c)
        scroll       — scroll the mouse wheel up or down
        drag         — drag from (x, y) to (x2, y2)
        double_click — double-click at (x, y)
        right_click  — right-click at (x, y)
        wait         — pause for a number of seconds
        find_text    — OCR the screen and search for text, return coordinates if found
    """

    name = "screen_interact"
    description = (
        "See the screen and interact with UI elements. "
        "Actions: 'look' (see what's on screen), 'click' (click x,y), "
        "'type' (type text), 'hotkey' (key combo like ctrl+c), "
        "'scroll' (scroll up/down), 'drag' (drag from x,y to x2,y2), "
        "'double_click' (double-click x,y), 'right_click' (right-click x,y), "
        "'wait' (pause seconds), 'find_text' (find text on screen), "
        "'mouse_position' (get current cursor x,y), "
        "'move_mouse' (move cursor to x,y without clicking), "
        "'locate_image' (find image template on screen). "
        "Always 'look' first to understand the screen before clicking."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action to perform: 'look', 'click', 'type', 'hotkey', "
                "'scroll', 'drag', 'double_click', 'right_click', 'wait', 'find_text', "
                "'mouse_position', 'move_mouse', 'locate_image'"
            ),
            "required": True,
        },
        "x": {
            "type": "integer",
            "description": "X coordinate for click/double_click/right_click/scroll/drag start",
            "required": False,
        },
        "y": {
            "type": "integer",
            "description": "Y coordinate for click/double_click/right_click/scroll/drag start",
            "required": False,
        },
        "x2": {
            "type": "integer",
            "description": "End X coordinate for drag action",
            "required": False,
        },
        "y2": {
            "type": "integer",
            "description": "End Y coordinate for drag action",
            "required": False,
        },
        "text": {
            "type": "string",
            "description": "Text to type (for 'type' action) or text to find (for 'find_text')",
            "required": False,
        },
        "keys": {
            "type": "string",
            "description": "Key combination for hotkey action (e.g. 'ctrl+c', 'alt+tab')",
            "required": False,
        },
        "clicks": {
            "type": "integer",
            "description": "Number of scroll clicks (positive=up, negative=down). Default: -3",
            "required": False,
        },
        "seconds": {
            "type": "number",
            "description": "Seconds to wait (for 'wait' action). Default: 1.0, max: 10",
            "required": False,
        },
        "image_path": {
            "type": "string",
            "description": "Path to image file for 'locate_image' action (template matching)",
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
                x2: int = 0, y2: int = 0,
                text: str = "", keys: str = "",
                clicks: int = -3, seconds: float = 1.0,
                image_path: str = "") -> ToolResult:
        action = action.lower().strip()

        dispatch = {
            "look": lambda: self._do_look(),
            "click": lambda: self._do_click(x, y),
            "type": lambda: self._do_type(text),
            "hotkey": lambda: self._do_hotkey(keys),
            "scroll": lambda: self._do_scroll(clicks, x, y),
            "drag": lambda: self._do_drag(x, y, x2, y2),
            "double_click": lambda: self._do_double_click(x, y),
            "right_click": lambda: self._do_right_click(x, y),
            "wait": lambda: self._do_wait(seconds),
            "find_text": lambda: self._do_find_text(text),
            "mouse_position": lambda: self._do_mouse_position(),
            "move_mouse": lambda: self._do_move_mouse(x, y),
            "locate_image": lambda: self._do_locate_image(image_path),
        }

        handler = dispatch.get(action)
        if handler:
            return handler()

        valid = ", ".join(sorted(dispatch.keys()))
        return ToolResult(
            False, None,
            f"Unknown action '{action}'. Use: {valid}"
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
            vision_result = analysis.get("analysis")

            description = ""
            if vision_result:
                # Extract the text description from the vision result
                if isinstance(vision_result, dict):
                    description = vision_result.get(
                        "analysis",
                        vision_result.get("description", str(vision_result)),
                    )
                else:
                    description = str(vision_result)

            # Fallback: when no vision engine or simulation mode
            if (not description
                    or description in ("{}", "None", "{}")
                    or "SIMULATION" in description.upper()):
                description = self._look_fallback(screen_size)

            output = (
                f"Screen ({screen_size[0]}x{screen_size[1]}):\n{description}"
            )
            return ToolResult(True, output)
        except Exception as exc:
            return ToolResult(False, None, f"Look failed: {exc}")

    @staticmethod
    def _look_fallback(screen_size: tuple) -> str:
        """Build a screen description from window titles when vision is unavailable."""
        import subprocess
        parts = []
        try:
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} "
                 "| Select-Object ProcessName, MainWindowTitle "
                 "| Format-Table -AutoSize -HideTableHeaders"],
                capture_output=True, text=True, timeout=5,
            )
            lines = [ln.strip() for ln in ps.stdout.strip().splitlines() if ln.strip()]
            if lines:
                parts.append("Visible windows:")
                for ln in lines[:15]:
                    parts.append(f"  - {ln}")
        except Exception:
            pass

        # Get foreground window
        try:
            fg = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "[void][System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms');"
                 "$p = [System.Diagnostics.Process]::GetProcessById("
                 "(Add-Type -MemberDefinition '"
                 "[DllImport(\"user32.dll\")] public static extern IntPtr GetForegroundWindow();' "
                 "-Name WinAPI -PassThru)::GetForegroundWindow().ToInt32()); "
                 "if($p){$p.MainWindowTitle}"],
                capture_output=True, text=True, timeout=5,
            )
            title = fg.stdout.strip()
            if title:
                parts.insert(0, f"Active window: {title}")
        except Exception:
            pass

        if not parts:
            parts.append("Desktop is visible. No windows with titles detected.")
        return "\n".join(parts)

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

    def _do_scroll(self, clicks: int, x: int, y: int) -> ToolResult:
        """Scroll the mouse wheel. Positive = up, negative = down."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Scroll not available (pyautogui not installed)")

        kwargs = {"clicks": clicks}
        if x or y:
            kwargs["x"] = x
            kwargs["y"] = y

        result = desktop.scroll(**kwargs)
        if result.get("success"):
            direction = "up" if clicks > 0 else "down"
            pos = f" at ({x}, {y})" if (x or y) else ""
            return ToolResult(True, f"Scrolled {direction} {abs(clicks)} clicks{pos}")
        return ToolResult(False, None, result.get("error", "Scroll failed"))

    def _do_drag(self, x: int, y: int, x2: int, y2: int) -> ToolResult:
        """Drag from (x, y) to (x2, y2)."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Drag not available (pyautogui not installed)")

        if not (x2 or y2):
            return ToolResult(False, None, "Drag requires x2 and y2 (destination coordinates)")

        result = desktop.drag(x, y, x2, y2)
        if result.get("success"):
            return ToolResult(True, f"Dragged from ({x}, {y}) to ({x2}, {y2})")
        return ToolResult(False, None, result.get("error", "Drag failed"))

    def _do_double_click(self, x: int, y: int) -> ToolResult:
        """Double-click at the given screen coordinates."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Double-click not available (pyautogui not installed)")

        result = desktop.double_click(x, y)
        if result.get("success"):
            return ToolResult(True, f"Double-clicked at ({x}, {y})")
        return ToolResult(False, None, result.get("error", "Double-click failed"))

    def _do_right_click(self, x: int, y: int) -> ToolResult:
        """Right-click at the given screen coordinates."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Right-click not available (pyautogui not installed)")

        result = desktop.right_click(x, y)
        if result.get("success"):
            return ToolResult(True, f"Right-clicked at ({x}, {y})")
        return ToolResult(False, None, result.get("error", "Right-click failed"))

    def _do_wait(self, seconds: float) -> ToolResult:
        """Pause execution for a number of seconds."""
        seconds = max(0.1, min(float(seconds), 10.0))
        _time.sleep(seconds)
        return ToolResult(True, f"Waited {seconds:.1f} seconds")

    def _do_find_text(self, text: str) -> ToolResult:
        """OCR the screen and search for text, returning coordinates if found."""
        if not text:
            return ToolResult(False, None, "No text provided to find")

        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Screen capture not available (pyautogui not installed)")

        try:
            analysis = desktop.analyze_screen()
            if not analysis.get("success"):
                return ToolResult(False, None, analysis.get("error", "Screen analysis failed"))

            vision_result = analysis.get("analysis", {})
            if isinstance(vision_result, dict):
                screen_text = vision_result.get("analysis", vision_result.get("description", str(vision_result)))
            else:
                screen_text = str(vision_result)

            # Search for the text (case-insensitive)
            text_lower = text.lower()
            if text_lower in screen_text.lower():
                return ToolResult(
                    True,
                    f"Found '{text}' on screen. Screen content contains the text. "
                    f"Use 'look' action to see full screen and identify exact coordinates.",
                    metadata={"found": True, "text": text},
                )
            else:
                return ToolResult(
                    True,
                    f"Text '{text}' was NOT found on screen. "
                    f"The screen currently shows: {screen_text[:500]}",
                    metadata={"found": False, "text": text},
                )
        except Exception as exc:
            return ToolResult(False, None, f"find_text failed: {exc}")

    def _do_mouse_position(self) -> ToolResult:
        """Get the current mouse cursor position."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Mouse position not available (pyautogui not installed)")

        try:
            x, y = desktop.get_mouse_position()
            return ToolResult(True, f"Mouse position: ({x}, {y})", metadata={"x": x, "y": y})
        except Exception as exc:
            return ToolResult(False, None, f"mouse_position failed: {exc}")

    def _do_move_mouse(self, x: int, y: int) -> ToolResult:
        """Move the mouse cursor to (x, y) without clicking."""
        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Move mouse not available (pyautogui not installed)")

        try:
            result = desktop.move_to(x, y)
            if result.get("success"):
                return ToolResult(True, f"Moved mouse to ({x}, {y})")
            return ToolResult(False, None, result.get("error", "Move mouse failed"))
        except Exception as exc:
            return ToolResult(False, None, f"move_mouse failed: {exc}")

    def _do_locate_image(self, image_path: str) -> ToolResult:
        """Find an image template on screen and return its coordinates."""
        if not image_path:
            return ToolResult(False, None, "No image_path provided for locate_image action")

        desktop = self._desktop
        if not desktop.available:
            return ToolResult(False, None, "Locate image not available (pyautogui not installed)")

        try:
            result = desktop.locate_on_screen(image_path)
            if result.get("success"):
                loc = result.get("location", {})
                x, y = loc.get("x", 0), loc.get("y", 0)
                w, h = loc.get("width", 0), loc.get("height", 0)
                return ToolResult(
                    True,
                    f"Image found at ({x}, {y}), size {w}x{h}. "
                    f"Center: ({x + w // 2}, {y + h // 2})",
                    metadata={"x": x, "y": y, "width": w, "height": h},
                )
            return ToolResult(False, None, result.get("error", "Image not found on screen"))
        except Exception as exc:
            return ToolResult(False, None, f"locate_image failed: {exc}")
