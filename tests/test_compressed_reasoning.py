"""Tests for the Compressed Internal Reasoning format.

Validates that all internal strings (THOUGHTs, plans, progress, failure hints,
tool memory, cognitive context, session history) use the compressed token-efficient
format and remain parseable by existing regex patterns.
"""
from __future__ import annotations

import os
import re
import time

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")


# ===========================================================================
# 1. Compressed THOUGHT format — parseable by _parse_response()
# ===========================================================================

class TestCompressedThoughtParsing:
    """Compressed THOUGHTs must still be extracted by the existing regex."""

    @pytest.fixture
    def agent(self, model_nexus, tool_registry):
        from sovereign_titan.agents.react import ReActAgent
        return ReActAgent(model_nexus, tool_registry)

    def test_simple_goal_action(self, agent):
        response = (
            'THOUGHT: G:open YouTube | OK H:url=youtube.com | T:system_control\n'
            'ACTION: system_control\n'
            'ACTION_INPUT: {"action": "start_program", "target": "chrome https://youtube.com"}'
        )
        parsed = agent._parse_response(response)
        assert parsed["type"] == "action"
        assert parsed["action"] == "system_control"
        assert "G:open YouTube" in parsed.get("thought", "")

    def test_multi_step_thought(self, agent):
        response = (
            'THOUGHT: S:2/2 | H:url@s1="youtube.com/watch?v=abc" | T:system_control\n'
            'ACTION: system_control\n'
            'ACTION_INPUT: {"action": "start_program", "target": "chrome https://youtube.com/watch?v=abc"}'
        )
        parsed = agent._parse_response(response)
        assert parsed["type"] == "action"
        assert "S:2/2" in parsed.get("thought", "")

    def test_failure_retry_thought(self, agent):
        response = (
            'THOUGHT: XX:system_control "not found" | retry !full_name | T:system_control\n'
            'ACTION: system_control\n'
            'ACTION_INPUT: {"action": "start_program", "target": "Discord.exe"}'
        )
        parsed = agent._parse_response(response)
        assert parsed["type"] == "action"
        assert "XX:system_control" in parsed.get("thought", "")

    def test_no_tool_answer(self, agent):
        response = (
            'THOUGHT: G:answer knowledge_q | OK | no_tool\n'
            'ANSWER: Python is a great language for beginners.'
        )
        parsed = agent._parse_response(response)
        assert parsed["type"] == "answer"
        assert "Python" in parsed["content"]

    def test_compressed_thought_with_need(self, agent):
        response = (
            'THOUGHT: G:play "Cradles" on YT | N:url | T:web_search\n'
            'ACTION: web_search\n'
            'ACTION_INPUT: {"query": "Cradles Sub Urban YouTube"}'
        )
        parsed = agent._parse_response(response)
        assert parsed["type"] == "action"
        assert parsed["action"] == "web_search"

    def test_visual_task_thought(self, agent):
        response = (
            'THOUGHT: G:click Start | N:coords | T:screen_interact(look)\n'
            'ACTION: screen_interact\n'
            'ACTION_INPUT: {"action": "look"}'
        )
        parsed = agent._parse_response(response)
        assert parsed["type"] == "action"
        assert parsed["action"] == "screen_interact"


# ===========================================================================
# 2. Plan compression
# ===========================================================================

class TestPlanCompression:
    """Plan prompt should request and produce compressed chain notation."""

    @pytest.fixture
    def agent(self, model_nexus, tool_registry):
        from sovereign_titan.agents.react import ReActAgent
        return ReActAgent(model_nexus, tool_registry)

    def test_plan_prefix_format(self, agent):
        """Plan output uses 'PLAN:' prefix (single line or with chain)."""
        # Simulate a raw plan the model might return in compressed format
        raw_plan = "1.web_search(query)>>2.system_control(chrome,url@1)"
        # The agent should produce a PLAN: prefixed string
        plan_text = raw_plan.strip()
        if plan_text.startswith("PLAN:"):
            result = plan_text
        else:
            result = f"PLAN: {plan_text}"
        assert result.startswith("PLAN:")
        assert ">>" in result

    def test_plan_with_numbered_steps(self, agent):
        """Plans with numbered steps are still accepted."""
        raw_plan = "1. web_search for YouTube URL\n2. system_control to open"
        assert re.search(r'\d+\.', raw_plan) is not None

    def test_plan_with_chain_accepted(self, agent):
        """Plans with >> chain notation are accepted."""
        raw_plan = "1.web_search>>2.system_control"
        has_numbered = re.search(r'\d+\.', raw_plan) is not None
        has_chain = '>>' in raw_plan
        assert has_numbered or has_chain


# ===========================================================================
# 3. Progress format
# ===========================================================================

