from __future__ import annotations

import logging
import os
import shutil
import tempfile
from pathlib import Path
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

    def __init__(self, headless: bool = True, browser_type: str = "chromium",
                 use_chrome_profile: bool = False):
        self.headless = headless
        self.browser_type = browser_type
        self.use_chrome_profile = use_chrome_profile
        self.logger = logging.getLogger("BrowserController")

        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None
        self.page: Any = None
        self._temp_profile_dir: Optional[str] = None
        self._is_persistent: bool = False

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

            launch_args = []
            if not self.headless:
                launch_args.append("--start-maximized")

            # Use the user's actual Chrome profile for Google sign-in support.
            # We copy the real Chrome profile to an automation directory so
            # the original stays unlocked for normal browsing.  Cookies and
            # sessions are preserved, so Google OAuth "just works".
            if self.use_chrome_profile and self.browser_type == "chromium":
                chrome_user_data = Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "User Data"
                automation_dir = Path.home() / ".sovereign" / "automation_profile"
                automation_dir.mkdir(parents=True, exist_ok=True)

                # Only seed the automation profile on first creation.
                # Chrome cookies are encrypted per-profile and cannot be
                # transferred, so we only copy Preferences for initial setup.
                # After the first manual Google sign-in, the persistent context
                # stores its own session cookies that survive across runs.
                dst_default = automation_dir / "Default"
                first_run = not dst_default.exists()
                if first_run:
                    self.logger.info("First-run: seeding automation profile preferences...")
                    dst_default.mkdir(parents=True, exist_ok=True)
                    src_default = chrome_user_data / "Default"
                    for name in ("Preferences", "Secure Preferences"):
                        src_file = src_default / name
                        dst_file = dst_default / name
                        if src_file.exists():
                            try:
                                shutil.copy2(str(src_file), str(dst_file))
                            except Exception as exc:
                                self.logger.debug("Could not copy %s: %s", name, exc)
                    # Copy Local State to parent dir
                    ls_src = chrome_user_data / "Local State"
                    if ls_src.exists():
                        try:
                            shutil.copy2(str(ls_src), str(automation_dir / "Local State"))
                        except Exception:
                            pass

                # Disable automation detection flags so Google doesn't block
                # sign-in with "browser may not be secure" warning.
                launch_args.extend([
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--no-first-run",
                    "--disable-features=AutomationControlled",
                ])

                self.context = self.playwright.chromium.launch_persistent_context(
                    str(automation_dir),
                    headless=self.headless,
                    channel="chrome",
                    args=launch_args,
                    no_viewport=not self.headless,
                    viewport={"width": 1280, "height": 720} if self.headless else None,
                    ignore_default_args=["--enable-automation"],
                )
                self.browser = None  # persistent context has no separate browser
                self._is_persistent = True
                self.page = self.context.pages[0] if self.context.pages else self.context.new_page()

                # Remove navigator.webdriver flag that Google uses to detect automation
                self.context.add_init_script(
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                )

                # Listen for new pages (OAuth popups, new tabs) so we can switch
                self.context.on("page", self._on_new_page)

                self._initialized = True
                self.logger.info("Browser started with persistent automation profile at %s", automation_dir)
                return {"success": True, "browser": "chrome (persistent profile)"}

            if self.browser_type == "firefox":
                self.browser = self.playwright.firefox.launch(headless=self.headless)
            elif self.browser_type == "webkit":
                self.browser = self.playwright.webkit.launch(headless=self.headless)
            else:
                self.browser = self.playwright.chromium.launch(
                    headless=self.headless,
                    args=launch_args,
                )

            # In headed mode, use no_viewport so the browser fills its window
            if not self.headless:
                self.context = self.browser.new_context(no_viewport=True)
            else:
                self.context = self.browser.new_context(
                    viewport={"width": 1280, "height": 720}
                )
            self.page = self.context.new_page()

            self._initialized = True
            self.logger.info(f"Browser started: {self.browser_type}")

            return {"success": True, "browser": self.browser_type}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _on_new_page(self, page: Any) -> None:
        """Callback when a new page/tab opens (e.g. OAuth popup).

        Automatically switch ``self.page`` to the newest page so subsequent
        actions target the correct tab.
        """
        self.logger.info("New page opened: %s", page.url)
        self.page = page

    def ensure_active_page(self) -> None:
        """Make sure ``self.page`` points to a live, active page.

        In persistent-context mode, pages can close or new ones can open
        (e.g. during OAuth redirects).  This finds the best candidate:
        the last page in ``context.pages`` that is still open.
        """
        if not self._initialized or not self.context:
            return
        try:
            # Quick check — if current page is alive, keep it
            _ = self.page.url
            return
        except Exception:
            pass
        # Current page is dead — find a live one
        try:
            pages = self.context.pages
            if pages:
                self.page = pages[-1]
                self.logger.info("Switched to active page: %s", self.page.url)
            else:
                self.page = self.context.new_page()
                self.logger.info("All pages closed — opened new blank page")
        except Exception as exc:
            self.logger.error("Could not recover active page: %s", exc)

    def stop(self) -> None:
        """Stop the browser."""
        try:
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
            # Clean up temp profile dir
            if self._temp_profile_dir:
                try:
                    shutil.rmtree(self._temp_profile_dir, ignore_errors=True)
                except Exception:
                    pass
                self._temp_profile_dir = None

            self._initialized = False
            self._is_persistent = False
            self.logger.info("Browser stopped")
        except Exception as e:
            self.logger.error(f"Error stopping browser: {e}")

    def goto(self, url: str, wait_until: str = "domcontentloaded") -> Dict[str, Any]:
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

        self.ensure_active_page()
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

        self.ensure_active_page()
        try:
            self.page.click(selector)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        """Fill an input field."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        self.ensure_active_page()
        try:
            self.page.fill(selector, value)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def type(self, selector: str, text: str, delay: int = 50) -> Dict[str, Any]:
        """Type text into an element with delay between keystrokes."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        self.ensure_active_page()
        try:
            self.page.type(selector, text, delay=delay)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def press(self, key: str) -> Dict[str, Any]:
        """Press a key."""
        if not self._initialized:
            return {"success": False, "error": "Browser not started"}

        self.ensure_active_page()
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

        self.ensure_active_page()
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

        self.ensure_active_page()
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

        self.ensure_active_page()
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
