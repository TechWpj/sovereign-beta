"""Tests for TemporalPatternStore -- interaction recording, idle prediction,
mode success tracking, and persistence round-trips."""
from __future__ import annotations

import json
import os
from datetime import datetime

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.cognitive.temporal_patterns import TemporalPatternStore


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_store(tmp_path):
    """Create a TemporalPatternStore that persists inside *tmp_path*."""
    return TemporalPatternStore(persist_path=str(tmp_path / "temporal.json"))


def _patch_now(monkeypatch, day_name: str, hour: int):
    """Monkeypatch datetime.now() in the temporal_patterns module so it
    returns a deterministic day-of-week and hour."""

    class _FakeDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            # Pick a date that falls on the requested weekday.
            # 2026-03-02 is a Monday, so offset accordingly.
            day_index = [
                "Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday",
            ].index(day_name)
            # 2026-03-02 is Monday (weekday 0).  Add day_index to land on
            # the desired day.
            return datetime(2026, 3, 2 + day_index, hour, 0, 0)

    monkeypatch.setattr(
        "sovereign_titan.cognitive.temporal_patterns.datetime", _FakeDateTime,
    )


# ===================================================================
# 1. Interaction recording
# ===================================================================

class TestRecordInteraction:
    """Verify record_interaction updates the histogram correctly."""

    def test_increments_histogram_for_current_slot(self, tmp_path, monkeypatch):
        _patch_now(monkeypatch, "Wednesday", 14)
        store = _make_store(tmp_path)
        store.record_interaction()
        assert store._histogram["Wednesday"]["14"] == 1

    def test_increments_total_interactions(self, tmp_path, monkeypatch):
        _patch_now(monkeypatch, "Friday", 9)
        store = _make_store(tmp_path)
        assert store._total_interactions == 0
        store.record_interaction()
        assert store._total_interactions == 1

    def test_multiple_records_in_same_slot_accumulate(self, tmp_path, monkeypatch):
        _patch_now(monkeypatch, "Monday", 22)
        store = _make_store(tmp_path)
        for _ in range(5):
            store.record_interaction()
        assert store._histogram["Monday"]["22"] == 5
        assert store._total_interactions == 5


# ===================================================================
# 2. Idle prediction
# ===================================================================

class TestPredictIdleProbability:
    """Verify idle probability heuristic."""

    def test_returns_half_with_no_data(self, tmp_path, monkeypatch):
        _patch_now(monkeypatch, "Monday", 10)
        store = _make_store(tmp_path)
        assert store.predict_idle_probability() == 0.5

    def test_high_probability_for_low_activity_slot(self, tmp_path, monkeypatch):
        """Put many interactions in Tuesday-15 then ask about Wednesday-3
        (an empty slot). The empty slot should be considered idle."""
        _patch_now(monkeypatch, "Tuesday", 15)
        store = _make_store(tmp_path)
        for _ in range(20):
            store.record_interaction()

        # Now switch to a slot with zero interactions
        _patch_now(monkeypatch, "Wednesday", 3)
        prob = store.predict_idle_probability()
        assert prob > 0.6, f"Expected >0.6, got {prob}"

    def test_low_probability_for_high_activity_slot(self, tmp_path, monkeypatch):
        """Fill a single slot with many interactions, then query that same
        slot.  Since it is the *only* non-zero slot it IS the average, so
        it is above average*1.5 only if we add a second low slot.
        Strategy: add a small amount to another slot so the average drops,
        making our hot slot clearly above average*1.5."""
        _patch_now(monkeypatch, "Thursday", 10)
        store = _make_store(tmp_path)
        for _ in range(30):
            store.record_interaction()

        # Add a tiny amount in another slot to pull the average down
        _patch_now(monkeypatch, "Thursday", 11)
        store.record_interaction()

        # Now query the hot slot
        _patch_now(monkeypatch, "Thursday", 10)
        prob = store.predict_idle_probability()
        assert prob < 0.4, f"Expected <0.4, got {prob}"


# ===================================================================
# 3. Mode success
# ===================================================================

class TestModeSuccess:
    """Verify mode outcome recording and success rate retrieval."""

    def test_record_mode_outcome_stores_data(self, tmp_path, monkeypatch):
        _patch_now(monkeypatch, "Monday", 8)  # morning
        store = _make_store(tmp_path)
        store.record_mode_outcome("fast_answer", True)
        assert len(store._mode_success["morning"]["fast_answer"]) == 1

    def test_get_mode_success_rate_returns_none_with_few_entries(
        self, tmp_path, monkeypatch,
    ):
        _patch_now(monkeypatch, "Monday", 14)  # afternoon
        store = _make_store(tmp_path)
        store.record_mode_outcome("react", True)
        store.record_mode_outcome("react", False)
        # Only 2 entries -- should return None
        assert store.get_mode_success_rate("react") is None

    def test_get_mode_success_rate_returns_float_with_enough_entries(
        self, tmp_path, monkeypatch,
    ):
        _patch_now(monkeypatch, "Saturday", 19)  # evening
        store = _make_store(tmp_path)
        store.record_mode_outcome("dag", True)
        store.record_mode_outcome("dag", True)
        store.record_mode_outcome("dag", False)
        rate = store.get_mode_success_rate("dag")
        assert isinstance(rate, float)
        assert abs(rate - 2.0 / 3.0) < 1e-9


# ===================================================================
# 4. Persistence
# ===================================================================

class TestPersistence:
    """Verify persist / load round-trip and corrupt-file resilience."""

    def test_persist_load_round_trip(self, tmp_path, monkeypatch):
        path = str(tmp_path / "temporal.json")

        _patch_now(monkeypatch, "Sunday", 23)  # night
        store = TemporalPatternStore(persist_path=path)
        for _ in range(4):
            store.record_interaction()
        store.record_mode_outcome("react", True)
        store.record_mode_outcome("react", False)

        # Force persist (normally happens every 10 interactions)
        store._persist()

        # Create a brand-new instance pointing at the same file
        store2 = TemporalPatternStore(persist_path=path)
        assert store2._total_interactions == 4
        assert store2._histogram["Sunday"]["23"] == 4
        assert len(store2._mode_success["night"]["react"]) == 2

    def test_corrupt_file_handled_gracefully(self, tmp_path, monkeypatch):
        path = tmp_path / "temporal.json"
        path.write_text("{{{not valid json!!!", encoding="utf-8")

        _patch_now(monkeypatch, "Monday", 0)
        # Should not raise; starts fresh
        store = TemporalPatternStore(persist_path=str(path))
        assert store._total_interactions == 0
        assert store._histogram["Monday"]["0"] == 0
