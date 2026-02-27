"""Phase 4C — Tests for MapReduceResearchDAG."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.research_dag import (
    MapReduceResearchDAG,
    MAX_QUERIES,
    FETCH_TIMEOUT,
)


@pytest.fixture
def tool_registry():
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


@pytest.fixture
def model_nexus():
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    return ModelNexus({"backend": "simulation"})


@pytest.fixture
def dag(model_nexus, tool_registry):
    return MapReduceResearchDAG(
        model_nexus=model_nexus,
        tool_registry=tool_registry,
    )


class TestResearchDAGCreation:
    """Verify MapReduceResearchDAG instantiation and configuration."""

    def test_creation(self, dag):
        assert dag is not None

    def test_max_queries_cap(self, dag):
        assert MAX_QUERIES == 5

    def test_fetch_timeout(self, dag):
        assert FETCH_TIMEOUT == 15

    def test_has_run_streaming_method(self, dag):
        assert hasattr(dag, 'run_streaming')

    def test_has_decompose_method(self, dag):
        assert hasattr(dag, '_decompose')

    def test_has_map_search_method(self, dag):
        assert hasattr(dag, '_map_search')

    def test_has_distill_all_method(self, dag):
        assert hasattr(dag, '_distill_all')

    def test_has_reduce_method(self, dag):
        assert hasattr(dag, '_reduce')


class TestResearchDAGFanOut:
    """Verify fan-out is capped at MAX_QUERIES."""

    def test_max_queries_is_reasonable(self, dag):
        assert 1 <= MAX_QUERIES <= 10

    def test_distiller_optional(self, model_nexus, tool_registry):
        """DAG should work without a distiller."""
        dag = MapReduceResearchDAG(
            model_nexus=model_nexus,
            tool_registry=tool_registry,
            distiller=None,
        )
        assert dag.distiller is None
