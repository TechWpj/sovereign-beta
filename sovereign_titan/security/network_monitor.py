"""Real-Time Network Traffic Monitor.

Replaces slow PowerShell-based connection gathering with fast psutil-native
monitoring. Provides live visibility into ALL connections with bandwidth,
protocol classification, encryption detection, and process mapping.
"""
from __future__ import annotations

import logging
import socket
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import psutil

logger = logging.getLogger("NetworkMonitor")

# Well-known port-to-protocol mappings
PORT_PROTOCOLS: Dict[int, str] = {
    20: "ftp-data", 21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp",
    53: "dns", 67: "dhcp", 68: "dhcp", 80: "http", 110: "pop3",
    119: "nntp", 123: "ntp", 135: "msrpc", 137: "netbios", 138: "netbios",
    139: "netbios", 143: "imap", 161: "snmp", 162: "snmp-trap",
    389: "ldap", 443: "https", 445: "smb", 465: "smtps", 514: "syslog",
    587: "smtp-tls", 636: "ldaps", 993: "imaps", 995: "pop3s",
    1433: "mssql", 1521: "oracle", 3306: "mysql", 3389: "rdp",
    5432: "postgres", 5672: "amqp", 5900: "vnc", 6379: "redis",
    8080: "http-alt", 8443: "https-alt", 9200: "elasticsearch",
    9300: "elasticsearch", 27017: "mongodb",
}

# Ports that typically carry encrypted traffic
TLS_PORTS = frozenset({443, 465, 587, 636, 853, 993, 995, 8443})

# Ports that typically carry cleartext
CLEARTEXT_PORTS = frozenset({20, 21, 23, 25, 80, 110, 119, 143, 161, 514})


@dataclass
class ConnectionInfo:
    """Information about a single network connection."""
    pid: int
    process_name: str
    local_addr: str
    local_port: int
    remote_addr: str
    remote_port: int
    status: str
    family: str  # "IPv4" or "IPv6"
    protocol: str  # e.g. "https", "ssh", "unknown"
    is_encrypted: bool
    direction: str  # "outbound", "inbound", "listening"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pid": self.pid,
            "process_name": self.process_name,
            "local_addr": self.local_addr,
            "local_port": self.local_port,
            "remote_addr": self.remote_addr,
            "remote_port": self.remote_port,
            "status": self.status,
            "family": self.family,
            "protocol": self.protocol,
            "is_encrypted": self.is_encrypted,
            "direction": self.direction,
        }


@dataclass
class NetworkSnapshot:
    """Point-in-time snapshot of all network activity."""
    timestamp: float
    connections: List[ConnectionInfo]
    bytes_sent: int
    bytes_recv: int
    bytes_sent_delta: int = 0
    bytes_recv_delta: int = 0
    per_process_io: Dict[str, Dict[str, int]] = field(default_factory=dict)
    connection_count_by_state: Dict[str, int] = field(default_factory=dict)
    connection_count_by_protocol: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "connection_count": len(self.connections),
            "bytes_sent": self.bytes_sent,
            "bytes_recv": self.bytes_recv,
            "bytes_sent_delta": self.bytes_sent_delta,
            "bytes_recv_delta": self.bytes_recv_delta,
            "per_process_io": self.per_process_io,
            "connection_count_by_state": self.connection_count_by_state,
            "connection_count_by_protocol": self.connection_count_by_protocol,
            "connections": [c.to_dict() for c in self.connections],
        }

    def summary(self) -> str:
        """Human-readable summary of the snapshot."""
        lines = [
            f"Network Snapshot @ {time.strftime('%H:%M:%S', time.localtime(self.timestamp))}",
            f"  Connections: {len(self.connections)}",
            f"  Bandwidth: sent={self.bytes_sent_delta:,} bytes, recv={self.bytes_recv_delta:,} bytes",
        ]
        if self.connection_count_by_state:
            states = ", ".join(f"{k}={v}" for k, v in sorted(self.connection_count_by_state.items()))
            lines.append(f"  States: {states}")
        if self.connection_count_by_protocol:
            protos = ", ".join(f"{k}={v}" for k, v in sorted(
                self.connection_count_by_protocol.items(), key=lambda x: -x[1]))
            lines.append(f"  Protocols: {protos}")
        encrypted = sum(1 for c in self.connections if c.is_encrypted)
        cleartext = sum(1 for c in self.connections if not c.is_encrypted and c.status != "LISTEN")
        lines.append(f"  Encrypted: {encrypted}, Cleartext: {cleartext}")
        return "\n".join(lines)


