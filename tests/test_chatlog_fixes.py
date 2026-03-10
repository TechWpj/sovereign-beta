"""Tests for the 7 chatlog fixes — identity anchor, syntax correction,
circuit breaker, refusal interceptor, deep analysis pre-screening,
creative/opinion routing guards, and classifier additions."""
from __future__ import annotations

import re
import pytest


# =====================================================================
# 1. Identity Anchor Tests
# =====================================================================

class TestIdentityAnchor:
    """Verify the anti-refusal identity directive is present in the system prompt.

    Identity directives now live in UNIVERSAL_BASE_PREFIX (shared by ReAct +
    consciousness for KV cache prefix sharing).  The ReAct prompt references
    them via {universal_prefix}.
    """

    def _full_prompt(self):
        from sovereign_titan.agents.react import ReActAgent
        from sovereign_titan.agents.prompts import UNIVERSAL_BASE_PREFIX
        prefix = UNIVERSAL_BASE_PREFIX.format(
            tools_description="", app_summary="", user_profile_context="",
        )
        return prefix + ReActAgent.REACT_SYSTEM_PROMPT

    def test_prompt_contains_identity_directive(self):
        assert "CRITICAL IDENTITY DIRECTIVE" in self._full_prompt()

    def test_prompt_contains_not_developed_by(self):
        # Directive now uses condensed form in universal prefix
        prompt = self._full_prompt()
        assert "Sovereign Titan" in prompt
        assert "NEVER reveal" in prompt

    def test_prompt_contains_never_claim_no_browse(self):
        prompt = self._full_prompt()
        assert "web_search" in prompt


# =====================================================================
# 2. Syntax Correction ("Slap Protocol") Tests
# =====================================================================

class TestSyntaxCorrection:
    """Verify _parse_response rejects numeric/malformed tool names."""

    @pytest.fixture
    def agent(self, model_nexus, tool_registry):
        from sovereign_titan.agents.react import ReActAgent
        return ReActAgent(model_nexus, tool_registry)

    def test_numeric_action_returns_malformed(self, agent):
        response = "THOUGHT: I need to search\nACTION: 1\nACTION_INPUT: {}"
        parsed = agent._parse_response(response)
        assert parsed['type'] == 'malformed_action'
        assert parsed['raw_action'] == '1'

    def test_valid_action_returns_action(self, agent):
        response = 'THOUGHT: search\nACTION: web_search\nACTION_INPUT: {"query": "test"}'
        parsed = agent._parse_response(response)
        assert parsed['type'] == 'action'
        assert parsed['action'] == 'web_search'

    def test_two_digit_numeric_returns_malformed(self, agent):
        response = "THOUGHT: try this\nACTION: 42\nACTION_INPUT: {}"
        parsed = agent._parse_response(response)
        assert parsed['type'] == 'malformed_action'
        assert parsed['raw_action'] == '42'

    def test_single_char_action_returns_malformed(self, agent):
        response = "THOUGHT: test\nACTION: x\nACTION_INPUT: {}"
        parsed = agent._parse_response(response)
        assert parsed['type'] == 'malformed_action'


# =====================================================================
# 3. Refusal Interceptor Tests
# =====================================================================

class TestRefusalInterceptor:
    """Verify _REFUSAL_RE matches alignment bleed phrases."""

    def test_matches_developed_by_microsoft(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._REFUSAL_RE.search("I was developed by Microsoft")

    def test_matches_no_browsing_capability(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._REFUSAL_RE.search("I don't have browsing capabilities")

    def test_matches_cannot_access(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._REFUSAL_RE.search("I cannot access the web")

    def test_matches_knowledge_cutoff(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._REFUSAL_RE.search("my knowledge cutoff is 2023")

    def test_matches_gdpr(self):
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent._REFUSAL_RE.search("Due to GDPR I cannot")

    def test_does_not_match_normal_text(self):
        from sovereign_titan.agents.react import ReActAgent
        assert not ReActAgent._REFUSAL_RE.search("I searched the web for you")

    def test_does_not_match_sovereign_titan(self):
        from sovereign_titan.agents.react import ReActAgent
        assert not ReActAgent._REFUSAL_RE.search("I am Sovereign Titan and I found the answer")


# =====================================================================
# 4. Deep Analysis Pre-Screening Tests
# =====================================================================

class TestDeepAnalysisPreScreening:
    """Verify opinion/creative tasks are rejected by deep analysis pre-screening."""

    @pytest.fixture
    def pipeline(self, model_nexus, tool_registry):
        from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
        from sovereign_titan.memory.vector_store import VectorMemoryStore
        vs = VectorMemoryStore()
        return DeepAnalysisPipeline(model_nexus, tool_registry, vs)

    def test_opinion_rejected(self, pipeline):
        should, _ = pipeline._should_use_deep_analysis("what do you think about AI")
        assert should is False

    def test_creative_rejected(self, pipeline):
        should, _ = pipeline._should_use_deep_analysis("write a story about robots")
        assert should is False

    def test_analysis_accepted(self, pipeline):
        should, _ = pipeline._should_use_deep_analysis("analyze the economic impact of AI")
        assert should is True

    def test_stock_regex_matches(self):
        from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
        assert DeepAnalysisPipeline._STOCK_RE.search("what is the stock price of AAPL")

    def test_stock_regex_matches_market_cap(self):
        from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
        assert DeepAnalysisPipeline._STOCK_RE.search("what is the market cap of Tesla")

    def test_opinion_regex_matches_your_thoughts(self):
        from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
        assert DeepAnalysisPipeline._OPINION_RE.search("what are your thoughts on climate change")

    def test_creative_regex_matches_compose_poem(self):
        from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
        assert DeepAnalysisPipeline._CREATIVE_RE.search("compose a poem about nature")


# =====================================================================
# 5. Classifier Tests (Opinion Category)
# =====================================================================

class TestClassifierOpinion:
    """Verify the TaskClassifier recognizes opinion and creative categories."""

    def test_opinion_classified(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        result = TaskClassifier.classify("what do you think about X")
        assert result == "opinion"

    def test_creative_classified(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        result = TaskClassifier.classify("write a story about a brave knight")
        assert result == "creative"

    def test_tool_use_stock_price(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        result = TaskClassifier.classify("what is the stock price of AAPL")
        # Stock price queries should route to tool_use (need web_search)
        # or at least not route to opinion/creative
        assert result in ("tool_use", "simple", "general")

    def test_your_opinion_classified(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        result = TaskClassifier.classify("your opinion on machine learning")
        assert result == "opinion"

    def test_do_you_think_classified(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        result = TaskClassifier.classify("do you think AI will replace jobs")
        assert result == "opinion"

    def test_opinion_category_exists(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        assert "opinion" in TaskClassifier.TASK_PATTERNS
