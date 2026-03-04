"""Port Scanner Tool — port scanning and service fingerprinting for Titan."""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from sovereign_titan.tools.base import BaseTool, ToolResult


class PortScannerTool(BaseTool):
    """Scan local and remote ports with service identification and baseline tracking."""

    name = "port_scanner"
    description = (
        "Port scanner with service fingerprinting. "
        "Actions: 'local_scan' (scan local listening ports), "
        "'remote_scan' (scan remote target), "
        "'save_baseline' (save current scan as baseline), "
        "'compare' (compare current scan to baseline)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action: local_scan, remote_scan, save_baseline, compare",
            "required": True,
        },
        "target": {
            "type": "string",
            "description": "Target IP/hostname for remote_scan (ignored for local_scan)",
            "required": False,
        },
        "ports": {
            "type": "string",
            "description": "Comma-separated port list for remote_scan (default: common ports)",
            "required": False,
        },
    }

    def __init__(self, scanner=None):
        super().__init__()
        self.logger = logging.getLogger("PortScannerTool")
        self._scanner = scanner

    def _get_scanner(self):
        if self._scanner is None:
            from sovereign_titan.security.port_scanner import PortScanner
            self._scanner = PortScanner()
        return self._scanner

    def execute(self, action: str, target: str = "", ports: str = "") -> ToolResult:
        action = action.lower().strip()
        scanner = self._get_scanner()

        try:
            if action == "local_scan":
                result = scanner.scan_local()
                return ToolResult(True, result.summary(), metadata=result.to_dict())

            elif action == "remote_scan":
                if not target:
                    return ToolResult(False, None, "remote_scan requires 'target' (IP or hostname)")
                port_list = None
                if ports:
                    try:
                        port_list = [int(p.strip()) for p in ports.split(",") if p.strip()]
                    except ValueError:
                        return ToolResult(False, None, "Invalid ports format. Use comma-separated numbers.")
                result = scanner.scan_remote(target, port_list)
                return ToolResult(True, result.summary(), metadata=result.to_dict())

            elif action == "save_baseline":
                result = scanner.scan_local()
                saved = scanner.save_baseline(result)
                return ToolResult(True, (
                    f"Baseline saved for {result.target}: {len(result.open_ports)} open ports"
                ), metadata=saved)

            elif action == "compare":
                result = scanner.scan_local()
                diff = scanner.compare_baseline(result)
                if "error" in diff:
                    return ToolResult(True, diff["error"])
                lines = [f"Baseline comparison for {diff['target']}:"]
                if diff["drift_detected"]:
                    if diff["new_ports"]:
                        lines.append(f"  NEW ports: {diff['new_ports']}")
                    if diff["removed_ports"]:
                        lines.append(f"  REMOVED ports: {diff['removed_ports']}")
                else:
                    lines.append("  No drift detected — matches baseline")
                return ToolResult(True, "\n".join(lines), metadata=diff)

            else:
                return ToolResult(
                    False, None,
                    f"Unknown action '{action}'. Use: local_scan, remote_scan, save_baseline, compare"
                )
        except Exception as exc:
            return ToolResult(False, None, f"Port scanner error: {exc}")
