"""Tests for the 6 conversational improvements (context expansion, session
expansion, adaptive temperature, tone detection, anti-repetition,
quality gate).
"""
from __future__ import annotations

import re
import types
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers — lightweight stubs
# ---------------------------------------------------------------------------

def _make_agent(**overrides):
    """Create a minimal ReActAgent with mocked dependencies."""
    from sovereign_titan.agents.react import ReActAgent

    model = MagicMock()
    model.generate = MagicMock(return_value="THOUGHT: test\nANSWER: Hello!")
    registry = MagicMock()
    registry.tools = {}
    registry.get_tools_description = MagicMock(return_value="")

    defaults = dict(model_nexus=model, tool_registry=registry)
    defaults.update(overrides)
    return ReActAgent(**defaults)


# ===================================================================
# Improvement 1: Context Window Expansion
# ===================================================================

class TestContextWindowExpansion:
    def test_context_length_default_32k(self):
        from sovereign_titan import settings
        assert settings.TITAN_CONTEXT_LENGTH == 32768

    def test_session_context_chars_setting_exists(self):
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_SESSION_CONTEXT_CHARS")
        assert settings.TITAN_SESSION_CONTEXT_CHARS == 6000

    def test_context_buffer_maxlen_200(self):
        from sovereign_titan.cognitive.model_nexus import ModelNexus
        # ModelNexus.__init__ requires backend detection; inspect the code directly
        import inspect
        src = inspect.getsource(ModelNexus.__init__)
        assert "maxlen=200" in src


# ===================================================================
# Improvement 2: Conversation Session Expansion
# ===================================================================

class TestConversationSessionExpansion:
    def test_default_window_size_12(self):
        from sovereign_titan.memory.session import _DEFAULT_WINDOW_SIZE
        assert _DEFAULT_WINDOW_SIZE == 12

    def test_default_relevance_k_5(self):
        from sovereign_titan.memory.session import _DEFAULT_RELEVANCE_K
        assert _DEFAULT_RELEVANCE_K == 5

    def test_default_relevance_min_035(self):
        from sovereign_titan.memory.session import _DEFAULT_RELEVANCE_MIN
        assert _DEFAULT_RELEVANCE_MIN == 0.35

    def test_snippet_length_200(self):
        """Recent turn snippets are now 200 chars."""
        from sovereign_titan.memory.session import ConversationSession
        session = ConversationSession()
        long_content = "A" * 300
        session.record_turn("user", long_content)
        ctx = session.get_augmented_context("test")
        # The user turn snippet should be at most 200 chars (prefix "U:" + 200)
        parts = ctx.replace("HIST: ", "").split(" | ")
        user_part = [p for p in parts if p.startswith("U:")]
        if user_part:
            # "U:" prefix + up to 200 content chars
            assert len(user_part[0]) <= 202

    def test_hard_cap_uses_setting(self):
        """Hard cap should come from TITAN_SESSION_CONTEXT_CHARS."""
        from sovereign_titan.memory.session import ConversationSession
        session = ConversationSession()
        # Record many long turns to exceed cap
        for i in range(20):
            session.record_turn("user", f"User message {i} " * 100)
            session.record_turn("assistant", f"Assistant reply {i} " * 100)

        with patch("sovereign_titan.settings.TITAN_SESSION_CONTEXT_CHARS", 500):
            ctx = session.get_augmented_context("test")
            assert len(ctx) <= 503  # 500 + "..."


# ===================================================================
# Improvement 3: Adaptive Response Temperature
# ===================================================================

class TestAdaptiveTemperature:
    def test_temperature_map_exists(self):
        from sovereign_titan.agents.react import ReActAgent
        assert hasattr(ReActAgent, "_TEMPERATURE_MAP")
        assert "factual" in ReActAgent._TEMPERATURE_MAP
        assert "creative" in ReActAgent._TEMPERATURE_MAP

    def test_factual_queries(self):
        agent = _make_agent()
        assert agent._classify_temperature("Who is the president of France?") == 0.2
        assert agent._classify_temperature("What is the capital of Japan?") == 0.2

    def test_creative_queries(self):
        agent = _make_agent()
        assert agent._classify_temperature("Write a story about a robot") == 0.7
        assert agent._classify_temperature("Write me a poem about the sea") == 0.7

    def test_conversation_queries(self):
        agent = _make_agent()
        assert agent._classify_temperature("Hey how are you?") == 0.5
        assert agent._classify_temperature("Thanks!") == 0.5
        assert agent._classify_temperature("Hello there") == 0.5

    def test_technical_queries(self):
        agent = _make_agent()
        assert agent._classify_temperature("Explain how transformers work") == 0.25
        assert agent._classify_temperature("How to implement a binary tree") == 0.25

    def test_general_fallback(self):
        agent = _make_agent()
        assert agent._classify_temperature("open Discord") == 0.3


# ===================================================================
# Improvement 4: Tone-Matching / Emotional Intelligence
# ===================================================================

