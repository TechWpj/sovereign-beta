"""Verify Screen Tool — VLM-based screen verification.

Takes a screenshot and uses the Vision Engine's visual_qa to answer
a question about what's currently on screen.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class VerifyScreenTool(BaseTool):
    """Answer questions about the current screen state using vision."""

    name = "verify_screen"
    description = (
        "Take a screenshot and answer a question about what's on screen. "
        "Uses OCR + language model (or VLM when enabled) to verify UI state. "
        "Example: verify_screen(question='Is Calculator open?')"
    )
    parameters = {
        "question": {
            "type": "string",
            "description": "Question about the current screen state",
            "required": True,
        },
    }

    def __init__(self) -> None:
        super().__init__()
        self._desktop_controller: Any = None
        self._vision_engine: Any = None

    def set_desktop_controller(self, controller: Any) -> None:
        """Wire the desktop controller for screenshot capture."""
        self._desktop_controller = controller

    def set_vision_engine(self, engine: Any) -> None:
        """Wire the vision engine for image analysis."""
        self._vision_engine = engine

    def execute(self, **kwargs) -> ToolResult:
        question = kwargs.get("question", "").strip()
        if not question:
            return ToolResult(False, None, "No question provided")

        if not self._vision_engine:
            return ToolResult(False, None, "Vision engine not available")

        # Capture screenshot
        screenshot_path = self._capture_screenshot()
        if not screenshot_path:
            return ToolResult(False, None, "Failed to capture screenshot")

        # Ask vision engine
        try:
            result = self._vision_engine.visual_qa(screenshot_path, question)
            if result.get("success"):
                answer = result.get("description", "Unable to determine")
                return ToolResult(True, answer)
            else:
                return ToolResult(False, None, result.get("error", "Vision analysis failed"))
        except Exception as exc:
            return ToolResult(False, None, f"Screen verification failed: {exc}")

    def _capture_screenshot(self) -> Optional[str]:
        """Capture a screenshot and return the file path."""
        if self._desktop_controller and hasattr(self._desktop_controller, "screenshot"):
            try:
                result = self._desktop_controller.screenshot()
                if isinstance(result, dict):
                    return result.get("path") or result.get("file_path")
                return result
            except Exception:
                pass

        # Fallback: use PIL directly
        try:
            from PIL import ImageGrab
            import tempfile
            import os

            img = ImageGrab.grab()
            path = os.path.join(tempfile.gettempdir(), "titan_verify_screen.png")
            img.save(path)
            return path
        except Exception:
            return None
