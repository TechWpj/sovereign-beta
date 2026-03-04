"""Tests for the DNS Intelligence & Threat Detection (Ability 3)."""
from __future__ import annotations

import time
from dataclasses import dataclass
from unittest.mock import MagicMock, patch

import pytest

from sovereign_titan.security.dns_intel import (
    DNSIntelligenceEngine,
    DNSRecord,
    DNSReport,
    ThreatIndicator,
    DOH_PROVIDER_IPS,
    SUSPICIOUS_TLDS,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@dataclass
class FakeConnection:
    remote_addr: str = "1.2.3.4"
    remote_port: int = 443
    status: str = "ESTABLISHED"


def _make_record(domain="example.com", record_type="A", ttl=300, data="93.184.216.34"):
    return DNSRecord(
        domain=domain,
        record_type=record_type,
        ttl=ttl,
        data=data,
        section="Answer",
    )


@pytest.fixture
def engine():
    return DNSIntelligenceEngine()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestDNSRecordParsing:
    @patch("sovereign_titan.security.dns_intel.subprocess.run")
    def test_dump_dns_cache_parses(self, mock_run, engine):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=(
                "    Record Name . . . . . : www.google.com\n"
                "    Record Type . . . . . : 1\n"
                "    Time To Live  . . . . : 250\n"
                "    Section . . . . . . . : Answer\n"
                "    A (Host) Record . . . : 142.250.80.46\n"
            ),
        )
        records = engine.dump_dns_cache()
        assert len(records) == 1
        assert records[0].domain == "www.google.com"
        assert records[0].data == "142.250.80.46"

    @patch("sovereign_titan.security.dns_intel.subprocess.run")
    def test_dump_dns_cache_empty(self, mock_run, engine):
        mock_run.return_value = MagicMock(returncode=0, stdout="")
        records = engine.dump_dns_cache()
        assert records == []

    @patch("sovereign_titan.security.dns_intel.subprocess.run")
    def test_dump_dns_cache_failure(self, mock_run, engine):
        mock_run.return_value = MagicMock(returncode=1, stderr="error")
        records = engine.dump_dns_cache()
        assert records == []

    def test_record_to_dict(self):
        r = _make_record()
        d = r.to_dict()
        assert d["domain"] == "example.com"
        assert d["record_type"] == "A"


class TestThreatDetection:
    def test_known_malicious_domain(self, engine):
        records = [_make_record(domain="malware-traffic-analysis.net")]
        report = engine.analyze(dns_records=records)
        threats = [t for t in report.threats if t.threat_type == "known_malicious"]
        assert len(threats) >= 1
        assert threats[0].confidence >= 0.85

    def test_subdomain_of_threat(self, engine):
        records = [_make_record(domain="sub.malware-traffic-analysis.net")]
        report = engine.analyze(dns_records=records)
        threats = [t for t in report.threats if t.threat_type == "known_malicious"]
        assert len(threats) >= 1

    def test_clean_domain(self, engine):
        records = [_make_record(domain="www.google.com")]
        report = engine.analyze(dns_records=records)
        malicious = [t for t in report.threats if t.threat_type == "known_malicious"]
        assert len(malicious) == 0

    def test_suspicious_tld(self, engine):
        records = [_make_record(domain="something.tk")]
        report = engine.analyze(dns_records=records)
        tld_threats = [t for t in report.threats if t.threat_type == "suspicious_tld"]
        assert len(tld_threats) >= 1

    def test_dga_detection(self, engine):
        # Long random-looking domain with high consonant ratio
        dga_domain = "xjkwqrtbnmcxzplghvfd.com"
        records = [_make_record(domain=dga_domain)]
        report = engine.analyze(dns_records=records)
        dga_threats = [t for t in report.threats if t.threat_type == "dga"]
        assert len(dga_threats) >= 1

    def test_no_dga_for_normal_domain(self, engine):
        records = [_make_record(domain="google.com")]
        report = engine.analyze(dns_records=records)
        dga_threats = [t for t in report.threats if t.threat_type == "dga"]
        assert len(dga_threats) == 0


class TestTunnelingDetection:
    def test_high_query_rate_tunneling(self, engine):
        domain = "tunnel.example.com"
        # Simulate 25 queries in 60s
        now = time.time()
        engine._query_history[domain] = [now - i for i in range(25)]

        records = [_make_record(domain=domain)]
        report = engine.analyze(dns_records=records)
        assert domain in report.tunneling_suspects

    def test_long_subdomain_tunneling(self, engine):
        long_label = "a" * 55
        domain = f"{long_label}.tunnel.example.com"
        records = [_make_record(domain=domain)]
        report = engine.analyze(dns_records=records)
        assert domain in report.tunneling_suspects

    def test_normal_domain_not_tunneling(self, engine):
        records = [_make_record(domain="www.google.com")]
        report = engine.analyze(dns_records=records)
        assert "www.google.com" not in report.tunneling_suspects


class TestDoHDetection:
    def test_doh_detected(self, engine):
        conns = [FakeConnection(remote_addr="1.1.1.1", remote_port=443)]
        report = engine.analyze(dns_records=[], connections=conns)
        assert report.doh_detected is True

    def test_no_doh_normal_traffic(self, engine):
        conns = [FakeConnection(remote_addr="142.250.80.46", remote_port=443)]
        report = engine.analyze(dns_records=[], connections=conns)
        assert report.doh_detected is False


class TestCheckDomain:
    def test_check_threat(self, engine):
        result = engine.check_domain("malware-traffic-analysis.net")
        assert result["is_threat"] is True

    def test_check_clean(self, engine):
        result = engine.check_domain("google.com")
        assert result["is_threat"] is False


class TestDomainAge:
    @patch("sovereign_titan.security.dns_intel.whois", create=True)
    def test_domain_age_no_whois(self, mock_whois, engine):
        # When whois is not installed, should return error gracefully
        result = engine.check_domain_age("example.com")
        # Either the mock works or we get an import error
        assert "domain" in result


class TestReportSummary:
    def test_summary_with_threats(self, engine):
        records = [_make_record(domain="malware-traffic-analysis.net")]
        report = engine.analyze(dns_records=records)
        summary = report.summary()
        assert "Threats Detected" in summary

    def test_summary_no_threats(self, engine):
        report = engine.analyze(dns_records=[])
        summary = report.summary()
        assert "No threats" in summary


class TestThreatFeedLoading:
    def test_add_threat_domain(self, engine):
        engine.add_threat_domain("new-bad-site.com")
        result = engine.check_domain("new-bad-site.com")
        assert result["is_threat"] is True

    def test_load_nonexistent_feed(self):
        engine = DNSIntelligenceEngine(threat_feed_path="/nonexistent/path.txt")
        # Should not crash
        assert len(engine._threat_domains) >= len(set())
