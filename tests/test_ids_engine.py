"""Tests for the IDS Rules Engine (Ability 5)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List

import pytest

from sovereign_titan.security.ids_engine import (
    IDSEngine,
    IDSAlert,
    IDSReport,
    IDSRule,
    SEVERITY_SCORES,
    AUTH_PORTS,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@dataclass
class FakeConnection:
    # Default to unknown process so IDS rules trigger during tests.
    # Use a known-safe name (chrome.exe, svchost.exe) when testing whitelisting.
    process_name: str = "unknown_tool.exe"
    local_addr: str = "192.168.1.10"
    local_port: int = 54321
    remote_addr: str = "142.250.80.46"
    remote_port: int = 443
    status: str = "ESTABLISHED"
    is_encrypted: bool = True
    direction: str = "outbound"


@dataclass
class FakeDNSRecord:
    domain: str = "example.com"
    record_type: str = "A"
    data: str = "93.184.216.34"


@pytest.fixture
def engine():
    return IDSEngine()


# ---------------------------------------------------------------------------
# Tests — Default Rules
# ---------------------------------------------------------------------------

class TestDefaultRules:
    def test_all_default_rules_registered(self, engine):
        rules = engine.get_rules()
        rule_ids = {r.rule_id for r in rules}
        assert "BEH-001" in rule_ids
        assert "BEH-002" in rule_ids
        assert "BEH-003" in rule_ids
        assert "RATE-001" in rule_ids
        assert "LAT-001" in rule_ids
        assert "SIG-001" in rule_ids

    def test_all_rules_enabled_by_default(self, engine):
        for rule in engine.get_rules():
            assert rule.enabled is True


class TestEnableDisableRules:
    def test_disable_rule(self, engine):
        assert engine.disable_rule("BEH-001") is True
        rule = engine._rules["BEH-001"]
        assert rule.enabled is False

    def test_enable_rule(self, engine):
        engine.disable_rule("BEH-001")
        assert engine.enable_rule("BEH-001") is True
        assert engine._rules["BEH-001"].enabled is True

    def test_disable_nonexistent_rule(self, engine):
        assert engine.disable_rule("NONEXIST") is False

    def test_disabled_rule_not_evaluated(self, engine):
        engine.disable_rule("BEH-001")
        # Create port scan conditions
        conns = [FakeConnection(remote_addr="1.2.3.4", local_port=i) for i in range(25)]
        engine._port_scan_tracker["1.2.3.4"]["ports"] = set(range(25))
        engine._port_scan_tracker["1.2.3.4"]["first_seen"] = time.time()

        report = engine.analyze(conns)
        beh001_alerts = [a for a in report.alerts if a.rule_id == "BEH-001"]
        assert len(beh001_alerts) == 0


class TestPortScanDetection:
    def test_port_scan_detected(self, engine):
        """BEH-001: >20 unique ports from single IP triggers alert."""
        conns = [
            FakeConnection(remote_addr="10.0.0.1", local_port=port)
            for port in range(25)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-001"]
        assert len(alerts) >= 1
        assert alerts[0].severity == "high"

    def test_no_port_scan_below_threshold(self, engine):
        conns = [
            FakeConnection(remote_addr="10.0.0.1", local_port=port)
            for port in range(5)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-001"]
        assert len(alerts) == 0


class TestBruteForceDetection:
    def test_brute_force_detected(self, engine):
        """BEH-002: >10 auth port attempts triggers alert."""
        conns = [
            FakeConnection(remote_addr="10.0.0.1", local_port=22)
            for _ in range(15)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-002"]
        assert len(alerts) >= 1

    def test_no_brute_force_on_non_auth_port(self, engine):
        conns = [
            FakeConnection(remote_addr="10.0.0.1", local_port=80)
            for _ in range(15)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-002"]
        assert len(alerts) == 0


class TestExfiltrationDetection:
    def test_exfiltration_high_outbound(self, engine):
        """BEH-003: >50 outbound connections from single process."""
        conns = [
            FakeConnection(process_name="suspicious.exe", direction="outbound",
                          remote_addr=f"1.2.3.{i % 256}")
            for i in range(55)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-003"]
        assert len(alerts) >= 1
        assert alerts[0].severity == "critical"

    def test_no_exfiltration_normal(self, engine):
        conns = [
            FakeConnection(process_name="chrome.exe", direction="outbound")
            for _ in range(5)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-003"]
        assert len(alerts) == 0


class TestRateSpikeDetection:
    def test_rate_spike_detected(self, engine):
        """RATE-001: >50 connections from single IP."""
        ip = "10.0.0.99"
        conns = [FakeConnection(remote_addr=ip) for _ in range(55)]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "RATE-001"]
        assert len(alerts) >= 1

    def test_no_rate_spike_normal(self, engine):
        conns = [FakeConnection(remote_addr="10.0.0.1") for _ in range(5)]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "RATE-001"]
        assert len(alerts) == 0


class TestLateralMovement:
    def test_lateral_movement_detected(self, engine):
        """LAT-001: Internal→internal on unusual port."""
        conns = [FakeConnection(
            process_name="suspicious.exe",
            local_addr="192.168.1.10",
            remote_addr="192.168.1.20",
            remote_port=4444,  # Unusual port
            status="ESTABLISHED",
        )]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "LAT-001"]
        assert len(alerts) >= 1

    def test_no_lateral_on_common_port(self, engine):
        conns = [FakeConnection(
            process_name="suspicious.exe",
            local_addr="192.168.1.10",
            remote_addr="192.168.1.20",
            remote_port=443,  # Common port
            status="ESTABLISHED",
        )]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "LAT-001"]
        assert len(alerts) == 0

    def test_no_lateral_external_ip(self, engine):
        conns = [FakeConnection(
            local_addr="192.168.1.10",
            remote_addr="8.8.8.8",  # External
            remote_port=4444,
            status="ESTABLISHED",
        )]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "LAT-001"]
        assert len(alerts) == 0


class TestDNSTxtPayload:
    def test_base64_payload_detected(self, engine):
        """SIG-001: Base64 in DNS domain labels."""
        b64_label = "dGhpcyBpcyBhIHRlc3QgcGF5bG9hZCBmb3IgZG5zIHR1bm5lbGluZw=="
        dns = [FakeDNSRecord(domain=f"{b64_label}.evil.com")]
        report = engine.analyze(connections=[], dns_records=dns)
        alerts = [a for a in report.alerts if a.rule_id == "SIG-001"]
        assert len(alerts) >= 1

    def test_normal_dns_no_alert(self, engine):
        dns = [FakeDNSRecord(domain="www.google.com")]
        report = engine.analyze(connections=[], dns_records=dns)
        alerts = [a for a in report.alerts if a.rule_id == "SIG-001"]
        assert len(alerts) == 0


class TestAlertToAnomaly:
    def test_to_anomaly_high(self):
        alert = IDSAlert(
            rule_id="BEH-001",
            rule_name="Port Scan",
            severity="high",
            source_ip="10.0.0.1",
            description="Port scan detected",
            evidence={"process": "nmap.exe", "port": 0},
        )
        anomaly = alert.to_anomaly()
        assert anomaly.score == SEVERITY_SCORES["high"]
        assert anomaly.level == "concerning"
        assert "IDS" in anomaly.reason

    def test_to_anomaly_critical(self):
        alert = IDSAlert(
            rule_id="BEH-003",
            rule_name="Exfiltration",
            severity="critical",
            source_ip="localhost",
            description="Data exfiltration",
            evidence={"process": "bad.exe", "port": 443},
        )
        anomaly = alert.to_anomaly()
        assert anomaly.score == 0.9
        assert anomaly.level == "critical"

    def test_to_anomaly_low(self):
        alert = IDSAlert(
            rule_id="TEST",
            rule_name="Test",
            severity="low",
            source_ip="10.0.0.1",
            description="Test alert",
        )
        anomaly = alert.to_anomaly()
        assert anomaly.score == 0.35
        assert anomaly.level == "notable"


class TestReportSummary:
    def test_summary_no_alerts(self, engine):
        report = engine.analyze(connections=[])
        summary = report.summary()
        assert "No alerts" in summary

    def test_summary_with_alerts(self, engine):
        conns = [FakeConnection(remote_addr="10.0.0.1", local_port=i) for i in range(25)]
        report = engine.analyze(conns)
        if report.alerts:
            summary = report.summary()
            assert "Alerts:" in summary


class TestAlertStorage:
    def test_alerts_stored(self, engine):
        conns = [FakeConnection(remote_addr="10.0.0.1", local_port=i) for i in range(25)]
        engine.analyze(conns)
        all_alerts = engine.get_alerts()
        # Should have stored any alerts generated
        assert isinstance(all_alerts, list)

    def test_get_alerts_severity_filter(self, engine):
        conns = [FakeConnection(remote_addr="10.0.0.1", local_port=i) for i in range(25)]
        engine.analyze(conns)
        high_alerts = engine.get_alerts(severity="high")
        for a in high_alerts:
            assert a.severity == "high"


class TestInternalIPCheck:
    def test_private_ips(self):
        assert IDSEngine._is_internal("192.168.1.1") is True
        assert IDSEngine._is_internal("10.0.0.1") is True
        assert IDSEngine._is_internal("172.16.0.1") is True
        assert IDSEngine._is_internal("127.0.0.1") is True

    def test_public_ips(self):
        assert IDSEngine._is_internal("8.8.8.8") is False
        assert IDSEngine._is_internal("142.250.80.46") is False


class TestWhitelisting:
    """Ensure safe processes, loopback, and ephemeral ports don't trigger alerts."""

    def test_safe_process_no_port_scan(self, engine):
        """chrome.exe connecting to many ports should NOT trigger port scan."""
        conns = [
            FakeConnection(process_name="chrome.exe", remote_addr="10.0.0.1", local_port=port)
            for port in range(25)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-001"]
        assert len(alerts) == 0

    def test_loopback_no_lateral_movement(self, engine):
        """127.0.0.1 → 127.0.0.1 should NOT trigger lateral movement."""
        conns = [FakeConnection(
            process_name="suspicious.exe",
            local_addr="127.0.0.1",
            remote_addr="127.0.0.1",
            remote_port=4444,
            status="ESTABLISHED",
        )]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "LAT-001"]
        assert len(alerts) == 0

    def test_safe_process_no_exfiltration(self, engine):
        """claude.exe with many outbound connections is normal."""
        conns = [
            FakeConnection(process_name="claude.exe", direction="outbound",
                          remote_addr=f"1.2.3.{i % 256}")
            for i in range(55)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-003"]
        assert len(alerts) == 0

    def test_safe_process_no_rate_spike(self, engine):
        """svchost.exe with many connections should NOT trigger rate spike."""
        conns = [FakeConnection(process_name="svchost.exe", remote_addr="10.0.0.1")
                 for _ in range(55)]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "RATE-001"]
        assert len(alerts) == 0

    def test_ephemeral_ports_no_port_scan(self, engine):
        """Ephemeral local ports (>49152) should not count as scanned ports."""
        conns = [
            FakeConnection(process_name="suspicious.exe", remote_addr="10.0.0.1",
                          local_port=49152 + i)
            for i in range(25)
        ]
        report = engine.analyze(conns)
        alerts = [a for a in report.alerts if a.rule_id == "BEH-001"]
        assert len(alerts) == 0

    def test_loopback_helper(self):
        assert IDSEngine._is_loopback("127.0.0.1") is True
        assert IDSEngine._is_loopback("::1") is True
        assert IDSEngine._is_loopback("0.0.0.0") is True
        assert IDSEngine._is_loopback("192.168.1.1") is False

    def test_safe_process_helper(self):
        assert IDSEngine._is_safe_process("chrome.exe") is True
        assert IDSEngine._is_safe_process("svchost.exe") is True
        assert IDSEngine._is_safe_process("Claude.exe") is True  # case-insensitive
        assert IDSEngine._is_safe_process("suspicious.exe") is False
        assert IDSEngine._is_safe_process("") is False

    def test_empty_ip(self):
        assert IDSEngine._is_internal("") is False
