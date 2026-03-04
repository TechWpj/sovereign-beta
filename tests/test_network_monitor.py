"""Tests for the Real-Time Network Traffic Monitor (Ability 1)."""
from __future__ import annotations

import time
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from sovereign_titan.security.network_monitor import (
    ConnectionInfo,
    NetworkMonitor,
    NetworkSnapshot,
    PORT_PROTOCOLS,
    TLS_PORTS,
    CLEARTEXT_PORTS,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_conn(
    pid=1234,
    process_name="chrome.exe",
    local_addr="192.168.1.10",
    local_port=54321,
    remote_addr="142.250.80.46",
    remote_port=443,
    status="ESTABLISHED",
    family="IPv4",
    protocol="https",
    is_encrypted=True,
    direction="outbound",
) -> ConnectionInfo:
    return ConnectionInfo(
        pid=pid,
        process_name=process_name,
        local_addr=local_addr,
        local_port=local_port,
        remote_addr=remote_addr,
        remote_port=remote_port,
        status=status,
        family=family,
        protocol=protocol,
        is_encrypted=is_encrypted,
        direction=direction,
    )


@pytest.fixture
def monitor():
    return NetworkMonitor()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestConnectionInfo:
    def test_to_dict(self):
        conn = _make_conn()
        d = conn.to_dict()
        assert d["pid"] == 1234
        assert d["process_name"] == "chrome.exe"
        assert d["remote_port"] == 443
        assert d["is_encrypted"] is True
        assert d["protocol"] == "https"

    def test_direction_field(self):
        conn = _make_conn(direction="listening", status="LISTEN")
        assert conn.direction == "listening"


class TestNetworkSnapshot:
    def test_summary(self):
        conns = [_make_conn(), _make_conn(is_encrypted=False, remote_port=80, protocol="http")]
        snap = NetworkSnapshot(
            timestamp=time.time(),
            connections=conns,
            bytes_sent=1000,
            bytes_recv=2000,
            bytes_sent_delta=100,
            bytes_recv_delta=200,
            connection_count_by_state={"ESTABLISHED": 2},
            connection_count_by_protocol={"https": 1, "http": 1},
        )
        summary = snap.summary()
        assert "Connections: 2" in summary
        assert "Encrypted: 1" in summary

    def test_to_dict(self):
        snap = NetworkSnapshot(
            timestamp=123.0,
            connections=[_make_conn()],
            bytes_sent=500,
            bytes_recv=600,
        )
        d = snap.to_dict()
        assert d["connection_count"] == 1
        assert d["bytes_sent"] == 500


class TestNetworkMonitor:
    def test_classify_protocol_known_port(self, monitor):
        assert monitor._classify_protocol(443, 0) == "https"
        assert monitor._classify_protocol(22, 0) == "ssh"
        assert monitor._classify_protocol(80, 0) == "http"
        assert monitor._classify_protocol(3306, 0) == "mysql"

    def test_classify_protocol_unknown_port(self, monitor):
        assert monitor._classify_protocol(55555, 44444) == "unknown"

    def test_classify_protocol_local_port_fallback(self, monitor):
        assert monitor._classify_protocol(55555, 80) == "http"

    def test_is_encrypted_tls_port(self, monitor):
        assert monitor._is_encrypted(443, 0) is True
        assert monitor._is_encrypted(993, 0) is True
        assert monitor._is_encrypted(8443, 0) is True

    def test_is_encrypted_cleartext_port(self, monitor):
        assert monitor._is_encrypted(80, 0) is False
        assert monitor._is_encrypted(21, 0) is False

    def test_classify_direction(self, monitor):
        assert monitor._classify_direction("LISTEN", "") == "listening"
        assert monitor._classify_direction("ESTABLISHED", "1.2.3.4") == "outbound"
        assert monitor._classify_direction("ESTABLISHED", "") == "listening"

    def test_is_private_ip(self, monitor):
        assert monitor._is_private_ip("127.0.0.1") is True
        assert monitor._is_private_ip("10.0.0.1") is True
        assert monitor._is_private_ip("192.168.1.1") is True
        assert monitor._is_private_ip("172.16.0.1") is True
        assert monitor._is_private_ip("172.32.0.1") is False
        assert monitor._is_private_ip("8.8.8.8") is False
        assert monitor._is_private_ip("") is True

    @patch("sovereign_titan.security.network_monitor.psutil")
    def test_take_snapshot(self, mock_psutil, monitor):
        # Mock net_io_counters
        mock_io = MagicMock()
        mock_io.bytes_sent = 5000
        mock_io.bytes_recv = 10000
        mock_psutil.net_io_counters.return_value = mock_io

        # Mock net_connections to return empty (avoid needing real connections)
        mock_psutil.net_connections.return_value = []

        snapshot = monitor.take_snapshot()
        assert isinstance(snapshot, NetworkSnapshot)
        assert snapshot.bytes_sent == 5000
        assert snapshot.bytes_recv == 10000
        assert snapshot.connections == []

    def test_get_connections_filter(self, monitor):
        # Populate a snapshot manually
        conns = [
            _make_conn(process_name="chrome.exe", status="ESTABLISHED", protocol="https"),
            _make_conn(process_name="firefox.exe", status="ESTABLISHED", protocol="http", is_encrypted=False),
            _make_conn(process_name="sshd.exe", status="LISTEN", protocol="ssh", is_encrypted=False),
        ]
        snap = NetworkSnapshot(
            timestamp=time.time(),
            connections=conns,
            bytes_sent=0, bytes_recv=0,
        )
        monitor._snapshots.append(snap)

        # Filter by process
        result = monitor.get_connections(process="chrome")
        assert len(result) == 1
        assert result[0].process_name == "chrome.exe"

        # Filter by status
        result = monitor.get_connections(status="LISTEN")
        assert len(result) == 1
        assert result[0].process_name == "sshd.exe"

        # Filter encrypted only
        result = monitor.get_connections(encrypted_only=True)
        assert len(result) == 1

    def test_bandwidth_trend_insufficient_data(self, monitor):
        trend = monitor.get_bandwidth_trend()
        assert trend["samples"] == 0

    def test_bandwidth_trend_with_data(self, monitor):
        now = time.time()
        for i in range(5):
            snap = NetworkSnapshot(
                timestamp=now + i * 10,
                connections=[],
                bytes_sent=i * 1000,
                bytes_recv=i * 2000,
                bytes_sent_delta=1000,
                bytes_recv_delta=2000,
            )
            monitor._snapshots.append(snap)
        trend = monitor.get_bandwidth_trend(window=5)
        assert trend["samples"] == 5

    def test_geolocate_private_ip(self, monitor):
        result = monitor.geolocate_ip("192.168.1.1")
        assert result["country"] == "Private"

    def test_geolocate_cache(self, monitor):
        monitor._geoip_cache["8.8.8.8"] = {"ip": "8.8.8.8", "country": "US"}
        monitor._geoip_cache_times["8.8.8.8"] = time.time()
        result = monitor.geolocate_ip("8.8.8.8")
        assert result["country"] == "US"

    def test_to_ndr_connections(self, monitor):
        conns = [
            _make_conn(remote_addr="1.2.3.4", remote_port=443, status="ESTABLISHED"),
            _make_conn(remote_addr="", remote_port=0, status="LISTEN"),
        ]
        snap = NetworkSnapshot(
            timestamp=time.time(), connections=conns,
            bytes_sent=0, bytes_recv=0,
        )
        ndr = monitor.to_ndr_connections(snap)
        assert len(ndr) == 1
        assert ndr[0]["remote_addr"] == "1.2.3.4"

    def test_port_protocols_dict(self):
        """Verify PORT_PROTOCOLS has well-known mappings."""
        assert PORT_PROTOCOLS[80] == "http"
        assert PORT_PROTOCOLS[443] == "https"
        assert PORT_PROTOCOLS[22] == "ssh"
        assert len(PORT_PROTOCOLS) >= 30

    def test_process_name_cache(self, monitor):
        """Resolve System for PID 0."""
        assert monitor._resolve_process_name(0) == "System"
