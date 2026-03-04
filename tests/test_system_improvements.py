"""Tests for the 5 system improvements.

Covers:
- Improvement 1: Conversational State Machine (ConversationSession)
- Improvement 2: Adaptive Prompt Compiler (PromptCompiler)
- Improvement 3: Inference Cache + Request Deduplication
- Improvement 4: Closed-Loop Self-Improvement Pipeline
- Improvement 5: GPU Request Scheduler + API Rate Limiter
"""
from __future__ import annotations

import asyncio
import os
import time
from unittest.mock import MagicMock, patch

import pytest

# Force simulation mode
os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")


# =====================================================================
# Fixtures
# =====================================================================

@pytest.fixture
def react_agent():
    """A ReActAgent in simulation mode with minimal wiring."""
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry

    nexus = ModelNexus({"backend": "simulation"})
    registry = ToolRegistry()
    from sovereign_titan.agents.react import ReActAgent
    agent = ReActAgent(nexus, registry, max_iterations=3)
    return agent


# =====================================================================
# Improvement 1 — Conversational State Machine
# =====================================================================

class TestConversationSession:
    def test_record_and_retrieve_turns(self):
        """Session should store turns and return them in context."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession()
        session.record_turn("user", "Open YouTube")
        session.record_turn("assistant", "I instructed the system to open YouTube.")
        session.record_turn("user", "Now play a song")

        ctx = session.get_augmented_context("play something")
        assert ctx.startswith("HIST:")
        assert "Open YouTube" in ctx
        assert "play a song" in ctx

    def test_sliding_window_limits(self):
        """Only the last N turns should appear in the sliding window."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession(window_size=2)
        session.record_turn("user", "Turn 1")
        session.record_turn("assistant", "Reply 1")
        session.record_turn("user", "Turn 2")
        session.record_turn("assistant", "Reply 2")
        session.record_turn("user", "Turn 3")

        ctx = session.get_augmented_context("query")
        # Turn 1 should be pushed out of the window
        assert "Turn 1" not in ctx
        assert "Turn 3" in ctx

    def test_entity_tracking(self):
        """Entities mentioned should be tracked for pronoun resolution."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession()
        session.record_turn("user", "Open the Discord app")
        session.record_turn("assistant", "Opened Discord.")

        # "open that" should get entity context
        ctx = session.get_augmented_context("open that")
        assert "ENT:" in ctx

    def test_empty_session_returns_empty(self):
        """Empty session should return empty context."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession()
        ctx = session.get_augmented_context("hello")
        assert ctx == ""

    def test_clear_resets_state(self):
        """clear() should reset turns and entities."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession()
        session.record_turn("user", "Open Chrome")
        session.clear()
        ctx = session.get_augmented_context("open that")
        assert ctx == ""

    def test_max_context_chars_respected(self):
        """Context should be capped at the configurable session context limit."""
        from sovereign_titan.memory.session import ConversationSession
        from sovereign_titan import settings

        cap = settings.TITAN_SESSION_CONTEXT_CHARS

        session = ConversationSession()
        # Add many long turns
        for i in range(20):
            session.record_turn("user", f"{'x' * 200} turn {i}")
            session.record_turn("assistant", f"{'y' * 200} reply {i}")

        ctx = session.get_augmented_context("query")
        assert len(ctx) <= cap + 10  # small tolerance

    def test_session_wired_in_react_agent(self, react_agent):
        """ReAct agent should have a _session attribute."""
        assert hasattr(react_agent, '_session')

    def test_session_context_injected_in_run(self, react_agent):
        """When session has turns, context should appear in prompt building."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession()
        session.record_turn("user", "Hello world")
        session.record_turn("assistant", "Hi there!")
        react_agent._session = session

        # Verify the session produces context for a new query
        ctx = session.get_augmented_context("How are you?")
        assert ctx.startswith("HIST:")
        assert "Hello world" in ctx

    def test_get_entity_lookup(self):
        """get_entity() should return tracked entities."""
        from sovereign_titan.memory.session import ConversationSession

        session = ConversationSession()
        session.record_turn("user", "Open the Discord app for me")
        # "the Discord app" should be extracted as an entity
        # Check that at least one entity was tracked
        assert len(session._entities) > 0
        # The entity tracker normalizes to lowercase
        found = any("discord" in k for k in session._entities)
        assert found, f"Expected 'discord' in entities: {list(session._entities.keys())}"


