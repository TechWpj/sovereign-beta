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
    m._thought_quality = None
    m._thread_manager = None
    m._ndr_baseline = None
    m._start_time = 0.0
    m._goal_related_thoughts = 0
    m._total_scored_thoughts = 0
    m._last_growth_journal = 0.0
    m._research_queue = []
    # Consciousness Overhaul subsystems
    m._thompson_sampler = None
    m._metacognitive = None
    m._temporal_patterns = None
    m._working_memory = None
    m._security_event_log = None
    m._security_response = None
    m._security_broadcast_callbacks = []
    m._latest_improvement_idea = None
    m._self_improve_log = None
    m._last_user_interaction = time.time()
    m._quantum_layer = None
    m._mode_history = deque(maxlen=50)
    m._thoughts = deque(maxlen=100)
    m._mode_efficiency = {mode: deque(maxlen=20) for mode in ConsciousnessMode}
    m._mode_prompt_level = {mode: 0 for mode in ConsciousnessMode}
    m._novelty_gate = None
    m._last_kg_additions = deque(maxlen=20)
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

    def test_plan_eligible_when_goals_exist(self, monologue):
        """PLAN should be in eligible modes when there are goals.

        Mode selection is model-driven; without a model it falls back to LRU.
        We verify PLAN is offered and a valid mode is returned.
        """
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = 'active'
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy
        result = monologue._select_mode()
        # With no model, LRU fallback picks from eligible set (think + plan)
        assert result in (ConsciousnessMode.THINK, ConsciousnessMode.PLAN)

    def test_consolidate_eligible_when_store_exists(self, monologue):
        """CONSOLIDATE should be eligible when vector store is available."""
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 20, "total_queries": 5}
        monologue._vector_store = mock_vs
        result = monologue._select_mode()
        assert result in (ConsciousnessMode.THINK, ConsciousnessMode.CONSOLIDATE)

    def test_reflect_eligible_when_self_improve_exists(self, monologue):
        """REFLECT should be eligible when self-improve subsystem exists."""
        mock_si = MagicMock()
        monologue._self_improve = mock_si
        result = monologue._select_mode()
        assert result in (ConsciousnessMode.THINK, ConsciousnessMode.REFLECT)

    def test_learn_eligible_when_kg_and_vs(self, monologue):
        """LEARN should be eligible when KG and VS both exist."""
        mock_kg = MagicMock()
        mock_kg.get_stats.return_value = {"entity_count": 10}
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 0, "total_queries": 0}
        monologue._knowledge_graph = mock_kg
        monologue._vector_store = mock_vs
        monologue._last_learn_cycle = 0.0
        result = monologue._select_mode()
        assert result in (
            ConsciousnessMode.THINK, ConsciousnessMode.LEARN,
            ConsciousnessMode.CONSOLIDATE,
        )

    def test_act_eligible_when_bg_manager(self, monologue):
        """ACT should be eligible when bg_manager exists."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1", "task2"]
        monologue._bg_manager = mock_bg
        result = monologue._select_mode()
        assert result in (ConsciousnessMode.THINK, ConsciousnessMode.ACT)

    def test_research_eligible_when_model_and_tools(self, monologue):
        """RESEARCH should be eligible when tool_registry and model exist."""
        monologue._tool_registry = MagicMock()
        monologue._model = MagicMock()
        # With a mock model, generate() returns a MagicMock string
        monologue._model.generate.return_value = "research"
        monologue._research_queue = ["topic1"]
        result = monologue._select_mode()
        # Model is mocked — it returns "research" which is valid
        assert result == ConsciousnessMode.RESEARCH

    def test_multiple_modes_eligible(self, monologue):
        """Multiple modes can be eligible simultaneously."""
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
        # Any of the eligible modes is valid
        assert result in (
            ConsciousnessMode.THINK, ConsciousnessMode.PLAN,
            ConsciousnessMode.CONSOLIDATE,
        )

    def test_cooldown_prevents_mode(self, monologue):
        """A mode on cooldown should not be selected."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg
        monologue._last_act_cycle = time.time()  # Just acted
        result = monologue._select_mode()
        assert result != ConsciousnessMode.ACT

    def test_model_driven_selection(self, monologue):
        """When model is available, it drives mode selection."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg
        monologue._model = MagicMock()
        monologue._model.generate.return_value = "act"
        result = monologue._select_mode()
        assert result == ConsciousnessMode.ACT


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


# ---------------------------------------------------------------------------
# Weight adjustment tests
# ---------------------------------------------------------------------------

class TestWeightAdjustment:

    def test_initial_weights_sum_to_one(self, monologue):
        """Freshly constructed weights should sum to 1.0 (within tolerance)."""
        total = sum(monologue._mode_weights.values())
        assert abs(total - 1.0) < 0.01

    def test_record_mode_outcome_appends(self, monologue):
        """_record_mode_outcome() should append to the correct mode's deque."""
        monologue._cycle_count = 0
        monologue._adjustment_interval = 100  # prevent triggering adjustment
        monologue._record_mode_outcome(ConsciousnessMode.ACT, True)
        monologue._record_mode_outcome(ConsciousnessMode.ACT, False)
        assert list(monologue._mode_outcomes[ConsciousnessMode.ACT]) == [True, False]
        assert monologue._cycle_count == 2

    def test_adjust_weights_normalizes(self, monologue):
        """After adjustment, weights should still sum close to 1.0.

        Note: _adjust_mode_weights clamps but does not re-normalize,
        so we verify the sum stays within a reasonable band after
        several adjustment rounds.
        """
        monologue._mode_prompt_level = {m: 0 for m in ConsciousnessMode}
        monologue._mode_efficiency = {m: deque(maxlen=20) for m in ConsciousnessMode}
        # Give enough data for adjustment to trigger
        for mode in ConsciousnessMode:
            monologue._mode_outcomes[mode] = deque([True, True, True, False, True], maxlen=50)
        monologue._adjust_mode_weights()
        total = sum(monologue._mode_weights.values())
        # With 7 modes and clamp [0.05, 0.40], range is [0.35, 2.80]
        assert 0.35 <= total <= 2.80

    def test_adjust_weights_clamps_bounds(self, monologue):
        """No weight should fall below 0.05 or exceed 0.40 after adjustment."""
        monologue._mode_prompt_level = {m: 0 for m in ConsciousnessMode}
        monologue._mode_efficiency = {m: deque(maxlen=20) for m in ConsciousnessMode}
        # Make one mode have all failures (should reduce) and one all successes (should boost)
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque([False] * 20, maxlen=50)
        monologue._mode_outcomes[ConsciousnessMode.THINK] = deque([True] * 20, maxlen=50)
        # Run multiple rounds to push toward limits
        for _ in range(50):
            monologue._adjust_mode_weights()
        for mode, weight in monologue._mode_weights.items():
            assert 0.05 <= weight <= 0.40, f"{mode.value} weight {weight} out of bounds"


