"""Tests for prose tool-call detection, correction prompts, and auto-conversion.

These test the _detect_prose_tool_call(), _build_prose_correction_prompt(),
and _auto_convert_prose_to_action() methods on the ReActAgent class, which
recover from 3B models outputting prose descriptions instead of ACTION format.
"""
from __future__ import annotations

import pytest

from sovereign_titan.agents.react import ReActAgent


@pytest.fixture
def agent(model_nexus, tool_registry):
    """Minimal ReActAgent for unit-testing static/instance methods."""
    return ReActAgent(model_nexus, tool_registry)


# ===================================================================
# TestProseToolCallDetection
# ===================================================================

class TestProseToolCallDetection:
    """Test _detect_prose_tool_call() catches prose and avoids false positives."""

    # ---- Positive cases: should detect prose ----

    def test_ill_use_web_search(self, agent):
        resp = "I'll use web_search to find the latest news about SpaceX."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_i_will_use_calculator(self, agent):
        resp = "I will use calculator to compute the result."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "calculator"

    def test_i_should_use_system_control(self, agent):
        resp = "I should use system_control to open Chrome."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "system_control"

    def test_i_need_to_use_shell(self, agent):
        resp = "I need to use shell to run a command."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "shell"

    def test_i_am_going_to_use_web_fetch(self, agent):
        resp = "I am going to use web_fetch to download the page."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_fetch"

    def test_let_me_search(self, agent):
        resp = "Let me search for the weather forecast."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_ill_search(self, agent):
        resp = "I'll search for the latest Python release."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_let_me_calculate(self, agent):
        resp = "Let me calculate the total cost."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "calculator"

    def test_let_me_open(self, agent):
        resp = "Let me open Discord for you."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "system_control"

    def test_i_will_launch(self, agent):
        resp = "I will launch Spotify now."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "system_control"

    def test_using_the_tool(self, agent):
        resp = "I'll accomplish this using the web_search tool."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_with_the_tool(self, agent):
        resp = "We can do this with the calculator tool."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "calculator"

    def test_let_me_find(self, agent):
        resp = "Let me find information about that topic."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_let_me_browse(self, agent):
        resp = "Let me browse for the answer."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_let_me_look_up(self, agent):
        resp = "Let me look up the current time."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_search"

    def test_let_me_fetch(self, agent):
        resp = "Let me fetch that webpage."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "web_fetch"

    def test_ill_try_audio_control(self, agent):
        resp = "I'll try audio_control to change the volume."
        result = agent._detect_prose_tool_call(resp)
        assert result is not None
        assert result["tool"] == "audio_control"

    # ---- Negative cases: should NOT detect prose ----

    def test_no_false_positive_on_thought_action(self, agent):
        resp = (
            "THOUGHT: G:search news | N:results | T:web_search\n"
            "ACTION: web_search\n"
            'ACTION_INPUT: {"query": "latest news"}'
        )
        result = agent._detect_prose_tool_call(resp)
        assert result is None

    def test_no_false_positive_on_answer(self, agent):
        resp = "ANSWER: The capital of France is Paris."
        result = agent._detect_prose_tool_call(resp)
        assert result is None

    def test_no_false_positive_on_thought_answer(self, agent):
        resp = (
            "THOUGHT: This is a knowledge question.\n"
            "ANSWER: Python is a programming language."
        )
        result = agent._detect_prose_tool_call(resp)
        assert result is None

    def test_no_false_positive_on_plain_text(self, agent):
        resp = "The weather today is sunny and warm."
        result = agent._detect_prose_tool_call(resp)
        assert result is None

    def test_no_false_positive_on_greeting(self, agent):
        resp = "Hello! How can I help you today?"
        result = agent._detect_prose_tool_call(resp)
        assert result is None

    def test_no_false_positive_on_unrelated_will(self, agent):
        resp = "I will explain how transformers work in machine learning."
        result = agent._detect_prose_tool_call(resp)
        assert result is None

    def test_no_false_positive_case_insensitive_markers(self, agent):
        resp = (
            "thought: need to search\n"
            "action: web_search\n"
            'action_input: {"query": "test"}'
        )
        result = agent._detect_prose_tool_call(resp)
        assert result is None


# ===================================================================
# TestProseCorrectionPrompt
# ===================================================================

