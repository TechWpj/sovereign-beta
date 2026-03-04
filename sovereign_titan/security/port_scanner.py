"""Port Scanner & Service Fingerprinting.

Active scanning of local/remote open ports, banner grabbing, service
identification, vulnerability flagging, and baseline drift detection.
"""
from __future__ import annotations

import json
import logging
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

logger = logging.getLogger("PortScanner")

# Service identification signatures (banner prefix → service name)
SERVICE_SIGNATURES: Dict[str, str] = {
    "SSH-": "ssh",
    "HTTP/1.": "http",
    "HTTP/2": "http2",
    "220 ": "ftp",
    "220-": "ftp",
    "+OK": "pop3",
    "* OK": "imap",
    "+PONG": "redis",
    "-ERR": "redis",
    "MySQL": "mysql",
    "MariaDB": "mariadb",
    "PostgreSQL": "postgresql",
    "Microsoft SQL Server": "mssql",
    "mongod": "mongodb",
    "Elasticsearch": "elasticsearch",
    "RFB ": "vnc",
}

# Known vulnerable service versions (simplified — real IDS would use CVE DB)
KNOWN_VULNERABILITIES: Dict[str, List[Dict[str, str]]] = {
    "ssh": [
        {"pattern": r"OpenSSH[_ ]([1-6]\.|7\.[0-3])", "cve": "Multiple CVEs", "description": "Outdated OpenSSH version"},
    ],
    "http": [
        {"pattern": r"Apache/2\.2\.", "cve": "Multiple CVEs", "description": "Apache 2.2.x end of life"},
        {"pattern": r"nginx/1\.(0|1|2|3|4|5|6|7|8|9)\.", "cve": "Multiple CVEs", "description": "Outdated nginx version"},
    ],
    "ftp": [
        {"pattern": r"vsftpd 2\.", "cve": "CVE-2011-2523", "description": "vsftpd 2.x backdoor vulnerability"},
    ],
    "redis": [
        {"pattern": r"redis_version:([1-5]\.|6\.[01]\.)", "cve": "Multiple CVEs", "description": "Outdated Redis version"},
    ],
}

# Common port ranges for scanning
COMMON_PORTS = [
    21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 161, 389,
    443, 445, 465, 514, 587, 636, 993, 995, 1433, 1521, 3306,
    3389, 5432, 5672, 5900, 6379, 8080, 8443, 9200, 27017,
]


@dataclass
class PortResult:
    """Result of scanning a single port."""
    port: int
    state: str  # "open", "closed", "filtered"
    service: str = ""
    banner: str = ""
    version: str = ""
    vulnerabilities: List[Dict[str, str]] = field(default_factory=list)
    process_name: str = ""
    pid: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "port": self.port,
            "state": self.state,
            "service": self.service,
            "banner": self.banner,
            "version": self.version,
            "vulnerabilities": self.vulnerabilities,
            "process_name": self.process_name,
            "pid": self.pid,
        }


@dataclass
class ScanResult:
    """Result of a complete port scan."""
    target: str
    timestamp: float
    scan_type: str  # "local" or "remote"
    ports_scanned: int
    open_ports: List[PortResult]
    duration: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "timestamp": self.timestamp,
            "scan_type": self.scan_type,
            "ports_scanned": self.ports_scanned,
            "open_count": len(self.open_ports),
            "open_ports": [p.to_dict() for p in self.open_ports],
            "duration": round(self.duration, 2),
        }

    def summary(self) -> str:
        lines = [
            f"Port Scan: {self.target} ({self.scan_type})",
            f"  Scanned: {self.ports_scanned} ports in {self.duration:.1f}s",
            f"  Open: {len(self.open_ports)}",
        ]
        for p in self.open_ports:
            svc = f" ({p.service})" if p.service else ""
            ver = f" [{p.version}]" if p.version else ""
            proc = f" [{p.process_name}]" if p.process_name else ""
            vuln = f" ⚠ {len(p.vulnerabilities)} vulns" if p.vulnerabilities else ""
            lines.append(f"    {p.port}/tcp{svc}{ver}{proc}{vuln}")
        return "\n".join(lines)