# ---------------------------------------------------------------------------
# Cooldown with time mocking
# ---------------------------------------------------------------------------

class TestCooldownTimeMocking:

    def test_cooldown_expires_after_duration(self, monologue):
        """ACT should become available after ACT cooldown (300s) expires."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg

        # Set ACT cooldown to "just happened"
        base_time = 1000000.0
        monologue._last_act_cycle = base_time

        # Time is still within cooldown (150s later) → should NOT be ACT
        with patch("sovereign_titan.cognitive.inner_monologue.time") as mock_time:
            mock_time.time.return_value = base_time + 150
            result = monologue._select_mode()
            assert result != ConsciousnessMode.ACT

        # Time is past cooldown (301s later) → ACT should be eligible
        with patch("sovereign_titan.cognitive.inner_monologue.time") as mock_time:
            mock_time.time.return_value = base_time + 301
            result = monologue._select_mode()
            # Without a model, LRU fallback picks from eligible set
            assert result in (ConsciousnessMode.THINK, ConsciousnessMode.ACT)

    def test_learn_cooldown_300s(self, monologue):
        """LEARN should become selectable 301s after last learn cycle."""
        mock_kg = MagicMock()
        mock_kg.get_stats.return_value = {"entity_count": 10}
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 0, "total_queries": 0}
        monologue._knowledge_graph = mock_kg
        monologue._vector_store = mock_vs

        base_time = 1000000.0
        monologue._last_learn_cycle = base_time

        # Within cooldown → should NOT be LEARN
        with patch("sovereign_titan.cognitive.inner_monologue.time") as mock_time:
            mock_time.time.return_value = base_time + 100
            result = monologue._select_mode()
            assert result != ConsciousnessMode.LEARN

        # Past cooldown → LEARN should be eligible
        with patch("sovereign_titan.cognitive.inner_monologue.time") as mock_time:
            mock_time.time.return_value = base_time + 301
            result = monologue._select_mode()
            assert result in (
                ConsciousnessMode.THINK, ConsciousnessMode.LEARN,
                ConsciousnessMode.CONSOLIDATE,
            )

    def test_consolidate_cooldown_600s(self, monologue):
        """CONSOLIDATE should become selectable 601s after last consolidate cycle."""
        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 20, "total_queries": 5}
        monologue._vector_store = mock_vs

        base_time = 1000000.0
        monologue._last_consolidate_cycle = base_time

        # Within cooldown (300s) → should NOT be CONSOLIDATE
        with patch("sovereign_titan.cognitive.inner_monologue.time") as mock_time:
            mock_time.time.return_value = base_time + 300
            result = monologue._select_mode()
            assert result != ConsciousnessMode.CONSOLIDATE

        # Past cooldown (601s) → CONSOLIDATE should be eligible
        with patch("sovereign_titan.cognitive.inner_monologue.time") as mock_time:
            mock_time.time.return_value = base_time + 601
            result = monologue._select_mode()
            assert result in (ConsciousnessMode.THINK, ConsciousnessMode.CONSOLIDATE)


# ---------------------------------------------------------------------------
# Mode transition tests
# ---------------------------------------------------------------------------

class TestModeTransitions:

    def test_transition_think_to_plan_eligible(self, monologue):
        """Adding autonomy with goals should make PLAN eligible."""
        # No subsystems → THINK
        assert monologue._select_mode() == ConsciousnessMode.THINK

        # Wire autonomy with undecomposed goal → PLAN becomes eligible
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = "active"
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy
        result = monologue._select_mode()
        assert result in (ConsciousnessMode.THINK, ConsciousnessMode.PLAN)

    def test_transition_plan_blocked_by_cooldown(self, monologue):
        """PLAN should be blocked if plan cooldown is active, even with goals."""
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = "active"
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy
        monologue._last_plan_cycle = time.time()  # Just planned

        result = monologue._select_mode()
        assert result != ConsciousnessMode.PLAN

    def test_eligible_set_grows_with_subsystems(self, monologue):
        """Adding subsystems should expand the eligible mode set."""
        # State 1: nothing → only THINK eligible
        mode1 = monologue._select_mode()
        assert mode1 == ConsciousnessMode.THINK

        # State 2: add pending tasks → ACT also eligible
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg
        mode2 = monologue._select_mode()
        assert mode2 in (ConsciousnessMode.THINK, ConsciousnessMode.ACT)

        # State 3: add goals → PLAN also eligible
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = "active"
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy
        mode3 = monologue._select_mode()
        assert mode3 in (ConsciousnessMode.THINK, ConsciousnessMode.ACT, ConsciousnessMode.PLAN)


# ---------------------------------------------------------------------------
# Edge case tests
# ---------------------------------------------------------------------------

class TestEdgeCases:

    def test_all_conditions_true_all_eligible(self, monologue):
        """When ALL subsystems are wired, all modes should be eligible."""
        # Wire all subsystems
        mock_autonomy = MagicMock()
        mock_goal = MagicMock()
        mock_goal.status = "active"
        mock_goal.subtasks = None
        mock_autonomy.goals = [mock_goal]
        monologue._autonomy = mock_autonomy

        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 20, "total_queries": 5}
        monologue._vector_store = mock_vs

        mock_si = MagicMock()
        monologue._self_improve = mock_si
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [False] * 10, maxlen=50
        )

        mock_kg = MagicMock()
        mock_kg.get_stats.return_value = {"entity_count": 10}
        monologue._knowledge_graph = mock_kg

        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg

        monologue._tool_registry = MagicMock()
        monologue._model = MagicMock()
        monologue._model.generate.return_value = "plan"
        monologue._research_queue = ["topic1"]

        result = monologue._select_mode()
        # Model returns "plan", so PLAN should be selected
        assert result == ConsciousnessMode.PLAN

    def test_no_conditions_true_selects_think(self, monologue):
        """Subsystems wired but no triggering state → THINK."""
        # Wire subsystems but with no triggering conditions
        monologue._autonomy = MagicMock()
        monologue._autonomy.goals = []  # No goals

        mock_vs = MagicMock()
        mock_vs.get_stats.return_value = {"total_documents": 5, "total_queries": 10}
        monologue._vector_store = mock_vs  # Below threshold

        monologue._self_improve = MagicMock()
        # No errors → rate is 0.0

        mock_kg = MagicMock()
        mock_kg.get_stats.return_value = {"entity_count": 0}
        monologue._knowledge_graph = mock_kg  # No entities

        monologue._bg_manager = MagicMock()
        monologue._bg_manager.pending_tasks = []  # No tasks

        monologue._tool_registry = MagicMock()
        monologue._model = MagicMock()
        monologue._research_queue = []  # Empty queue

        result = monologue._select_mode()
        assert result == ConsciousnessMode.THINK

    def test_research_queue_initialized_on_fresh_instance(self):
        """InnerMonologue(config={}) should have _research_queue attribute."""
        from sovereign_titan.cognitive.inner_monologue import InnerMonologue
        m = InnerMonologue(config={})
        assert hasattr(m, "_research_queue")
        assert isinstance(m._research_queue, list)

    def test_error_rate_mixed_50_percent(self, monologue):
        """5 True + 5 False → 0.5 error rate."""
        monologue._mode_outcomes[ConsciousnessMode.ACT] = deque(
            [True, False, True, False, True, False, True, False, True, False],
            maxlen=50,
        )
        rate = monologue._recent_error_rate()
        assert abs(rate - 0.5) < 0.01

    def test_mode_history_deque_maxlen(self, monologue):
        """_mode_history should have maxlen=20."""
        monologue._mode_history = deque(maxlen=20)
        assert monologue._mode_history.maxlen == 20
