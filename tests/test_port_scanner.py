"""Tests for the Port Scanner & Service Fingerprinting (Ability 4)."""
from __future__ import annotations

import json
import socket
import time
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from sovereign_titan.security.port_scanner import (
    PortScanner,
    PortResult,
    ScanResult,
    SERVICE_SIGNATURES,
    KNOWN_VULNERABILITIES,
    COMMON_PORTS,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def scanner(tmp_path):
    return PortScanner(
        max_threads=5,
        connect_timeout=1.0,
        baseline_path=str(tmp_path / "baseline.json"),
    )


def _make_port_result(port=80, state="open", service="http", banner="HTTP/1.1 200 OK"):
    return PortResult(port=port, state=state, service=service, banner=banner)


def _make_scan_result(target="localhost", open_ports=None):
    if open_ports is None:
        open_ports = [_make_port_result()]
    return ScanResult(
        target=target,
        timestamp=time.time(),
        scan_type="local",
        ports_scanned=len(open_ports),
        open_ports=open_ports,
        duration=0.5,
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPortResult:
    def test_to_dict(self):
        pr = _make_port_result(port=22, service="ssh", banner="SSH-2.0-OpenSSH_8.9")
        d = pr.to_dict()
        assert d["port"] == 22
        assert d["service"] == "ssh"
        assert d["state"] == "open"


class TestScanResult:
    def test_summary(self):
        scan = _make_scan_result(open_ports=[
            _make_port_result(port=22, service="ssh"),
            _make_port_result(port=80, service="http"),
        ])
        summary = scan.summary()
        assert "Open: 2" in summary
        assert "22/tcp" in summary
        assert "80/tcp" in summary

    def test_to_dict(self):
        scan = _make_scan_result()
        d = scan.to_dict()
        assert d["target"] == "localhost"
        assert d["open_count"] == 1


class TestServiceIdentification:
    def test_ssh_banner(self, scanner):
        assert scanner._identify_service("SSH-2.0-OpenSSH_8.9", 0) == "ssh"

    def test_http_banner(self, scanner):
        assert scanner._identify_service("HTTP/1.1 200 OK", 0) == "http"

    def test_ftp_banner(self, scanner):
        assert scanner._identify_service("220 FTP server ready", 0) == "ftp"

    def test_redis_banner(self, scanner):
        assert scanner._identify_service("+PONG", 0) == "redis"

    def test_mysql_banner(self, scanner):
        assert scanner._identify_service("MySQL 8.0.31", 0) == "mysql"

    def test_vnc_banner(self, scanner):
        assert scanner._identify_service("RFB 003.008", 0) == "vnc"

    def test_unknown_banner_falls_back_to_port(self, scanner):
        assert scanner._identify_service("", 22) == "ssh"
        assert scanner._identify_service("", 443) == "https"

    def test_completely_unknown(self, scanner):
        assert scanner._identify_service("", 55555) == ""


class TestVersionExtraction:
    def test_openssh_version(self):
        assert "OpenSSH" in PortScanner._extract_version("SSH-2.0-OpenSSH_8.9p1")

    def test_apache_version(self):
        assert "Apache" in PortScanner._extract_version("Server: Apache/2.4.51")

    def test_nginx_version(self):
        assert "nginx" in PortScanner._extract_version("Server: nginx/1.21.4")

    def test_no_version(self):
        assert PortScanner._extract_version("") == ""

    def test_no_match(self):
        assert PortScanner._extract_version("Some random banner") == ""


class TestVulnerabilityCheck:
    def test_old_openssh(self):
        vulns = PortScanner._check_vulnerabilities("ssh", "SSH-2.0-OpenSSH_6.7p1")
        assert len(vulns) >= 1
        assert any("Outdated" in v["description"] for v in vulns)

    def test_current_ssh_no_vulns(self):
        vulns = PortScanner._check_vulnerabilities("ssh", "SSH-2.0-OpenSSH_9.5")
        assert len(vulns) == 0

    def test_old_apache(self):
        vulns = PortScanner._check_vulnerabilities("http", "Server: Apache/2.2.31")
        assert len(vulns) >= 1

    def test_no_banner(self):
        vulns = PortScanner._check_vulnerabilities("http", "")
        assert vulns == []


class TestLocalScan:
    @patch("sovereign_titan.security.port_scanner.psutil.net_connections")
    def test_local_scan_finds_ports(self, mock_conns, scanner):
        conn = MagicMock()
        conn.status = "LISTEN"
        conn.laddr = MagicMock()
        conn.laddr.port = 8080
        conn.pid = 1234

        mock_conns.return_value = [conn]

        with patch("sovereign_titan.security.port_scanner.psutil.Process") as mock_proc:
            mock_proc.return_value.name.return_value = "python.exe"
            with patch.object(scanner, "_grab_banner", return_value=""):
                result = scanner.scan_local()

        assert len(result.open_ports) == 1
        assert result.open_ports[0].port == 8080
        assert result.open_ports[0].process_name == "python.exe"

    @patch("sovereign_titan.security.port_scanner.psutil.net_connections")
    def test_local_scan_no_ports(self, mock_conns, scanner):
        mock_conns.return_value = []
        result = scanner.scan_local()
        assert len(result.open_ports) == 0


class TestRemoteScan:
    def test_scan_single_port_closed(self, scanner):
        result = scanner._scan_single_port("192.0.2.1", 65534)
        # 192.0.2.1 is TEST-NET, connection should fail
        assert result is not None
        assert result.state in ("closed", "filtered")


class TestBaseline:
    def test_save_and_compare_no_drift(self, scanner):
        scan = _make_scan_result(open_ports=[
            _make_port_result(port=22),
            _make_port_result(port=80),
        ])
        scanner.save_baseline(scan)

        diff = scanner.compare_baseline(scan)
        assert diff["drift_detected"] is False
        assert diff["new_ports"] == []
        assert diff["removed_ports"] == []

    def test_detect_new_port(self, scanner):
        original = _make_scan_result(open_ports=[_make_port_result(port=22)])
        scanner.save_baseline(original)

        current = _make_scan_result(open_ports=[
            _make_port_result(port=22),
            _make_port_result(port=3389),
        ])
        diff = scanner.compare_baseline(current)
        assert diff["drift_detected"] is True
        assert 3389 in diff["new_ports"]

    def test_detect_removed_port(self, scanner):
        original = _make_scan_result(open_ports=[
            _make_port_result(port=22),
            _make_port_result(port=80),
        ])
        scanner.save_baseline(original)

        current = _make_scan_result(open_ports=[_make_port_result(port=22)])
        diff = scanner.compare_baseline(current)
        assert diff["drift_detected"] is True
        assert 80 in diff["removed_ports"]

    def test_no_baseline_returns_error(self, scanner):
        scan = _make_scan_result()
        diff = scanner.compare_baseline(scan)
        assert "error" in diff

    def test_baseline_persistence(self, scanner):
        scan = _make_scan_result(open_ports=[_make_port_result(port=22)])
        scanner.save_baseline(scan)

        # Create new scanner with same path
        scanner2 = PortScanner(baseline_path=scanner._baseline_path)
        diff = scanner2.compare_baseline(scan)
        assert diff["drift_detected"] is False


class TestCommonPorts:
    def test_common_ports_populated(self):
        assert 22 in COMMON_PORTS
        assert 80 in COMMON_PORTS
        assert 443 in COMMON_PORTS
        assert len(COMMON_PORTS) >= 20
