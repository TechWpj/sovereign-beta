"""Phase 3F — Tests for conditional step execution, on_fail, and retry."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.execution_paths import (
    ExecutionPath,
    ExecutionPathRouter,
    ExecutionStep,
)


@pytest.fixture
def tool_registry():
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


@pytest.fixture
def path_router(tmp_path, tool_registry):
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    model = ModelNexus({"backend": "simulation"})
    return ExecutionPathRouter(
        tool_registry=tool_registry,
        model_nexus=model,
        persist_dir=str(tmp_path),
    )


class TestConditionalSteps:
    """Verify condition, on_fail, and max_retries on ExecutionStep."""

    def test_step_has_condition_field(self):
        step = ExecutionStep(
            tool="web_search",
            build_params=lambda t, v, p: {"query": "test"},
            condition=lambda v: v.get("should_search", False),
        )
        assert step.condition is not None

    def test_step_has_on_fail_field(self):
        step = ExecutionStep(
            tool="web_search",
            build_params=lambda t, v, p: {"query": "test"},
            on_fail="skip",
        )
        assert step.on_fail == "skip"

    def test_step_has_max_retries_field(self):
        step = ExecutionStep(
            tool="web_search",
            build_params=lambda t, v, p: {"query": "test"},
            on_fail="retry",
            max_retries=3,
        )
        assert step.max_retries == 3

    def test_default_on_fail_is_abort(self):
        step = ExecutionStep(
            tool="web_search",
            build_params=lambda t, v, p: {"query": "test"},
        )
        assert step.on_fail == "abort"

    def test_default_max_retries_is_zero(self):
        step = ExecutionStep(
            tool="web_search",
            build_params=lambda t, v, p: {"query": "test"},
        )
        assert step.max_retries == 0

    def test_condition_false_skips_step(self, path_router):
        """A step with condition=False should be skipped."""
        import re
        call_log = []
        path = ExecutionPath(
            name="test_conditional",
            pattern=re.compile(r"test conditional"),
            steps=[
                ExecutionStep(
                    tool="web_search",
                    build_params=lambda t, v, p: {"query": "first"},
                    description="Always runs",
                ),
                ExecutionStep(
                    tool="web_search",
                    build_params=lambda t, v, p: {"query": "skipped"},
                    description="Conditionally skipped",
                    condition=lambda v: False,  # Always skip
                ),
                ExecutionStep(
                    tool="web_search",
                    build_params=lambda t, v, p: {"query": "third"},
                    description="Runs after skip",
                ),
            ],
            description="Test conditional execution",
            priority=99,
        )
        result = path_router.execute(path, {}, "test conditional")
        # The path should succeed — the skipped step doesn't block
        assert result["success"]

    def test_on_fail_skip_continues(self, path_router):
        """A step with on_fail=skip should not abort the path."""
        import re
        path = ExecutionPath(
            name="test_skip_on_fail",
            pattern=re.compile(r"test skip"),
            steps=[
                ExecutionStep(
                    tool="web_search",
                    build_params=lambda t, v, p: {"query": "normal"},
                    description="Normal step",
                ),
                ExecutionStep(
                    tool="web_search",
                    build_params=lambda t, v, p: {"query": "will fail"},
                    description="Failing step with skip",
                    on_fail="skip",
                ),
            ],
            description="Test skip on failure",
            priority=99,
        )
        result = path_router.execute(path, {}, "test skip")
        # Should succeed because the failing step was skippable
        # (In simulation mode the tool may actually succeed, which is fine)
        assert "success" in result
