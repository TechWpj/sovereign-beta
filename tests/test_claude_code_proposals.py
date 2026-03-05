"""Tests for the proposal system: ProposalManager, propose mode, and self_improve ACT template."""
from __future__ import annotations

import json
import os
import time
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.self_improvement.proposals import Proposal, ProposalManager
from sovereign_titan.tools.claude_code import ClaudeCodeTool, _RECURSION_ENV_VAR
from sovereign_titan.tools.base import ToolResult


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def proposals_dir(tmp_path):
    d = tmp_path / "proposals"
    d.mkdir()
    return str(d)


@pytest.fixture
def pm(proposals_dir, tmp_path):
    return ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))


@pytest.fixture
def tool():
    return ClaudeCodeTool(cli_path="claude")


# ---------------------------------------------------------------------------
# TestProposalManager
# ---------------------------------------------------------------------------

class TestProposalManager:
    """Unit tests for Proposal + ProposalManager."""

    def test_create_proposal(self, pm):
        p = pm.create(prompt="fix bug", description="Fix the bug in calculator")
        assert p.id
        assert p.status == "pending"
        assert p.prompt == "fix bug"
        assert p.description == "Fix the bug in calculator"
        assert p.trigger == "user"
        assert p.created_at > 0

    def test_get_proposal(self, pm):
        p = pm.create(prompt="test", description="test desc")
        retrieved = pm.get(p.id)
        assert retrieved is not None
        assert retrieved.id == p.id
        assert retrieved.description == "test desc"

    def test_get_nonexistent(self, pm):
        assert pm.get("nonexistent") is None

    def test_list_pending(self, pm):
        pm.create(prompt="a", description="a")
        pm.create(prompt="b", description="b")
        assert len(pm.list_pending()) == 2
        assert pm.pending_count() == 2

    def test_list_all(self, pm):
        pm.create(prompt="a", description="a")
        pm.create(prompt="b", description="b")
        assert len(pm.list_all()) == 2

    def test_reject_proposal(self, pm):
        p = pm.create(prompt="x", description="x")
        rejected = pm.reject(p.id)
        assert rejected.status == "rejected"
        assert rejected.resolved_at > 0
        assert pm.pending_count() == 0

    def test_reject_nonexistent_raises(self, pm):
        with pytest.raises(KeyError):
            pm.reject("does_not_exist")

    def test_reject_already_rejected(self, pm):
        p = pm.create(prompt="x", description="x")
        pm.reject(p.id)
        with pytest.raises(ValueError, match="not pending"):
            pm.reject(p.id)

    def test_persistence_across_reload(self, proposals_dir, tmp_path):
        pm1 = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        pm1.create(prompt="persist", description="persist test", id="abc123")

        pm2 = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        p = pm2.get("abc123")
        assert p is not None
        assert p.prompt == "persist"
        assert p.description == "persist test"

    def test_max_pending_cap(self, proposals_dir, tmp_path):
        with patch("sovereign_titan.self_improvement.proposals.settings") as mock_settings:
            mock_settings.TITAN_PROPOSALS_MAX_PENDING = 2
            mock_settings.TITAN_PROPOSALS_DIR = proposals_dir
            pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
            pm.create(prompt="a", description="a")
            pm.create(prompt="b", description="b")
            with pytest.raises(ValueError, match="Too many pending"):
                pm.create(prompt="c", description="c")

    def test_proposal_to_dict(self, pm):
        p = pm.create(prompt="x", description="x", model="opus")
        d = p.to_dict()
        assert d["model"] == "opus"
        assert d["status"] == "pending"
        assert isinstance(d["files_changed"], list)

    def test_proposal_from_dict(self):
        data = {
            "id": "test123",
            "prompt": "test",
            "description": "test desc",
            "status": "pending",
            "model": "haiku",
            "created_at": 1000.0,
        }
        p = Proposal.from_dict(data)
        assert p.id == "test123"
        assert p.model == "haiku"
        assert p.created_at == 1000.0

    def test_proposal_from_dict_ignores_unknown_keys(self):
        data = {
            "id": "test456",
            "prompt": "test",
            "description": "test",
            "unknown_field": "should be ignored",
        }
        p = Proposal.from_dict(data)
        assert p.id == "test456"
        assert not hasattr(p, "unknown_field")


# ---------------------------------------------------------------------------
# TestClaudeCodeProposeMode
# ---------------------------------------------------------------------------

