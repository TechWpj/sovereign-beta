"""Tests for deterministic consciousness state transitions (Phase 5)."""
from __future__ import annotations

import inspect
import os
import time
from collections import deque
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.cognitive.inner_monologue import ConsciousnessMode


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def monologue():
    """Create an InnerMonologue instance with mocked subsystems."""
    from sovereign_titan.cognitive.inner_monologue import InnerMonologue
    m = InnerMonologue.__new__(InnerMonologue)
    # Minimal initialization for _select_mode testing
    m._knowledge_graph = None
    m._vector_store = None
    m._self_improve = None
    m._bg_manager = None
    m._autonomy = None
    m._consciousness_engine = None
    m._tool_registry = None
    m._model = None
    m._last_learn_cycle = 0.0
    m._last_reflect_cycle = 0.0
    m._last_act_cycle = 0.0
    m._last_consolidate_cycle = 0.0
    m._last_plan_cycle = 0.0
    m._last_research_cycle = 0.0
    m._mode_outcomes = {mode: deque(maxlen=50) for mode in ConsciousnessMode}
    m._mode_weights = {
        ConsciousnessMode.THINK: 0.18,
        ConsciousnessMode.LEARN: 0.20,
        ConsciousnessMode.REFLECT: 0.12,
        ConsciousnessMode.ACT: 0.16,
        ConsciousnessMode.PLAN: 0.14,
        ConsciousnessMode.CONSOLIDATE: 0.12,
        ConsciousnessMode.RESEARCH: 0.08,
    }
    return m


# ---------------------------------------------------------------------------
# Deterministic mode selection tests
# ---------------------------------------------------------------------------

class TestDeterministicModeSelection:

    def test_default_is_think(self, monologue):
        """With no subsystems wired, default should be THINK."""
        result = monologue._select_mode()
        assert result == ConsciousnessMode.THINK

    def test_mode_is_pure_function_of_state(self, monologue):
        """Same state must always produce the same mode."""
        results = [monologue._select_mode() for _ in range(100)]
        assert len(set(results)) == 1  # All same

    def test_no_random_in_select_mode(self, monologue):
        """The _select_mode method should not use random."""
        source = inspect.getsource(monologue._select_mode)
        assert "random.choices" not in source
        assert "random.choice" not in source
        assert "random.random" not in source

    def test_plan_mode_when_goals_exist(self, monologue):
        """PLAN should be selected when there are undecomposed goals."""
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = 'active'
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy
        result = monologue._select_mode()
        assert result == ConsciousnessMode.PLAN

    def test_consolidate_when_unmerged_memories(self, monologue):
        """CONSOLIDATE when vector store has unmerged memories."""
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 20, "total_queries": 5}
        monologue._vector_store = mock_vs
        result = monologue._select_mode()
        assert result == ConsciousnessMode.CONSOLIDATE

    def test_reflect_when_high_error_rate(self, monologue):
        """REFLECT when recent error rate exceeds threshold."""
        mock_si = MagicMock()
        monologue._self_improve = mock_si
        # Fill mode outcomes with mostly failures
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [False, False, False, False, True, False, False, False, True, False],
            maxlen=50,
        )
        result = monologue._select_mode()
        assert result == ConsciousnessMode.REFLECT

    def test_learn_when_new_knowledge(self, monologue):
        """LEARN when knowledge graph has unprocessed data."""
        mock_kg = MagicMock()
        mock_kg.get_stats.return_value = {"entity_count": 10}
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 0, "total_queries": 0}
        monologue._knowledge_graph = mock_kg
        monologue._vector_store = mock_vs
        monologue._last_learn_cycle = 0.0  # Long time ago
        result = monologue._select_mode()
        assert result == ConsciousnessMode.LEARN

    def test_act_when_pending_tasks(self, monologue):
        """ACT when background task manager has pending work."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1", "task2"]
        monologue._bg_manager = mock_bg
        result = monologue._select_mode()
        assert result == ConsciousnessMode.ACT

    def test_research_when_queue_nonempty(self, monologue):
        """RESEARCH when research queue has items."""
        monologue._tool_registry = MagicMock()
        monologue._model = MagicMock()
        monologue._research_queue = ["topic1"]
        result = monologue._select_mode()
        assert result == ConsciousnessMode.RESEARCH

    def test_priority_plan_beats_consolidate(self, monologue):
        """PLAN has higher priority than CONSOLIDATE."""
        # Set up conditions for both PLAN and CONSOLIDATE
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = 'active'
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy

        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 20, "total_queries": 5}
        monologue._vector_store = mock_vs

        result = monologue._select_mode()
        assert result == ConsciousnessMode.PLAN  # Higher priority

    def test_cooldown_prevents_mode(self, monologue):
        """A mode on cooldown should not be selected."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg
        monologue._last_act_cycle = time.time()  # Just acted
        result = monologue._select_mode()
        assert result != ConsciousnessMode.ACT

    def test_priority_consolidate_beats_reflect(self, monologue):
        """CONSOLIDATE (Rule 2) has higher priority than REFLECT (Rule 3)."""
        # Set up conditions for both CONSOLIDATE and REFLECT
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 20, "total_queries": 5}
        monologue._vector_store = mock_vs

        mock_si = MagicMock()
        monologue._self_improve = mock_si
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [False, False, False, False, True, False, False, False, True, False],
            maxlen=50,
        )

        result = monologue._select_mode()
        assert result == ConsciousnessMode.CONSOLIDATE


