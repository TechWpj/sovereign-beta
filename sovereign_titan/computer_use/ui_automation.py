"""UI Automation Controller — pywinauto wrapper for accessibility tree interaction.

Provides structured access to Windows UI elements via the UIA backend,
enabling click, type, and inspection of desktop application controls.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("UIAutomation")

try:
    import pywinauto
    from pywinauto import Application as PwaApp
    PYWINAUTO_AVAILABLE = True
except ImportError:
    PYWINAUTO_AVAILABLE = False
    PwaApp = None  # type: ignore[assignment,misc]


class UIAutomationController:
    """Wraps pywinauto UIA backend for structured UI element interaction."""

    MAX_CONTROLS = 100  # Cap element enumeration to prevent slowdowns

    def __init__(self) -> None:
        self.available = PYWINAUTO_AVAILABLE
        if not self.available:
            logger.warning("pywinauto not installed — UI automation disabled")

    def get_focused_window_controls(self) -> Dict[str, Any]:
        """Return the accessibility tree of the currently focused window.

        Returns dict with 'success', 'window_title', and 'controls' list.
        Each control has: control_type, text, automation_id, rect.
        """
        if not self.available:
            return {"success": False, "error": "pywinauto not installed"}

        try:
            from pywinauto import Desktop

            desktop = Desktop(backend="uia")
            focused = desktop.window(active_only=True)
            wrapper = focused.wrapper_object()
            title = wrapper.window_text()

            controls = []
            for child in wrapper.descendants():
                if len(controls) >= self.MAX_CONTROLS:
                    break
                try:
                    rect = child.rectangle()
                    controls.append({
                        "control_type": child.element_info.control_type or "",
                        "text": child.window_text() or "",
                        "automation_id": child.element_info.automation_id or "",
                        "rect": {
                            "left": rect.left, "top": rect.top,
                            "right": rect.right, "bottom": rect.bottom,
                        },
                    })
                except Exception:
                    continue

            return {
                "success": True,
                "window_title": title,
                "controls": controls,
                "count": len(controls),
                "truncated": len(controls) >= self.MAX_CONTROLS,
            }

        except Exception as exc:
            logger.error("get_focused_window_controls failed: %s", exc)
            return {"success": False, "error": str(exc)}

    def find_element(
        self,
        title: Optional[str] = None,
        control_type: Optional[str] = None,
        automation_id: Optional[str] = None,
        window_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Find a specific UI element by accessibility properties.

        Returns dict with 'success', 'element' (text, rect, control_type).
        """
        if not self.available:
            return {"success": False, "error": "pywinauto not installed"}

        try:
            app = self._connect_window(window_title)
            if app is None:
                return {"success": False, "error": f"Window not found: {window_title}"}

            dlg = app.top_window()
            criteria: Dict[str, Any] = {}
            if title:
                criteria["title"] = title
            if control_type:
                criteria["control_type"] = control_type
            if automation_id:
                criteria["auto_id"] = automation_id

            if not criteria:
                return {"success": False, "error": "No search criteria provided"}

            element = dlg.child_window(**criteria)
            wrapper = element.wrapper_object()
            rect = wrapper.rectangle()

            return {
                "success": True,
                "element": {
                    "text": wrapper.window_text(),
                    "control_type": wrapper.element_info.control_type,
                    "automation_id": wrapper.element_info.automation_id,
                    "rect": {
                        "left": rect.left, "top": rect.top,
                        "right": rect.right, "bottom": rect.bottom,
                    },
                },
            }

        except Exception as exc:
            logger.error("find_element failed: %s", exc)
            return {"success": False, "error": str(exc)}

    def click_element(
        self,
        title: Optional[str] = None,
        automation_id: Optional[str] = None,
        control_type: Optional[str] = None,
        window_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Click a UI element found by accessibility properties."""
        if not self.available:
            return {"success": False, "error": "pywinauto not installed"}

        try:
            app = self._connect_window(window_title)
            if app is None:
                return {"success": False, "error": f"Window not found: {window_title}"}

            dlg = app.top_window()
            criteria: Dict[str, Any] = {}
            if title:
                criteria["title"] = title
            if control_type:
                criteria["control_type"] = control_type
            if automation_id:
                criteria["auto_id"] = automation_id

            element = dlg.child_window(**criteria)
            element.click_input()

            return {"success": True, "action": "click", "target": title or automation_id or ""}

        except Exception as exc:
            logger.error("click_element failed: %s", exc)
            return {"success": False, "error": str(exc)}

    def type_into_element(
        self,
        text: str,
        title: Optional[str] = None,
        automation_id: Optional[str] = None,
        window_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Type text into a specific UI element."""
        if not self.available:
            return {"success": False, "error": "pywinauto not installed"}

        try:
            app = self._connect_window(window_title)
            if app is None:
                return {"success": False, "error": f"Window not found: {window_title}"}

            dlg = app.top_window()
            criteria: Dict[str, Any] = {}
            if title:
                criteria["title"] = title
            if automation_id:
                criteria["auto_id"] = automation_id

            element = dlg.child_window(**criteria)
            element.type_keys(text, with_spaces=True)

            return {"success": True, "action": "type", "text": text[:50]}

        except Exception as exc:
            logger.error("type_into_element failed: %s", exc)
            return {"success": False, "error": str(exc)}

    def _connect_window(self, window_title: Optional[str] = None) -> Optional[Any]:
        """Connect to a window by title, or the active window."""
        try:
            if window_title:
                app = PwaApp(backend="uia").connect(title_re=f".*{window_title}.*", timeout=5)
            else:
                from pywinauto import Desktop
                desktop = Desktop(backend="uia")
                focused = desktop.window(active_only=True)
                app = PwaApp(backend="uia").connect(handle=focused.handle)
            return app
        except Exception as exc:
            logger.debug("Window connect failed: %s", exc)
            return None