class TestToneDetection:
    def test_frustrated_tone(self):
        agent = _make_agent()
        directive = agent._detect_tone("This doesn't work ugh")
        assert directive is not None
        assert "frustrated" in directive.lower() or "solution" in directive.lower()

    def test_excited_tone(self):
        agent = _make_agent()
        directive = agent._detect_tone("Wow that's amazing!!!")
        assert directive is not None
        assert "excited" in directive.lower() or "energy" in directive.lower()

    def test_confused_tone(self):
        agent = _make_agent()
        directive = agent._detect_tone("I don't understand, can you explain?")
        assert directive is not None
        assert "confused" in directive.lower() or "simple" in directive.lower()

    def test_urgent_tone(self):
        agent = _make_agent()
        directive = agent._detect_tone("I need this ASAP, urgent!")
        assert directive is not None
        assert "urgent" in directive.lower() or "efficient" in directive.lower()

    def test_casual_tone(self):
        agent = _make_agent()
        directive = agent._detect_tone("hey yo what's up lol")
        assert directive is not None
        assert "casual" in directive.lower() or "relaxed" in directive.lower()

    def test_neutral_tone_none(self):
        agent = _make_agent()
        directive = agent._detect_tone("What is the speed of light?")
        assert directive is None

    def test_tone_injected_in_system_prompt(self):
        agent = _make_agent()
        # Frustrated message should inject tone into the system prompt
        static, dynamic = agent._build_system_prompt(query="This doesn't work ugh")
        prompt = static + "\n" + dynamic
        assert "TONE ADAPTATION" in prompt


# ===================================================================
# Improvement 5: Anti-Repetition Post-Processing
# ===================================================================

class TestAntiRepetition:
    def test_exact_duplicate_sentences(self):
        from sovereign_titan.agents.react import ReActAgent
        # Sentences must be 20+ chars to trigger dedup (short fragments are preserved for markdown)
        text = (
            "The sky is a beautiful shade of blue today. The sky is a beautiful shade of blue today. "
            "The clouds are fluffy and completely white. The clouds are fluffy and completely white. "
            "The sun is bright."
        )
        result = ReActAgent._deduplicate_answer(text)
        # Should remove duplicates, keeping first occurrence
        assert result.count("The sky is a beautiful shade of blue today") == 1
        assert result.count("The clouds are fluffy and completely white") == 1
        assert "The sun is bright" in result

    def test_near_duplicate_sentences(self):
        from sovereign_titan.agents.react import ReActAgent
        # These two sentences differ by only 1 word out of 12 → Jaccard ~0.92 (above 0.85 threshold)
        text = (
            "The quick brown fox jumps gracefully over the very lazy dog today in sunshine. "
            "The quick brown fox jumps gracefully over the very lazy dog now in sunshine. "
            "Something completely different here that is unique."
        )
        result = ReActAgent._deduplicate_answer(text)
        # Near-duplicates (Jaccard > 0.85) should be removed
        assert result.count("quick brown fox") == 1

    def test_short_text_unchanged(self):
        from sovereign_titan.agents.react import ReActAgent
        text = "Hello!"
        assert ReActAgent._deduplicate_answer(text) == text

    def test_empty_text(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._deduplicate_answer("") == ""

    def test_sanitize_chains_dedup(self):
        """_sanitize_answer should call _deduplicate_answer internally."""
        from sovereign_titan.agents.react import ReActAgent
        # Use sentences long enough (20+ chars) to trigger dedup
        text = "This is a longer sentence for testing purposes. This is a longer sentence for testing purposes. Goodbye world."
        result = ReActAgent._sanitize_answer(text)
        assert result.count("This is a longer sentence for testing purposes") == 1


# ===================================================================
# Improvement 6: Response Quality Gate
# ===================================================================

class TestQualityGate:
    def test_empty_answer_flagged(self):
        agent = _make_agent()
        hint = agent._check_answer_quality("", "explain quantum physics")
        assert hint is not None
        assert "empty" in hint.lower()

    def test_short_answer_for_complex_question(self):
        agent = _make_agent()
        hint = agent._check_answer_quality("Yes.", "Explain how neural networks learn")
        assert hint is not None
        assert "short" in hint.lower() or "detailed" in hint.lower()

    def test_short_answer_for_simple_question_ok(self):
        agent = _make_agent()
        hint = agent._check_answer_quality("Yes.", "Open Discord")
        assert hint is None  # Simple question, short answer is fine

    def test_duplicate_sentences_flagged(self):
        agent = _make_agent()
        text = (
            "Neural networks learn by adjusting weights. "
            "Neural networks learn by adjusting weights. "
            "Neural networks learn by adjusting weights. "
            "This is done through backpropagation."
        )
        hint = agent._check_answer_quality(text, "explain backpropagation")
        assert hint is not None
        assert "repeated" in hint.lower() or "duplicate" in hint.lower()

    def test_filler_heavy_flagged(self):
        agent = _make_agent()
        text = (
            "I hope this helps! "
            "Let me know if you need anything. "
            "Feel free to ask more questions. "
            "Don't hesitate to reach out."
        )
        hint = agent._check_answer_quality(text, "explain something")
        assert hint is not None
        assert "filler" in hint.lower()

    def test_good_answer_passes(self):
        agent = _make_agent()
        text = (
            "Neural networks learn through backpropagation, an algorithm that "
            "computes the gradient of the loss function with respect to each weight. "
            "The network adjusts weights in the direction that minimizes the loss. "
            "This process repeats over many iterations until the model converges."
        )
        hint = agent._check_answer_quality(text, "Explain how neural networks learn")
        assert hint is None

    def test_complex_question_regex(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._COMPLEX_QUESTION_RE.search("Explain how transformers work")
        assert ReActAgent._COMPLEX_QUESTION_RE.search("Why is the sky blue?")
        assert ReActAgent._COMPLEX_QUESTION_RE.search("Describe the process")
        assert not ReActAgent._COMPLEX_QUESTION_RE.search("open chrome")