# =====================================================================
# Improvement 2 — Adaptive Prompt Compiler
# =====================================================================

class TestPromptCompiler:
    def test_compile_within_budget(self):
        """Sections should all fit within a generous budget."""
        from sovereign_titan.agents.prompt_compiler import PromptCompiler, PromptSection

        compiler = PromptCompiler(max_context=32768, reserve=4096)
        sections = [
            PromptSection(name="identity", content="You are Titan.", tier=1),
            PromptSection(name="tools", content="Available tools: ...", tier=2),
            PromptSection(name="hints", content="Some hints here.", tier=4),
        ]
        result = compiler.compile(sections)
        assert "You are Titan." in result
        assert "Available tools:" in result
        assert "Some hints" in result

    def test_low_priority_dropped_on_tight_budget(self):
        """Tier 4 sections should be dropped when budget is tight."""
        from sovereign_titan.agents.prompt_compiler import PromptCompiler, PromptSection

        compiler = PromptCompiler(max_context=600, reserve=0)
        sections = [
            PromptSection(name="identity", content="A" * 400, tier=1),  # ~100 tokens
            PromptSection(name="tools", content="B" * 400, tier=2),     # ~100 tokens
            PromptSection(name="low", content="C" * 2000, tier=4),      # ~500 tokens - won't fit
        ]
        result = compiler.compile(sections)
        assert "A" * 100 in result
        assert "B" * 100 in result
        assert "C" * 100 not in result

    def test_estimate_tokens(self):
        """Token estimation should be roughly chars/4."""
        from sovereign_titan.agents.prompt_compiler import estimate_tokens

        assert estimate_tokens("") == 0
        assert estimate_tokens("hello world") >= 2
        assert estimate_tokens("a" * 400) == 101  # 400//4 + 1

    def test_build_sections_helper(self):
        """build_sections should create PromptSection objects with correct tiers."""
        from sovereign_titan.agents.prompt_compiler import PromptCompiler

        compiler = PromptCompiler()
        sections = compiler.build_sections(
            identity_and_format="I am Titan",
            tools_description="Tools here",
            verbosity_rules="Be concise",
        )
        assert len(sections) == 3
        tiers = {s.name: s.tier for s in sections}
        assert tiers["identity_format"] == 1
        assert tiers["tools"] == 2
        assert tiers["verbosity"] == 4

    def test_budget_property(self):
        """Budget should be max_context - reserve."""
        from sovereign_titan.agents.prompt_compiler import PromptCompiler

        compiler = PromptCompiler(max_context=16384, reserve=4096)
        assert compiler.budget == 12288

    def test_budget_floor(self):
        """Budget should never go below 512."""
        from sovereign_titan.agents.prompt_compiler import PromptCompiler

        compiler = PromptCompiler(max_context=100, reserve=200)
        assert compiler.budget == 512

    def test_setting_exists(self):
        """TITAN_PROMPT_BUDGET_RESERVE setting should exist."""
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_PROMPT_BUDGET_RESERVE")
        assert isinstance(settings.TITAN_PROMPT_BUDGET_RESERVE, int)

    def test_compiler_wired_in_react_agent(self, react_agent):
        """ReAct agent should have a _prompt_compiler attribute."""
        assert hasattr(react_agent, '_prompt_compiler')


# =====================================================================
# Improvement 3 — Inference Cache + Request Deduplication
# =====================================================================

