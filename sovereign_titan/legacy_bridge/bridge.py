"""LegacyIntegrationBridge -- main orchestrator class.

Extracted from sovereign_titan_v101_unified.py lines 9561-9829.
"""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from sovereign_titan.legacy_bridge.config import DEFAULT_CONFIG, VERSION
from sovereign_titan.legacy_bridge.types import (
    ActionRequest,
    ActionType,
    DecisionRule,
    GovernanceMode,
    MatchResult,
    OCRResult,
    ScreenRegion,
    ScreenState,
)
from sovereign_titan.legacy_bridge.audit import AuditLogger
from sovereign_titan.legacy_bridge.screen import ScreenReader
from sovereign_titan.legacy_bridge.controller import ActionController
from sovereign_titan.legacy_bridge.governance import GovernanceProtocol
from sovereign_titan.legacy_bridge.data_entry import HighFrequencyDataEntry


class LegacyIntegrationBridge:
    """
    Legacy Integration Bridge - Main orchestrator class.

    Provides a unified interface for AI agents to interact with
    legacy desktop applications through:

    - Screen reading (OCR, image matching)
    - Action execution (mouse, keyboard)
    - Governance (decision matrix, review queue)
    - High-frequency data entry
    - Comprehensive audit logging
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or DEFAULT_CONFIG
        self.version = VERSION
        self.start_time = time.time()

        self.logger = logging.getLogger("LegacyBridge")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        self.logger.info(f"Initializing Legacy Integration Bridge v{VERSION}")

        # ==============================================================
        # Initialize Components
        # ==============================================================

        # Audit Logger
        self.audit = AuditLogger(
            self.config.get("governance", {}).get("audit_logging", {})
        )

        # Screen Reader (The "Eyes")
        self.screen_reader = ScreenReader(
            self.config.get("screen_reader", {}),
            self.audit,
        )

        # Action Controller (The "Hands")
        self.action_controller = ActionController(
            self.config.get("action_controller", {}),
            self.screen_reader,
            self.audit,
        )

        # Governance Protocol (The "Brain")
        self.governance = GovernanceProtocol(
            self.config.get("governance", {}),
            self.screen_reader,
            self.action_controller,
            self.audit,
        )

        # High-Frequency Data Entry
        self.high_frequency = HighFrequencyDataEntry(
            self.config.get("high_frequency_mode", {}),
            self.screen_reader,
            self.action_controller,
            self.governance,
        )

        self.logger.info("Legacy Integration Bridge initialized successfully")

    # ==================================================================
    # CONVENIENCE METHODS - Universal GUI Adapter Interface
    # ==================================================================

    def locate_and_click(self, element_image: str,
                         confidence: float = 0.8,
                         timeout: float = 10.0) -> Dict[str, Any]:
        """
        Locate element by image and click it.

        This is the primary method for interacting with any GUI element.
        Works regardless of the application's UI framework.
        """
        return self.action_controller.locate_and_click(
            element_image, confidence, timeout=timeout
        )

    def safe_keyboard_input(self, text: str,
                            verify: bool = True) -> Dict[str, Any]:
        """
        Type text with verification.

        Ensures accurate data entry through OCR verification
        and automatic retry with clipboard fallback.
        """
        return self.action_controller.safe_keyboard_input(text, verify)

    def read_screen(self, region: Optional[ScreenRegion] = None) -> ScreenState:
        """
        Capture and analyze current screen state.

        Returns comprehensive screen analysis including:
        - OCR text extraction
        - UI element detection
        - Screen hash for change detection
        """
        return self.screen_reader.get_screen_state()

    def find_text(self, pattern: str) -> List[OCRResult]:
        """Find text on screen matching pattern."""
        state = self.screen_reader.get_screen_state()
        return state.find_text(pattern)

    def wait_for_text(self, pattern: str, timeout: float = 30.0) -> Optional[OCRResult]:
        """Wait for text to appear on screen."""
        return self.screen_reader.wait_for_text(pattern, timeout)

    def wait_for_image(self, template: str, timeout: float = 30.0) -> Optional[MatchResult]:
        """Wait for image to appear on screen."""
        return self.screen_reader.wait_for_image(template, timeout)

    # ==================================================================
    # ACTION SUBMISSION WITH GOVERNANCE
    # ==================================================================

    def submit_action(self, action_type: ActionType,
                      parameters: Dict[str, Any],
                      context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Submit an action through the full governance pipeline.

        All actions go through:
        1. Safety checks
        2. Rate limiting
        3. Decision matrix evaluation
        4. Review queue (for commit actions)
        5. Execution
        6. Verification
        """
        action = ActionRequest(
            id=str(uuid.uuid4())[:12],
            action_type=action_type,
            parameters=parameters,
        )

        return self.governance.process_action(action, context)

    def click(self, x: int, y: int, **kwargs) -> Dict[str, Any]:
        """Governed click action."""
        return self.submit_action(
            ActionType.CLICK,
            {"x": x, "y": y, **kwargs},
        )

    def type_text(self, text: str, verify: bool = True) -> Dict[str, Any]:
        """Governed type action."""
        return self.submit_action(
            ActionType.TYPE,
            {"text": text, "verify": verify},
        )

    def commit(self, action_name: str,
               nested_action: ActionType,
               nested_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Submit a commit-type action that requires approval.

        Examples: Save, Submit, Send, Delete, Confirm
        """
        return self.submit_action(
            ActionType.COMMIT,
            {
                "action_name": action_name,
                "nested_action_type": nested_action.value,
                "nested_params": nested_params,
            },
        )

    # ==================================================================
    # HIGH-FREQUENCY DATA ENTRY
    # ==================================================================

    def enter_data_batch(self, data: List[Dict[str, Any]],
                         field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """
        Enter a batch of data records.

        Optimized for high-frequency scenarios like accounting
        data entry or order processing.
        """
        return self.high_frequency.enter_data_batch(data, field_mapping)

    def register_field(self, name: str, **kwargs) -> None:
        """Register a field template for high-frequency data entry."""
        self.high_frequency.register_field_template(name, **kwargs)

    # ==================================================================
    # GOVERNANCE CONTROLS
    # ==================================================================

    def set_mode(self, mode: str) -> None:
        """
        Set governance mode.

        Modes:
        - "low_latency": Auto-approve most actions
        - "standard": Review commit actions only
        - "strict": Review all significant actions
        """
        self.governance.set_mode(GovernanceMode(mode))

    def pause(self) -> None:
        """Pause all automated actions."""
        self.governance.pause()

    def resume(self) -> None:
        """Resume automated actions."""
        self.governance.resume()

    def emergency_stop(self) -> None:
        """Trigger emergency stop."""
        self.governance.trigger_emergency_stop()

    def get_pending_reviews(self) -> List[ActionRequest]:
        """Get actions pending human review."""
        return self.governance.review_queue.get_pending()

    def approve_action(self, action_id: str, approver: str = "human") -> bool:
        """Approve a pending action."""
        return self.governance.review_queue.approve(action_id, approver)

    def reject_action(self, action_id: str, reason: str = "") -> bool:
        """Reject a pending action."""
        return self.governance.review_queue.reject(action_id, reason=reason)

    def add_decision_rule(self, rule: DecisionRule) -> None:
        """Add a rule to the decision matrix."""
        self.governance.decision_matrix.add_rule(rule)

    # ==================================================================
    # STATUS & STATISTICS
    # ==================================================================

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "version": self.version,
            "uptime_seconds": time.time() - self.start_time,
            "governance": self.governance.get_stats(),
            "screen_reader": self.screen_reader.get_stats(),
            "action_controller": self.action_controller.get_stats(),
            "high_frequency": self.high_frequency.get_stats(),
            "audit": self.audit.get_session_stats(),
        }

    def shutdown(self) -> None:
        """Graceful shutdown."""
        self.logger.info("Shutting down Legacy Integration Bridge...")
        self.audit.flush()
        self.logger.info("Shutdown complete")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()
        return False