class TestProseCorrectionPrompt:
    """Test _build_prose_correction_prompt() output quality."""

    def test_contains_tool_name(self, agent):
        info = {"tool": "web_search", "intent": "I'll use web_search"}
        prompt = agent._build_prose_correction_prompt(
            info, "I'll use web_search to find it.", "search for weather",
        )
        assert "web_search" in prompt

    def test_contains_format_example(self, agent):
        info = {"tool": "calculator", "intent": "Let me calculate"}
        prompt = agent._build_prose_correction_prompt(
            info, "Let me calculate that.", "what is 5+5",
        )
        assert "ACTION:" in prompt
        assert "ACTION_INPUT:" in prompt
        assert "THOUGHT:" in prompt

    def test_contains_task(self, agent):
        info = {"tool": "web_search", "intent": "I'll search"}
        prompt = agent._build_prose_correction_prompt(
            info, "I'll search for it.", "latest SpaceX news",
        )
        assert "latest SpaceX news" in prompt

    def test_includes_inferred_params_for_web_search(self, agent):
        info = {"tool": "web_search", "intent": "Let me search"}
        prompt = agent._build_prose_correction_prompt(
            info, "Let me search for it.", "search for the weather",
        )
        assert "query" in prompt

    def test_includes_inferred_params_for_system_control(self, agent):
        info = {"tool": "system_control", "intent": "I'll open"}
        prompt = agent._build_prose_correction_prompt(
            info, "I'll open it.", "open Discord",
        )
        assert "action" in prompt or "target" in prompt

    def test_format_error_header(self, agent):
        info = {"tool": "web_search", "intent": "I'll use web_search"}
        prompt = agent._build_prose_correction_prompt(
            info, "I'll use web_search.", "test",
        )
        assert prompt.startswith("FORMAT ERROR:")


# ===================================================================
# TestAutoConvertProseToAction
# ===================================================================

class TestAutoConvertProseToAction:
    """Test _auto_convert_prose_to_action() fallback conversion."""

    def test_convert_web_search(self, agent):
        info = {"tool": "web_search", "intent": "I'll search"}
        result = agent._auto_convert_prose_to_action(
            info, "search for the weather in NYC", "I'll search for weather",
        )
        assert result is not None
        assert result["type"] == "action"
        assert result["action"] == "web_search"
        assert "query" in result["action_input"]

    def test_convert_system_control_open(self, agent):
        info = {"tool": "system_control", "intent": "I'll open"}
        result = agent._auto_convert_prose_to_action(
            info, "open Discord", "I'll open Discord now.",
        )
        assert result is not None
        assert result["type"] == "action"
        assert result["action"] == "system_control"
        assert result["action_input"]["action"] == "start_program"

    def test_convert_web_search_with_quoted_string(self, agent):
        info = {"tool": "web_search", "intent": "I'll search"}
        result = agent._auto_convert_prose_to_action(
            info,
            "find information",  # task has no extractable query
            'I\'ll search for "Python tutorials" online.',
        )
        # Should either use _infer_empty_input or fall back to quoted string
        assert result is not None
        assert result["action"] == "web_search"

    def test_convert_calculator_with_quoted_expression(self, agent):
        info = {"tool": "calculator", "intent": "Let me calculate"}
        result = agent._auto_convert_prose_to_action(
            info,
            "compute something",
            'Let me calculate "245 * 18" for you.',
        )
        assert result is not None
        assert result["action"] == "calculator"
        assert result["action_input"]["expression"] == "245 * 18"

    def test_returns_none_for_unknown_tool(self, agent):
        info = {"tool": "nonexistent_tool", "intent": "I'll use it"}
        result = agent._auto_convert_prose_to_action(
            info, "do something", "I'll use nonexistent_tool.",
        )
        assert result is None

    def test_returns_none_when_no_params_extractable(self, agent):
        info = {"tool": "container_control", "intent": "I'll try"}
        result = agent._auto_convert_prose_to_action(
            info, "manage containers", "I'll try container_control.",
        )
        # container_control has no _infer_empty_input mapping and no quotes
        assert result is None

    def test_auto_converted_has_thought(self, agent):
        info = {"tool": "web_search", "intent": "Let me search"}
        result = agent._auto_convert_prose_to_action(
            info, "search for news", "Let me search for it.",
        )
        assert result is not None
        assert "thought" in result
        assert "[auto-converted from prose]" in result["thought"]

    def test_system_control_quoted_fallback(self, agent):
        info = {"tool": "system_control", "intent": "I'll open"}
        result = agent._auto_convert_prose_to_action(
            info,
            "do something",  # not matchable by _infer_empty_input
            'I\'ll open "Spotify" for you.',
        )
        assert result is not None
        assert result["action"] == "system_control"
        assert result["action_input"]["target"] == "Spotify"