class TestInferenceCache:
    def test_cache_miss_returns_none(self):
        """Cache miss should return None."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache()
        result = cache.get("hello", "system", 0.7, 2048)
        assert result is None

    def test_cache_hit(self):
        """Stored entry should be returned on hit."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache()
        data = {"text": "Hello back!", "tokens_generated": 5}
        cache.put("hello", "system", 0.7, 2048, data)
        result = cache.get("hello", "system", 0.7, 2048)
        assert result is not None
        assert result["text"] == "Hello back!"

    def test_cache_different_params_miss(self):
        """Different params should not match."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache()
        cache.put("hello", "system", 0.7, 2048, {"text": "x"})
        assert cache.get("hello", "system", 0.5, 2048) is None  # different temp

    def test_cache_ttl_expiry(self):
        """Expired entries should return None."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache(default_ttl=0.01)  # 10ms TTL
        cache.put("hello", "system", 0.7, 2048, {"text": "x"})
        time.sleep(0.05)
        assert cache.get("hello", "system", 0.7, 2048) is None

    def test_cache_lru_eviction(self):
        """Oldest entries should be evicted when full."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache(max_entries=2)
        cache.put("a", None, 0.7, 100, {"text": "A"})
        cache.put("b", None, 0.7, 100, {"text": "B"})
        cache.put("c", None, 0.7, 100, {"text": "C"})  # evicts "a"
        assert cache.get("a", None, 0.7, 100) is None
        assert cache.get("b", None, 0.7, 100) is not None

    def test_should_cache_tool_calling(self):
        """Tool calling role should not be cached."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache()
        assert cache.should_cache(role="tool_calling") is False
        assert cache.should_cache(role="reasoning") is True

    def test_clear_cache(self):
        """clear() should empty the cache."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache()
        cache.put("a", None, 0.7, 100, {"text": "A"})
        count = cache.clear()
        assert count == 1
        assert cache.get("a", None, 0.7, 100) is None

    def test_cache_stats(self):
        """get_stats() should report hits and misses."""
        from sovereign_titan.cognitive.inference_cache import InferenceCache

        cache = InferenceCache()
        cache.put("a", None, 0.7, 100, {"text": "A"})
        cache.get("a", None, 0.7, 100)  # hit
        cache.get("b", None, 0.7, 100)  # miss
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1

    def test_cache_wired_in_model_nexus(self):
        """ModelNexus should have a _cache attribute."""
        from sovereign_titan.cognitive.model_nexus import ModelNexus

        nexus = ModelNexus({"backend": "simulation"})
        assert hasattr(nexus, '_cache')


class TestRequestDeduplicator:
    def test_dedup_creation(self):
        """Deduplicator should initialize without errors."""
        from sovereign_titan.cognitive.request_dedup import RequestDeduplicator

        dedup = RequestDeduplicator()
        stats = dedup.get_stats()
        assert stats["total_requests"] == 0
        assert stats["coalesced"] == 0

    def test_leader_gets_is_leader_true(self):
        """First request should be the leader."""
        from sovereign_titan.cognitive.request_dedup import RequestDeduplicator

        dedup = RequestDeduplicator()

        async def _test():
            async with dedup.acquire("hello", "sys", 0.7, 100) as slot:
                assert slot.is_leader is True
                slot.set_result({"text": "world"})
                assert slot.result["text"] == "world"

        asyncio.get_event_loop().run_until_complete(_test())


# =====================================================================
# Improvement 4 — Closed-Loop Self-Improvement Pipeline
# =====================================================================

class TestSelfImprovementClosedLoop:
    @pytest.fixture
    def engine(self):
        from sovereign_titan.self_improvement.engine import SelfImprovementEngine
        return SelfImprovementEngine()

    def test_get_response_guidance_no_patterns(self, engine):
        """No patterns → None guidance."""
        assert engine.get_response_guidance("hello") is None

    def test_get_response_guidance_with_pattern(self, engine):
        """Matching pattern should return guidance."""
        from sovereign_titan.self_improvement.types import ResponsePattern

        pattern = ResponsePattern(
            pattern_type="improvement",
            trigger="open chrome",
            preferred_response="Use system_control with chrome URL",
            confidence=0.8,
        )
        engine.patterns[pattern.id] = pattern

        result = engine.get_response_guidance("please open chrome for me")
        assert result is not None
        assert "system_control" in result

    def test_get_response_guidance_low_confidence_skipped(self, engine):
        """Low confidence patterns should be skipped."""
        from sovereign_titan.self_improvement.types import ResponsePattern

        pattern = ResponsePattern(
            pattern_type="improvement",
            trigger="test",
            preferred_response="test response",
            confidence=0.3,  # Below 0.7 threshold
        )
        engine.patterns[pattern.id] = pattern

        assert engine.get_response_guidance("test query") is None

    def test_record_outcome_success(self, engine):
        """record_outcome should add feedback."""
        engine.record_outcome("hello", "world", True, "general")
        assert len(engine.feedback) == 1
        assert engine.feedback[0].rating == 1.0

    def test_record_outcome_failure(self, engine):
        """Failed outcome should have low rating."""
        engine.record_outcome("hello", "error", False, "tool_use")
        assert engine.feedback[0].rating == 0.3

    def test_should_retrain_false(self, engine):
        """No patterns → should not retrain."""
        assert engine.should_retrain(threshold=50) is False

    def test_should_retrain_true(self, engine):
        """Enough patterns → should retrain."""
        from sovereign_titan.self_improvement.types import ResponsePattern

        for i in range(60):
            p = ResponsePattern(
                pattern_type="improvement",
                trigger=f"trigger_{i}",
                preferred_response=f"response_{i}",
                confidence=0.8,
            )
            engine.patterns[p.id] = p

        assert engine.should_retrain(threshold=50) is True

    def test_trigger_retrain_empty(self, engine):
        """Retrain with no feedback should return None."""
        result = engine.trigger_retrain()
        assert result is None

    def test_trigger_retrain_with_data(self, engine, tmp_path):
        """Retrain with feedback should export data."""
        # Add some high-quality feedback
        for i in range(5):
            engine.add_feedback(f"query_{i}", f"response_{i}", 0.9)

        with patch.object(engine, 'export_training_data') as mock_export:
            mock_export.return_value = {"examples_exported": 5, "output_path": str(tmp_path / "out.jsonl")}

            # Mock settings
            with patch("sovereign_titan.self_improvement.engine.settings") as mock_settings:
                mock_settings.TITAN_TRAINING_DATA_DIR = str(tmp_path)
                mock_settings.TITAN_SELF_IMPROVE_LEARN_THRESHOLD = 100  # prevent auto-learn
                mock_settings.TITAN_SELF_IMPROVE_NEUTRAL_LEARN = False

                result = engine.trigger_retrain()
                assert result is not None


# =====================================================================
# Improvement 5 — GPU Request Scheduler + API Rate Limiter
# =====================================================================

class TestGPUScheduler:
    def test_acquire_and_release(self):
        """Basic acquire/release cycle should work."""
        from sovereign_titan.cognitive.gpu_scheduler import GPUScheduler, P0_CRITICAL

        scheduler = GPUScheduler()

        async def _test():
            async with scheduler.acquire(P0_CRITICAL):
                pass  # GPU held then released

        asyncio.get_event_loop().run_until_complete(_test())
        stats = scheduler.get_stats()
        assert stats["total_acquires"] == 1
        assert stats["p0_acquires"] == 1

    def test_priority_ordering(self):
        """Higher priority requests should be served first."""
        from sovereign_titan.cognitive.gpu_scheduler import (
            GPUScheduler, P0_CRITICAL, P1_NORMAL, P2_LOW,
        )

        scheduler = GPUScheduler()
        order = []

        async def _test():
            # Hold GPU with a P2 request
            async with scheduler.acquire(P2_LOW):
                # Queue P0 and P1 while GPU is held
                async def p1_task():
                    async with scheduler.acquire(P1_NORMAL):
                        order.append("P1")

                async def p0_task():
                    async with scheduler.acquire(P0_CRITICAL):
                        order.append("P0")

                t0 = asyncio.create_task(p0_task())
                t1 = asyncio.create_task(p1_task())
                await asyncio.sleep(0.05)  # Let them queue

            # After release, P0 should run before P1
            await asyncio.gather(t0, t1)
            assert order[0] == "P0"
            assert order[1] == "P1"

        asyncio.get_event_loop().run_until_complete(_test())

    def test_skip_if_busy(self):
        """skip_if_busy should return True when GPU is held."""
        from sovereign_titan.cognitive.gpu_scheduler import GPUScheduler, P0_CRITICAL

        scheduler = GPUScheduler()

        async def _test():
            assert scheduler.skip_if_busy() is False
            async with scheduler.acquire(P0_CRITICAL):
                assert scheduler.skip_if_busy() is True
            assert scheduler.skip_if_busy() is False

        asyncio.get_event_loop().run_until_complete(_test())

    def test_stats_tracking(self):
        """Stats should track all priority levels."""
        from sovereign_titan.cognitive.gpu_scheduler import (
            GPUScheduler, P0_CRITICAL, P1_NORMAL, P2_LOW,
        )

        scheduler = GPUScheduler()

        async def _test():
            async with scheduler.acquire(P0_CRITICAL):
                pass
            async with scheduler.acquire(P1_NORMAL):
                pass
            async with scheduler.acquire(P2_LOW):
                pass

        asyncio.get_event_loop().run_until_complete(_test())
        stats = scheduler.get_stats()
        assert stats["p0_acquires"] == 1
        assert stats["p1_acquires"] == 1
        assert stats["p2_acquires"] == 1

    def test_backward_compat_model_lock(self):
        """model_lock import should still work via adapter."""
        from sovereign_titan.cognitive.model_lock import model_lock

        async def _test():
            async with model_lock:
                pass  # Should not raise

        asyncio.get_event_loop().run_until_complete(_test())

    def test_model_lock_locked(self):
        """model_lock.locked() should work."""
        from sovereign_titan.cognitive.model_lock import model_lock
        assert hasattr(model_lock, 'locked')


class TestTokenBucketRateLimiter:
    def test_allow_within_rate(self):
        """Requests within rate should be allowed."""
        from sovereign_titan.api.server import _TokenBucket

        bucket = _TokenBucket(rate=10, per=60.0)
        for _ in range(10):
            assert bucket.allow("test_ip") is True

    def test_deny_over_rate(self):
        """Requests exceeding rate should be denied."""
        from sovereign_titan.api.server import _TokenBucket

        bucket = _TokenBucket(rate=3, per=60.0)
        bucket.allow("ip1")
        bucket.allow("ip1")
        bucket.allow("ip1")
        assert bucket.allow("ip1") is False  # 4th request denied

    def test_different_keys_independent(self):
        """Different keys should have independent buckets."""
        from sovereign_titan.api.server import _TokenBucket

        bucket = _TokenBucket(rate=1, per=60.0)
        assert bucket.allow("ip1") is True
        assert bucket.allow("ip2") is True  # Different key

    def test_retry_after(self):
        """retry_after should return positive value when rate limited."""
        from sovereign_titan.api.server import _TokenBucket

        bucket = _TokenBucket(rate=1, per=60.0)
        bucket.allow("ip1")  # Use the one token
        assert bucket.allow("ip1") is False
        retry = bucket.retry_after("ip1")
        assert retry > 0

    def test_settings_exist(self):
        """Rate limit settings should exist."""
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_RATE_LIMIT_PER_IP")
        assert hasattr(settings, "TITAN_RATE_LIMIT_PER_KEY")
        assert settings.TITAN_RATE_LIMIT_PER_IP == 60
        assert settings.TITAN_RATE_LIMIT_PER_KEY == 120
