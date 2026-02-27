"""Phase 3F — Tests for _estimate_complexity() hybrid UX."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.react import ReActAgent


@pytest.fixture
def agent():
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry
    model = ModelNexus({"backend": "simulation"})
    tools = ToolRegistry()
    return ReActAgent(model_nexus=model, tool_registry=tools)


class TestComplexityEstimator:
    """Verify _estimate_complexity classifies tasks correctly."""

    @pytest.mark.parametrize("task", [
        "research AI trends and create a report",
        "analyze market data and build a document",
        "compare cloud providers and write a report",
        "monitor stock price changes",
        "book a flight to New York",
        "purchase tickets for the concert",
        "track Bitcoin price updates",
    ])
    def test_background_tasks(self, agent, task):
        assert agent._estimate_complexity(task) == "background", (
            f"Expected 'background' for: {task}"
        )

    @pytest.mark.parametrize("task", [
        "what time is it",
        "open YouTube",
        "play Cradles on YouTube",
        "set volume to 50",
        "what is the capital of France",
        "search for weather",
        "kill chrome process",
        "take a screenshot",
    ])
    def test_inline_tasks(self, agent, task):
        assert agent._estimate_complexity(task) == "inline", (
            f"Expected 'inline' for: {task}"
        )

    def test_returns_string(self, agent):
        result = agent._estimate_complexity("hello")
        assert isinstance(result, str)
        assert result in ("inline", "background")
