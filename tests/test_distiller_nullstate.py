"""Phase 1C — Verify distiller null-state marker handling."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.distiller import ObservationDistiller, _NO_DATA_MARKER


class TestDistillerNullState:
    """Verify the distiller correctly handles the no-data marker."""

    def test_no_data_marker_constant_exists(self):
        assert _NO_DATA_MARKER == "[NO RELEVANT DATA FOUND]"

    def test_marker_is_non_empty_string(self):
        assert isinstance(_NO_DATA_MARKER, str)
        assert len(_NO_DATA_MARKER) > 0

    def test_distiller_class_exists(self):
        assert hasattr(ObservationDistiller, 'distill')
