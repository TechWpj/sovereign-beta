"""IDS Tool — intrusion detection for Titan."""
from __future__ import annotations

import logging
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class IDSTool(BaseTool):
    """Run intrusion detection analysis with behavioral and signature rules."""

    name = "ids_scan"
    description = (
        "Intrusion Detection System (IDS). "
        "Actions: 'analyze' (run all IDS rules on current connections), "
        "'alerts' (view recent alerts), 'rules' (list all rules), "
        "'enable_rule' (enable a rule by ID), 'disable_rule' (disable a rule by ID), "
        "'summary' (quick IDS overview)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action: analyze, alerts, rules, enable_rule, disable_rule, summary",
            "required": True,
        },
        "target": {
            "type": "string",
            "description": "Rule ID for enable_rule/disable_rule, or severity filter for alerts",
            "required": False,
        },
    }

    def __init__(self, engine=None, network_monitor=None, dns_engine=None):
        super().__init__()
        self.logger = logging.getLogger("IDSTool")
        self._engine = engine
        self._network_monitor = network_monitor
        self._dns_engine = dns_engine

    def _get_engine(self):
        if self._engine is None:
            from sovereign_titan.security.ids_engine import IDSEngine
            self._engine = IDSEngine()
        return self._engine

    def _get_monitor(self):
        if self._network_monitor is None:
            from sovereign_titan.security.network_monitor import NetworkMonitor
            self._network_monitor = NetworkMonitor()
        return self._network_monitor

    def execute(self, action: str, target: str = "") -> ToolResult:
        action = action.lower().strip()
        engine = self._get_engine()

        try:
            if action == "analyze":
                monitor = self._get_monitor()
                snapshot = monitor.take_snapshot()

                # Get DNS records if dns engine available
                dns_records = None
                if self._dns_engine:
                    try:
                        dns_records = self._dns_engine.dump_dns_cache()
                    except Exception:
                        pass

                report = engine.analyze(snapshot.connections, dns_records)
                return ToolResult(True, report.summary(), metadata=report.to_dict())

            elif action == "alerts":
                severity = target if target else None
                alerts = engine.get_alerts(severity=severity)
                if not alerts:
                    return ToolResult(True, "No recent IDS alerts")
                lines = [f"IDS Alerts ({len(alerts)}):"]
                for a in alerts[-20:]:
                    lines.append(
                        f"  [{a.severity.upper()}] {a.rule_id}: {a.description} "
                        f"(src: {a.source_ip})"
                    )
                return ToolResult(True, "\n".join(lines))

            elif action == "rules":
                rules = engine.get_rules()
                lines = [f"IDS Rules ({len(rules)}):"]
                for r in rules:
                    status = "ON" if r.enabled else "OFF"
                    lines.append(f"  [{status}] {r.rule_id}: {r.name} ({r.severity})")
                    lines.append(f"       {r.description}")
                return ToolResult(True, "\n".join(lines))

            elif action == "enable_rule":
                if not target:
                    return ToolResult(False, None, "enable_rule requires 'target' (rule ID)")
                if engine.enable_rule(target):
                    return ToolResult(True, f"Rule {target} enabled")
                return ToolResult(False, None, f"Rule '{target}' not found")

            elif action == "disable_rule":
                if not target:
                    return ToolResult(False, None, "disable_rule requires 'target' (rule ID)")
                if engine.disable_rule(target):
                    return ToolResult(True, f"Rule {target} disabled")
                return ToolResult(False, None, f"Rule '{target}' not found")

            elif action == "summary":
                monitor = self._get_monitor()
                snapshot = monitor.take_snapshot()
                report = engine.analyze(snapshot.connections)
                return ToolResult(True, report.summary())

            else:
                return ToolResult(
                    False, None,
                    f"Unknown action '{action}'. Use: analyze, alerts, rules, "
                    "enable_rule, disable_rule, summary"
                )
        except Exception as exc:
            return ToolResult(False, None, f"IDS error: {exc}")
