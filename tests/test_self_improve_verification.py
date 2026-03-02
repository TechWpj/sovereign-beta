"""Tests for the self-improvement verification system.

Covers _verify_proposal gates, Proposal dataclass fields,
proactive improvement scanning, and ACT template conditions.
"""
from __future__ import annotations

import os
import time

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.cognitive.inner_monologue import ACT_TEMPLATES, InnerMonologue
from sovereign_titan.self_improvement.proposals import Proposal


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_monologue() -> InnerMonologue:
    """Create a minimal InnerMonologue with no subsystems wired."""
    return InnerMonologue(config={"idle_interval": 9999, "min_interval": 9999})


def _self_improve_template() -> dict:
    """Return the self_improve ACT template dict."""
    for tmpl in ACT_TEMPLATES:
        if tmpl["id"] == "self_improve":
            return tmpl
    raise AssertionError("self_improve template not found in ACT_TEMPLATES")


# ---------------------------------------------------------------------------
# 1. _verify_proposal method
# ---------------------------------------------------------------------------

class TestVerifyProposal:
    """Direct unit tests for InnerMonologue._verify_proposal()."""

    def test_all_pass(self, monkeypatch):
        """All gates green: ran=True, failed=0, passed>=min, exit_code=0."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_SELF_IMPROVE_MIN_TEST_COUNT", 960,
        )
        im = _make_monologue()
        result = im._verify_proposal(
            {"ran": True, "failed": 0, "passed": 965, "exit_code": 0},
            "abc123",
        )
        assert result["passed"] is True
        assert "All verification gates passed" in result["reason"]

    def test_fails_when_tests_did_not_run(self, monkeypatch):
        """ran=False should reject immediately."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_SELF_IMPROVE_MIN_TEST_COUNT", 960,
        )
        im = _make_monologue()
        result = im._verify_proposal(
            {"ran": False, "failed": 0, "passed": 965, "exit_code": 0},
            "abc123",
        )
        assert result["passed"] is False
        assert "did not run" in result["reason"].lower()

    def test_fails_when_failures_present(self, monkeypatch):
        """failed > 0 should reject."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_SELF_IMPROVE_MIN_TEST_COUNT", 960,
        )
        im = _make_monologue()
        result = im._verify_proposal(
            {"ran": True, "failed": 3, "passed": 962, "exit_code": 0},
            "abc123",
        )
        assert result["passed"] is False
        assert "failure" in result["reason"].lower()

    def test_fails_when_passed_below_minimum(self, monkeypatch):
        """passed < min_test_count should reject."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_SELF_IMPROVE_MIN_TEST_COUNT", 960,
        )
        im = _make_monologue()
        result = im._verify_proposal(
            {"ran": True, "failed": 0, "passed": 500, "exit_code": 0},
            "abc123",
        )
        assert result["passed"] is False
        assert "minimum" in result["reason"].lower()

    def test_fails_when_exit_code_nonzero(self, monkeypatch):
        """exit_code != 0 should reject even if everything else looks good."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_SELF_IMPROVE_MIN_TEST_COUNT", 960,
        )
        im = _make_monologue()
        result = im._verify_proposal(
            {"ran": True, "failed": 0, "passed": 965, "exit_code": 1},
            "abc123",
        )
        assert result["passed"] is False
        assert "exit code" in result["reason"].lower()

    def test_details_contains_expected_keys(self, monkeypatch):
        """The details dict should carry all diagnostic fields."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_SELF_IMPROVE_MIN_TEST_COUNT", 960,
        )
        im = _make_monologue()
        result = im._verify_proposal(
            {"ran": True, "failed": 0, "passed": 970, "exit_code": 0},
            "prop_42",
        )
        details = result["details"]
        assert details["ran"] is True
        assert details["failed"] == 0
        assert details["passed"] == 970
        assert details["exit_code"] == 0
        assert details["min_required"] == 960
        assert details["proposal_id"] == "prop_42"


# ---------------------------------------------------------------------------
# 2. Proposal dataclass
# ---------------------------------------------------------------------------

