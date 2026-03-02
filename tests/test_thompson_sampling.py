"""Tests for ThompsonSampler (sovereign_titan.cognitive.thompson_sampling)."""
from __future__ import annotations

import json
import os
import random

import pytest

from sovereign_titan.cognitive.thompson_sampling import ThompsonSampler


# ── helpers ──────────────────────────────────────────────────────────────

def _make_sampler(tmp_path) -> ThompsonSampler:
    """Create a sampler backed by a file inside *tmp_path*."""
    return ThompsonSampler(persist_path=str(tmp_path / "thompson.json"))


# =====================================================================
# 1.  Basic functionality
# =====================================================================

class TestBasicFunctionality:
    """Core select / update / ensure_modes behaviour."""

    def test_select_returns_eligible_mode(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        modes = ["analytical", "creative", "balanced"]
        result = sampler.select(modes)
        assert result in modes

    def test_update_increments_alpha_on_success(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["analytical"])
        old_alpha = sampler._distributions["analytical"]["alpha"]
        sampler.update("analytical", success=True)
        assert sampler._distributions["analytical"]["alpha"] == old_alpha + 1.0

    def test_update_increments_beta_on_failure(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["analytical"])
        old_beta = sampler._distributions["analytical"]["beta"]
        sampler.update("analytical", success=False)
        assert sampler._distributions["analytical"]["beta"] == old_beta + 1.0

    def test_select_single_eligible_mode(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        for _ in range(10):
            assert sampler.select(["only_mode"]) == "only_mode"

    def test_ensure_modes_adds_new_with_default_prior(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["new_mode"])
        assert "new_mode" in sampler._distributions
        assert sampler._distributions["new_mode"]["alpha"] == 2.0
        assert sampler._distributions["new_mode"]["beta"] == 2.0


# =====================================================================
# 2.  Distribution behaviour
# =====================================================================

class TestDistributionBehavior:
    """Sampling skew, decay, and stats."""

    def test_heavy_success_skews_selection(self, tmp_path):
        """After many successes on 'A', it should be selected most often."""
        random.seed(42)
        sampler = _make_sampler(tmp_path)
        modes = ["A", "B"]
        sampler.ensure_modes(modes)

        # Give 'A' many successes
        for _ in range(30):
            sampler.update("A", success=True)

        counts = {"A": 0, "B": 0}
        for _ in range(100):
            choice = sampler.select(modes)
            counts[choice] += 1

        # 'A' should dominate
        assert counts["A"] > counts["B"], (
            f"Expected A to dominate, got A={counts['A']} B={counts['B']}"
        )

    def test_decay_reduces_values_but_keeps_floor(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["m"])

        # Inflate alpha so decay is visible
        sampler._distributions["m"]["alpha"] = 10.0
        sampler._distributions["m"]["beta"] = 10.0

        # Manually trigger decay
        sampler._total_selections = 49
        sampler.select(["m"])  # selection 50 => triggers decay

        assert sampler._distributions["m"]["alpha"] < 10.0
        assert sampler._distributions["m"]["beta"] < 10.0
        assert sampler._distributions["m"]["alpha"] >= 1.0
        assert sampler._distributions["m"]["beta"] >= 1.0

    def test_decay_triggers_at_interval(self, tmp_path):
        """Decay fires every 50 selections, not before."""
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["m"])
        sampler._distributions["m"]["alpha"] = 10.0

        # Manually set counter to 48, do one select (counter becomes 49) — no decay
        sampler._total_selections = 48
        sampler.select(["m"])  # counter 49
        assert sampler._distributions["m"]["alpha"] == 10.0, "Decay should not fire at 49"

        # Next select brings counter to 50 — decay fires
        sampler.select(["m"])  # counter 50
        assert sampler._distributions["m"]["alpha"] < 10.0, "Decay should fire at 50"

    def test_get_stats_after_updates(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["x", "y"])
        sampler.update("x", success=True)
        sampler.update("x", success=True)
        sampler.update("y", success=False)

        stats = sampler.get_stats()
        assert stats["modes"]["x"]["alpha"] == 4.0    # 2.0 + 2
        assert stats["modes"]["x"]["beta"] == 2.0
        assert stats["modes"]["y"]["alpha"] == 2.0
        assert stats["modes"]["y"]["beta"] == 3.0      # 2.0 + 1
        # expected = alpha / (alpha + beta)
        assert stats["modes"]["x"]["expected"] == round(4.0 / 6.0, 4)


# =====================================================================
# 3.  Persistence
# =====================================================================

class TestPersistence:
    """Persist / load round-trips and error handling."""

    def test_persist_load_round_trip(self, tmp_path):
        path = str(tmp_path / "thompson.json")

        # Create, update, let it persist
        s1 = ThompsonSampler(persist_path=path)
        s1.ensure_modes(["a", "b"])
        s1.update("a", success=True)
        s1.update("b", success=False)

        # New instance should load same state
        s2 = ThompsonSampler(persist_path=path)
        assert s2._distributions["a"]["alpha"] == s1._distributions["a"]["alpha"]
        assert s2._distributions["b"]["beta"] == s1._distributions["b"]["beta"]

    def test_corrupt_file_handled_gracefully(self, tmp_path):
        path = tmp_path / "thompson.json"
        path.write_text("NOT VALID JSON {{{{", encoding="utf-8")

        # Should not raise; starts fresh
        sampler = ThompsonSampler(persist_path=str(path))
        assert sampler._distributions == {}
        assert sampler._total_selections == 0

    def test_missing_file_starts_fresh(self, tmp_path):
        path = str(tmp_path / "nonexistent" / "thompson.json")
        sampler = ThompsonSampler(persist_path=path)
        assert sampler._distributions == {}
        assert sampler._total_selections == 0


# =====================================================================
# 4.  Feature flag / integration
# =====================================================================

class TestFeatureFlag:
    """Default priors, starvation prevention, counter tracking."""

    def test_default_prior_is_2_2(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        sampler.ensure_modes(["mode_a"])
        dist = sampler._distributions["mode_a"]
        assert dist["alpha"] == 2.0
        assert dist["beta"] == 2.0

    def test_no_mode_starved_over_many_iterations(self, tmp_path):
        """With default priors and no updates, every mode should be
        selected at least once over many iterations."""
        random.seed(7)
        sampler = _make_sampler(tmp_path)
        modes = ["analytical", "creative", "balanced", "protective"]
        counts = {m: 0 for m in modes}

        for _ in range(200):
            choice = sampler.select(modes)
            counts[choice] += 1

        for mode in modes:
            assert counts[mode] > 0, f"Mode '{mode}' was never selected (starved)"

    def test_total_selections_counter(self, tmp_path):
        sampler = _make_sampler(tmp_path)
        assert sampler._total_selections == 0
        for i in range(5):
            sampler.select(["a", "b"])
        assert sampler._total_selections == 5
