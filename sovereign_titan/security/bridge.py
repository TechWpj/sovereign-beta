from __future__ import annotations

import logging
from typing import Any, Dict

from sovereign_titan.security.kernel import SecurityKernel
from sovereign_titan.security.decorators import pre_authorized


class SecuredLegacyBridge:
    """
    Wrapper around LegacyIntegrationBridge with SecurityKernel enforcement.

    All bridge actions flow through security checks.
    """

    def __init__(self, security_kernel: SecurityKernel,
                 legacy_bridge: Any):  # Type would be LegacyIntegrationBridge
        self._security_kernel = security_kernel
        self._bridge = legacy_bridge
        self.logger = logging.getLogger("SecuredBridge")

    @pre_authorized("click")
    def locate_and_click(self, element_image: str,
                        confidence: float = 0.8,
                        **kwargs) -> Dict[str, Any]:
        """Security-wrapped click action."""
        pre_auth = kwargs.get('_pre_authorized', False)

        if not pre_auth and kwargs.get('_requires_review'):
            # Queue for review
            return {
                "success": False,
                "status": "pending_review",
                "message": "Click action requires approval"
            }

        # Execute via bridge
        return self._bridge.locate_and_click(element_image, confidence)

    @pre_authorized("keyboard")
    def safe_keyboard_input(self, text: str,
                           verify: bool = True,
                           **kwargs) -> Dict[str, Any]:
        """Security-wrapped keyboard input."""
        pre_auth = kwargs.get('_pre_authorized', False)

        if not pre_auth and kwargs.get('_requires_review'):
            return {
                "success": False,
                "status": "pending_review",
                "message": "Keyboard input requires approval"
            }

        return self._bridge.safe_keyboard_input(text, verify)

    def read_screen(self):
        """Screen reading is always allowed (read-only)."""
        return self._bridge.read_screen()

    def emergency_stop(self):
        """Emergency stop - always allowed."""
        session = self._security_kernel.get_current_session()
        if session:
            self._security_kernel.trigger_emergency_stop(session, "Bridge emergency stop")
        return self._bridge.emergency_stop()
