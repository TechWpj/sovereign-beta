from __future__ import annotations

import logging
import os
import tempfile
from io import BytesIO
from typing import Any, Dict, Optional, Tuple

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
    # Safety settings
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1
except ImportError:
    PYAUTOGUI_AVAILABLE = False
    pyautogui = None  # type: ignore[assignment]


class DesktopController:
    """
    Desktop automation using PyAutoGUI.

    Capabilities:
    - Mouse movement and clicking
    - Keyboard input
    - Screenshots
    - Window management
    - Screen OCR
    """

    def __init__(self, vision_engine: Optional[Any] = None):
        self.vision = vision_engine
        self.logger = logging.getLogger("DesktopController")

        if PYAUTOGUI_AVAILABLE:
            self.screen_width, self.screen_height = pyautogui.size()
            self.logger.info(f"Desktop controller ready: {self.screen_width}x{self.screen_height}")
        else:
            self.screen_width = self.screen_height = 0
            self.logger.warning("PyAutoGUI not available")

    @property
    def available(self) -> bool:
        return PYAUTOGUI_AVAILABLE

    def screenshot(self, region: Optional[Tuple[int, int, int, int]] = None,
                   save_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Take a screenshot.

        Args:
            region: Optional (x, y, width, height) to capture
            save_path: Optional path to save screenshot

        Returns:
            Dictionary with image data or path
        """
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            if region:
                screenshot = pyautogui.screenshot(region=region)
            else:
                screenshot = pyautogui.screenshot()

            if save_path:
                screenshot.save(save_path)
                return {"success": True, "path": save_path, "size": screenshot.size}
            else:
                # Return as bytes
                buffer = BytesIO()
                screenshot.save(buffer, format='PNG')
                return {
                    "success": True,
                    "image_bytes": buffer.getvalue(),
                    "size": screenshot.size
                }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def click(self, x: int, y: int, button: str = "left",
              clicks: int = 1, interval: float = 0.1) -> Dict[str, Any]:
        """
        Click at a position.

        Args:
            x, y: Screen coordinates
            button: 'left', 'right', or 'middle'
            clicks: Number of clicks
            interval: Time between clicks
        """
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.click(x, y, clicks=clicks, interval=interval, button=button)
            return {"success": True, "position": (x, y), "button": button}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def double_click(self, x: int, y: int) -> Dict[str, Any]:
        """Double-click at position."""
        return self.click(x, y, clicks=2)

    def right_click(self, x: int, y: int) -> Dict[str, Any]:
        """Right-click at position."""
        return self.click(x, y, button="right")

    def move_to(self, x: int, y: int, duration: float = 0.25) -> Dict[str, Any]:
        """Move mouse to position."""
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.moveTo(x, y, duration=duration)
            return {"success": True, "position": (x, y)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def drag(self, start_x: int, start_y: int, end_x: int, end_y: int,
             duration: float = 0.5) -> Dict[str, Any]:
        """Drag from one position to another."""
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.moveTo(start_x, start_y)
            pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration)
            return {"success": True, "from": (start_x, start_y), "to": (end_x, end_y)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def type_text(self, text: str, interval: float = 0.02) -> Dict[str, Any]:
        """
        Type text using keyboard.

        Args:
            text: Text to type
            interval: Time between keystrokes
        """
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.typewrite(text, interval=interval)
            return {"success": True, "text": text}
        except Exception as e:
            # typewrite doesn't support all characters, try write instead
            try:
                pyautogui.write(text)
                return {"success": True, "text": text}
            except Exception as e2:
                return {"success": False, "error": str(e2)}

    def press_key(self, key: str) -> Dict[str, Any]:
        """Press a single key."""
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.press(key)
            return {"success": True, "key": key}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def hotkey(self, *keys: str) -> Dict[str, Any]:
        """
        Press a hotkey combination.

        Example: hotkey('ctrl', 'c') for copy
        """
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.hotkey(*keys)
            return {"success": True, "keys": keys}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def scroll(self, clicks: int, x: Optional[int] = None,
               y: Optional[int] = None) -> Dict[str, Any]:
        """
        Scroll the mouse wheel.

        Args:
            clicks: Positive = up, negative = down
            x, y: Optional position to scroll at
        """
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            pyautogui.scroll(clicks, x, y)
            return {"success": True, "clicks": clicks}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def locate_on_screen(self, image_path: str, confidence: float = 0.9) -> Dict[str, Any]:
        """
        Find an image on screen.

        Args:
            image_path: Path to image to find
            confidence: Match confidence (0-1)

        Returns:
            Position if found
        """
        if not self.available:
            return {"success": False, "error": "PyAutoGUI not available"}

        try:
            location = pyautogui.locateOnScreen(image_path, confidence=confidence)
            if location:
                center = pyautogui.center(location)
                return {
                    "success": True,
                    "found": True,
                    "position": (center.x, center.y),
                    "region": (location.left, location.top, location.width, location.height)
                }
            return {"success": True, "found": False}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_mouse_position(self) -> Tuple[int, int]:
        """Get current mouse position."""
        if self.available:
            return pyautogui.position()
        return (0, 0)

    def analyze_screen(self) -> Dict[str, Any]:
        """
        Take screenshot and analyze with vision.

        Returns description of what's on screen.
        """
        screenshot_result = self.screenshot()

        if not screenshot_result["success"]:
            return screenshot_result

        if self.vision:
            # Save temp file for vision analysis
            temp_path = tempfile.mktemp(suffix=".png")

            if "image_bytes" in screenshot_result:
                with open(temp_path, 'wb') as f:
                    f.write(screenshot_result["image_bytes"])

            analysis = self.vision.describe_screenshot(temp_path)

            os.unlink(temp_path)

            return {
                "success": True,
                "analysis": analysis,
                "screen_size": (self.screen_width, self.screen_height)
            }

        return {
            "success": True,
            "message": "Screenshot taken but no vision engine for analysis",
            "screen_size": (self.screen_width, self.screen_height)
        }
