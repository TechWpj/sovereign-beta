"""Legacy Bridge type definitions -- enums, named tuples, and dataclasses.

Extracted from sovereign_titan_v101_unified.py lines 6785-7009.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, NamedTuple, Optional, Tuple


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ActionType(Enum):
    """Types of actions the system can perform."""
    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    TYPE = "type"
    KEY_PRESS = "key_press"
    KEY_COMBO = "key_combo"
    SCROLL = "scroll"
    DRAG = "drag"
    MOVE = "move"
    WAIT = "wait"
    SCREENSHOT = "screenshot"
    OCR_READ = "ocr_read"
    COMMIT = "commit"  # Special action requiring approval


class ActionStatus(Enum):
    """Status of an action in the review queue."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class GovernanceMode(Enum):
    """Governance strictness levels."""
    LOW_LATENCY = "low_latency"    # Auto-approve most actions
    STANDARD = "standard"          # Review commits only
    STRICT = "strict"              # Review all significant actions


class ScreenRegionType(Enum):
    """Types of screen regions for analysis."""
    TEXT_FIELD = "text_field"
    BUTTON = "button"
    CHECKBOX = "checkbox"
    DROPDOWN = "dropdown"
    TABLE = "table"
    LABEL = "label"
    NUMERIC_FIELD = "numeric_field"
    DATE_FIELD = "date_field"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Named tuples
# ---------------------------------------------------------------------------

class MatchResult(NamedTuple):
    """Result of image template matching."""
    found: bool
    x: int
    y: int
    width: int
    height: int
    confidence: float
    center_x: int
    center_y: int


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class ScreenRegion:
    """Represents a region on the screen."""
    x: int
    y: int
    width: int
    height: int
    region_type: ScreenRegionType = ScreenRegionType.UNKNOWN
    label: Optional[str] = None

    @property
    def center(self) -> Tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)

    @property
    def bounds(self) -> Tuple[int, int, int, int]:
        return (self.x, self.y, self.x + self.width, self.y + self.height)

    def contains(self, x: int, y: int) -> bool:
        return (self.x <= x < self.x + self.width and
                self.y <= y < self.y + self.height)


@dataclass
class OCRResult:
    """Result of OCR text extraction."""
    text: str
    confidence: float
    region: ScreenRegion
    raw_data: Optional[Dict[str, Any]] = None
    timestamp: float = field(default_factory=time.time)

    @property
    def is_numeric(self) -> bool:
        cleaned = self.text.replace(",", "").replace(".", "").replace("-", "").strip()
        return cleaned.isdigit() or self._is_decimal()

    def _is_decimal(self) -> bool:
        try:
            float(self.text.replace(",", ""))
            return True
        except ValueError:
            return False

    def as_number(self) -> Optional[float]:
        if self.is_numeric:
            try:
                return float(self.text.replace(",", ""))
            except ValueError:
                return None
        return None


@dataclass
class ScreenState:
    """Complete state of a screen capture."""
    screenshot_path: str
    timestamp: float
    ocr_results: List[OCRResult]
    detected_regions: List[ScreenRegion]
    screen_hash: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def find_text(self, pattern: str, case_sensitive: bool = False) -> List[OCRResult]:
        """Find OCR results matching a pattern."""
        results: List[OCRResult] = []
        flags = 0 if case_sensitive else re.IGNORECASE
        regex = re.compile(pattern, flags)

        for result in self.ocr_results:
            if regex.search(result.text):
                results.append(result)

        return results

    def get_field_value(self, label: str) -> Optional[OCRResult]:
        """Get field value by its label (looks for text to the right or below label)."""
        label_results = self.find_text(label)
        if not label_results:
            return None

        label_region = label_results[0].region

        # Look for value to the right or below
        candidates: List[Tuple[OCRResult, int]] = []
        for result in self.ocr_results:
            if result == label_results[0]:
                continue

            r = result.region
            # Check if to the right (within 200px, same vertical level)
            if (r.x > label_region.x + label_region.width and
                    r.x < label_region.x + label_region.width + 200 and
                    abs(r.y - label_region.y) < 30):
                candidates.append((result, r.x - label_region.x))
            # Check if below (within 50px, same horizontal level)
            elif (r.y > label_region.y + label_region.height and
                  r.y < label_region.y + label_region.height + 50 and
                  abs(r.x - label_region.x) < 50):
                candidates.append((result, r.y - label_region.y))

        if candidates:
            # Return closest candidate
            candidates.sort(key=lambda x: x[1])
            return candidates[0][0]

        return None


@dataclass
class ActionRequest:
    """Request for an action to be executed."""
    id: str
    action_type: ActionType
    parameters: Dict[str, Any]
    status: ActionStatus = ActionStatus.PENDING
    created_at: float = field(default_factory=time.time)
    executed_at: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    requires_approval: bool = False
    approval_reason: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[float] = None
    pre_state: Optional[ScreenState] = None
    post_state: Optional[ScreenState] = None
    audit_id: Optional[str] = None

    @property
    def is_commit_action(self) -> bool:
        return self.action_type == ActionType.COMMIT

    @property
    def elapsed_time(self) -> Optional[float]:
        if self.executed_at:
            return self.executed_at - self.created_at
        return None


@dataclass
class DecisionRule:
    """Rule for the decision matrix."""
    id: str
    name: str
    condition: str  # Python expression to evaluate
    action: str  # "approve", "reject", "escalate", "warn"
    priority: int = 0
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditLogEntry:
    """Entry for the audit log."""
    id: str
    timestamp: float
    action_type: str
    action_id: Optional[str]
    status: str
    details: Dict[str, Any]
    screenshot_path: Optional[str] = None
    ocr_data: Optional[Dict[str, Any]] = None
    user: Optional[str] = None
    session_id: Optional[str] = None