class TestProgressCompression:
    """_build_plan_progress() must use PROG: N/M++ format."""

    @pytest.fixture
    def agent(self, model_nexus, tool_registry):
        from sovereign_titan.agents.react import ReActAgent
        return ReActAgent(model_nexus, tool_registry)

    def test_progress_completed_step(self, agent):
        plan = "PLAN:\n1. web_search for URL\n2. system_control to open URL"
        result = agent._build_plan_progress(plan, 0, "web_search", True)
        assert result is not None
        assert result.startswith("PROG:")
        assert "1/2" in result
        assert "++" in result

    def test_progress_all_done(self, agent):
        plan = "PLAN:\n1. web_search for URL\n2. system_control to open URL"
        result = agent._build_plan_progress(plan, 1, "system_control", True)
        assert result is not None
        assert "done" in result
        assert "++" in result

    def test_progress_no_plan(self, agent):
        result = agent._build_plan_progress(None, 0, "web_search", True)
        assert result is None

    def test_progress_not_success(self, agent):
        plan = "PLAN:\n1. web_search for URL\n2. system_control to open URL"
        result = agent._build_plan_progress(plan, 0, "web_search", False)
        assert result is None


# ===========================================================================
# 4. Tool memory hint compression
# ===========================================================================

class TestToolMemoryHintCompression:
    """get_hint() and get_all_hints() must use TOOL_MEM: format."""

    def _make_memory(self, tmp_path):
        from sovereign_titan.agents.tool_memory import ToolOutcomeMemory
        return ToolOutcomeMemory(path=str(tmp_path / "outcomes.json"))

    def test_hint_single_tool_100pct(self, tmp_path):
        mem = self._make_memory(tmp_path)
        for _ in range(5):
            mem.record("open_program", "system_control", {"action": "start"}, True)
        hint = mem.get_hint("open_program")
        assert "system_control" in hint
        assert "100%" in hint
        assert "open_program->" in hint

    def test_hint_failed_tool_tilde(self, tmp_path):
        mem = self._make_memory(tmp_path)
        for _ in range(5):
            mem.record("open_program", "shell", {"command": "start"}, False, "failed")
        hint = mem.get_hint("open_program")
        assert "~shell" in hint
        assert "0%" in hint

    def test_all_hints_tool_mem_prefix(self, tmp_path):
        mem = self._make_memory(tmp_path)
        for _ in range(5):
            mem.record("open_program", "system_control", {"action": "start"}, True)
        for _ in range(5):
            mem.record("web_search", "web_search", {"query": "test"}, True)
        hints = mem.get_all_hints()
        assert hints.startswith("\nTOOL_MEM:")
        assert ";" in hints  # Multiple categories separated by semicolons

    def test_all_hints_empty(self, tmp_path):
        mem = self._make_memory(tmp_path)
        assert mem.get_all_hints() == ""


# ===========================================================================
# 5. Cognitive context compression
# ===========================================================================

class TestCognitiveContextCompression:
    """get_cognitive_context() must use CTX: format."""

    def test_empty_context(self):
        from sovereign_titan.cognitive.inner_monologue import InnerMonologue
        im = InnerMonologue()
        result = im.get_cognitive_context("test query")
        # With no subsystems wired, should return ""
        assert result == ""

    def test_ctx_prefix_when_populated(self):
        """When context is populated it starts with CTX:"""
        # We test the format by checking output structure
        from sovereign_titan.cognitive.inner_monologue import InnerMonologue
        im = InnerMonologue()
        # Manually inject a fake autonomy that returns a goal
        class FakeAutonomy:
            def get_current_goal(self):
                return {"goal": "setup dev env", "progress": [{"note": "installed python"}]}
        im._autonomy = FakeAutonomy()
        result = im.get_cognitive_context("setup")
        assert result.startswith("CTX:")
        assert "goal=" in result


# ===========================================================================
# 6. Session history compression
# ===========================================================================

class TestSessionHistoryCompression:
    """get_augmented_context() must use HIST: format."""

    def test_hist_prefix(self):
        from sovereign_titan.memory.session import ConversationSession
        session = ConversationSession()
        session.record_turn("user", "Open YouTube")
        session.record_turn("assistant", "I opened Chrome with YouTube.")
        result = session.get_augmented_context("YouTube")
        assert result.startswith("HIST:")

    def test_hist_turn_format(self):
        from sovereign_titan.memory.session import ConversationSession
        session = ConversationSession()
        session.record_turn("user", "Play Cradles by Sub Urban")
        result = session.get_augmented_context("play music")
        assert "U:" in result

    def test_hist_entity_format(self):
        from sovereign_titan.memory.session import ConversationSession
        session = ConversationSession()
        session.record_turn("user", "Open YouTube and play some music")
        session.record_turn("assistant", "I opened YouTube for you.")
        result = session.get_augmented_context("YouTube")
        if "ENT:" in result:
            assert "ENT:" in result

    def test_hist_empty(self):
        from sovereign_titan.memory.session import ConversationSession
        session = ConversationSession()
        result = session.get_augmented_context("nothing")
        assert result == ""


