"""Automation flow system — deterministic browser automation engine."""
from sovereign_titan.automation.engine import AutomationEngine, AutomationTask, AutomationState
from sovereign_titan.automation.field_map import FIELD_MAP, AUTOCOMPLETE_MAP, map_fields_to_profile

__all__ = [
    "AutomationEngine",
    "AutomationTask",
    "AutomationState",
    "FIELD_MAP",
    "AUTOCOMPLETE_MAP",
    "map_fields_to_profile",
]
