"""UI Inspection Tool — accessibility tree exploration and interaction.

Provides structured access to Windows UI elements for the ReAct agent,
enabling inspection, search, click, and type operations via the UIA backend.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class UIInspectTool(BaseTool):
    """Inspect and interact with UI elements via the Windows accessibility tree."""

    name = "ui_inspect"
    description = (
        "Inspect and interact with Windows UI elements using the accessibility tree. "
        "Actions: get_controls (list all controls in focused window), "
        "find (search for a specific element), "
        "click (click a UI element by name/id), "
        "type (type text into a field)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action to perform: get_controls, find, click, type",
            "required": True,
        },
        "title": {
            "type": "string",
            "description": "Element title/text to search for",
            "required": False,
        },
        "automation_id": {
            "type": "string",
            "description": "Element automation ID",
            "required": False,
        },
        "control_type": {
            "type": "string",
            "description": "Element control type (Button, Edit, Text, etc.)",
            "required": False,
        },
        "window_title": {
            "type": "string",
            "description": "Target window title (default: focused window)",
            "required": False,
        },
        "text": {
            "type": "string",
            "description": "Text to type (for 'type' action)",
            "required": False,
        },
    }

    def __init__(self) -> None:
        super().__init__()
        self._controller = None

    def _get_controller(self):
        if self._controller is None:
            from sovereign_titan.computer_use.ui_automation import UIAutomationController
            self._controller = UIAutomationController()
        return self._controller

    def execute(self, **kwargs) -> ToolResult:
        action = kwargs.get("action", "").lower().strip()
        controller = self._get_controller()

        if not controller.available:
            return ToolResult(
                False, None,
                "UI automation unavailable — install pywinauto: pip install pywinauto",
            )

        if action == "get_controls":
            result = controller.get_focused_window_controls()
        elif action == "find":
            result = controller.find_element(
                title=kwargs.get("title"),
                control_type=kwargs.get("control_type"),
                automation_id=kwargs.get("automation_id"),
                window_title=kwargs.get("window_title"),
            )
        elif action == "click":
            result = controller.click_element(
                title=kwargs.get("title"),
                automation_id=kwargs.get("automation_id"),
                control_type=kwargs.get("control_type"),
                window_title=kwargs.get("window_title"),
            )
        elif action == "type":
            text = kwargs.get("text", "")
            if not text:
                return ToolResult(False, None, "No text provided for type action")
            result = controller.type_into_element(
                text=text,
                title=kwargs.get("title"),
                automation_id=kwargs.get("automation_id"),
                window_title=kwargs.get("window_title"),
            )
        else:
            return ToolResult(
                False, None,
                f"Unknown action '{action}'. Use: get_controls, find, click, type",
            )

        if result.get("success"):
            return ToolResult(True, json.dumps(result, indent=2))
        else:
            return ToolResult(False, None, result.get("error", "Unknown error"))
