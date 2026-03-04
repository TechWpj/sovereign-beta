"""Network Monitor Tool — real-time network traffic visibility for Titan."""
from __future__ import annotations

import logging
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class NetworkMonitorTool(BaseTool):
    """Monitor network connections, bandwidth, and traffic patterns in real time."""

    name = "network_monitor"
    description = (
        "Real-time network traffic monitor. "
        "Actions: 'snapshot' (full network snapshot), 'connections' (filtered list), "
        "'bandwidth' (bandwidth trend), 'process_connections' (connections for a process), "
        "'geolookup' (geolocate an IP), 'summary' (quick overview)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action: snapshot, connections, bandwidth, process_connections, geolookup, summary",
            "required": True,
        },
        "target": {
            "type": "string",
            "description": "Filter target (process name for process_connections, IP for geolookup)",
            "required": False,
        },
        "filter_status": {
            "type": "string",
            "description": "Filter by connection status (ESTABLISHED, LISTEN, etc.)",
            "required": False,
        },
        "filter_protocol": {
            "type": "string",
            "description": "Filter by protocol (https, ssh, etc.)",
            "required": False,
        },
    }

    def __init__(self, monitor=None):
        super().__init__()
        self.logger = logging.getLogger("NetworkMonitorTool")
        self._monitor = monitor

    def _get_monitor(self):
        if self._monitor is None:
            from sovereign_titan.security.network_monitor import NetworkMonitor
            self._monitor = NetworkMonitor()
        return self._monitor

    def execute(
        self,
        action: str,
        target: str = "",
        filter_status: str = "",
        filter_protocol: str = "",
    ) -> ToolResult:
        action = action.lower().strip()
        monitor = self._get_monitor()

        try:
            if action == "snapshot":
                snapshot = monitor.take_snapshot()
                return ToolResult(True, snapshot.summary(), metadata=snapshot.to_dict())

            elif action == "connections":
                conns = monitor.get_connections(
                    status=filter_status or None,
                    protocol=filter_protocol or None,
                )
                lines = [f"Connections ({len(conns)}):"]
                for c in conns[:50]:
                    lines.append(
                        f"  {c.process_name} ({c.pid}) {c.local_addr}:{c.local_port} → "
                        f"{c.remote_addr}:{c.remote_port} [{c.status}] {c.protocol}"
                        f"{' 🔒' if c.is_encrypted else ''}"
                    )
                if len(conns) > 50:
                    lines.append(f"  ... and {len(conns) - 50} more")
                return ToolResult(True, "\n".join(lines))

            elif action == "bandwidth":
                trend = monitor.get_bandwidth_trend()
                return ToolResult(True, str(trend), metadata=trend)

            elif action == "process_connections":
                if not target:
                    return ToolResult(False, None, "process_connections requires 'target' (process name)")
                conns = monitor.get_connections(process=target)
                lines = [f"Connections for '{target}' ({len(conns)}):"]
                for c in conns[:30]:
                    lines.append(
                        f"  {c.remote_addr}:{c.remote_port} [{c.status}] {c.protocol}"
                    )
                return ToolResult(True, "\n".join(lines))

            elif action == "geolookup":
                if not target:
                    return ToolResult(False, None, "geolookup requires 'target' (IP address)")
                geo = monitor.geolocate_ip(target)
                return ToolResult(True, str(geo), metadata=geo)

            elif action == "summary":
                snapshot = monitor.take_snapshot()
                return ToolResult(True, snapshot.summary())

            else:
                return ToolResult(
                    False, None,
                    f"Unknown action '{action}'. Use: snapshot, connections, bandwidth, "
                    "process_connections, geolookup, summary"
                )
        except Exception as exc:
            return ToolResult(False, None, f"Network monitor error: {exc}")
