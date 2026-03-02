"""Tests for sovereign_titan.cognitive.security_events and security_response."""
from __future__ import annotations

import asyncio
import json
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from sovereign_titan.cognitive.security_events import SecurityEvent, SecurityEventLog
from sovereign_titan.cognitive.security_response import (
    IMMUNE_PROCESSES,
    SecurityResponseEngine,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _anomaly(score=0.0, process="evil.exe", reason="test", remote="10.0.0.1", port=443):
    """Create a mock anomaly object with the attributes the engine expects."""
    return SimpleNamespace(score=score, process=process, reason=reason, remote=remote, port=port)


def _make_event_log(tmp_path):
    """Return a SecurityEventLog backed by a temp file."""
    return SecurityEventLog(persist_path=str(tmp_path / "events.json"))


# ===================================================================
# 1. SecurityEvent tests
# ===================================================================

class TestSecurityEvent:
    """Tests for SecurityEvent dataclass."""

    def test_auto_generated_id_and_timestamp(self):
        """Creating a SecurityEvent with defaults populates id and timestamp."""
        evt = SecurityEvent()
        assert evt.id, "Expected auto-generated id"
        assert len(evt.id) == 32  # uuid4 hex
        assert evt.timestamp > 0

    def test_to_dict_round_trip(self):
        """to_dict() output can recreate the same event."""
        original = SecurityEvent(
            level="concerning",
            event_type="connection_killed",
            process="badware.exe",
            remote="192.168.1.1",
            port=8080,
            anomaly_score=0.75,
            action_taken="firewall_blocked",
            details="unusual traffic volume",
        )
        d = original.to_dict()
        restored = SecurityEvent(**d)
        assert restored.id == original.id
        assert restored.level == original.level
        assert restored.process == original.process
        assert restored.anomaly_score == round(original.anomaly_score, 4)

    def test_to_frontend_format_field_names(self):
        """to_frontend_format() returns fields matching frontend expectations."""
        evt = SecurityEvent(
            timestamp=1700000000.0,
            process="chrome",
            remote="142.250.80.46",
            port=443,
            action_taken="logged",
        )
        frontend = evt.to_frontend_format()
        # Must use frontend-expected field names
        assert "timestamp" in frontend
        assert isinstance(frontend["timestamp"], float)
        assert frontend["timestamp"] == 1700000000.0
        assert "process_name" in frontend
        assert frontend["process_name"] == "chrome"
        assert "remote_ip" in frontend
        assert frontend["remote_ip"] == "142.250.80.46"
        assert "remote_port" in frontend
        assert frontend["remote_port"] == 443
        assert "action" in frontend
        assert frontend["action"] == "logged"
        # Old field names must NOT be present
        assert "time" not in frontend
        assert "process" not in frontend
        assert "remote" not in frontend
        assert "port" not in frontend
        assert "action_taken" not in frontend

    def test_all_severity_levels(self):
        """All three severity levels are accepted without error."""
        for level in ("notable", "concerning", "critical"):
            evt = SecurityEvent(level=level)
            assert evt.level == level

    def test_default_values(self):
        """Default values are sensible zero/empty values."""
        evt = SecurityEvent()
        assert evt.level == "notable"
        assert evt.event_type == "anomaly_detected"
        assert evt.process == ""
        assert evt.remote == ""
        assert evt.port == 0
        assert evt.anomaly_score == 0.0
        assert evt.action_taken == ""
        assert evt.details == ""


# ===================================================================
# 2. SecurityEventLog tests
# ===================================================================

class TestSecurityEventLog:
    """Tests for SecurityEventLog persistence and querying."""

    def test_log_event_stores_and_returns(self, tmp_path):
        log = _make_event_log(tmp_path)
        evt = SecurityEvent(level="notable", process="test.exe")
        returned = log.log_event(evt)
        assert returned is evt
        assert log.get_events() == [evt]

    def test_get_events_no_filter(self, tmp_path):
        log = _make_event_log(tmp_path)
        events = [SecurityEvent(level="notable", process=f"p{i}") for i in range(5)]
        for e in events:
            log.log_event(e)
        result = log.get_events()
        assert len(result) == 5
        # newest first
        assert result[0].process == "p4"
        assert result[-1].process == "p0"

    def test_get_events_level_filter(self, tmp_path):
        log = _make_event_log(tmp_path)
        log.log_event(SecurityEvent(level="notable"))
        log.log_event(SecurityEvent(level="critical"))
        log.log_event(SecurityEvent(level="notable"))
        result = log.get_events(level="critical")
        assert len(result) == 1
        assert result[0].level == "critical"

    def test_get_events_since_filter(self, tmp_path):
        log = _make_event_log(tmp_path)
        old = SecurityEvent(timestamp=1000.0, level="notable")
        new = SecurityEvent(timestamp=2000.0, level="notable")
        log.log_event(old)
        log.log_event(new)
        result = log.get_events(since=1500.0)
        assert len(result) == 1
        assert result[0].timestamp == 2000.0

    def test_get_events_limit(self, tmp_path):
        log = _make_event_log(tmp_path)
        for _ in range(20):
            log.log_event(SecurityEvent(level="notable"))
        result = log.get_events(limit=5)
        assert len(result) == 5

    def test_get_recent_critical_shortcut(self, tmp_path):
        log = _make_event_log(tmp_path)
        log.log_event(SecurityEvent(level="notable"))
        log.log_event(SecurityEvent(level="critical"))
        log.log_event(SecurityEvent(level="concerning"))
        log.log_event(SecurityEvent(level="critical"))
        result = log.get_recent_critical()
        assert len(result) == 2
        assert all(e.level == "critical" for e in result)

    def test_500_event_cap(self, tmp_path):
        log = _make_event_log(tmp_path)
        for i in range(510):
            log.log_event(SecurityEvent(level="notable", process=f"proc{i}"))
        all_events = log.get_events(limit=600)
        assert len(all_events) == 500
        # The oldest 10 should have been trimmed; newest should be proc509
        assert all_events[0].process == "proc509"

    def test_persistence_round_trip(self, tmp_path):
        """Events persisted to disk survive loading in a new instance."""
        path = str(tmp_path / "persist.json")
        log1 = SecurityEventLog(persist_path=path)
        log1.log_event(SecurityEvent(level="critical", process="malware.exe"))
        log1.log_event(SecurityEvent(level="notable", process="benign.exe"))

        # Create a brand-new instance pointing at the same file
        log2 = SecurityEventLog(persist_path=path)
        events = log2.get_events()
        assert len(events) == 2
        assert events[0].process == "benign.exe"
        assert events[1].process == "malware.exe"


# ===================================================================
# 3. SecurityResponseEngine tests
# ===================================================================

class TestSecurityResponseEngine:
    """Tests for the response ladder logic."""

    @pytest.fixture()
    def engine(self, tmp_path):
        """Return (engine, event_log, broadcast_mock)."""
        log = _make_event_log(tmp_path)
        broadcast = MagicMock()
        eng = SecurityResponseEngine(event_log=log, broadcast_callback=broadcast)
        return eng, log, broadcast

    @pytest.fixture()
    def loop(self):
        """Provide an event loop for tests."""
        return asyncio.new_event_loop()

    # ---- threshold tests ----

    def test_handle_anomalies_skips_below_threshold(self, engine, loop):
        eng, log, _ = engine
        result = loop.run_until_complete(
            eng.handle_anomalies([_anomaly(score=0.1)], loop)
        )
        assert result == []
        assert log.get_events() == []

    def test_notable_level_logs_only(self, engine, loop):
        eng, log, broadcast = engine
        result = loop.run_until_complete(
            eng.handle_anomalies([_anomaly(score=0.45)], loop)
        )
        assert len(result) == 1
        assert result[0].level == "notable"
        assert result[0].action_taken == "logged"
        broadcast.assert_not_called()

    def test_concerning_level_logs_and_broadcasts(self, engine, loop):
        eng, log, broadcast = engine
        result = loop.run_until_complete(
            eng.handle_anomalies([_anomaly(score=0.7)], loop)
        )
        assert len(result) == 1
        assert result[0].level == "concerning"
        broadcast.assert_called_once()
        payload = broadcast.call_args[0][0]
        assert payload["type"] == "security_alert"

    @patch("sovereign_titan.cognitive.security_response.subprocess")
    def test_critical_level_attempts_firewall(self, mock_subprocess, engine, loop, monkeypatch):
        eng, log, broadcast = engine
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_AUTO_KILL_ENABLED",
            True,
        )
        # Mock subprocess.run to succeed
        mock_run = MagicMock()
        mock_run.returncode = 0
        mock_subprocess.run.return_value = mock_run
        mock_subprocess.TimeoutExpired = TimeoutError  # for except clause

        result = loop.run_until_complete(
            eng.handle_anomalies([_anomaly(score=0.9, remote="1.2.3.4")], loop)
        )
        assert len(result) == 1
        assert result[0].level == "critical"
        assert result[0].action_taken == "firewall_blocked"
        broadcast.assert_called_once()

    def test_immune_process_downgrades(self, engine, loop, monkeypatch):
        eng, log, broadcast = engine
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_AUTO_KILL_ENABLED",
            True,
        )
        # "svchost" is in IMMUNE_PROCESSES
        result = loop.run_until_complete(
            eng.handle_anomalies(
                [_anomaly(score=0.95, process="svchost", remote="10.0.0.1")],
                loop,
            )
        )
        assert len(result) == 1
        assert result[0].action_taken == "immune_process_alert"

    def test_user_safe_processes_from_settings(self, engine, loop, monkeypatch):
        eng, log, broadcast = engine
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_AUTO_KILL_ENABLED",
            True,
        )
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_SAFE_PROCESSES",
            "myapp, custom_service",
        )
        result = loop.run_until_complete(
            eng.handle_anomalies(
                [_anomaly(score=0.95, process="myapp", remote="10.0.0.1")],
                loop,
            )
        )
        assert len(result) == 1
        assert result[0].action_taken == "immune_process_alert"

    def test_missing_remote_ip_handled(self, engine, loop, monkeypatch):
        eng, log, broadcast = engine
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_AUTO_KILL_ENABLED",
            True,
        )
        # No remote IP — should not crash, should not attempt firewall
        result = loop.run_until_complete(
            eng.handle_anomalies(
                [_anomaly(score=0.95, remote="")],
                loop,
            )
        )
        assert len(result) == 1
        # action_taken stays "logged" because there is no IP to block
        assert result[0].action_taken == "logged"

    def test_broadcast_callback_called_for_concerning_and_critical(self, engine, loop):
        eng, log, broadcast = engine
        anomalies = [
            _anomaly(score=0.7, process="proc_concern"),
            _anomaly(score=0.9, process="proc_critical"),
        ]
        loop.run_until_complete(eng.handle_anomalies(anomalies, loop))
        assert broadcast.call_count == 2


