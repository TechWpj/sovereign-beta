"""DNS Intelligence Tool — DNS monitoring and threat detection for Titan."""
from __future__ import annotations

import logging
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class DNSIntelTool(BaseTool):
    """Monitor DNS activity, detect threats, and analyze domain reputation."""

    name = "dns_intel"
    description = (
        "DNS intelligence and threat detection. "
        "Actions: 'analyze' (full DNS analysis), 'cache' (dump DNS cache), "
        "'check_domain' (check single domain), 'domain_age' (WHOIS age check), "
        "'summary' (quick DNS overview)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action: analyze, cache, check_domain, domain_age, summary",
            "required": True,
        },
        "target": {
            "type": "string",
            "description": "Domain name for check_domain/domain_age",
            "required": False,
        },
    }

    def __init__(self, engine=None, network_monitor=None):
        super().__init__()
        self.logger = logging.getLogger("DNSIntelTool")
        self._engine = engine
        self._network_monitor = network_monitor

    def _get_engine(self):
        if self._engine is None:
            from sovereign_titan.security.dns_intel import DNSIntelligenceEngine
            self._engine = DNSIntelligenceEngine()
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
                report = engine.analyze(connections=snapshot.connections)
                return ToolResult(True, report.summary(), metadata=report.to_dict())

            elif action == "cache":
                records = engine.dump_dns_cache()
                lines = [f"DNS Cache ({len(records)} records):"]
                for r in records[:50]:
                    lines.append(f"  {r.domain} → {r.data} ({r.record_type}, TTL={r.ttl})")
                if len(records) > 50:
                    lines.append(f"  ... and {len(records) - 50} more")
                return ToolResult(True, "\n".join(lines))

            elif action == "check_domain":
                if not target:
                    return ToolResult(False, None, "check_domain requires 'target' (domain name)")
                result = engine.check_domain(target)
                if result["is_threat"]:
                    return ToolResult(True, (
                        f"THREAT: {target}\n"
                        f"  Type: {result['threat_type']}\n"
                        f"  Confidence: {result['confidence']:.0%}"
                    ), metadata=result)
                return ToolResult(True, f"Domain '{target}' — no threats detected", metadata=result)

            elif action == "domain_age":
                if not target:
                    return ToolResult(False, None, "domain_age requires 'target' (domain name)")
                result = engine.check_domain_age(target)
                if "error" in result:
                    return ToolResult(True, f"Domain age for {target}: {result['error']}")
                return ToolResult(True, (
                    f"Domain: {target}\n"
                    f"  Created: {result.get('creation_date', 'N/A')}\n"
                    f"  Age: {result.get('age_days', 'N/A')} days\n"
                    f"  New domain: {result.get('is_new', False)}"
                ), metadata=result)

            elif action == "summary":
                report = engine.analyze()
                return ToolResult(True, report.summary())

            else:
                return ToolResult(
                    False, None,
                    f"Unknown action '{action}'. Use: analyze, cache, check_domain, domain_age, summary"
                )
        except Exception as exc:
            return ToolResult(False, None, f"DNS intel error: {exc}")
