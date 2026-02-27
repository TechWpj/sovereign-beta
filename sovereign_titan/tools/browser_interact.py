"""Browser interaction tool — automate web pages via Playwright BrowserController."""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class BrowserInteractTool(BaseTool):
    """Automate web page interactions using CSS selectors via Playwright.

    This tool wraps the existing BrowserController for page-level automation:
    filling forms, clicking elements by selector, extracting text, and running JS.
    Use this when you need to interact with web page internals (DOM elements),
    as opposed to screen_interact which works with screen coordinates.
    """

    name = "browser_interact"
    description = (
        "Automate web page interactions via CSS selectors. "
        "Actions: 'goto' (navigate to URL), 'click' (click element by selector), "
        "'fill' (fill input field), 'type_text' (type into element), "
        "'press' (press key), 'get_text' (get page text), "
        "'get_elements' (list matching elements), 'screenshot' (capture page), "
        "'wait' (wait for element), 'evaluate' (run JavaScript), "
        "'reload' (refresh page), 'get_url' (current URL), "
        "'hover' (hover over element), 'select_option' (pick dropdown option), "
        "'go_back' (browser back button). "
        "Use screen_interact for coordinate-based UI interaction instead."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action to perform: 'goto', 'click', 'fill', 'type_text', "
                "'press', 'get_text', 'get_elements', 'screenshot', 'wait', 'evaluate', "
                "'reload', 'get_url', 'hover', 'select_option', 'go_back'"
            ),
            "required": True,
        },
        "url": {
            "type": "string",
            "description": "URL to navigate to (for 'goto' action)",
            "required": False,
        },
        "selector": {
            "type": "string",
            "description": "CSS selector for targeting elements (for click/fill/type_text/get_elements/wait)",
            "required": False,
        },
        "value": {
            "type": "string",
            "description": "Value to fill into an input (for 'fill' action)",
            "required": False,
        },
        "text": {
            "type": "string",
            "description": "Text to type character by character (for 'type_text' action)",
            "required": False,
        },
        "key": {
            "type": "string",
            "description": "Key to press (for 'press' action, e.g. 'Enter', 'Tab')",
            "required": False,
        },
        "script": {
            "type": "string",
            "description": "JavaScript code to evaluate (for 'evaluate' action)",
            "required": False,
        },
        "timeout": {
            "type": "integer",
            "description": "Timeout in milliseconds (for 'wait' action, default 30000)",
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self._computer_interface = None
        self._fallback_browser = None
        self.logger = logging.getLogger("BrowserInteract")

    def set_computer_interface(self, computer_interface) -> None:
        """Late-bind the ComputerUseInterface (called from entry.py)."""
        self._computer_interface = computer_interface

    @property
    def _browser(self):
        """Get the BrowserController, preferring the shared one from ComputerUseInterface."""
        if self._computer_interface is not None:
            return self._computer_interface.browser
        if self._fallback_browser is None:
            from sovereign_titan.computer_use.browser import BrowserController
            self._fallback_browser = BrowserController(headless=False)
        return self._fallback_browser

    def _ensure_browser(self) -> Optional[ToolResult]:
        """Start the browser if it's not running. Returns error ToolResult or None."""
        browser = self._browser
        if not browser.available:
            return ToolResult(
                False, None,
                "Browser automation not available (playwright not installed). "
                "Install with: pip install playwright && python -m playwright install"
            )
        # Start browser if no page is active
        if not hasattr(browser, '_page') or browser._page is None:
            result = browser.start()
            if not result.get("success"):
                return ToolResult(False, None, f"Failed to start browser: {result.get('error')}")
        return None

    def execute(self, action: str, url: str = "", selector: str = "",
                value: str = "", text: str = "", key: str = "",
                script: str = "", timeout: int = 30000) -> ToolResult:
        action = action.lower().strip()

        dispatch = {
            "goto": lambda: self._goto(url),
            "click": lambda: self._click(selector),
            "fill": lambda: self._fill(selector, value),
            "type_text": lambda: self._type_text(selector, text),
            "press": lambda: self._press(key),
            "get_text": lambda: self._get_text(),
            "get_elements": lambda: self._get_elements(selector),
            "screenshot": lambda: self._screenshot(),
            "wait": lambda: self._wait(selector, timeout),
            "evaluate": lambda: self._evaluate(script),
            "reload": lambda: self._reload(),
            "get_url": lambda: self._get_url(),
            "hover": lambda: self._hover(selector),
            "select_option": lambda: self._select_option(selector, value),
            "go_back": lambda: self._go_back(),
        }

        handler = dispatch.get(action)
        if not handler:
            valid = ", ".join(sorted(dispatch.keys()))
            return ToolResult(False, None, f"Unknown action '{action}'. Use: {valid}")

        try:
            return handler()
        except Exception as exc:
            return ToolResult(False, None, f"Browser action '{action}' failed: {exc}")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _goto(self, url: str) -> ToolResult:
        """Navigate to a URL."""
        if not url:
            return ToolResult(False, None, "No URL provided for goto action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.goto(url)
        if result.get("success"):
            title = result.get("title", "")
            return ToolResult(True, f"Navigated to {url} — page title: \"{title}\"")
        return ToolResult(False, None, f"Navigation failed: {result.get('error')}")

    def _click(self, selector: str) -> ToolResult:
        """Click an element by CSS selector."""
        if not selector:
            return ToolResult(False, None, "No selector provided for click action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.click(selector)
        if result.get("success"):
            return ToolResult(True, f"Clicked element: {selector}")
        return ToolResult(False, None, f"Click failed: {result.get('error')}")

    def _fill(self, selector: str, value: str) -> ToolResult:
        """Fill an input field with a value."""
        if not selector:
            return ToolResult(False, None, "No selector provided for fill action")
        if not value:
            return ToolResult(False, None, "No value provided for fill action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.fill(selector, value)
        if result.get("success"):
            preview = value[:50] + ("..." if len(value) > 50 else "")
            return ToolResult(True, f"Filled {selector} with: {preview}")
        return ToolResult(False, None, f"Fill failed: {result.get('error')}")

    def _type_text(self, selector: str, text: str) -> ToolResult:
        """Type text into an element character by character."""
        if not selector:
            return ToolResult(False, None, "No selector provided for type_text action")
        if not text:
            return ToolResult(False, None, "No text provided for type_text action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.type(selector, text)
        if result.get("success"):
            preview = text[:50] + ("..." if len(text) > 50 else "")
            return ToolResult(True, f"Typed into {selector}: {preview}")
        return ToolResult(False, None, f"Type failed: {result.get('error')}")

    def _press(self, key: str) -> ToolResult:
        """Press a keyboard key."""
        if not key:
            return ToolResult(False, None, "No key provided for press action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.press(key)
        if result.get("success"):
            return ToolResult(True, f"Pressed key: {key}")
        return ToolResult(False, None, f"Press failed: {result.get('error')}")

    def _get_text(self) -> ToolResult:
        """Get visible text content of the current page."""
        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.get_text()
        if result.get("success"):
            text = result.get("text", "")
            if len(text) > 2000:
                text = text[:2000] + "\n... (truncated)"
            return ToolResult(True, f"Page text:\n{text}")
        return ToolResult(False, None, f"get_text failed: {result.get('error')}")

    def _get_elements(self, selector: str) -> ToolResult:
        """List elements matching a CSS selector."""
        if not selector:
            return ToolResult(False, None, "No selector provided for get_elements action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.get_elements(selector)
        if result.get("success"):
            elements = result.get("elements", [])
            if not elements:
                return ToolResult(True, f"No elements found matching: {selector}")
            lines = []
            for i, el in enumerate(elements[:20]):  # Limit to 20
                tag = el.get("tag", "?")
                text = el.get("text", "")[:80]
                visible = el.get("visible", True)
                lines.append(f"  {i+1}. <{tag}> \"{text}\" {'(visible)' if visible else '(hidden)'}")
            return ToolResult(True, f"Elements matching '{selector}' ({len(elements)} found):\n" + "\n".join(lines))
        return ToolResult(False, None, f"get_elements failed: {result.get('error')}")

    def _screenshot(self) -> ToolResult:
        """Take a screenshot of the current page."""
        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.screenshot()
        if result.get("success"):
            path = result.get("path", "")
            return ToolResult(True, f"Browser screenshot saved to: {path}", metadata={"screenshot_path": path})
        return ToolResult(False, None, f"Screenshot failed: {result.get('error')}")

    def _wait(self, selector: str, timeout: int) -> ToolResult:
        """Wait for an element to appear on the page."""
        if not selector:
            return ToolResult(False, None, "No selector provided for wait action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.wait_for_selector(selector, timeout=timeout)
        if result.get("success"):
            return ToolResult(True, f"Element appeared: {selector}")
        return ToolResult(False, None, f"Timed out waiting for '{selector}': {result.get('error')}")

    def _evaluate(self, script: str) -> ToolResult:
        """Run JavaScript on the page and return the result."""
        if not script:
            return ToolResult(False, None, "No script provided for evaluate action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.evaluate(script)
        if result.get("success"):
            value = result.get("result", None)
            return ToolResult(True, f"JavaScript result: {str(value)[:2000]}")
        return ToolResult(False, None, f"evaluate failed: {result.get('error')}")

    def _reload(self) -> ToolResult:
        """Reload the current page."""
        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.reload()
        if result.get("success"):
            title = result.get("title", "")
            return ToolResult(True, f"Page reloaded — title: \"{title}\"")
        return ToolResult(False, None, f"Reload failed: {result.get('error')}")

    def _get_url(self) -> ToolResult:
        """Get the current page URL."""
        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.get_url()
        if result.get("success"):
            return ToolResult(True, f"Current URL: {result.get('url', '')}")
        return ToolResult(False, None, f"get_url failed: {result.get('error')}")

    def _hover(self, selector: str) -> ToolResult:
        """Hover over an element by CSS selector."""
        if not selector:
            return ToolResult(False, None, "No selector provided for hover action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.hover(selector)
        if result.get("success"):
            return ToolResult(True, f"Hovered over: {selector}")
        return ToolResult(False, None, f"Hover failed: {result.get('error')}")

    def _select_option(self, selector: str, value: str) -> ToolResult:
        """Select an option from a dropdown element."""
        if not selector:
            return ToolResult(False, None, "No selector provided for select_option action")
        if not value:
            return ToolResult(False, None, "No value provided for select_option action")

        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.select_option(selector, value)
        if result.get("success"):
            return ToolResult(True, f"Selected '{value}' in {selector}")
        return ToolResult(False, None, f"select_option failed: {result.get('error')}")

    def _go_back(self) -> ToolResult:
        """Navigate back in browser history."""
        err = self._ensure_browser()
        if err:
            return err

        result = self._browser.go_back()
        if result.get("success"):
            title = result.get("title", "")
            url = result.get("url", "")
            return ToolResult(True, f"Navigated back to: {url} — title: \"{title}\"")
        return ToolResult(False, None, f"go_back failed: {result.get('error')}")