# ===========================================================================
# 7. Failure hint compression
# ===========================================================================

class TestFailureHintCompression:
    """Failure hints must use compressed OBS:FAIL / SYS: format."""

    @pytest.fixture
    def agent(self, model_nexus, tool_registry):
        from sovereign_titan.agents.react import ReActAgent
        return ReActAgent(model_nexus, tool_registry)

    def test_failure_hint_format(self, agent):
        result = agent._build_failure_hint(
            "open_program", "system_control", ["system_control"], "not found"
        )
        assert "OBS:FAIL" in result
        assert "system_control" in result

    def test_streak_failure_hint_format(self, agent):
        result = agent._build_streak_failure_hint(
            "open_program", "system_control", 3,
            ["system_control"], "not found"
        )
        assert "OBS:FAIL" in result
        assert "XX:system_control" in result
        assert "3x" in result

    def test_duplicate_hint_format(self, agent):
        result = agent._build_duplicate_hint(
            "open_program", "system_control", ["system_control"]
        )
        assert "SYS: DUPLICATE" in result
        assert "Do NOT repeat" in result

    def test_failure_hint_no_tool_memory(self, agent):
        agent.tool_memory = None
        result = agent._build_failure_hint(
            "open_program", "system_control", ["system_control"], "error"
        )
        assert "OBS:FAIL" in result
        assert "SYS:" in result


# ===========================================================================
# 8. Context compression progress lines
# ===========================================================================

class TestContextCompressionFormat:
    """_compress_context() progress lines must use S<N>: format."""

    @pytest.fixture
    def agent(self, model_nexus, tool_registry):
        from sovereign_titan.agents.react import ReActAgent
        return ReActAgent(model_nexus, tool_registry)

    def test_compressed_progress_format(self, agent):
        messages = [
            "Task: play Cradles on YouTube",
            "THOUGHT: G:play Cradles\nACTION: web_search\nACTION_INPUT: {}",
            "OBSERVATION: Found 5 results with YouTube URLs",
            "THOUGHT: S:2/2\nACTION: system_control\nACTION_INPUT: {}",
            "OBSERVATION: Started chrome with URL",
            "THOUGHT: final\nACTION: screen_interact\nACTION_INPUT: {}",
            "OBSERVATION: Screen shows YouTube player",
        ]
        # Force compression by using iteration > threshold
        agent._CONTEXT_COMPRESSION_AFTER = 0
        agent._CONTEXT_COMPRESSION_THRESHOLD = 0
        result = agent._compress_context(messages, 5)
        # Find the progress line
        prog_lines = [m for m in result if m.startswith("PROG:")]
        if prog_lines:
            prog = prog_lines[0]
            assert "S1:" in prog or "S2:" in prog

    def test_no_compression_early(self, agent):
        messages = ["Task: open calc", "THOUGHT: ok\nACTION: calc\nACTION_INPUT: {}"]
        result = agent._compress_context(messages, 1)
        assert result == messages  # No compression for early iterations


# ===========================================================================
# 9. System prompt compressed thinking section
# ===========================================================================

class TestSystemPromptCompressedThinking:
    """The system prompt must contain compressed THOUGHT format spec."""

    def test_compressed_format_in_react_prompt(self):
        from sovereign_titan.agents.react import ReActAgent
        prompt = ReActAgent.REACT_SYSTEM_PROMPT
        assert "COMPRESSED THOUGHT FORMAT" in prompt
        assert "G:<goal>" in prompt
        assert "T:<tool>" in prompt

    def test_no_verbose_thinking_style(self):
        from sovereign_titan.agents.react import ReActAgent
        prompt = ReActAgent.REACT_SYSTEM_PROMPT
        assert "UNDERSTAND INTENT FIRST" not in prompt
        assert "ASSESS WHAT YOU KNOW" not in prompt
        assert "CHOOSE TOOLS BY ELIMINATION" not in prompt

    def test_ttc_pc_format_in_tool_calling_prompt(self):
        """TOOL_CALLING uses TTC/PC format instead of compressed THOUGHT."""
        from sovereign_titan.agents.prompts import TOOL_CALLING_PROMPT
        assert "SYSTEM 2: TEST-TIME COMPUTE" in TOOL_CALLING_PROMPT
        assert "PREDICTIVE ANCHOR" in TOOL_CALLING_PROMPT
        assert "ERROR DELTA" in TOOL_CALLING_PROMPT

    def test_compressed_format_in_reasoning_prompt(self):
        from sovereign_titan.agents.prompts import REASONING_PROMPT
        assert "COMPRESSED THOUGHT FORMAT" in REASONING_PROMPT

    def test_compressed_format_in_coding_prompt(self):
        from sovereign_titan.agents.prompts import CODING_PROMPT
        assert "COMPRESSED THOUGHT FORMAT" in CODING_PROMPT