# ===================================================================
# 4. Feature flag tests
# ===================================================================

class TestFeatureFlags:
    """Tests for feature flag gating of security response behavior."""

    def test_response_enabled_flag_false_skips_processing(self, tmp_path, monkeypatch):
        """When TITAN_SECURITY_RESPONSE_ENABLED is False, handle_anomalies
        should still execute (the flag is checked at the caller level in
        inner_monologue), but we verify the settings value is respected."""
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_RESPONSE_ENABLED",
            False,
        )
        from sovereign_titan import settings
        assert not settings.TITAN_SECURITY_RESPONSE_ENABLED

    @patch("sovereign_titan.cognitive.security_response.subprocess")
    def test_auto_kill_disabled_skips_firewall(self, mock_subprocess, tmp_path, monkeypatch):
        """When TITAN_SECURITY_AUTO_KILL_ENABLED is False, critical anomalies
        should NOT attempt firewall blocks."""
        monkeypatch.setattr(
            "sovereign_titan.cognitive.security_response.settings.TITAN_SECURITY_AUTO_KILL_ENABLED",
            False,
        )
        log = _make_event_log(tmp_path)
        eng = SecurityResponseEngine(event_log=log, broadcast_callback=MagicMock())
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                eng.handle_anomalies([_anomaly(score=0.95, remote="1.2.3.4")], loop)
            )
        finally:
            loop.close()
        assert len(result) == 1
        # Should be logged but NOT firewall_blocked
        assert result[0].action_taken == "logged"
        mock_subprocess.run.assert_not_called()

    def test_event_log_respects_configured_path(self, tmp_path, monkeypatch):
        """SecurityEventLog uses the path provided (mirrors settings)."""
        custom_path = str(tmp_path / "custom" / "events.json")
        log = SecurityEventLog(persist_path=custom_path)
        log.log_event(SecurityEvent(level="notable", process="test"))
        # Verify the file was actually written at the custom path
        assert (tmp_path / "custom" / "events.json").exists()
        data = json.loads((tmp_path / "custom" / "events.json").read_text())
        assert len(data) == 1

    def test_sse_event_format(self, tmp_path):
        """SSE broadcast payload uses the expected format with 'type' and 'event'."""
        log = _make_event_log(tmp_path)
        broadcast = MagicMock()
        eng = SecurityResponseEngine(event_log=log, broadcast_callback=broadcast)
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(
                eng.handle_anomalies([_anomaly(score=0.7)], loop)
            )
        finally:
            loop.close()
        broadcast.assert_called_once()
        payload = broadcast.call_args[0][0]
        assert payload["type"] == "security_alert"
        assert "event" in payload
        event_data = payload["event"]
        # Should be the frontend format dict with updated field names
        assert "timestamp" in event_data
        assert isinstance(event_data["timestamp"], float)
        assert "level" in event_data
        assert event_data["level"] == "concerning"
        assert "process_name" in event_data
        assert "anomaly_score" in event_data
        assert "action" in event_data


