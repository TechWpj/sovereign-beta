"""Tests for InnerMonologue consciousness instructions."""
from __future__ import annotations

import pytest

from sovereign_titan.cognitive.inner_monologue import InnerMonologue


class TestCategoryInstructions:
    """CATEGORY_INSTRUCTIONS should have analysis-only framing for key categories."""

    def test_capabilities_is_analysis_only(self):
        cap = InnerMonologue.CATEGORY_INSTRUCTIONS["capabilities"]
        # May use "analysis only" or "internal simulation only" framing
        assert "analysis only" in cap.lower() or "simulation only" in cap.lower()
        assert "do NOT claim" in cap or "do not claim" in cap.lower()

    def test_planning_is_analysis_only(self):
        plan = InnerMonologue.CATEGORY_INSTRUCTIONS["planning"]
        # May use "analysis", "predict", "meditation", or "simulation" framing
        assert any(kw in plan.lower() for kw in ("analysis", "predict", "meditation", "simulation"))
        assert "do NOT claim" in plan or "do not claim" in plan.lower()

    def test_all_categories_present(self):
        expected = {
            "self_awareness", "environment", "capabilities", "temporal",
            "planning", "memory", "curiosity", "observation", "security",
        }
        assert expected == set(InnerMonologue.CATEGORY_INSTRUCTIONS.keys())
