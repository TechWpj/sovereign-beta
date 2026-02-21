from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, Dict, List, Optional

from sovereign_titan.computer_use.desktop import DesktopController
from sovereign_titan.computer_use.browser import BrowserController


class ComputerUseInterface:
    """
    Unified interface for computer control.

    Combines desktop and browser automation with AI understanding.
    """

    def __init__(self, vision_engine: Optional[Any] = None,
                 headless_browser: bool = True):
        self.desktop = DesktopController(vision_engine)
        self.browser = BrowserController(headless=headless_browser)
        self.vision = vision_engine
        self.logger = logging.getLogger("ComputerUse")

        # Action history for context
        self.action_history: List[Dict] = []

    def execute_action(self, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a computer action.

        Supported actions:
        - screenshot: Take screenshot
        - click: Click at x, y
        - type: Type text
        - hotkey: Press hotkey combination
        - scroll: Scroll up/down
        - browser_goto: Navigate browser to URL
        - browser_click: Click element in browser
        - browser_fill: Fill form field
        - browser_screenshot: Screenshot browser
        """
        result: Dict[str, Any] = {"action": action, "params": params, "timestamp": time.time()}

        try:
            if action == "screenshot":
                result.update(self.desktop.screenshot(**params))
            elif action == "click":
                result.update(self.desktop.click(**params))
            elif action == "type":
                result.update(self.desktop.type_text(**params))
            elif action == "hotkey":
                result.update(self.desktop.hotkey(*params.get("keys", [])))
            elif action == "scroll":
                result.update(self.desktop.scroll(**params))
            elif action == "move":
                result.update(self.desktop.move_to(**params))
            elif action == "browser_goto":
                result.update(self.browser.goto(**params))
            elif action == "browser_click":
                result.update(self.browser.click(**params))
            elif action == "browser_fill":
                result.update(self.browser.fill(**params))
            elif action == "browser_type":
                result.update(self.browser.type(**params))
            elif action == "browser_screenshot":
                result.update(self.browser.screenshot(**params))
            elif action == "browser_content":
                result.update(self.browser.get_text())
            else:
                result.update({"success": False, "error": f"Unknown action: {action}"})
        except Exception as e:
            result.update({"success": False, "error": str(e)})

        self.action_history.append(result)
        return result

    def analyze_and_act(self, instruction: str, model: Optional[Any] = None) -> Dict[str, Any]:
        """
        Analyze the screen and determine actions from natural language.

        Args:
            instruction: Natural language instruction (e.g., "Click the Submit button")
            model: Optional LLM for understanding
        """
        # Take screenshot
        screenshot = self.desktop.screenshot()

        if not screenshot["success"]:
            return {"success": False, "error": "Could not capture screen"}

        # Analyze with vision
        if self.vision:
            analysis = self.desktop.analyze_screen()
        else:
            analysis: Dict[str, Any] = {"description": "No vision analysis available"}

        # If we have a model, let it decide the action
        if model:
            prompt = f"""You are controlling a computer. Based on the screen analysis and the instruction, determine the action to take.

Screen Analysis:
{json.dumps(analysis, indent=2, default=str)}

Instruction: {instruction}

Respond with a JSON object:
{{
    "action": "click|type|hotkey|scroll|browser_goto|browser_click|browser_fill",
    "params": {{}},
    "reasoning": "why this action"
}}

If you need to click, estimate x,y coordinates based on the screen size and element positions.
"""

            response = model.generate(prompt=prompt, temperature=0.2, max_tokens=500)

            try:
                json_match = re.search(r'\{[\s\S]*\}', response)
                if json_match:
                    action_plan = json.loads(json_match.group())
                    return self.execute_action(
                        action_plan["action"],
                        action_plan.get("params", {})
                    )
            except Exception:
                pass

        return {
            "success": False,
            "error": "Could not determine action",
            "analysis": analysis
        }

    def get_status(self) -> Dict[str, Any]:
        return {
            "desktop_available": self.desktop.available,
            "browser_available": self.browser.available,
            "browser_initialized": self.browser._initialized,
            "vision_available": self.vision is not None,
            "action_count": len(self.action_history)
        }

    def cleanup(self) -> None:
        """Clean up resources."""
        self.browser.stop()
