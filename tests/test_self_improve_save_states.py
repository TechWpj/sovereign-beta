"""Tests for self-improvement save states, rollback detection, auto-retry, and post-merge verification."""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from sovereign_titan.self_improvement.proposals import Proposal, ProposalManager
from sovereign_titan.self_improvement.change_log import ChangeEntry, SelfImprovementLog


# ---------------------------------------------------------------------------
# Proposal dataclass — new fields
# ---------------------------------------------------------------------------

class TestProposalFields:
    """Proposal dataclass should serialize/deserialize new fields."""

    def test_save_state_tag_default(self):
        p = Proposal()
        assert p.save_state_tag == ""

    def test_merge_commit_default(self):
        p = Proposal()
        assert p.merge_commit == ""

    def test_round_trip_with_new_fields(self):
        p = Proposal(
            save_state_tag="save/abc123",
            merge_commit="deadbeef1234",
        )
        d = p.to_dict()
        assert d["save_state_tag"] == "save/abc123"
        assert d["merge_commit"] == "deadbeef1234"
        restored = Proposal.from_dict(d)
        assert restored.save_state_tag == "save/abc123"
        assert restored.merge_commit == "deadbeef1234"

    def test_rolled_back_status_allowed(self):
        p = Proposal(status="rolled_back")
        assert p.status == "rolled_back"


# ---------------------------------------------------------------------------
# ChangeEntry — new fields
# ---------------------------------------------------------------------------

class TestChangeEntryFields:
    """ChangeEntry should have save_state_tag and merge_commit fields."""

    def test_save_state_tag_default(self):
        e = ChangeEntry(tracking_code="SI-0001")
        assert e.save_state_tag == ""

    def test_merge_commit_default(self):
        e = ChangeEntry(tracking_code="SI-0001")
        assert e.merge_commit == ""

    def test_round_trip(self):
        e = ChangeEntry(
            tracking_code="SI-0001",
            save_state_tag="save/xyz",
            merge_commit="abc123",
        )
        d = e.to_dict()
        assert d["save_state_tag"] == "save/xyz"
        assert d["merge_commit"] == "abc123"


# ---------------------------------------------------------------------------
# ChangeLog — rolled_back in summary
# ---------------------------------------------------------------------------

class TestChangeLogSummary:
    """get_summary should include rolled_back count."""

    def test_rolled_back_in_summary(self, tmp_path):
        log = SelfImprovementLog(log_path=str(tmp_path / "si_log.json"))
        entry = log.log_change(
            proposal_id="p1",
            description="test",
            status="proposed",
        )
        log.update_status(entry.tracking_code, "rolled_back")
        summary = log.get_summary()
        assert "rolled_back" in summary
        assert summary["rolled_back"] == 1


# ---------------------------------------------------------------------------
# ProposalManager — save state tag creation
# ---------------------------------------------------------------------------

class TestSaveStateTag:
    """approve() should create a save-state git tag before merge."""

    @patch("sovereign_titan.self_improvement.proposals.subprocess.run")
    def test_approve_creates_tag(self, mock_run, tmp_path):
        proposals_dir = tmp_path / "proposals"
        proposals_dir.mkdir()
        pm = ProposalManager(proposals_dir=str(proposals_dir), repo_root=str(tmp_path))

        p = pm.create(description="test improvement", branch_name="proposal/test")
        pid = p.id

        # Configure mock to succeed for all subprocess calls
        mock_run.return_value = MagicMock(
            returncode=0, stdout="abcdef123456\n", stderr=""
        )

        with patch.object(pm, '_update_architecture_changelog'):
            pm.approve(pid)

        approved = pm.get(pid)
        assert approved.save_state_tag == f"save/{pid}"
        assert approved.merge_commit == "abcdef123456"

        # Verify git tag was called
        tag_calls = [
            c for c in mock_run.call_args_list
            if "tag" in c[0][0]
        ]
        assert len(tag_calls) >= 1


# ---------------------------------------------------------------------------
# ProposalManager — rollback detection
# ---------------------------------------------------------------------------

class TestRollbackDetection:
    """detect_rollbacks() should find proposals whose merge commits are missing."""

    @patch("sovereign_titan.self_improvement.proposals.subprocess.run")
    def test_detect_rollback_when_commit_missing(self, mock_run, tmp_path):
        proposals_dir = tmp_path / "proposals"
        proposals_dir.mkdir()
        pm = ProposalManager(proposals_dir=str(proposals_dir), repo_root=str(tmp_path))

        # Create a proposal that appears approved with a merge commit
        p = pm.create(description="rolled back change")
        p.status = "approved"
        p.merge_commit = "deadbeef1234567890"
        pm._save(p)
        pm._cache[p.id] = p

        # Mock git log to NOT contain the merge commit
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="aaaa\nbbbb\ncccc\n",
            stderr="",
        )

        rolled_back = pm.detect_rollbacks()
        assert len(rolled_back) == 1
        assert rolled_back[0].id == p.id
        assert rolled_back[0].status == "rolled_back"

    @patch("sovereign_titan.self_improvement.proposals.subprocess.run")
    def test_no_rollback_when_commit_present(self, mock_run, tmp_path):
        proposals_dir = tmp_path / "proposals"
        proposals_dir.mkdir()
        pm = ProposalManager(proposals_dir=str(proposals_dir), repo_root=str(tmp_path))

        p = pm.create(description="still valid")
        p.status = "approved"
        p.merge_commit = "deadbeef1234567890"
        pm._save(p)
        pm._cache[p.id] = p

        # Mock git log to contain the merge commit
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="aaaa\ndeadbeef1234567890\ncccc\n",
            stderr="",
        )

        rolled_back = pm.detect_rollbacks()
        assert len(rolled_back) == 0


