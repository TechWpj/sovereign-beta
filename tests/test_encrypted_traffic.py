"""Tests for the Encrypted Traffic Analyzer (Ability 2)."""
from __future__ import annotations

import time
from dataclasses import dataclass
from unittest.mock import MagicMock, patch

import pytest

from sovereign_titan.security.encrypted_traffic import (
    CertificateInfo,
    EncryptedTrafficAnalyzer,
    EncryptedTrafficReport,
    EncryptionProfile,
    TLS_PORTS,
    CLEARTEXT_PORTS,
    SENSITIVE_CLEARTEXT_PORTS,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@dataclass
class FakeConnection:
    """Minimal stand-in for ConnectionInfo."""
    process_name: str = "chrome.exe"
    remote_addr: str = "142.250.80.46"
    remote_port: int = 443
    local_port: int = 54321
    status: str = "ESTABLISHED"
    is_encrypted: bool = True
    direction: str = "outbound"


@pytest.fixture
def analyzer():
    return EncryptedTrafficAnalyzer(cert_check_timeout=2)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestEncryptionClassification:
    def test_tls_port_classified_encrypted(self, analyzer):
        conns = [FakeConnection(remote_port=443, is_encrypted=True)]
        report = analyzer.analyze(conns)
        assert report.encrypted_count == 1
        assert report.cleartext_count == 0
        assert report.encryption_ratio == 1.0

    def test_cleartext_port_classified(self, analyzer):
        conns = [FakeConnection(remote_port=80, is_encrypted=False)]
        report = analyzer.analyze(conns)
        assert report.cleartext_count == 1
        assert report.encrypted_count == 0

    def test_mixed_connections(self, analyzer):
        conns = [
            FakeConnection(remote_port=443, is_encrypted=True),
            FakeConnection(remote_port=80, is_encrypted=False),
            FakeConnection(remote_port=8443, is_encrypted=True),
        ]
        report = analyzer.analyze(conns)
        assert report.encrypted_count == 2
        assert report.cleartext_count == 1
        assert abs(report.encryption_ratio - 2/3) < 0.01

    def test_listen_sockets_excluded(self, analyzer):
        conns = [
            FakeConnection(status="LISTEN", remote_port=443),
            FakeConnection(status="ESTABLISHED", remote_port=80, is_encrypted=False),
        ]
        report = analyzer.analyze(conns)
        assert report.total_connections == 1


class TestCleartextRiskFlags:
    def test_cleartext_on_sensitive_port(self, analyzer):
        conns = [FakeConnection(
            process_name="ftp_client.exe",
            remote_port=21,
            is_encrypted=False,
        )]
        report = analyzer.analyze(conns)
        assert len(report.risk_flags) == 1
        assert report.risk_flags[0]["severity"] == "high"
        assert "cleartext" in report.risk_flags[0]["description"].lower()

    def test_no_risk_for_encrypted(self, analyzer):
        conns = [FakeConnection(remote_port=443, is_encrypted=True)]
        report = analyzer.analyze(conns)
        assert len(report.risk_flags) == 0

    def test_cleartext_on_non_sensitive_port(self, analyzer):
        conns = [FakeConnection(remote_port=8080, is_encrypted=False)]
        report = analyzer.analyze(conns)
        assert len(report.risk_flags) == 0  # 8080 not in SENSITIVE_CLEARTEXT_PORTS


class TestEncryptionProfile:
    def test_process_profile_built(self, analyzer):
        conns = [
            FakeConnection(process_name="chrome.exe", remote_port=443, is_encrypted=True),
            FakeConnection(process_name="chrome.exe", remote_port=80, is_encrypted=False),
            FakeConnection(process_name="firefox.exe", remote_port=443, is_encrypted=True),
        ]
        report = analyzer.analyze(conns)
        assert len(report.process_profiles) == 2

        chrome = next(p for p in report.process_profiles if p.process_name == "chrome.exe")
        assert chrome.total_connections == 2
        assert chrome.encrypted_connections == 1
        assert chrome.encryption_ratio == 0.5


class TestCertificateValidation:
    def test_cert_info_defaults(self):
        cert = CertificateInfo(host="example.com", port=443)
        assert cert.is_expired is False
        assert cert.is_self_signed is False
        assert cert.error == ""

    def test_cert_to_dict(self):
        cert = CertificateInfo(
            host="example.com", port=443,
            subject={"commonName": "example.com"},
            is_expired=True,
        )
        d = cert.to_dict()
        assert d["host"] == "example.com"
        assert d["is_expired"] is True

    @patch("sovereign_titan.security.encrypted_traffic.socket.create_connection")
    def test_cert_connection_refused(self, mock_conn, analyzer):
        mock_conn.side_effect = ConnectionRefusedError()
        cert = analyzer.validate_certificate("example.com", 443)
        assert "refused" in cert.error.lower()

    @patch("sovereign_titan.security.encrypted_traffic.socket.create_connection")
    def test_cert_timeout(self, mock_conn, analyzer):
        import socket
        mock_conn.side_effect = socket.timeout()
        cert = analyzer.validate_certificate("example.com", 443)
        assert "timed out" in cert.error.lower()

    def test_cert_cache(self, analyzer):
        cert = CertificateInfo(host="cached.com", port=443, error="test")
        analyzer._cert_cache["cached.com:443"] = cert
        analyzer._cert_cache_times["cached.com:443"] = time.time()
        result = analyzer.validate_certificate("cached.com", 443)
        assert result.error == "test"

    def test_cert_risk_score_expired(self, analyzer):
        cert = CertificateInfo(host="x", port=443, is_expired=True)
        assert analyzer.get_cert_risk_score(cert) == 0.8

    def test_cert_risk_score_self_signed(self, analyzer):
        cert = CertificateInfo(host="x", port=443, is_self_signed=True)
        assert analyzer.get_cert_risk_score(cert) == 0.7

    def test_cert_risk_score_expiring_soon(self, analyzer):
        cert = CertificateInfo(host="x", port=443, days_until_expiry=15)
        assert analyzer.get_cert_risk_score(cert) == 0.4

    def test_cert_risk_score_healthy(self, analyzer):
        cert = CertificateInfo(host="x", port=443, days_until_expiry=365)
        assert analyzer.get_cert_risk_score(cert) == 0.0


class TestEntropy:
    def test_empty_data(self):
        assert EncryptedTrafficAnalyzer.compute_entropy(b"") == 0.0

    def test_uniform_data(self):
        # All same byte = 0 entropy
        assert EncryptedTrafficAnalyzer.compute_entropy(b"\x00" * 100) == 0.0

    def test_high_entropy(self):
        # Random-ish data should have high entropy
        import os
        data = os.urandom(1024)
        entropy = EncryptedTrafficAnalyzer.compute_entropy(data)
        assert entropy > 7.0  # Encrypted data is typically > 7.5

    def test_low_entropy_text(self):
        data = b"hello world " * 100
        entropy = EncryptedTrafficAnalyzer.compute_entropy(data)
        assert entropy < 4.0


class TestReportSummary:
    def test_summary_no_issues(self, analyzer):
        conns = [FakeConnection(remote_port=443, is_encrypted=True)]
        report = analyzer.analyze(conns)
        summary = report.summary()
        assert "Encrypted: 1" in summary

    def test_summary_with_risk_flags(self, analyzer):
        conns = [FakeConnection(remote_port=23, is_encrypted=False)]
        report = analyzer.analyze(conns)
        summary = report.summary()
        assert "Risk Flags" in summary
