"""Encrypted Traffic Tool — TLS/SSL traffic analysis for Titan."""
from __future__ import annotations

import logging
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class EncryptedTrafficTool(BaseTool):
    """Analyze encrypted vs cleartext traffic patterns and validate certificates."""

    name = "encrypted_traffic"
    description = (
        "Analyze encrypted traffic patterns. "
        "Actions: 'analyze' (full analysis from network snapshot), "
        "'cert_check' (validate TLS certificate for a host), "
        "'process_ratio' (encryption ratio for a specific process), "
        "'summary' (quick encrypted traffic overview)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action: analyze, cert_check, process_ratio, summary",
            "required": True,
        },
        "target": {
            "type": "string",
            "description": "Target host for cert_check, or process name for process_ratio",
            "required": False,
        },
        "port": {
            "type": "integer",
            "description": "Port for cert_check (default 443)",
            "required": False,
        },
    }

    def __init__(self, analyzer=None, network_monitor=None):
        super().__init__()
        self.logger = logging.getLogger("EncryptedTrafficTool")
        self._analyzer = analyzer
        self._network_monitor = network_monitor

    def _get_analyzer(self):
        if self._analyzer is None:
            from sovereign_titan.security.encrypted_traffic import EncryptedTrafficAnalyzer
            self._analyzer = EncryptedTrafficAnalyzer()
        return self._analyzer

    def _get_monitor(self):
        if self._network_monitor is None:
            from sovereign_titan.security.network_monitor import NetworkMonitor
            self._network_monitor = NetworkMonitor()
        return self._network_monitor

    def execute(
        self,
        action: str,
        target: str = "",
        port: int = 443,
    ) -> ToolResult:
        action = action.lower().strip()
        analyzer = self._get_analyzer()

        try:
            if action == "analyze":
                monitor = self._get_monitor()
                snapshot = monitor.take_snapshot()
                report = analyzer.analyze(snapshot.connections)
                return ToolResult(True, report.summary(), metadata=report.to_dict())

            elif action == "cert_check":
                if not target:
                    return ToolResult(False, None, "cert_check requires 'target' (hostname)")
                cert = analyzer.validate_certificate(target, port)
                if cert.error:
                    return ToolResult(True, f"Certificate for {target}:{port}: {cert.error}",
                                     metadata=cert.to_dict())
                lines = [
                    f"Certificate for {target}:{port}:",
                    f"  Subject: {cert.subject.get('commonName', 'N/A')}",
                    f"  Issuer: {cert.issuer.get('commonName', 'N/A')}",
                    f"  Expires: {cert.not_after} ({cert.days_until_expiry} days)",
                    f"  Self-signed: {cert.is_self_signed}",
                    f"  Expired: {cert.is_expired}",
                ]
                if cert.san:
                    lines.append(f"  SANs: {', '.join(cert.san[:5])}")
                return ToolResult(True, "\n".join(lines), metadata=cert.to_dict())

            elif action == "process_ratio":
                if not target:
                    return ToolResult(False, None, "process_ratio requires 'target' (process name)")
                monitor = self._get_monitor()
                snapshot = monitor.take_snapshot()
                report = analyzer.analyze(snapshot.connections)
                for profile in report.process_profiles:
                    if target.lower() in profile.process_name.lower():
                        return ToolResult(True, (
                            f"Encryption profile for {profile.process_name}:\n"
                            f"  Total: {profile.total_connections}\n"
                            f"  Encrypted: {profile.encrypted_connections}\n"
                            f"  Cleartext: {profile.cleartext_connections}\n"
                            f"  Ratio: {profile.encryption_ratio:.0%}"
                        ), metadata=profile.to_dict())
                return ToolResult(True, f"No connections found for process '{target}'")

            elif action == "summary":
                monitor = self._get_monitor()
                snapshot = monitor.take_snapshot()
                report = analyzer.analyze(snapshot.connections)
                return ToolResult(True, report.summary())

            else:
                return ToolResult(
                    False, None,
                    f"Unknown action '{action}'. Use: analyze, cert_check, process_ratio, summary"
                )
        except Exception as exc:
            return ToolResult(False, None, f"Encrypted traffic error: {exc}")