class NetworkMonitor:
    """Real-time network traffic monitor using psutil."""

    def __init__(self, geoip_cache_ttl: int = 3600):
        self._prev_bytes_sent: int = 0
        self._prev_bytes_recv: int = 0
        self._prev_timestamp: float = 0.0
        self._snapshots: List[NetworkSnapshot] = []
        self._max_snapshots: int = 60
        self._geoip_cache: Dict[str, Dict[str, Any]] = {}
        self._geoip_cache_ttl: int = geoip_cache_ttl
        self._geoip_cache_times: Dict[str, float] = {}
        self._process_name_cache: Dict[int, str] = {}

    def take_snapshot(self) -> NetworkSnapshot:
        """Take a complete snapshot of current network state."""
        now = time.time()

        # Get network I/O counters
        net_io = psutil.net_io_counters()
        bytes_sent = net_io.bytes_sent
        bytes_recv = net_io.bytes_recv

        # Calculate deltas
        sent_delta = bytes_sent - self._prev_bytes_sent if self._prev_bytes_sent else 0
        recv_delta = bytes_recv - self._prev_bytes_recv if self._prev_bytes_recv else 0

        self._prev_bytes_sent = bytes_sent
        self._prev_bytes_recv = bytes_recv
        self._prev_timestamp = now

        # Get all connections
        connections = self._get_all_connections()

        # Aggregate stats
        state_counts: Dict[str, int] = defaultdict(int)
        proto_counts: Dict[str, int] = defaultdict(int)
        process_io: Dict[str, Dict[str, int]] = defaultdict(lambda: {"connections": 0})

        for conn in connections:
            state_counts[conn.status] += 1
            proto_counts[conn.protocol] += 1
            process_io[conn.process_name]["connections"] += 1

        snapshot = NetworkSnapshot(
            timestamp=now,
            connections=connections,
            bytes_sent=bytes_sent,
            bytes_recv=bytes_recv,
            bytes_sent_delta=sent_delta,
            bytes_recv_delta=recv_delta,
            per_process_io=dict(process_io),
            connection_count_by_state=dict(state_counts),
            connection_count_by_protocol=dict(proto_counts),
        )

        # Keep history
        self._snapshots.append(snapshot)
        if len(self._snapshots) > self._max_snapshots:
            self._snapshots = self._snapshots[-self._max_snapshots:]

        return snapshot

    def get_connections(
        self,
        process: Optional[str] = None,
        status: Optional[str] = None,
        protocol: Optional[str] = None,
        encrypted_only: bool = False,
    ) -> List[ConnectionInfo]:
        """Get filtered connections from the latest snapshot."""
        if not self._snapshots:
            self.take_snapshot()

        connections = self._snapshots[-1].connections

        if process:
            process_lower = process.lower()
            connections = [c for c in connections if process_lower in c.process_name.lower()]
        if status:
            status_upper = status.upper()
            connections = [c for c in connections if c.status == status_upper]
        if protocol:
            protocol_lower = protocol.lower()
            connections = [c for c in connections if c.protocol == protocol_lower]
        if encrypted_only:
            connections = [c for c in connections if c.is_encrypted]

        return connections

    def get_bandwidth_trend(self, window: int = 10) -> Dict[str, Any]:
        """Get bandwidth trend over recent snapshots."""
        recent = self._snapshots[-window:] if self._snapshots else []
        if len(recent) < 2:
            return {"samples": 0, "avg_sent_per_sec": 0, "avg_recv_per_sec": 0}

        total_sent = sum(s.bytes_sent_delta for s in recent[1:])
        total_recv = sum(s.bytes_recv_delta for s in recent[1:])
        time_span = recent[-1].timestamp - recent[0].timestamp

        if time_span <= 0:
            return {"samples": len(recent), "avg_sent_per_sec": 0, "avg_recv_per_sec": 0}

        return {
            "samples": len(recent),
            "time_span_seconds": round(time_span, 1),
            "avg_sent_per_sec": round(total_sent / time_span),
            "avg_recv_per_sec": round(total_recv / time_span),
            "total_sent": total_sent,
            "total_recv": total_recv,
        }

    def geolocate_ip(self, ip: str) -> Dict[str, Any]:
        """Geolocate an IP address using ip-api.com (free, no key needed)."""
        # Check cache
        now = time.time()
        if ip in self._geoip_cache:
            cache_time = self._geoip_cache_times.get(ip, 0)
            if now - cache_time < self._geoip_cache_ttl:
                return self._geoip_cache[ip]

        # Skip private/local IPs
        if self._is_private_ip(ip):
            result = {"ip": ip, "country": "Private", "city": "", "isp": "Local Network"}
            self._geoip_cache[ip] = result
            self._geoip_cache_times[ip] = now
            return result

        try:
            import requests
            resp = requests.get(f"http://ip-api.com/json/{ip}", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                result = {
                    "ip": ip,
                    "country": data.get("country", "Unknown"),
                    "country_code": data.get("countryCode", ""),
                    "city": data.get("city", ""),
                    "region": data.get("regionName", ""),
                    "isp": data.get("isp", ""),
                    "org": data.get("org", ""),
                    "lat": data.get("lat"),
                    "lon": data.get("lon"),
                }
                self._geoip_cache[ip] = result
                self._geoip_cache_times[ip] = now
                return result
        except Exception as exc:
            logger.debug("GeoIP lookup failed for %s: %s", ip, exc)

        result = {"ip": ip, "country": "Unknown", "city": "", "isp": ""}
        self._geoip_cache[ip] = result
        self._geoip_cache_times[ip] = now
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_all_connections(self) -> List[ConnectionInfo]:
        """Get all TCP/UDP connections via psutil."""
        connections: List[ConnectionInfo] = []

        for kind in ("tcp", "udp"):
            try:
                for conn in psutil.net_connections(kind=kind):
                    try:
                        # Get process name
                        pid = conn.pid or 0
                        proc_name = self._resolve_process_name(pid)

                        # Parse addresses
                        local_addr = conn.laddr.ip if conn.laddr else ""
                        local_port = conn.laddr.port if conn.laddr else 0
                        remote_addr = conn.raddr.ip if conn.raddr else ""
                        remote_port = conn.raddr.port if conn.raddr else 0

                        # Determine family
                        family = "IPv4" if conn.family == socket.AF_INET else "IPv6"

                        # Classify protocol
                        protocol = self._classify_protocol(remote_port, local_port)

                        # Determine encryption
                        is_encrypted = self._is_encrypted(remote_port, local_port)

                        # Determine direction
                        status = conn.status if hasattr(conn, "status") and conn.status else "NONE"
                        direction = self._classify_direction(status, remote_addr)

                        connections.append(ConnectionInfo(
                            pid=pid,
                            process_name=proc_name,
                            local_addr=local_addr,
                            local_port=local_port,
                            remote_addr=remote_addr,
                            remote_port=remote_port,
                            status=status,
                            family=family,
                            protocol=protocol,
                            is_encrypted=is_encrypted,
                            direction=direction,
                        ))
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
            except (psutil.AccessDenied, OSError) as exc:
                logger.debug("Cannot enumerate %s connections: %s", kind, exc)

        return connections

    def _resolve_process_name(self, pid: int) -> str:
        """Resolve PID to process name with caching."""
        if pid == 0:
            return "System"
        if pid in self._process_name_cache:
            return self._process_name_cache[pid]
        try:
            name = psutil.Process(pid).name()
            self._process_name_cache[pid] = name
            return name
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return f"pid:{pid}"

    @staticmethod
    def _classify_protocol(remote_port: int, local_port: int) -> str:
        """Classify the protocol based on port numbers."""
        if remote_port in PORT_PROTOCOLS:
            return PORT_PROTOCOLS[remote_port]
        if local_port in PORT_PROTOCOLS:
            return PORT_PROTOCOLS[local_port]
        return "unknown"

    @staticmethod
    def _is_encrypted(remote_port: int, local_port: int) -> bool:
        """Determine if the connection is likely encrypted."""
        return remote_port in TLS_PORTS or local_port in TLS_PORTS

    @staticmethod
    def _classify_direction(status: str, remote_addr: str) -> str:
        """Classify connection direction."""
        if status == "LISTEN":
            return "listening"
        if not remote_addr:
            return "listening"
        return "outbound"

    @staticmethod
    def _is_private_ip(ip: str) -> bool:
        """Check if an IP address is private/local."""
        if not ip:
            return True
        if ip.startswith(("127.", "10.", "192.168.", "0.", "::", "fe80:")):
            return True
        if ip.startswith("172."):
            try:
                second_octet = int(ip.split(".")[1])
                return 16 <= second_octet <= 31
            except (ValueError, IndexError):
                pass
        return False

    def to_ndr_connections(self, snapshot: Optional[NetworkSnapshot] = None) -> List[Dict[str, Any]]:
        """Convert snapshot connections to NDR baseline format for integration."""
        if snapshot is None:
            if not self._snapshots:
                return []
            snapshot = self._snapshots[-1]

        return [
            {
                "process": c.process_name,
                "pid": c.pid,
                "remote_addr": c.remote_addr,
                "remote_port": c.remote_port,
            }
            for c in snapshot.connections
            if c.remote_addr and c.status != "LISTEN"
        ]
