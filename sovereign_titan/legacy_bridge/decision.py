"""DecisionMatrix -- rule-based governance engine.

Extracted from sovereign_titan_v101_unified.py lines 8682-8908.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from sovereign_titan.utils import safe_eval
from sovereign_titan.legacy_bridge.types import (
    ActionRequest,
    DecisionRule,
    ScreenState,
)
from sovereign_titan.legacy_bridge.audit import AuditLogger


class DecisionMatrix:
    """
    Decision Matrix - Rule-based governance engine.

    Evaluates screen state against defined rules to determine
    whether actions should proceed, be blocked, or escalated.
    """

    def __init__(self, config: Dict[str, Any], audit_logger: AuditLogger):
        self.config = config
        self.audit = audit_logger
        self.logger = logging.getLogger("LegacyBridge.DecisionMatrix")

        self.enabled = config.get("enabled", True)
        self.strict_validation = config.get("strict_validation", True)

        # Rules storage
        self._rules: List[DecisionRule] = []

        # Load rules from file if specified
        rules_file = config.get("rules_file")
        if rules_file and Path(rules_file).exists():
            self.load_rules_from_file(rules_file)

        # Add default rules
        self._add_default_rules()

        # Statistics
        self.stats: Dict[str, int] = {
            "evaluations": 0,
            "approvals": 0,
            "rejections": 0,
            "escalations": 0,
        }

    # ------------------------------------------------------------------
    # Default rules
    # ------------------------------------------------------------------

    def _add_default_rules(self) -> None:
        """Add default safety rules."""
        default_rules = [
            DecisionRule(
                id="safety_001",
                name="Block negative amounts",
                condition="'amount' in context and context['amount'] < 0",
                action="reject",
                priority=100,
            ),
            DecisionRule(
                id="safety_002",
                name="Escalate large transactions",
                condition="'amount' in context and context['amount'] > 10000",
                action="escalate",
                priority=90,
            ),
            DecisionRule(
                id="safety_003",
                name="Block suspicious patterns",
                condition="'text' in context and 'delete all' in context['text'].lower()",
                action="reject",
                priority=100,
            ),
            DecisionRule(
                id="default_approve",
                name="Default approval",
                condition="True",
                action="approve",
                priority=0,
            ),
        ]

        for rule in default_rules:
            if rule.id not in [r.id for r in self._rules]:
                self._rules.append(rule)

        # Sort by priority (highest first)
        self._rules.sort(key=lambda r: r.priority, reverse=True)

    # ------------------------------------------------------------------
    # Rule management
    # ------------------------------------------------------------------

    def load_rules_from_file(self, filepath: str) -> int:
        """Load rules from JSON file."""
        try:
            with open(filepath, "r") as f:
                data = json.load(f)

            loaded = 0
            for rule_data in data.get("rules", []):
                rule = DecisionRule(
                    id=rule_data["id"],
                    name=rule_data["name"],
                    condition=rule_data["condition"],
                    action=rule_data["action"],
                    priority=rule_data.get("priority", 0),
                    enabled=rule_data.get("enabled", True),
                    metadata=rule_data.get("metadata", {}),
                )
                self._rules.append(rule)
                loaded += 1

            self._rules.sort(key=lambda r: r.priority, reverse=True)
            self.logger.info(f"Loaded {loaded} rules from {filepath}")
            return loaded

        except Exception as e:
            self.logger.error(f"Failed to load rules: {e}")
            return 0

    def add_rule(self, rule: DecisionRule) -> None:
        """Add a rule to the matrix."""
        self._rules.append(rule)
        self._rules.sort(key=lambda r: r.priority, reverse=True)

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a rule by ID."""
        for i, rule in enumerate(self._rules):
            if rule.id == rule_id:
                del self._rules[i]
                return True
        return False

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------

    def evaluate(self, screen_state: ScreenState,
                 action: ActionRequest,
                 additional_context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Evaluate action against decision matrix.

        Args:
            screen_state: Current screen state
            action: Proposed action
            additional_context: Extra context for rule evaluation

        Returns:
            Evaluation result with decision and matched rules
        """
        if not self.enabled:
            return {
                "decision": "approve",
                "reason": "Decision matrix disabled",
                "matched_rules": [],
            }

        self.stats["evaluations"] += 1

        # Build evaluation context
        context: Dict[str, Any] = {
            "action_type": action.action_type.value,
            "action_params": action.parameters,
            "screen_hash": screen_state.screen_hash,
            "text_count": len(screen_state.ocr_results),
            "texts": [r.text for r in screen_state.ocr_results],
            "numeric_values": [
                r.as_number() for r in screen_state.ocr_results
                if r.is_numeric and r.as_number() is not None
            ],
            **(additional_context or {}),
        }

        # Extract specific values
        for result in screen_state.ocr_results:
            if result.is_numeric:
                num = result.as_number()
                if num is not None:
                    if "amount" not in context:
                        context["amount"] = num

        # Evaluate rules
        matched_rules: List[Dict[str, str]] = []
        final_decision = "approve"
        final_reason = "Default approval"

        for rule in self._rules:
            if not rule.enabled:
                continue

            try:
                if safe_eval(rule.condition, context):
                    matched_rules.append({
                        "id": rule.id,
                        "name": rule.name,
                        "action": rule.action,
                    })

                    # First matching rule determines outcome
                    if final_decision == "approve" or rule.priority > 50:
                        final_decision = rule.action
                        final_reason = rule.name

                        if rule.action in ["reject", "escalate"]:
                            break  # Stop on reject/escalate

            except Exception as e:
                self.logger.warning(f"Rule evaluation error ({rule.id}): {e}")

        # Update statistics
        if final_decision == "approve":
            self.stats["approvals"] += 1
        elif final_decision == "reject":
            self.stats["rejections"] += 1
        elif final_decision == "escalate":
            self.stats["escalations"] += 1

        # Audit log
        self.audit.log_decision(
            rule_id=matched_rules[0]["id"] if matched_rules else "none",
            rule_name=final_reason,
            result=final_decision,
            context={"action_id": action.id, "matched_count": len(matched_rules)},
        )

        return {
            "decision": final_decision,
            "reason": final_reason,
            "matched_rules": matched_rules,
            "context_summary": {
                "text_count": context["text_count"],
                "numeric_values": context.get("numeric_values", [])[:5],
            },
        }

    # ------------------------------------------------------------------
    # Queries / stats
    # ------------------------------------------------------------------

    def get_rules(self) -> List[DecisionRule]:
        """Get all rules."""
        return self._rules.copy()

    def get_stats(self) -> Dict[str, Any]:
        """Get decision matrix statistics."""
        return {
            **self.stats,
            "total_rules": len(self._rules),
            "enabled_rules": sum(1 for r in self._rules if r.enabled),
        }
