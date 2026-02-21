"""ActionController -- universal GUI adapter (the "Hands").

Extracted from sovereign_titan_v101_unified.py lines 7881-8422.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional, Tuple

from sovereign_titan.utils import Timer
from sovereign_titan.legacy_bridge.types import MatchResult, ScreenRegion
from sovereign_titan.legacy_bridge.audit import AuditLogger
from sovereign_titan.legacy_bridge.screen import ScreenReader

# Optional heavy dependency -- imported lazily inside the class
try:
    import pyautogui as _pyautogui
except ImportError:
    _pyautogui = None


class ActionController:
    """
    Action Controller - Universal GUI Adapter.

    The "Hands" of the system. Provides:
    - Mouse control (click, drag, scroll)
    - Keyboard input with verification
    - Template-based element interaction
    - Retry logic for unreliable actions
    """

    def __init__(self, config: Dict[str, Any],
                 screen_reader: ScreenReader,
                 audit_logger: AuditLogger):
        self.config = config
        self.screen_reader = screen_reader
        self.audit = audit_logger
        self.logger = logging.getLogger("LegacyBridge.ActionController")

        # Mouse configuration
        mouse_config = config.get("mouse", {})
        self.move_duration = mouse_config.get("move_duration", 0.1)
        self.click_delay = mouse_config.get("click_delay", 0.05)
        self.double_click_interval = mouse_config.get("double_click_interval", 0.1)
        self.drag_duration = mouse_config.get("drag_duration", 0.3)
        self.scroll_amount = mouse_config.get("scroll_amount", 3)
        self.failsafe_enabled = mouse_config.get("failsafe_enabled", True)

        # Keyboard configuration
        keyboard_config = config.get("keyboard", {})
        self.typing_interval = keyboard_config.get("typing_interval", 0.02)
        self.key_press_duration = keyboard_config.get("key_press_duration", 0.05)
        self.verification_enabled = keyboard_config.get("verification_enabled", True)
        self.verification_timeout = keyboard_config.get("verification_timeout", 2.0)
        self.clipboard_fallback = keyboard_config.get("clipboard_fallback", True)
        self.special_char_delay = keyboard_config.get("special_char_delay", 0.1)

        # Image matching configuration
        image_config = config.get("image_matching", {})
        self.default_confidence = image_config.get("default_confidence", 0.8)
        self.min_confidence = image_config.get("min_confidence", 0.5)
        self.max_confidence = image_config.get("max_confidence", 0.99)
        self.multi_scale = image_config.get("multi_scale_search", True)

        # Retry configuration
        retry_config = config.get("retry_policy", {})
        self.max_retries = retry_config.get("max_retries", 3)
        self.base_delay = retry_config.get("base_delay", 0.5)
        self.max_delay = retry_config.get("max_delay", 5.0)
        self.exponential_backoff = retry_config.get("exponential_backoff", True)

        # PyAutoGUI lazy loading
        self._pyautogui = None

        # Action statistics
        self.stats: Dict[str, int] = {
            "clicks": 0,
            "keystrokes": 0,
            "scroll_actions": 0,
            "failed_actions": 0,
            "retries": 0,
        }

        # Safety: Track last action for emergency stop
        self.last_action_time: float = 0
        self.consecutive_failures: int = 0
        self.max_consecutive_failures: int = 5

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_pyautogui(self):
        """Lazy load PyAutoGUI."""
        if self._pyautogui is None:
            try:
                import pyautogui
                pyautogui.FAILSAFE = self.failsafe_enabled
                pyautogui.PAUSE = 0.01  # Minimal pause between actions
                self._pyautogui = pyautogui
            except ImportError:
                raise RuntimeError("PyAutoGUI not installed. Run: pip install pyautogui")
        return self._pyautogui

    def _check_safety(self) -> None:
        """Check safety conditions before action."""
        if self.consecutive_failures >= self.max_consecutive_failures:
            raise RuntimeError(
                f"Safety stop: {self.consecutive_failures} consecutive failures"
            )

    def _record_success(self) -> None:
        """Record successful action."""
        self.consecutive_failures = 0
        self.last_action_time = time.time()

    def _record_failure(self) -> None:
        """Record failed action."""
        self.consecutive_failures += 1
        self.stats["failed_actions"] += 1

    # ==================================================================
    # MOUSE OPERATIONS
    # ==================================================================

    def move_to(self, x: int, y: int, duration: Optional[float] = None) -> bool:
        """Move mouse to coordinates."""
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            pyautogui.moveTo(x, y, duration=duration or self.move_duration)
            self._record_success()
            return True
        except Exception as e:
            self.logger.error(f"Move failed: {e}")
            self._record_failure()
            return False

    def click(self, x: Optional[int] = None, y: Optional[int] = None,
              button: str = "left", clicks: int = 1) -> bool:
        """
        Perform mouse click.

        Args:
            x, y: Coordinates (uses current position if None)
            button: "left", "right", or "middle"
            clicks: Number of clicks
        """
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            if x is not None and y is not None:
                pyautogui.click(x, y, clicks=clicks, button=button,
                                _pause=self.click_delay)
            else:
                pyautogui.click(clicks=clicks, button=button,
                                _pause=self.click_delay)

            self.stats["clicks"] += clicks
            self._record_success()
            self.logger.debug(f"Click: ({x}, {y}) button={button} clicks={clicks}")
            return True

        except Exception as e:
            self.logger.error(f"Click failed: {e}")
            self._record_failure()
            return False

    def double_click(self, x: Optional[int] = None,
                     y: Optional[int] = None) -> bool:
        """Perform double click."""
        return self.click(x, y, clicks=2)

    def right_click(self, x: Optional[int] = None,
                    y: Optional[int] = None) -> bool:
        """Perform right click."""
        return self.click(x, y, button="right")

    def drag_to(self, end_x: int, end_y: int,
                start_x: Optional[int] = None, start_y: Optional[int] = None,
                duration: Optional[float] = None) -> bool:
        """Drag from start to end position."""
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            if start_x is not None and start_y is not None:
                pyautogui.moveTo(start_x, start_y)

            pyautogui.drag(
                end_x - (start_x or pyautogui.position()[0]),
                end_y - (start_y or pyautogui.position()[1]),
                duration=duration or self.drag_duration
            )
            self._record_success()
            return True

        except Exception as e:
            self.logger.error(f"Drag failed: {e}")
            self._record_failure()
            return False

    def scroll(self, amount: int, x: Optional[int] = None,
               y: Optional[int] = None) -> bool:
        """
        Scroll at position.

        Args:
            amount: Positive for up, negative for down
            x, y: Position to scroll at
        """
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            if x is not None and y is not None:
                pyautogui.scroll(amount, x, y)
            else:
                pyautogui.scroll(amount)

            self.stats["scroll_actions"] += 1
            self._record_success()
            return True

        except Exception as e:
            self.logger.error(f"Scroll failed: {e}")
            self._record_failure()
            return False

    # ==================================================================
    # KEYBOARD OPERATIONS
    # ==================================================================

    def type_text(self, text: str, interval: Optional[float] = None) -> bool:
        """
        Type text string.

        Args:
            text: Text to type
            interval: Delay between keystrokes
        """
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            pyautogui.write(text, interval=interval or self.typing_interval)
            self.stats["keystrokes"] += len(text)
            self._record_success()
            self.logger.debug(f"Typed: {text[:50]}...")
            return True

        except Exception as e:
            self.logger.error(f"Type failed: {e}")
            self._record_failure()
            return False

    def safe_keyboard_input(self, text: str,
                            verify: bool = True,
                            field_region: Optional[ScreenRegion] = None) -> Dict[str, Any]:
        """
        Type text with verified accuracy.

        This is a HIGH-ASSURANCE typing method that:
        1. Types the text
        2. Optionally verifies the typed text via OCR
        3. Retries on verification failure
        4. Falls back to clipboard paste if typing fails

        Args:
            text: Text to type
            verify: Whether to verify typed text
            field_region: Region to verify text in

        Returns:
            Result dict with success status and details
        """
        self._check_safety()
        pyautogui = self._get_pyautogui()

        result: Dict[str, Any] = {
            "success": False,
            "text": text,
            "method": "keyboard",
            "verified": False,
            "attempts": 0,
            "errors": [],
        }

        for attempt in range(self.max_retries + 1):
            result["attempts"] = attempt + 1

            try:
                # Clear field first (select all, delete)
                pyautogui.hotkey("ctrl", "a")
                time.sleep(0.05)
                pyautogui.press("delete")
                time.sleep(0.05)

                # Type text
                pyautogui.write(text, interval=self.typing_interval)
                self.stats["keystrokes"] += len(text)

                # Verify if requested
                if verify and self.verification_enabled:
                    time.sleep(0.1)  # Wait for UI update

                    # Capture and OCR the field
                    if field_region:
                        screenshot = self.screen_reader.capture_screen(field_region)
                    else:
                        screenshot = self.screen_reader.capture_screen()

                    ocr_results = self.screen_reader.extract_text(screenshot)

                    # Check if typed text appears
                    found = False
                    for ocr_result in ocr_results:
                        if text in ocr_result.text or ocr_result.text in text:
                            found = True
                            break

                    if found:
                        result["verified"] = True
                        result["success"] = True
                        self._record_success()
                        return result
                    else:
                        result["errors"].append(f"Verification failed on attempt {attempt + 1}")
                        continue
                else:
                    result["success"] = True
                    self._record_success()
                    return result

            except Exception as e:
                result["errors"].append(str(e))
                self.logger.warning(f"Typing attempt {attempt + 1} failed: {e}")

        # Fallback to clipboard paste
        if self.clipboard_fallback and not result["success"]:
            try:
                import pyperclip
                pyperclip.copy(text)
                pyautogui.hotkey("ctrl", "v")
                result["method"] = "clipboard"
                result["success"] = True
                self._record_success()
                self.logger.info("Used clipboard fallback for text input")
            except Exception as e:
                result["errors"].append(f"Clipboard fallback failed: {e}")
                self._record_failure()

        return result

    def press_key(self, key: str, presses: int = 1) -> bool:
        """Press a single key."""
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            pyautogui.press(key, presses=presses)
            self.stats["keystrokes"] += presses
            self._record_success()
            return True
        except Exception as e:
            self.logger.error(f"Key press failed: {e}")
            self._record_failure()
            return False

    def hotkey(self, *keys) -> bool:
        """Press key combination (e.g., Ctrl+S)."""
        self._check_safety()
        pyautogui = self._get_pyautogui()

        try:
            pyautogui.hotkey(*keys)
            self.stats["keystrokes"] += len(keys)
            self._record_success()
            self.logger.debug(f"Hotkey: {'+'.join(keys)}")
            return True
        except Exception as e:
            self.logger.error(f"Hotkey failed: {e}")
            self._record_failure()
            return False

    # ==================================================================
    # TEMPLATE-BASED INTERACTIONS
    # ==================================================================

    def locate_and_click(self, element_image: str,
                         confidence: Optional[float] = None,
                         button: str = "left",
                         clicks: int = 1,
                         offset_x: int = 0,
                         offset_y: int = 0,
                         timeout: float = 10.0) -> Dict[str, Any]:
        """
        Locate an element by visual template and click it.

        This is the UNIVERSAL GUI ADAPTER method for interacting
        with any application regardless of its UI framework.

        Args:
            element_image: Path to template image file
            confidence: Match confidence threshold (0-1)
            button: Mouse button to click
            clicks: Number of clicks
            offset_x, offset_y: Click offset from center
            timeout: Max time to wait for element

        Returns:
            Result dict with success status and match details
        """
        confidence = confidence or self.default_confidence

        result: Dict[str, Any] = {
            "success": False,
            "template": element_image,
            "confidence_requested": confidence,
            "match": None,
            "clicked_at": None,
            "error": None,
        }

        # Wait for and locate element
        start_time = time.time()
        match: Optional[MatchResult] = None

        while time.time() - start_time < timeout:
            match = self.screen_reader.locate_image(element_image, confidence)
            if match:
                break
            time.sleep(0.2)

        if not match:
            result["error"] = f"Element not found within {timeout}s"
            self.logger.warning(f"locate_and_click failed: {result['error']}")
            return result

        result["match"] = {
            "x": match.x,
            "y": match.y,
            "width": match.width,
            "height": match.height,
            "confidence": match.confidence,
        }

        # Calculate click position
        click_x = match.center_x + offset_x
        click_y = match.center_y + offset_y

        # Perform click
        if self.click(click_x, click_y, button=button, clicks=clicks):
            result["success"] = True
            result["clicked_at"] = (click_x, click_y)
            self.logger.info(
                f"locate_and_click success: {element_image} at ({click_x}, {click_y})"
            )
        else:
            result["error"] = "Click action failed"

        return result

    def wait_and_click(self, element_image: str,
                       timeout: float = 30.0,
                       confidence: float = 0.8) -> bool:
        """Wait for element to appear then click it."""
        result = self.locate_and_click(element_image, confidence, timeout=timeout)
        return result["success"]

    def type_into_field(self, field_image: str,
                        text: str,
                        confidence: float = 0.8,
                        clear_first: bool = True,
                        verify: bool = True) -> Dict[str, Any]:
        """
        Locate a field by image and type into it.

        Args:
            field_image: Template image of the field
            text: Text to type
            confidence: Match confidence
            clear_first: Whether to clear field before typing
            verify: Whether to verify typed text
        """
        result: Dict[str, Any] = {
            "success": False,
            "field_found": False,
            "text_typed": False,
            "verified": False,
            "error": None,
        }

        # Locate field
        match = self.screen_reader.locate_image(field_image, confidence)
        if not match:
            result["error"] = "Field not found"
            return result

        result["field_found"] = True

        # Click to focus
        if not self.click(match.center_x, match.center_y):
            result["error"] = "Failed to click field"
            return result

        time.sleep(0.1)  # Wait for focus

        # Create region for verification
        field_region = ScreenRegion(
            x=match.x,
            y=match.y,
            width=match.width,
            height=match.height,
        )

        # Type text
        type_result = self.safe_keyboard_input(text, verify=verify,
                                                field_region=field_region)

        result["text_typed"] = type_result["success"]
        result["verified"] = type_result.get("verified", False)
        result["success"] = type_result["success"]

        if not result["success"]:
            result["error"] = "; ".join(type_result.get("errors", []))

        return result

    # ==================================================================
    # UTILITY METHODS
    # ==================================================================

    def get_mouse_position(self) -> Tuple[int, int]:
        """Get current mouse position."""
        pyautogui = self._get_pyautogui()
        return pyautogui.position()

    def get_screen_size(self) -> Tuple[int, int]:
        """Get screen dimensions."""
        pyautogui = self._get_pyautogui()
        return pyautogui.size()

    def sleep(self, seconds: float) -> None:
        """Sleep for specified duration."""
        time.sleep(seconds)

    def reset_stats(self) -> None:
        """Reset action statistics."""
        self.stats = {
            "clicks": 0,
            "keystrokes": 0,
            "scroll_actions": 0,
            "failed_actions": 0,
            "retries": 0,
        }
        self.consecutive_failures = 0

    def get_stats(self) -> Dict[str, Any]:
        """Get action statistics."""
        return {
            **self.stats,
            "consecutive_failures": self.consecutive_failures,
            "last_action_time": self.last_action_time,
        }