class PortScanner:
    """Port scanner with service fingerprinting and baseline tracking."""

    def __init__(
        self,
        max_threads: int = 50,
        connect_timeout: float = 2.0,
        baseline_path: Optional[str] = None,
    ):
        self._max_threads = max_threads
        self._connect_timeout = connect_timeout
        self._baseline_path = baseline_path or "./workspace/security/port_baseline.json"
        self._baselines: Dict[str, Dict[str, Any]] = {}
        self._load_baselines()

    def scan_local(self) -> ScanResult:
        """Scan local listening ports via psutil (fast, no network needed)."""
        start = time.time()
        open_ports: List[PortResult] = []

        try:
            for conn in psutil.net_connections(kind="tcp"):
                if conn.status == "LISTEN" and conn.laddr:
                    port = conn.laddr.port
                    pid = conn.pid or 0
                    proc_name = ""
                    if pid:
                        try:
                            proc_name = psutil.Process(pid).name()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            proc_name = f"pid:{pid}"

                    # Try banner grab on localhost
                    banner = self._grab_banner("127.0.0.1", port)
                    service = self._identify_service(banner, port)
                    version = self._extract_version(banner)
                    vulns = self._check_vulnerabilities(service, banner)

                    result = PortResult(
                        port=port,
                        state="open",
                        service=service,
                        banner=banner,
                        version=version,
                        vulnerabilities=vulns,
                        process_name=proc_name,
                        pid=pid,
                    )

                    # Avoid duplicates
                    if not any(p.port == port for p in open_ports):
                        open_ports.append(result)
        except (psutil.AccessDenied, OSError) as exc:
            logger.warning("Local scan access denied: %s", exc)

        open_ports.sort(key=lambda p: p.port)
        duration = time.time() - start

        return ScanResult(
            target="localhost",
            timestamp=time.time(),
            scan_type="local",
            ports_scanned=len(open_ports),
            open_ports=open_ports,
            duration=duration,
        )

    def scan_remote(
        self,
        target: str,
        ports: Optional[List[int]] = None,
    ) -> ScanResult:
        """Scan remote target for open ports via TCP connect."""
        start = time.time()
        if ports is None:
            ports = COMMON_PORTS

        open_ports: List[PortResult] = []

        with ThreadPoolExecutor(max_workers=self._max_threads) as pool:
            futures = {
                pool.submit(self._scan_single_port, target, port): port
                for port in ports
            }
            for future in as_completed(futures):
                try:
                    result = future.result(timeout=self._connect_timeout + 2)
                    if result and result.state == "open":
                        open_ports.append(result)
                except Exception:
                    pass

        open_ports.sort(key=lambda p: p.port)
        duration = time.time() - start

        return ScanResult(
            target=target,
            timestamp=time.time(),
            scan_type="remote",
            ports_scanned=len(ports),
            open_ports=open_ports,
            duration=duration,
        )

    def save_baseline(self, scan: ScanResult) -> Dict[str, Any]:
        """Save a scan result as the baseline for its target."""
        baseline = {
            "target": scan.target,
            "timestamp": scan.timestamp,
            "ports": {str(p.port): p.to_dict() for p in scan.open_ports},
        }
        self._baselines[scan.target] = baseline
        self._persist_baselines()
        return {"saved": True, "target": scan.target, "port_count": len(scan.open_ports)}

    def compare_baseline(self, scan: ScanResult) -> Dict[str, Any]:
        """Compare a scan result against the saved baseline."""
        baseline = self._baselines.get(scan.target)
        if not baseline:
            return {"error": f"No baseline saved for {scan.target}"}

        baseline_ports = set(int(p) for p in baseline.get("ports", {}).keys())
        current_ports = set(p.port for p in scan.open_ports)

        new_ports = current_ports - baseline_ports
        removed_ports = baseline_ports - current_ports

        return {
            "target": scan.target,
            "baseline_time": baseline.get("timestamp"),
            "scan_time": scan.timestamp,
            "baseline_ports": sorted(baseline_ports),
            "current_ports": sorted(current_ports),
            "new_ports": sorted(new_ports),
            "removed_ports": sorted(removed_ports),
            "drift_detected": bool(new_ports or removed_ports),
        }

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _scan_single_port(self, target: str, port: int) -> Optional[PortResult]:
        """Scan a single port via TCP connect."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self._connect_timeout)
            result_code = sock.connect_ex((target, port))
            if result_code == 0:
                banner = self._grab_banner_sock(sock, port)
                sock.close()
                service = self._identify_service(banner, port)
                version = self._extract_version(banner)
                vulns = self._check_vulnerabilities(service, banner)
                return PortResult(
                    port=port,
                    state="open",
                    service=service,
                    banner=banner,
                    version=version,
                    vulnerabilities=vulns,
                )
            sock.close()
            return PortResult(port=port, state="closed")
        except socket.timeout:
            return PortResult(port=port, state="filtered")
        except OSError:
            return PortResult(port=port, state="closed")

    def _grab_banner(self, host: str, port: int) -> str:
        """Grab a service banner from host:port."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self._connect_timeout)
            sock.connect((host, port))
            banner = self._grab_banner_sock(sock, port)
            sock.close()
            return banner
        except Exception:
            return ""

    @staticmethod
    def _grab_banner_sock(sock: socket.socket, port: int) -> str:
        """Grab banner from an already-connected socket."""
        try:
            # Some services send banners immediately, others need a probe
            sock.settimeout(1.5)
            try:
                banner = sock.recv(1024).decode("utf-8", errors="replace").strip()
                if banner:
                    return banner[:500]
            except socket.timeout:
                pass

            # Send HTTP probe for web servers
            if port in (80, 8080, 8443, 443, 3000, 5000, 8000, 9200):
                sock.sendall(b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n")
                try:
                    banner = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    return banner[:500]
                except socket.timeout:
                    pass

            return ""
        except Exception:
            return ""

    @staticmethod
    def _identify_service(banner: str, port: int) -> str:
        """Identify service from banner or port number."""
        if banner:
            for prefix, service in SERVICE_SIGNATURES.items():
                if prefix.lower() in banner.lower():
                    return service

        # Fall back to port-based identification
        from sovereign_titan.security.network_monitor import PORT_PROTOCOLS
        return PORT_PROTOCOLS.get(port, "")

    @staticmethod
    def _extract_version(banner: str) -> str:
        """Extract version string from a service banner."""
        if not banner:
            return ""

        # Common version patterns
        patterns = [
            r"(OpenSSH[_ ][\d.]+\S*)",
            r"(Apache/[\d.]+)",
            r"(nginx/[\d.]+)",
            r"(MySQL[\s/][\d.]+)",
            r"(MariaDB[\s/-][\d.]+)",
            r"(Redis[:\s]v?[\d.]+)",
            r"(PostgreSQL\s[\d.]+)",
            r"(vsftpd\s[\d.]+)",
            r"(Server:\s*\S+/[\d.]+)",
        ]

        for pattern in patterns:
            m = re.search(pattern, banner, re.IGNORECASE)
            if m:
                return m.group(1).strip()

        return ""

    @staticmethod
    def _check_vulnerabilities(service: str, banner: str) -> List[Dict[str, str]]:
        """Check banner against known vulnerability patterns."""
        if not banner or not service:
            return []

        vulns: List[Dict[str, str]] = []
        service_vulns = KNOWN_VULNERABILITIES.get(service, [])

        for vuln in service_vulns:
            if re.search(vuln["pattern"], banner, re.IGNORECASE):
                vulns.append({
                    "cve": vuln["cve"],
                    "description": vuln["description"],
                })

        return vulns

    def _persist_baselines(self) -> None:
        """Save baselines to disk."""
        try:
            p = Path(self._baseline_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(self._baselines, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.debug("Failed to save baselines: %s", exc)

    def _load_baselines(self) -> None:
        """Load baselines from disk."""
        try:
            p = Path(self._baseline_path)
            if p.exists():
                self._baselines = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.debug("Failed to load baselines: %s", exc)
