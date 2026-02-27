from __future__ import annotations

import logging
import tempfile
from typing import Any, Dict, List, Optional

try:
    from playwright.sync_api import sync_playwright
    from playwright.async_api import async_playwright  # noqa: F401
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    sync_playwright = None  # type: ignore[assignment,misc]
    async_playwright = None  # type: ignore[assignment,misc]


class BrowserController:
    """
    Browser automation using Playwright.

    Capabilities:
    - Navigate to URLs
    - Click elements
    - Fill forms
    - Extract content
    - Take screenshots
    - Execute JavaScript
    """

    def __init__(self, headless: bool = True, browser_type: str = "chromium"):
        self.headless = headless
        self.browser_type = browser_type
        self.logger = logging.getLogger("BrowserController")

        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None
        self.page: Any = None

        self._initialized = False

    @property
    def available(self) -> bool:
        return PLAYWRIGHT_AVAILABLE

    def start(self) -> Dict[str, Any]:
        """Start the browser."""
        if not self.available:
            return {"success": False, "error": "Playwright not available. Install: pip install playwright && playwright install"}

        try:
            self.playwright = sync_playwright().start()

            if self.browser_type == "firefox":
                self.browser = self.playwright.firefox.launch(headless=self.headless)
            elif self.browser_type == "webkit":
                self.browser = self.playwright.webkit.launch(headless=self.headless)
            else:
                self.browser = self.playwright.chromium.launch(headless=self.headless)

            self.context = self.browser.new_context(
                viewport={"width": 1280, "height": 720}
            )
            self.page = self.context.new_page()

            self._initialized = True
            self.logger.info(f"Browser started: {self.browser_type}")

            return {"success": True, "browser": self.browser_type}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def stop(self) -> None:
        """Stop the browser."""
        try:
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()

            self._initialized = False
            self.logger.info("Browser stopped")
        except Exception as e:
            self.logger.error(f"Error stopping browser: {e}")

    def goto(self, url: str, wait_until: str = "networkidle") -> Dict[str, Any]:
        """
        Navigate to a URL.

        Args:
            url: URL to navigate to
            wait_until: 'load', 'domcontentloaded', 'networkidle'
        """
        if not self._initialized:
            result = self.start()
            if not result["success"]:
                return result

        try:
            self.page.goto(url, wait_until=wait_until)
            return {
                "success": True,
                "url": self.page.url,
                "title": self.page.title()
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def click(self, selector: str) -> Dict[str, Any]:
        """Click an element by selector."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.click(selector)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        """Fill an input field."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.fill(selector, value)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def type(self, selector: str, text: str, delay: int = 50) -> Dict[str, Any]:
        """Type text into an element with delay between keystrokes."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.type(selector, text, delay=delay)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def press(self, key: str) -> Dict[str, Any]:
        """Press a key."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.keyboard.press(key)
            return {"success": True, "key": key}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def screenshot(self, path: Optional[str] = None,
                   full_page: bool = False) -> Dict[str, Any]:
        """Take a screenshot."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            path = path or tempfile.mktemp(suffix=".png")
            self.page.screenshot(path=path, full_page=full_page)
            return {"success": True, "path": path}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_content(self) -> Dict[str, Any]:
        """Get page HTML content."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            return {
                "success": True,
                "html": self.page.content(),
                "url": self.page.url,
                "title": self.page.title()
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_text(self) -> Dict[str, Any]:
        """Get visible text content."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            text = self.page.inner_text("body")
            return {
                "success": True,
                "text": text,
                "url": self.page.url
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def evaluate(self, script: str) -> Dict[str, Any]:
        """Execute JavaScript and return result."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            result = self.page.evaluate(script)
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def wait_for_selector(self, selector: str, timeout: int = 30000) -> Dict[str, Any]:
        """Wait for an element to appear."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.wait_for_selector(selector, timeout=timeout)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def reload(self) -> Dict[str, Any]:
        """Reload the current page."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.reload()
            return {"success": True, "url": self.page.url, "title": self.page.title()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_url(self) -> Dict[str, Any]:
        """Get the current page URL."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            return {"success": True, "url": self.page.url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def hover(self, selector: str) -> Dict[str, Any]:
        """Hover over an element by selector."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.hover(selector)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def select_option(self, selector: str, value: str) -> Dict[str, Any]:
        """Select an option from a dropdown by value."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.select_option(selector, value)
            return {"success": True, "selector": selector, "value": value}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def go_back(self) -> Dict[str, Any]:
        """Navigate back in browser history."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            self.page.go_back()
            return {"success": True, "url": self.page.url, "title": self.page.title()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_elements(self, selector: str) -> Dict[str, Any]:
        """Get information about matching elements."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        try:
            elements = self.page.query_selector_all(selector)

            element_info: List[Dict[str, Any]] = []
            for el in elements[:20]:  # Limit to 20
                info = {
                    "tag": el.evaluate("el => el.tagName.toLowerCase()"),
                    "text": el.inner_text()[:100] if el.inner_text() else "",
                    "visible": el.is_visible()
                }
                element_info.append(info)

            return {
                "success": True,
                "count": len(elements),
                "elements": element_info
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
