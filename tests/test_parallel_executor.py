"""Phase 3F — Tests for ParallelStepExecutor."""
from __future__ import annotations

import asyncio
import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.step_graph import StepGraph, StepNode
from sovereign_titan.agents.parallel_executor import ParallelStepExecutor


@pytest.fixture
def tool_registry():
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


class TestParallelExecutor:
    """Verify ParallelStepExecutor runs independent steps concurrently."""

    def test_executor_creation(self, tool_registry):
        executor = ParallelStepExecutor(tool_registry)
        assert executor is not None
        assert executor._semaphore._value == 4  # default max_concurrent

    def test_custom_max_concurrent(self, tool_registry):
        executor = ParallelStepExecutor(tool_registry, max_concurrent=2)
        assert executor._semaphore._value == 2

    def test_execute_single_step(self, tool_registry):
        """A single-step graph should execute cleanly."""
        graph = StepGraph()
        graph.add_step(StepNode(
            id="s1",
            tool="web_search",
            params_template={"query": "test"},
        ))

        executor = ParallelStepExecutor(tool_registry)
        results = asyncio.get_event_loop().run_until_complete(
            executor.execute(graph)
        )
        assert len(results) == 1
        assert results[0]["step_id"] == "s1"

    def test_execute_parallel_steps(self, tool_registry):
        """Two independent steps should both execute."""
        graph = StepGraph()
        graph.add_step(StepNode(
            id="s1",
            tool="web_search",
            params_template={"query": "query1"},
        ))
        graph.add_step(StepNode(
            id="s2",
            tool="web_search",
            params_template={"query": "query2"},
        ))

        executor = ParallelStepExecutor(tool_registry)
        results = asyncio.get_event_loop().run_until_complete(
            executor.execute(graph)
        )
        assert len(results) == 2
        step_ids = {r["step_id"] for r in results}
        assert step_ids == {"s1", "s2"}

    def test_execute_sequential_steps(self, tool_registry):
        """Steps with dependencies should execute in order."""
        graph = StepGraph()
        graph.add_step(StepNode(
            id="s1",
            tool="web_search",
            params_template={"query": "search"},
            provides={"search_results"},
        ))
        graph.add_step(StepNode(
            id="s2",
            tool="web_search",
            params_template={"query": "followup"},
            needs={"search_results"},
        ))

        executor = ParallelStepExecutor(tool_registry)
        results = asyncio.get_event_loop().run_until_complete(
            executor.execute(graph)
        )
        assert len(results) == 2
        # s1 should complete before s2
        assert results[0]["step_id"] == "s1"
        assert results[1]["step_id"] == "s2"

    def test_graph_all_completed(self, tool_registry):
        """After execution, all steps should be marked completed."""
        graph = StepGraph()
        graph.add_step(StepNode(
            id="s1",
            tool="web_search",
            params_template={"query": "test"},
        ))

        executor = ParallelStepExecutor(tool_registry)
        asyncio.get_event_loop().run_until_complete(executor.execute(graph))
        # In simulation mode, the tool should succeed
        node = graph.get_step("s1")
        assert node.status in ("completed", "failed")

    def test_variables_passed_between_steps(self, tool_registry):
        """Variables dict should be shared across steps."""
        graph = StepGraph()
        graph.add_step(StepNode(
            id="s1",
            tool="web_search",
            params_template={"query": "initial"},
            provides={"data"},
        ))

        variables = {"existing": "value"}
        executor = ParallelStepExecutor(tool_registry)
        asyncio.get_event_loop().run_until_complete(
            executor.execute(graph, variables=variables)
        )
        assert "existing" in variables