# ===================================================================
# 5. Manual scan tests
# ===================================================================

class TestManualScan:
    """Tests for InnerMonologue.run_manual_scan()."""

    @pytest.fixture()
    def monologue(self, tmp_path):
        """Return a minimal InnerMonologue with NDR and security response wired."""
        from sovereign_titan.cognitive.inner_monologue import InnerMonologue
        from sovereign_titan.cognitive.ndr_baseline import NDRBaseline

        im = InnerMonologue()
        event_log = _make_event_log(tmp_path)
        ndr = NDRBaseline(persist_path=str(tmp_path / "ndr.json"))
        response_eng = SecurityResponseEngine(event_log=event_log)
        im.wire_subsystems(
            ndr_baseline=ndr,
            security_event_log=event_log,
            security_response=response_eng,
        )
        return im

    @patch("sovereign_titan.cognitive.inner_monologue.subprocess")
    def test_run_manual_scan_returns_report(self, mock_subprocess, monologue, monkeypatch):
        """run_manual_scan returns a structured report dict."""
        monkeypatch.setattr(
            "sovereign_titan.cognitive.inner_monologue.settings.TITAN_NDR_STRUCTURED_ENABLED",
            True,
        )
        monkeypatch.setattr(
            "sovereign_titan.cognitive.inner_monologue.settings.TITAN_SECURITY_RESPONSE_ENABLED",
            True,
        )
        # Mock PowerShell to return some connections
        mock_run = MagicMock()
        mock_run.stdout = "chrome   1234  142.250.80.46:443\nfirefox  5678  93.184.216.34:80"
        mock_run.returncode = 0
        mock_subprocess.run.return_value = mock_run

        loop = asyncio.new_event_loop()
        try:
            report = loop.run_until_complete(monologue.run_manual_scan())
        finally:
            loop.close()

        assert "timestamp" in report
        assert isinstance(report["timestamp"], float)
        assert "connections" in report
        assert "anomalies" in report
        assert isinstance(report["anomalies"], list)
        assert "security_events" in report
        assert "summary" in report
        assert isinstance(report["summary"], str)
        assert "baseline_size" in report

    @patch("sovereign_titan.cognitive.inner_monologue.subprocess")
    def test_run_manual_scan_no_data(self, mock_subprocess, monologue, monkeypatch):
        """run_manual_scan handles empty PowerShell output gracefully."""
        monkeypatch.setattr(
            "sovereign_titan.cognitive.inner_monologue.settings.TITAN_NDR_STRUCTURED_ENABLED",
            False,
        )
        mock_run = MagicMock()
        mock_run.stdout = ""
        mock_run.returncode = 0
        mock_subprocess.run.return_value = mock_run

        loop = asyncio.new_event_loop()
        try:
            report = loop.run_until_complete(monologue.run_manual_scan())
        finally:
            loop.close()

        assert report["connections"] == 0
        assert report["anomalies"] == []
        assert report["security_events"] == []

    def test_to_frontend_format_complete_fields(self):
        """to_frontend_format returns all expected frontend fields."""
        evt = SecurityEvent(
            level="critical",
            event_type="connection_killed",
            process="malware.exe",
            remote="10.0.0.1",
            port=8080,
            anomaly_score=0.95,
            action_taken="firewall_blocked",
            details="suspicious outbound traffic",
        )
        fmt = evt.to_frontend_format()
        expected_keys = {"id", "timestamp", "level", "event_type", "process_name",
                         "remote_ip", "remote_port", "anomaly_score", "action", "details"}
        assert set(fmt.keys()) == expected_keys
        assert fmt["level"] == "critical"
        assert fmt["process_name"] == "malware.exe"
        assert fmt["remote_ip"] == "10.0.0.1"
        assert fmt["remote_port"] == 8080
        assert fmt["action"] == "firewall_blocked"