class TestClaudeCodeProposeMode:
    """Tests for claude_code propose mode edge cases."""

    def test_empty_prompt_rejected(self, tool):
        result = tool.execute(prompt="", mode="propose")
        assert not result.success
        assert "No prompt" in result.error

    def test_recursion_guard(self, tool):
        with patch.dict(os.environ, {_RECURSION_ENV_VAR: "1"}):
            result = tool.execute(prompt="fix bug", mode="propose")
            assert not result.success
            assert "Recursion" in result.error

    def test_invalid_model(self, tool):
        result = tool.execute(prompt="fix bug", model="gpt-4", mode="propose")
        assert not result.success
        assert "Invalid model" in result.error

    def test_invalid_working_dir(self, tool):
        result = tool.execute(
            prompt="fix bug",
            working_dir="/nonexistent/path/xyz",
            mode="propose",
        )
        assert not result.success
        assert "does not exist" in result.error

    def test_max_pending_blocks_propose(self, tool, proposals_dir, tmp_path):
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        # Create one proposal first (before lowering the cap)
        pm.create(prompt="a", description="a")
        tool.set_proposal_manager(pm)
        with patch("sovereign_titan.tools.claude_code.settings") as mock_settings:
            mock_settings.TITAN_PROPOSALS_MAX_PENDING = 1
            mock_settings.TITAN_PROPOSALS_WORKTREE_BASE = str(tmp_path / "wt")
            mock_settings.TITAN_PROPOSALS_CLAUDE_TIMEOUT = 60
            result = tool.execute(prompt="fix bug", mode="propose", working_dir=str(tmp_path))
            assert not result.success
            assert "Too many pending" in result.error

    def test_direct_mode_still_works(self, tool):
        """Direct mode should attempt to call the CLI (will fail gracefully in test env)."""
        with patch("subprocess.run", side_effect=FileNotFoundError("not found")):
            result = tool.execute(prompt="fix bug", mode="direct")
            assert not result.success
            assert "not found" in result.error

    def test_default_mode_is_propose(self, tool):
        """Verify the default mode parameter is 'propose'."""
        import inspect
        sig = inspect.signature(tool.execute)
        assert sig.parameters["mode"].default == "propose"

    def test_default_budget_is_five(self, tool):
        """Verify the default budget was updated to 5.00."""
        import inspect
        sig = inspect.signature(tool.execute)
        assert sig.parameters["max_budget"].default == 5.0


# ---------------------------------------------------------------------------
# TestSelfImproveACTTemplate
# ---------------------------------------------------------------------------

class TestSelfImproveACTTemplate:
    """Tests for the self_improve ACT template and context building."""

    def test_template_exists(self):
        from sovereign_titan.cognitive.inner_monologue import ACT_TEMPLATES
        ids = [t["id"] for t in ACT_TEMPLATES]
        assert "self_improve" in ids

    def test_template_weight(self):
        from sovereign_titan.cognitive.inner_monologue import ACT_TEMPLATES
        tmpl = next(t for t in ACT_TEMPLATES if t["id"] == "self_improve")
        assert tmpl["weight"] == 2.0
        assert tmpl["direct"] is True

    def test_condition_requires_idle_and_idea(self):
        from sovereign_titan.cognitive.inner_monologue import ACT_TEMPLATES
        tmpl = next(t for t in ACT_TEMPLATES if t["id"] == "self_improve")
        cond = tmpl["condition"]

        # Neither idle nor idea
        assert not cond({"idle_minutes": 5, "has_recent_improvement_idea": False})
        # Idle but no idea
        assert not cond({"idle_minutes": 20, "has_recent_improvement_idea": False})
        # Idea but not idle enough
        assert not cond({"idle_minutes": 5, "has_recent_improvement_idea": True})
        # Both conditions met
        assert cond({"idle_minutes": 20, "has_recent_improvement_idea": True})

    def test_condition_boundary_at_15_min(self):
        from sovereign_titan.cognitive.inner_monologue import ACT_TEMPLATES
        tmpl = next(t for t in ACT_TEMPLATES if t["id"] == "self_improve")
        cond = tmpl["condition"]

        # Exactly 15 min — should be False (> 15 required, not >=)
        assert not cond({"idle_minutes": 15, "has_recent_improvement_idea": True})
        # Just over 15 min
        assert cond({"idle_minutes": 15.1, "has_recent_improvement_idea": True})

    def test_known_tools_includes_claude_code(self):
        from sovereign_titan.agents.react import ReActAgent
        assert "claude_code" in ReActAgent._KNOWN_TOOLS

    def test_schema_has_mode_and_trigger(self):
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        p = ClaudeCodeParams(prompt="test")
        assert p.mode == "propose"
        assert p.trigger == "user"
        assert p.max_budget == 5.00

    def test_schema_mode_validation(self):
        from pydantic import ValidationError
        from sovereign_titan.tools.schemas import ClaudeCodeParams
        with pytest.raises(ValidationError):
            ClaudeCodeParams(prompt="test", mode="invalid_mode")

    def test_execution_path_passes_propose_mode(self):
        from sovereign_titan.agents.execution_paths import _build_claude_code_params
        result = _build_claude_code_params("fix bug", {"prompt": "fix bug"})
        assert result["mode"] == "propose"


