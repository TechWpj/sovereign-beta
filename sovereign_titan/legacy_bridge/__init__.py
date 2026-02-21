"""Legacy Integration Bridge -- enterprise RPA framework for AI-driven desktop automation.

Provides screen reading, action execution, governance, and high-frequency
data entry for legacy desktop applications.
"""
from __future__ import annotations

from sovereign_titan.legacy_bridge.types import (
    ActionRequest,
    ActionStatus,
    ActionType,
    AuditLogEntry,
    DecisionRule,
    GovernanceMode,
    MatchResult,
    OCRResult,
    ScreenRegion,
    ScreenRegionType,
    ScreenState,
)
from sovereign_titan.legacy_bridge.config import DEFAULT_CONFIG, VERSION
from sovereign_titan.legacy_bridge.audit import AuditLogger
from sovereign_titan.legacy_bridge.screen import ScreenReader
from sovereign_titan.legacy_bridge.controller import ActionController
from sovereign_titan.legacy_bridge.review import ReviewQueue
from sovereign_titan.legacy_bridge.decision import DecisionMatrix
from sovereign_titan.legacy_bridge.governance import GovernanceProtocol
from sovereign_titan.legacy_bridge.data_entry import HighFrequencyDataEntry
from sovereign_titan.legacy_bridge.bridge import LegacyIntegrationBridge

__all__ = [
    # Types / enums / dataclasses
    "ActionRequest",
    "ActionStatus",
    "ActionType",
    "AuditLogEntry",
    "DecisionRule",
    "GovernanceMode",
    "MatchResult",
    "OCRResult",
    "ScreenRegion",
    "ScreenRegionType",
    "ScreenState",
    # Config
    "DEFAULT_CONFIG",
    "VERSION",
    # Classes
    "AuditLogger",
    "ScreenReader",
    "ActionController",
    "ReviewQueue",
    "DecisionMatrix",
    "GovernanceProtocol",
    "HighFrequencyDataEntry",
    "LegacyIntegrationBridge",
]