# ---------------------------------------------------------------------------
# ProposalManager — revert
# ---------------------------------------------------------------------------

class TestRevert:
    """revert() should git revert the merge commit and mark as rolled_back."""

    @patch("sovereign_titan.self_improvement.proposals.subprocess.run")
    def test_revert_approved_proposal(self, mock_run, tmp_path):
        proposals_dir = tmp_path / "proposals"
        proposals_dir.mkdir()
        pm = ProposalManager(proposals_dir=str(proposals_dir), repo_root=str(tmp_path))

        p = pm.create(description="to be reverted")
        p.status = "approved"
        p.merge_commit = "abc123"
        pm._save(p)
        pm._cache[p.id] = p

        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        result = pm.revert(p.id)
        assert result.status == "rolled_back"

        # Verify git revert was called with the merge commit
        revert_calls = [
            c for c in mock_run.call_args_list
            if "revert" in c[0][0]
        ]
        assert len(revert_calls) == 1
        assert "abc123" in revert_calls[0][0][0]

    def test_revert_non_approved_raises(self, tmp_path):
        proposals_dir = tmp_path / "proposals"
        proposals_dir.mkdir()
        pm = ProposalManager(proposals_dir=str(proposals_dir), repo_root=str(tmp_path))

        p = pm.create(description="still pending")
        with pytest.raises(ValueError):
            pm.revert(p.id)


# ---------------------------------------------------------------------------
# Post-merge verification
# ---------------------------------------------------------------------------

class TestPostMergeVerification:
    """approve() should auto-revert if post-merge tests fail."""

    @patch("sovereign_titan.self_improvement.proposals.settings")
    @patch("sovereign_titan.self_improvement.proposals.subprocess.run")
    def test_post_merge_test_failure_triggers_revert(self, mock_run, mock_settings, tmp_path):
        mock_settings.TITAN_PROPOSALS_DIR = str(tmp_path / "proposals")
        mock_settings.TITAN_PROPOSALS_MAX_PENDING = 10
        mock_settings.TITAN_SELF_IMPROVE_POST_MERGE_VERIFY = True

        proposals_dir = tmp_path / "proposals"
        proposals_dir.mkdir()
        pm = ProposalManager(proposals_dir=str(proposals_dir), repo_root=str(tmp_path))

        p = pm.create(description="will fail post-merge")
        pid = p.id

        call_count = [0]

        def side_effect(*args, **kwargs):
            call_count[0] += 1
            cmd = args[0] if args else kwargs.get("args", [])

            if "tag" in cmd:
                return MagicMock(returncode=0, stdout="", stderr="")
            elif "merge" in cmd:
                return MagicMock(returncode=0, stdout="", stderr="")
            elif "rev-parse" in cmd:
                return MagicMock(returncode=0, stdout="abc123\n", stderr="")
            elif "pytest" in cmd:
                # Post-merge tests fail
                return MagicMock(returncode=1, stdout="FAILED tests\n", stderr="error")
            elif "revert" in cmd:
                return MagicMock(returncode=0, stdout="", stderr="")
            elif "branch" in cmd:
                return MagicMock(returncode=0, stdout="", stderr="")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_run.side_effect = side_effect

        with pytest.raises(RuntimeError, match="Post-merge tests failed"):
            with patch.object(pm, '_update_architecture_changelog'):
                pm.approve(pid)

        # The proposal should be marked as rolled_back
        rolled = pm.get(pid)
        assert rolled.status == "rolled_back"


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

class TestNewSettings:
    """New settings should be importable with correct defaults."""

    def test_max_retries_default(self):
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_SELF_IMPROVE_MAX_RETRIES")
        assert settings.TITAN_SELF_IMPROVE_MAX_RETRIES == 2

    def test_post_merge_verify_default(self):
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_SELF_IMPROVE_POST_MERGE_VERIFY")
        assert settings.TITAN_SELF_IMPROVE_POST_MERGE_VERIFY is True


# ---------------------------------------------------------------------------
# InnerMonologue — rollback check wiring
# ---------------------------------------------------------------------------

class TestRollbackCheckWiring:
    """InnerMonologue should accept and store proposal_manager."""

    def test_wire_proposal_manager(self):
        from sovereign_titan.cognitive.inner_monologue import InnerMonologue
        m = InnerMonologue()

        fake_pm = MagicMock()
        m.wire_subsystems(proposal_manager=fake_pm)
        assert m._proposal_manager is fake_pm