# ---------------------------------------------------------------------------
# Helper method tests
# ---------------------------------------------------------------------------

class TestHelperMethods:

    def test_has_undecomposed_goals_empty(self, monologue):
        assert not monologue._has_undecomposed_goals()

    def test_has_unmerged_memories_no_store(self, monologue):
        assert not monologue._has_unmerged_memories()

    def test_recent_error_rate_empty(self, monologue):
        assert monologue._recent_error_rate() == 0.0

    def test_has_new_knowledge_no_graph(self, monologue):
        assert not monologue._has_new_knowledge()

    def test_has_pending_tasks_no_manager(self, monologue):
        assert not monologue._has_pending_tasks()

    def test_has_research_queue_empty(self, monologue):
        assert not monologue._has_research_queue()

    def test_recent_error_rate_all_failures(self, monologue):
        """Error rate should be 1.0 when all outcomes are failures."""
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [False, False, False, False, False],
            maxlen=50,
        )
        assert monologue._recent_error_rate() == 1.0

    def test_recent_error_rate_all_successes(self, monologue):
        """Error rate should be 0.0 when all outcomes are successes."""
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [True, True, True, True, True],
            maxlen=50,
        )
        assert monologue._recent_error_rate() == 0.0

    def test_recent_error_rate_below_min_count(self, monologue):
        """Error rate returns 0.0 when fewer than 3 outcomes."""
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [False, False],
            maxlen=50,
        )
        assert monologue._recent_error_rate() == 0.0

    def test_has_unmerged_memories_low_doc_count(self, monologue):
        """No consolidation needed when doc count <= 10."""
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 5, "total_queries": 0}
        monologue._vector_store = mock_vs
        assert not monologue._has_unmerged_memories()

    def test_has_new_knowledge_recent_learn(self, monologue):
        """No new knowledge if we learned recently (< 300s ago)."""
        mock_kg = MagicMock()
        mock_kg.get_stats.return_value = {"entity_count": 10}
        monologue._knowledge_graph = mock_kg
        monologue._last_learn_cycle = time.time()  # Just learned
        assert not monologue._has_new_knowledge()

    def test_has_pending_tasks_with_tasks(self, monologue):
        """Should return True when bg_manager has pending tasks."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg
        assert monologue._has_pending_tasks()

    def test_has_research_queue_with_items(self, monologue):
        """Should return True when research queue has items."""
        monologue._research_queue = ["topic1", "topic2"]
        assert monologue._has_research_queue()