# ---------------------------------------------------------------------------
# TestArchitectureChangelog
# ---------------------------------------------------------------------------

class TestArchitectureChangelog:
    """Tests for auto-update of ARCHITECTURE.md changelog on proposal approval."""

    def _setup_arch(self, tmp_path):
        """Create a minimal ARCHITECTURE.md in a fake repo."""
        pkg_dir = tmp_path / "sovereign_titan"
        pkg_dir.mkdir()
        arch = pkg_dir / "ARCHITECTURE.md"
        arch.write_text("# Architecture\n\n## Changelog\n", encoding="utf-8")
        return arch

    def test_changelog_appended_on_approve(self, proposals_dir, tmp_path):
        arch = self._setup_arch(tmp_path)
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        p = pm.create(
            prompt="fix routing",
            description="Fix semantic routing threshold",
            files_changed=["routing/embeddings.py"],
        )
        # Simulate merge success
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="abc123\n", stderr="")):
            pm.approve(p.id)
        content = arch.read_text(encoding="utf-8")
        assert f"Proposal {p.id}" in content
        assert "Fix semantic routing threshold" in content
        assert "routing/embeddings.py" in content

    def test_no_changelog_for_irrelevant_files(self, proposals_dir, tmp_path):
        arch = self._setup_arch(tmp_path)
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        p = pm.create(
            prompt="update readme",
            description="Update README.md",
            files_changed=["README.md", "docs/guide.md"],
        )
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="abc123\n", stderr="")):
            pm.approve(p.id)
        content = arch.read_text(encoding="utf-8")
        assert f"Proposal {p.id}" not in content

    def test_changelog_with_no_arch_file(self, proposals_dir, tmp_path):
        """Approval still succeeds even if ARCHITECTURE.md is missing."""
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        p = pm.create(
            prompt="fix agent",
            description="Fix agent bug",
            files_changed=["agents/react.py"],
        )
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="abc123\n", stderr="")):
            result = pm.approve(p.id)
        assert result.status == "approved"

    def test_changelog_truncates_long_file_lists(self, proposals_dir, tmp_path):
        arch = self._setup_arch(tmp_path)
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        many_files = [f"tools/tool_{i}.py" for i in range(15)]
        p = pm.create(
            prompt="bulk update",
            description="Update many tools",
            files_changed=many_files,
        )
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="abc123\n", stderr="")):
            pm.approve(p.id)
        content = arch.read_text(encoding="utf-8")
        assert "(+5 more)" in content

    def test_changelog_multiple_key_dirs(self, proposals_dir, tmp_path):
        arch = self._setup_arch(tmp_path)
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        p = pm.create(
            prompt="cross-cutting change",
            description="Update agent and tools",
            files_changed=["agents/react.py", "tools/base.py", "memory/rag.py"],
        )
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="abc123\n", stderr="")):
            pm.approve(p.id)
        content = arch.read_text(encoding="utf-8")
        assert "agents/react.py" in content
        assert "tools/base.py" in content
        assert "memory/rag.py" in content

    def test_changelog_timestamp_format(self, proposals_dir, tmp_path):
        arch = self._setup_arch(tmp_path)
        pm = ProposalManager(proposals_dir=proposals_dir, repo_root=str(tmp_path))
        p = pm.create(
            prompt="fix bug",
            description="Fix a bug",
            files_changed=["cli/entry.py"],
        )
        with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="abc123\n", stderr="")):
            pm.approve(p.id)
        content = arch.read_text(encoding="utf-8")
        # Should contain a timestamp like [2026-03-01 12:34]
        import re
        assert re.search(r"\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}\]", content)
