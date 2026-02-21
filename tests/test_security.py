"""Tests for SecurityKernel: authentication, clearance, emergency stop."""
from __future__ import annotations

import shutil
import tempfile
import pytest

from sovereign_titan.security.types import (
    ActionCategory,
    ClearanceLevel,
    SecuritySession,
    SystemRole,
)


def _authed_kernel():
    """Helper: return a SecurityKernel with an active admin session.

    Uses a fresh temp directory for audit so the key-hash file doesn't
    persist across test runs.
    """
    from sovereign_titan.security.kernel import SecurityKernel

    tmpdir = tempfile.mkdtemp(prefix="titan_test_audit_")
    sk = SecurityKernel({"audit_directory": tmpdir})
    sk.authenticate({"admin_key": "test-key-123"})
    # Stash tmpdir so tests can clean up if needed
    sk._test_tmpdir = tmpdir
    return sk


class TestSecurityKernel:

    def test_authenticate_admin(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
            assert session.is_valid
            assert session.clearance >= ClearanceLevel.SYS_ADMIN
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_current_session_after_auth(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_check_clearance(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
            assert sk.check_clearance(session, ClearanceLevel.OBSERVER)
            assert sk.check_clearance(session, ClearanceLevel.SYS_ADMIN)
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_authorize_read_action(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
            ok, decision, _ = sk.authorize_action(
                session, ActionCategory.READ_DATA, {}
            )
            assert ok is True
            assert decision == "clearance"
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_emergency_stop(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
            assert not sk.is_emergency_stopped
            sk.trigger_emergency_stop(session, "test stop")
            assert sk.is_emergency_stopped
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_emergency_stop_blocks_actions(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
            sk.trigger_emergency_stop(session, "test")
            ok, decision, _ = sk.authorize_action(
                session, ActionCategory.READ_DATA, {}
            )
            assert ok is False
            assert decision == "denied"
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_reset_emergency_stop(self):
        sk = _authed_kernel()
        try:
            session = sk.get_current_session()
            assert session is not None
            sk.trigger_emergency_stop(session, "test")
            sk.reset_emergency_stop(session)
            assert not sk.is_emergency_stopped
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)

    def test_stats(self):
        sk = _authed_kernel()
        try:
            stats = sk.get_stats()
            assert "stats" in stats
            assert "audit" in stats
            assert "emergency_stop" in stats
        finally:
            shutil.rmtree(sk._test_tmpdir, ignore_errors=True)