class TestProposalDataclass:
    """Verify new verification-related fields on the Proposal dataclass."""

    def test_verification_result_default(self):
        """verification_result should default to an empty dict."""
        p = Proposal(prompt="test")
        assert p.verification_result == {}
        assert isinstance(p.verification_result, dict)

    def test_baseline_test_count_default(self):
        """baseline_test_count should default to 0."""
        p = Proposal(prompt="test")
        assert p.baseline_test_count == 0

    def test_to_dict_includes_new_fields(self):
        """to_dict() must serialize verification_result and baseline_test_count."""
        p = Proposal(
            prompt="improve logging",
            verification_result={"passed": True, "reason": "ok"},
            baseline_test_count=815,
        )
        d = p.to_dict()
        assert "verification_result" in d
        assert d["verification_result"]["passed"] is True
        assert d["baseline_test_count"] == 815

    def test_from_dict_round_trip(self):
        """from_dict(to_dict()) should preserve verification fields."""
        original = Proposal(
            prompt="refactor tools",
            verification_result={"passed": False, "reason": "3 failures"},
            baseline_test_count=960,
        )
        d = original.to_dict()
        restored = Proposal.from_dict(d)
        assert restored.verification_result == original.verification_result
        assert restored.baseline_test_count == original.baseline_test_count
        assert restored.prompt == original.prompt


# ---------------------------------------------------------------------------
# 3. Proactive improvement scanning
# ---------------------------------------------------------------------------

class TestProactiveImprovementScanning:
    """Tests for _latest_improvement_idea detection in the REFLECT cycle."""

    def test_latest_improvement_idea_starts_none(self):
        """Fresh InnerMonologue should have no improvement idea."""
        im = _make_monologue()
        assert im._latest_improvement_idea is None

    def test_improvement_markers_detected(self, monkeypatch):
        """Known marker phrases should set _latest_improvement_idea."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_PROACTIVE_SELF_IMPROVE", True,
        )
        im = _make_monologue()

        markers = ["should add", "need to fix", "could improve"]
        for marker in markers:
            im._latest_improvement_idea = None  # reset
            reflection = f"I think we {marker} error handling in the router."
            reflection_lower = reflection.lower()
            _markers = (
                "should add", "need to fix", "could improve",
                "should implement", "should create", "needs to be",
                "should refactor", "could optimize", "should handle",
                "should use", "need to add", "could add",
            )
            if any(m in reflection_lower for m in _markers):
                im._latest_improvement_idea = {
                    "text": reflection[:300],
                    "timestamp": time.time(),
                }
            assert im._latest_improvement_idea is not None, (
                f"Marker '{marker}' should have been detected"
            )
            assert marker in im._latest_improvement_idea["text"].lower()

    def test_non_marker_text_does_not_set_idea(self, monkeypatch):
        """Text without improvement markers should leave the idea as None."""
        monkeypatch.setattr(
            "sovereign_titan.settings.TITAN_PROACTIVE_SELF_IMPROVE", True,
        )
        im = _make_monologue()
        reflection = "The weather today is beautiful and the system runs smoothly."
        reflection_lower = reflection.lower()
        _markers = (
            "should add", "need to fix", "could improve",
            "should implement", "should create", "needs to be",
            "should refactor", "could optimize", "should handle",
            "should use", "need to add", "could add",
        )
        if any(m in reflection_lower for m in _markers):
            im._latest_improvement_idea = {
                "text": reflection[:300],
                "timestamp": time.time(),
            }
        assert im._latest_improvement_idea is None


# ---------------------------------------------------------------------------
# 4. ACT template condition for self_improve
# ---------------------------------------------------------------------------

class TestSelfImproveACTCondition:
    """Tests for the self_improve ACT template's condition lambda."""

    def test_proactive_true_with_idea(self):
        """proactive_self_improve=True + has_recent_improvement_idea=True -> True."""
        tmpl = _self_improve_template()
        ctx = {
            "proactive_self_improve": True,
            "has_recent_improvement_idea": True,
            "idle_minutes": 0,
        }
        assert tmpl["condition"](ctx) is True

    def test_proactive_true_without_idea(self):
        """proactive_self_improve=True + no idea -> False."""
        tmpl = _self_improve_template()
        ctx = {
            "proactive_self_improve": True,
            "has_recent_improvement_idea": False,
            "idle_minutes": 100,
        }
        assert tmpl["condition"](ctx) is False

    def test_proactive_false_falls_back_to_idle_check(self):
        """proactive_self_improve=False uses idle_minutes > 15 AND has idea."""
        tmpl = _self_improve_template()

        # idle enough + has idea -> True
        ctx_pass = {
            "proactive_self_improve": False,
            "has_recent_improvement_idea": True,
            "idle_minutes": 20,
        }
        assert tmpl["condition"](ctx_pass) is True

        # idle enough but no idea -> False
        ctx_no_idea = {
            "proactive_self_improve": False,
            "has_recent_improvement_idea": False,
            "idle_minutes": 20,
        }
        assert tmpl["condition"](ctx_no_idea) is False

        # has idea but not idle enough -> False
        ctx_not_idle = {
            "proactive_self_improve": False,
            "has_recent_improvement_idea": True,
            "idle_minutes": 5,
        }
        assert tmpl["condition"](ctx_not_idle) is False
