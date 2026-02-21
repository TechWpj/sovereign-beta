"""HighFrequencyDataEntry -- optimized batch data entry.

Extracted from sovereign_titan_v101_unified.py lines 9333-9555.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Any, Dict, List, Optional

from sovereign_titan.legacy_bridge.screen import ScreenReader
from sovereign_titan.legacy_bridge.controller import ActionController
from sovereign_titan.legacy_bridge.governance import GovernanceProtocol


class HighFrequencyDataEntry:
    """
    High-Frequency Data Entry Optimizer.

    Specialized for rapid, accurate data entry scenarios like:
    - Accounting data entry
    - Order management
    - Form filling at scale

    Features:
    - Batch processing
    - Predictive field detection
    - Parallel OCR
    - Optimized typing strategies
    """

    def __init__(self, config: Dict[str, Any],
                 screen_reader: ScreenReader,
                 action_controller: ActionController,
                 governance: GovernanceProtocol):
        self.config = config
        self.screen_reader = screen_reader
        self.action_controller = action_controller
        self.governance = governance
        self.logger = logging.getLogger("LegacyBridge.HighFrequency")

        self.enabled = config.get("enabled", False)
        self.batch_size = config.get("batch_size", 100)
        self.parallel_ocr = config.get("parallel_ocr", True)
        self.predictive_caching = config.get("predictive_caching", True)
        self.skip_visual_verification = config.get("skip_visual_verification", False)
        self.optimized_typing = config.get("optimized_typing", True)

        # Field templates cache
        self._field_templates: Dict[str, Dict] = {}

        # Performance tracking
        self.stats: Dict[str, Any] = {
            "entries_processed": 0,
            "batch_jobs": 0,
            "avg_entry_time_ms": 0,
            "errors": 0,
        }

    # ------------------------------------------------------------------
    # Field templates
    # ------------------------------------------------------------------

    def register_field_template(self, field_name: str,
                                template_image: Optional[str] = None,
                                tab_order: Optional[int] = None,
                                field_type: str = "text",
                                validation: Optional[str] = None) -> None:
        """
        Register a field template for fast data entry.

        Args:
            field_name: Unique field identifier
            template_image: Path to template image
            tab_order: Position in tab order (for tab-based navigation)
            field_type: "text", "numeric", "date", "dropdown"
            validation: Regex pattern for validation
        """
        self._field_templates[field_name] = {
            "image": template_image,
            "tab_order": tab_order,
            "type": field_type,
            "validation": validation,
            "last_position": None,
        }

    # ------------------------------------------------------------------
    # Batch processing
    # ------------------------------------------------------------------

    def enter_data_batch(self, data_rows: List[Dict[str, Any]],
                         field_mapping: Dict[str, str],
                         submit_after_each: bool = True) -> Dict[str, Any]:
        """
        Process a batch of data entries.

        Args:
            data_rows: List of data dictionaries
            field_mapping: Maps data keys to field names
            submit_after_each: Whether to submit after each row

        Returns:
            Batch processing results
        """
        results: Dict[str, Any] = {
            "success": True,
            "total_rows": len(data_rows),
            "processed": 0,
            "failed": 0,
            "errors": [],
        }

        self.stats["batch_jobs"] += 1
        start_time = time.time()

        for i, row in enumerate(data_rows):
            row_result = self._enter_single_row(row, field_mapping)

            if row_result["success"]:
                results["processed"] += 1

                if submit_after_each:
                    # Submit/confirm the entry
                    self._submit_entry()
            else:
                results["failed"] += 1
                results["errors"].append({
                    "row_index": i,
                    "error": row_result.get("error", "Unknown error"),
                })

                if results["failed"] > len(data_rows) * 0.1:
                    # Stop if more than 10% failures
                    results["success"] = False
                    break

        # Update statistics
        elapsed = time.time() - start_time
        if results["processed"] > 0:
            avg_time = (elapsed * 1000) / results["processed"]
            self.stats["avg_entry_time_ms"] = (
                (self.stats["avg_entry_time_ms"] + avg_time) / 2
            )

        self.stats["entries_processed"] += results["processed"]
        self.stats["errors"] += results["failed"]

        self.logger.info(
            f"Batch complete: {results['processed']}/{results['total_rows']} "
            f"in {elapsed:.2f}s"
        )

        return results

    # ------------------------------------------------------------------
    # Single-row helpers
    # ------------------------------------------------------------------

    def _enter_single_row(self, data: Dict[str, Any],
                          field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """Enter a single row of data."""
        result: Dict[str, Any] = {"success": True, "fields_entered": 0}

        # Sort fields by tab order if available
        fields = []
        for data_key, field_name in field_mapping.items():
            if data_key in data:
                template = self._field_templates.get(field_name, {})
                tab_order = template.get("tab_order", 999)
                fields.append((tab_order, data_key, field_name, data[data_key]))

        fields.sort(key=lambda x: x[0])

        # Enter each field
        for _, data_key, field_name, value in fields:
            try:
                field_result = self._enter_field(field_name, str(value))
                if field_result["success"]:
                    result["fields_entered"] += 1
                else:
                    result["success"] = False
                    result["error"] = f"Field {field_name}: {field_result.get('error')}"
                    break
            except Exception as e:
                result["success"] = False
                result["error"] = str(e)
                break

        return result

    def _enter_field(self, field_name: str, value: str) -> Dict[str, Any]:
        """Enter value into a specific field."""
        template = self._field_templates.get(field_name, {})

        # Navigate to field
        if template.get("image"):
            # Use image-based navigation
            nav_result = self.action_controller.locate_and_click(
                template["image"],
                confidence=0.8,
                timeout=5.0,
            )
            if not nav_result["success"]:
                return {"success": False, "error": "Could not locate field"}
        elif template.get("tab_order") is not None:
            # Use tab navigation (assumes first field is focused)
            pass  # Tab is handled in sorted order

        time.sleep(0.05)  # Brief pause for focus

        # Validate value
        if template.get("validation"):
            if not re.match(template["validation"], value):
                return {"success": False, "error": f"Validation failed: {value}"}

        # Enter value
        if self.optimized_typing and len(value) > 10:
            # Use clipboard for longer values
            try:
                import pyperclip
                pyperclip.copy(value)
                self.action_controller.hotkey("ctrl", "a")
                time.sleep(0.02)
                self.action_controller.hotkey("ctrl", "v")
            except Exception:
                self.action_controller.type_text(value)
        else:
            self.action_controller.type_text(value)

        # Tab to next field
        self.action_controller.press_key("tab")

        return {"success": True}

    def _submit_entry(self) -> bool:
        """Submit/confirm the current entry."""
        # Try common submit methods
        if self.action_controller.hotkey("ctrl", "s"):
            return True

        return self.action_controller.press_key("enter")

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get high-frequency mode statistics."""
        return {
            "enabled": self.enabled,
            "field_templates": len(self._field_templates),
            **self.stats,
        }
