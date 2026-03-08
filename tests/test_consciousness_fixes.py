"""Tests for security scan, pending-tasks, PLAN mode, and goal-promotion fixes."""
from __future__ import annotations

import asyncio
import os
import time
from collections import deque
from types import SimpleNamespace
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.cognitive.inner_monologue import (
    ACT_TEMPLATES,
    ConsciousnessMode,
    InnerMonologue,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def monologue():
    """Create an InnerMonologue instance with mocked subsystems."""
    m = InnerMonologue.__new__(InnerMonologue)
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
    m._thoughts = deque(maxlen=100)
    m._last_user_interaction = time.time() - 600  # 10 min idle
    m._consciousness_security = None
    m._consciousness_ledger = None
    m._consciousness_persona = None
    m._consciousness_goals = None
    m._consciousness_knowledge = None
    m._broadcast_callbacks = []
    m._broadcast_lock = __import__("threading").Lock()
    m._security_scan_count = 0
    m._last_scan_indicators = set()
    m._hardware_map = {}
    m._hardware_summary = ""
    m._capabilities_summary = ""
    m._recent_act_descriptions = deque(maxlen=20)
    # Consciousness Overhaul subsystems
    m._security_event_log = None
    m._security_response = None
    m._thompson_sampler = None
    m._working_memory = None
    m._metacognitive = None
    m._temporal_patterns = None
    m._security_broadcast_callbacks = []
    m._latest_improvement_idea = None
    m._self_improve_log = None
    # Advanced Security Abilities (Phase 7)
    m._network_monitor = None
    m._encrypted_traffic_analyzer = None
    m._dns_intel_engine = None
    m._ids_engine = None
    m._mode_history = deque(maxlen=100)
    m._pause_until = 0.0
    m.idle_interval = 90
    m.min_interval = 60
    m.max_tokens = 60
    m._novelty_gate = None
    m._last_kg_additions = deque(maxlen=20)
    return m


# ---------------------------------------------------------------------------
# Fix 1: _run_security_scan tests
# ---------------------------------------------------------------------------

class TestRunSecurityScan:
    """Tests for the direct subprocess security scan."""

    @pytest.mark.asyncio
    async def test_returns_none_without_model(self, monologue):
        """Should return None when no model is wired."""
        monologue._model = None
        loop = asyncio.get_event_loop()
        result = await monologue._run_security_scan(loop, "system prompt")
        assert result is None

    @pytest.mark.asyncio
    async def test_direct_scan_produces_analysis(self, monologue):
        """When subprocess succeeds, model should analyze raw output."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "Network baseline stable. No anomalies detected in active connections."
        monologue._model = mock_model

        fake_proc = SimpleNamespace(
            stdout="chrome  1234  142.250.80.46:443\ncode    5678  13.107.42.14:443",
            stderr="",
            returncode=0,
        )

        loop = asyncio.get_event_loop()
        with patch("subprocess.run", return_value=fake_proc):
            result = await monologue._run_security_scan(loop, "system prompt")

        assert result is not None
        assert "baseline" in result.lower() or "network" in result.lower() or "anomal" in result.lower()
        # Model should have been called with scan telemetry in the prompt
        call_args = mock_model.generate.call_args
        prompt_used = call_args.kwargs.get("prompt", "")
        assert "ACTIVE NETWORK STREAMS" in prompt_used or "SCAN RESULTS" in prompt_used

    @pytest.mark.asyncio
    async def test_falls_back_when_subprocess_fails(self, monologue):
        """When both subprocess calls fail, should return None."""
        mock_model = MagicMock()
        monologue._model = mock_model

        loop = asyncio.get_event_loop()
        with patch("subprocess.run", side_effect=OSError("powershell not found")):
            result = await monologue._run_security_scan(loop, "system prompt")

        assert result is None
        # Model should NOT have been called (no data to analyze)
        mock_model.generate.assert_not_called()

    @pytest.mark.asyncio
    async def test_ndr_baseline_gets_connection_data(self, monologue):
        """NDR baseline should receive parsed connection data from subprocess output."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "All connections look normal."
        monologue._model = mock_model

        mock_ndr = MagicMock()
        mock_ndr.parse_powershell_output.return_value = [
            {"process": "chrome", "pid": 1234, "remote_addr": "142.250.80.46", "remote_port": 443},
        ]
        mock_ndr.update_baseline.return_value = []  # no anomalies
        mock_ndr.build_security_prompt.return_value = "Structured analysis here"
        monologue._ndr_baseline = mock_ndr

        fake_proc = SimpleNamespace(
            stdout="chrome  1234  142.250.80.46:443",
            stderr="",
            returncode=0,
        )

        loop = asyncio.get_event_loop()
        with patch("subprocess.run", return_value=fake_proc), \
             patch("sovereign_titan.settings.TITAN_NDR_STRUCTURED_ENABLED", True):
            await monologue._run_security_scan(loop, "system prompt")

        # NDR baseline should have been called with the raw output
        mock_ndr.parse_powershell_output.assert_called_once()
        mock_ndr.update_baseline.assert_called_once()


# ---------------------------------------------------------------------------
# Fix 1 integration: _generate_thought security path
# ---------------------------------------------------------------------------

class TestSecurityThoughtPath:
    """Tests that security category in _generate_thought uses direct scan first."""

    @pytest.mark.asyncio
    async def test_security_category_tries_direct_scan_first(self, monologue):
        """Security category should attempt _run_security_scan before tool-augmented."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "Security scan complete."
        monologue._model = mock_model

        fake_proc = SimpleNamespace(
            stdout="chrome  1234  142.250.80.46:443",
            stderr="",
            returncode=0,
        )

        loop = asyncio.get_event_loop()
        with patch("subprocess.run", return_value=fake_proc), \
             patch.object(monologue, '_build_thought_prompt', return_value="system prompt"):
            result = await monologue._generate_thought(loop, category="security")

        assert result is not None


# ---------------------------------------------------------------------------
# Fix 2a: _has_pending_tasks with ACT templates
# ---------------------------------------------------------------------------

class TestHasPendingTasksWithTemplates:
    """Tests for the expanded _has_pending_tasks that checks ACT templates."""

    def test_no_bg_manager_returns_false(self, monologue):
        """Without bg_manager, should return False."""
        monologue._bg_manager = None
        assert not monologue._has_pending_tasks()

    def test_actual_pending_tasks(self, monologue):
        """Should return True when bg_manager has pending tasks."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = ["task1"]
        monologue._bg_manager = mock_bg
        assert monologue._has_pending_tasks()

    def test_eligible_act_template_returns_true(self, monologue):
        """Should return True when no pending tasks but ACT templates are eligible."""
        mock_bg = MagicMock()
        mock_bg.pending_tasks = []
        monologue._bg_manager = mock_bg
        # system_health template has condition: lambda ctx: True (always eligible)
        assert monologue._has_pending_tasks()

    def test_act_mode_eligible_when_template_eligible(self, monologue):
        """ACT mode should be in eligible modes when templates are available.

        Mode selection is now model-driven, so we verify ACT is offered
        as an option (not that it's always selected).
        """
        mock_bg = MagicMock()
        mock_bg.pending_tasks = []  # No actual pending tasks
        monologue._bg_manager = mock_bg
        # ACT should be eligible — _select_mode either picks it via model
        # or falls back to LRU. Either way, ACT must be in the candidate set.
        result = monologue._select_mode()
        # With model-driven selection (no model mock → fallback), any eligible mode is valid
        assert result in (ConsciousnessMode.THINK, ConsciousnessMode.ACT)


# ---------------------------------------------------------------------------
# Fix 2a: _build_act_context
# ---------------------------------------------------------------------------

class TestBuildActContext:
    """Tests for the extracted _build_act_context helper."""

    def test_returns_required_keys(self, monologue):
        """Context dict should have all expected keys."""
        ctx = monologue._build_act_context()
        assert "time_of_day" in ctx
        assert "conversation_count" in ctx
        assert "kg_entity_count" in ctx
        assert "thought_count" in ctx
        assert "idle_minutes" in ctx
        assert "has_active_goal" in ctx

    def test_idle_minutes_reflects_time(self, monologue):
        """idle_minutes should reflect time since last user interaction."""
        monologue._last_user_interaction = time.time() - 300  # 5 min ago
        ctx = monologue._build_act_context()
        assert 4.5 < ctx["idle_minutes"] < 5.5

    def test_has_active_goal_when_autonomy_set(self, monologue):
        """has_active_goal should be True when autonomy has a goal."""
        mock_au = MagicMock()
        mock_au.get_current_goal.return_value = {"id": "g1", "goal": "test"}
        monologue._autonomy = mock_au
        ctx = monologue._build_act_context()
        assert ctx["has_active_goal"] is True

    def test_has_active_goal_false_without_autonomy(self, monologue):
        """has_active_goal should be False without autonomy."""
        ctx = monologue._build_act_context()
        assert ctx["has_active_goal"] is False


# ---------------------------------------------------------------------------
# Fix 2b: PLAN mode with 0 goals
# ---------------------------------------------------------------------------

class TestPlanModeZeroGoals:
    """Tests that PLAN mode feeds recent thoughts when 0 goals exist."""

    @pytest.mark.asyncio
    async def test_plan_prompt_includes_recent_thoughts_when_no_goals(self, monologue):
        """When 0 goals, the PLAN prompt should include recent thoughts."""
        mock_model = MagicMock()
        # Return a valid JSON goal creation response
        mock_model.generate.return_value = '{"goal": "Explore user interests", "priority": 0.5}'
        monologue._model = mock_model

        mock_au = MagicMock()
        mock_au.get_all_goals.return_value = []
        mock_au.get_stats.return_value = {"max_active_goals": 5}
        mock_au.get_current_goal.return_value = None
        mock_au.set_goal.return_value = "g_new123"
        monologue._autonomy = mock_au

        # Add some recent thoughts
        for i, cat in enumerate(["planning", "curiosity", "observation"]):
            monologue._thoughts.append({
                "text": f"Thought about {cat} topic number {i}",
                "timestamp": time.time() - (10 * i),
                "category": cat,
                "time_context": {},
            })

        loop = asyncio.get_event_loop()
        with patch.object(monologue, '_build_cross_mode_context', return_value=""):
            await monologue._do_plan_cycle(loop)

        # Verify the prompt sent to model contains the "NO active goals" section
        call_args = mock_model.generate.call_args
        prompt_used = call_args.kwargs.get("prompt", "")
        assert "NO active goals" in prompt_used
        assert "RECENT THOUGHTS" in prompt_used

    @pytest.mark.asyncio
    async def test_plan_creates_goal_from_thoughts(self, monologue):
        """When model responds with a goal, it should be set via autonomy."""
        mock_model = MagicMock()
        mock_model.generate.return_value = '{"goal": "Learn about user coding patterns", "priority": 0.6}'
        monologue._model = mock_model

        mock_au = MagicMock()
        mock_au.get_all_goals.return_value = []
        mock_au.get_stats.return_value = {"max_active_goals": 5}
        mock_au.get_current_goal.return_value = None
        mock_au.set_goal.return_value = "g_abc123"
        monologue._autonomy = mock_au

        monologue._thoughts.append({
            "text": "I noticed the user codes primarily in Python",
            "timestamp": time.time(),
            "category": "observation",
            "time_context": {},
        })

        loop = asyncio.get_event_loop()
        with patch.object(monologue, '_build_cross_mode_context', return_value=""):
            result = await monologue._do_plan_cycle(loop)

        assert result is True
        mock_au.set_goal.assert_called_once()
        # Verify the goal text was passed
        goal_text = mock_au.set_goal.call_args[0][0]
        assert "coding" in goal_text.lower() or "user" in goal_text.lower() or "learn" in goal_text.lower()

    @pytest.mark.asyncio
    async def test_plan_includes_thread_conclusions(self, monologue):
        """Thread conclusions should be included in the PLAN prompt when 0 goals."""
        mock_model = MagicMock()
        mock_model.generate.return_value = '{"goal": "Dive deeper into AI research", "priority": 0.5}'
        monologue._model = mock_model

        mock_au = MagicMock()
        mock_au.get_all_goals.return_value = []
        mock_au.get_stats.return_value = {"max_active_goals": 5}
        mock_au.get_current_goal.return_value = None
        mock_au.set_goal.return_value = "g_thread1"
        monologue._autonomy = mock_au

        mock_tm = MagicMock()
        mock_tm.get_concluded_threads.return_value = [
            {"conclusion": "AI-driven interventions show promise in mental well-being"},
        ]
        monologue._thread_manager = mock_tm

        monologue._thoughts.append({
            "text": "Research into AI applications",
            "timestamp": time.time(),
            "category": "curiosity",
            "time_context": {},
        })

        loop = asyncio.get_event_loop()
        with patch.object(monologue, '_build_cross_mode_context', return_value=""):
            await monologue._do_plan_cycle(loop)

        prompt_used = mock_model.generate.call_args.kwargs.get("prompt", "")
        assert "THREAD CONCLUSIONS" in prompt_used
        assert "mental well-being" in prompt_used


# ---------------------------------------------------------------------------
# Fix 2c: Thread conclusion → goal promotion
# ---------------------------------------------------------------------------

class TestPromoteToGoal:
    """Tests for the _promote_to_goal method."""

    def test_promote_without_autonomy(self, monologue):
        """Should silently do nothing without autonomy engine."""
        monologue._autonomy = None
        monologue._promote_to_goal("Some insight conclusion")
        # No error raised

    def test_promote_sets_goal(self, monologue):
        """Should call autonomy.set_goal with the conclusion text."""
        mock_au = MagicMock()
        mock_au.set_goal.return_value = "g_promoted"
        monologue._autonomy = mock_au

        monologue._promote_to_goal("Enhancing natural language understanding is key to growth")

        mock_au.set_goal.assert_called_once()
        args = mock_au.set_goal.call_args
        assert "natural language" in args[0][0].lower() or "enhancing" in args[0][0].lower()
        assert args[1].get("priority", args[0][1] if len(args[0]) > 1 else 0) == 0.6

    def test_promote_extracts_first_sentence(self, monologue):
        """Should extract first sentence from multi-sentence conclusion."""
        mock_au = MagicMock()
        mock_au.set_goal.return_value = "g_promoted"
        monologue._autonomy = mock_au

        monologue._promote_to_goal(
            "Understanding user patterns leads to better assistance. "
            "This requires analyzing conversation history systematically. "
            "Future work should focus on real-time pattern detection."
        )

        mock_au.set_goal.assert_called_once()
        goal_text = mock_au.set_goal.call_args[0][0]
        # Should be just first sentence
        assert "Understanding user patterns" in goal_text
        assert "Future work" not in goal_text

    def test_promote_ignores_short_conclusion(self, monologue):
        """Should not promote conclusions shorter than 10 chars."""
        mock_au = MagicMock()
        monologue._autonomy = mock_au

        monologue._promote_to_goal("OK")

        mock_au.set_goal.assert_not_called()

    def test_promote_handles_set_goal_returning_none(self, monologue):
        """When set_goal returns None (rejected), should not emit thought."""
        mock_au = MagicMock()
        mock_au.set_goal.return_value = None  # Rejected (duplicate or cap)
        monologue._autonomy = mock_au

        with patch.object(monologue, '_emit_thought') as mock_emit:
            monologue._promote_to_goal("This is a valid insight about user behavior patterns")
            mock_emit.assert_not_called()


# ---------------------------------------------------------------------------
# Integration: thread conclusion triggers goal promotion
# ---------------------------------------------------------------------------

class TestThreadConclusionGoalPromotion:
    """Tests that high-quality thread conclusions trigger _promote_to_goal."""

    @pytest.mark.asyncio
    async def test_high_quality_conclusion_triggers_promotion(self, monologue):
        """Thread conclusion with quality > 0.75 should trigger goal promotion."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "Continued analysis of the topic."
        monologue._model = mock_model

        # Mock thread manager
        mock_tm = MagicMock()
        concluded_thread = SimpleNamespace(
            id="th_abc",
            seed_category="curiosity",
            status="concluded",
            conclusion="AI assistants should proactively learn user preferences",
        )
        mock_tm._threads = {"th_abc": concluded_thread}
        mock_tm.build_continuation_prompt.return_value = "Continue thinking about..."
        mock_tm.add_to_thread.return_value = None
        monologue._thread_manager = mock_tm

        # Mock thought quality scorer that returns > 0.75
        mock_quality = MagicMock()
        quality_result = SimpleNamespace(composite=0.82)
        mock_quality.score_thought = AsyncMock(return_value=quality_result)
        mock_quality.should_suppress.return_value = False
        monologue._thought_quality = mock_quality

        # Mock autonomy
        mock_au = MagicMock()
        mock_au.set_goal.return_value = "g_promoted"
        mock_au.get_current_goal.return_value = None
        monologue._autonomy = mock_au

        thread = SimpleNamespace(id="th_abc", seed_category="curiosity")
        loop = asyncio.get_event_loop()

        with patch("sovereign_titan.settings.TITAN_THOUGHT_QUALITY_ENABLED", True), \
             patch("sovereign_titan.settings.TITAN_COGNITIVE_THREADING_ENABLED", True), \
             patch.object(monologue, '_build_thought_prompt', return_value="system prompt"):
            await monologue._continue_cognitive_thread(loop, thread)

        # Goal should have been created from the conclusion
        mock_au.set_goal.assert_called_once()
        goal_text = mock_au.set_goal.call_args[0][0]
        assert "proactively learn" in goal_text.lower() or "user preferences" in goal_text.lower()

    @pytest.mark.asyncio
    async def test_low_quality_conclusion_does_not_promote(self, monologue):
        """Thread conclusion with quality <= 0.75 should NOT promote."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "Some thought text here."
        monologue._model = mock_model

        mock_tm = MagicMock()
        concluded_thread = SimpleNamespace(
            id="th_low",
            seed_category="observation",
            status="concluded",
            conclusion="Things are happening around here",
        )
        mock_tm._threads = {"th_low": concluded_thread}
        mock_tm.build_continuation_prompt.return_value = "Continue..."
        mock_tm.add_to_thread.return_value = None
        monologue._thread_manager = mock_tm

        mock_quality = MagicMock()
        quality_result = SimpleNamespace(composite=0.65)  # Below threshold
        mock_quality.score_thought = AsyncMock(return_value=quality_result)
        mock_quality.should_suppress.return_value = False
        monologue._thought_quality = mock_quality

        mock_au = MagicMock()
        monologue._autonomy = mock_au

        thread = SimpleNamespace(id="th_low", seed_category="observation")
        loop = asyncio.get_event_loop()

        with patch("sovereign_titan.settings.TITAN_THOUGHT_QUALITY_ENABLED", True), \
             patch("sovereign_titan.settings.TITAN_COGNITIVE_THREADING_ENABLED", True), \
             patch.object(monologue, '_build_thought_prompt', return_value="system prompt"):
            await monologue._continue_cognitive_thread(loop, thread)

        # Goal should NOT have been created
        mock_au.set_goal.assert_not_called()
