"""Tests for the 7 conversational layer upgrades.

Covers:
- Improvement 1: OS HUD Context Header
- Improvement 2: Translator Prompting Paradigm
- Improvement 3: Clarification-Forcing Prompts
- Improvement 4: Verbosity Toggles
- Improvement 5: Async Notification Prompts
- Improvement 6: Dynamic Prompt Registry
- Improvement 7: Micro-Agent Context Distiller
"""
from __future__ import annotations

import os
import re
from pathlib import Path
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
# Improvement 4 — Verbosity Toggles
# =====================================================================

class TestVerbosityToggles:
    def test_terminal_mode_returns_rules(self, react_agent):
        """Terminal mode should return concise instruction text."""
        react_agent._verbosity_override = "terminal"
        rules = react_agent._build_verbosity_rules()
        assert "Max 2 sentences" in rules
        assert "bullet points" in rules.lower()

    def test_assistant_mode_returns_response_style(self, react_agent):
        """Assistant mode returns concise response style rules."""
        react_agent._verbosity_override = "assistant"
        rules = react_agent._build_verbosity_rules()
        assert "RESPONSE STYLE" in rules
        assert "concise" in rules.lower()

    def test_debug_mode_returns_rules(self, react_agent):
        """Debug mode should mention deterministic path info."""
        react_agent._verbosity_override = "debug"
        rules = react_agent._build_verbosity_rules()
        assert "deterministic path" in rules.lower()

    def test_default_setting_is_assistant(self, react_agent):
        """When no override is set, falls back to settings.TITAN_VERBOSITY_MODE."""
        react_agent._verbosity_override = None
        with patch("sovereign_titan.settings.TITAN_VERBOSITY_MODE", "assistant"):
            rules = react_agent._build_verbosity_rules()
            assert "RESPONSE STYLE" in rules

    def test_verbosity_injected_into_system_prompt(self, react_agent):
        """Terminal mode rules should appear in the built system prompt."""
        react_agent._verbosity_override = "terminal"
        static, dynamic = react_agent._build_system_prompt(query="hello")
        prompt = static + "\n" + dynamic
        assert "VERBOSITY MODE" in prompt

    def test_setting_exists(self):
        """TITAN_VERBOSITY_MODE setting should exist."""
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_VERBOSITY_MODE")
        assert settings.TITAN_VERBOSITY_MODE in ("terminal", "assistant", "debug")


# =====================================================================
# Improvement 2 — Translator Prompting Paradigm
# =====================================================================

class TestTranslatorPrompting:
    def test_react_prompt_has_communication_rules(self, react_agent):
        """The REACT_SYSTEM_PROMPT should contain COMMUNICATION RULES."""
        assert "COMMUNICATION RULES" in react_agent.REACT_SYSTEM_PROMPT

    def test_react_prompt_has_translator_language(self, react_agent):
        """Should contain 'I instructed the system' language."""
        assert "I instructed the system" in react_agent.REACT_SYSTEM_PROMPT

    def test_tool_calling_prompt_has_communication_rules(self):
        """TOOL_CALLING_PROMPT should contain COMMUNICATION RULES."""
        from sovereign_titan.agents.prompts import TOOL_CALLING_PROMPT
        assert "COMMUNICATION RULES" in TOOL_CALLING_PROMPT

    def test_reasoning_prompt_has_communication_rules(self):
        """REASONING_PROMPT should contain COMMUNICATION RULES."""
        from sovereign_titan.agents.prompts import REASONING_PROMPT
        assert "COMMUNICATION RULES" in REASONING_PROMPT

    def test_coding_prompt_has_communication_rules(self):
        """CODING_PROMPT should contain COMMUNICATION RULES."""
        from sovereign_titan.agents.prompts import CODING_PROMPT
        assert "COMMUNICATION RULES" in CODING_PROMPT

    def test_all_prompts_mention_json_translation(self):
        """All prompts should mention translating JSON to natural language."""
        from sovereign_titan.agents.prompts import (
            TOOL_CALLING_PROMPT, REASONING_PROMPT, CODING_PROMPT,
        )
        for prompt in [TOOL_CALLING_PROMPT, REASONING_PROMPT, CODING_PROMPT]:
            assert "raw JSON" in prompt


# =====================================================================
# Improvement 1 — OS HUD Context Header
# =====================================================================

class TestHUDContextHeader:
    def test_hud_format_with_mock_psutil(self, react_agent):
        """HUD should produce [SYSTEM CONTEXT: ...] format."""
        mock_cpu = MagicMock(return_value=42.5)
        mock_mem = MagicMock()
        mock_mem.percent = 67.3

        with patch.dict("sys.modules", {"psutil": MagicMock()}):
            import sys
            sys.modules["psutil"].cpu_percent = mock_cpu
            sys.modules["psutil"].virtual_memory = MagicMock(return_value=mock_mem)

            hud = react_agent._build_hud_header()
            assert hud.startswith("[SYSTEM CONTEXT:")
            assert hud.endswith("]")
            assert "CPU:" in hud
            assert "RAM:" in hud

    def test_hud_includes_last_error_none(self, react_agent):
        """HUD should show Last Error: None when no errors."""
        react_agent._last_error = None
        hud = react_agent._build_hud_header()
        assert "Last Error: None" in hud

    def test_hud_includes_last_error_value(self, react_agent):
        """HUD should show the actual error when one is recorded."""
        react_agent._last_error = "Connection refused"
        hud = react_agent._build_hud_header()
        assert "Connection refused" in hud

    def test_hud_graceful_without_psutil(self, react_agent):
        """HUD should still work without psutil (just no CPU/RAM)."""
        with patch.dict("sys.modules", {"psutil": None}):
            # Force ImportError for psutil
            hud = react_agent._build_hud_header()
            # Should still have time and last error
            assert "Last Error:" in hud


# =====================================================================
# Improvement 5 — Async Notification Prompts
# =====================================================================

class TestAsyncNotifications:
    @pytest.fixture
    def server(self):
        """Minimal TitanAPIServer mock setup."""
        from sovereign_titan.api.server import TitanAPIServer

        titan = MagicMock()
        titan.cognitive_core = None
        titan.security = None
        titan.vector_store = None
        titan.tool_registry = None
        titan.react_agent = None
        titan.rag_pipeline = None
        titan.conversation_memory = None
        titan.inner_monologue = None
        titan.bg_manager = None
        titan.model_fleet = None

        # Prevent FastAPI app creation during test
        with patch("sovereign_titan.api.server.FASTAPI_AVAILABLE", False):
            srv = TitanAPIServer(titan)
        return srv

    def test_notification_queue_exists(self, server):
        """Server should have a notification queue."""
        assert hasattr(server, "_notification_queue")
        assert isinstance(server._notification_queue, list)

    def test_on_task_complete_populates_queue(self, server):
        """Completion callback should add to notification queue."""
        server._ws_clients = []  # No WebSocket clients
        server._on_task_complete("test_task", "success result")
        assert len(server._notification_queue) == 1
        assert "test_task" in server._notification_queue[0]

    def test_drain_clears_queue(self, server):
        """Drain should return notes and clear the queue."""
        server._notification_queue = ["Note 1", "Note 2"]
        drained = server._drain_notifications()
        assert "Note 1" in drained
        assert "Note 2" in drained
        assert len(server._notification_queue) == 0

    def test_drain_empty_returns_empty(self, server):
        """Drain on empty queue returns empty string."""
        server._notification_queue = []
        assert server._drain_notifications() == ""


# =====================================================================
# Improvement 3 — Clarification-Forcing Prompts
# =====================================================================

class TestClarificationForcing:
    def test_bare_verb_open(self, react_agent):
        """'open' alone should trigger clarification."""
        result = react_agent._needs_clarification("open")
        assert result is not None
        assert "open" in result.lower()

    def test_bare_verb_search(self, react_agent):
        """'search' alone should trigger clarification."""
        result = react_agent._needs_clarification("search")
        assert result is not None
        assert "search" in result.lower()

    def test_bare_verb_play(self, react_agent):
        """'play' alone should trigger clarification."""
        result = react_agent._needs_clarification("play")
        assert result is not None

    def test_normal_task_returns_none(self, react_agent):
        """A normal task with clear intent should return None."""
        assert react_agent._needs_clarification("open YouTube") is None

    def test_pronoun_reference_caught(self, react_agent):
        """'do it' should trigger clarification."""
        result = react_agent._needs_clarification("do it")
        assert result is not None
        assert "it" in result.lower()

    def test_ambiguous_that(self, react_agent):
        """'open that' should trigger clarification."""
        result = react_agent._needs_clarification("open that")
        assert result is not None

    def test_full_command_passes(self, react_agent):
        """'open Discord' should not need clarification."""
        assert react_agent._needs_clarification("open Discord") is None

    def test_search_with_query_passes(self, react_agent):
        """'search for Python tutorials' should not need clarification."""
        assert react_agent._needs_clarification("search for Python tutorials") is None

    def test_clarification_in_run_result(self, react_agent):
        """run() should return clarification flag for bare verbs."""
        result = react_agent.run("open")
        assert result.get("clarification") is True
        assert "open" in result["answer"].lower()


# =====================================================================
# Improvement 6 — Dynamic Prompt Registry
# =====================================================================

class TestPromptRegistry:
    @pytest.fixture
    def registry(self, tmp_path):
        """PromptRegistry backed by a temp directory."""
        from sovereign_titan.prompts.registry import PromptRegistry

        # Write a test prompt file
        (tmp_path / "coding.md").write_text("Test coding rules here.", encoding="utf-8")
        (tmp_path / "general.md").write_text("Test general rules.", encoding="utf-8")

        return PromptRegistry(library_dir=tmp_path)

    def test_loads_existing_file(self, registry):
        """Should load content from a matching category file."""
        content = registry.get_prompt("code")
        assert "Test coding rules" in content

    def test_cache_works(self, registry):
        """Second call should return cached content."""
        content1 = registry.get_prompt("code")
        content2 = registry.get_prompt("code")
        assert content1 == content2
        assert content1 is content2  # Same object (cached)

    def test_missing_file_returns_empty(self, registry):
        """Unknown category with no file returns empty string."""
        content = registry.get_prompt("nonexistent_category_xyz")
        # Should fall through to general.md
        assert content == "Test general rules."

    def test_reload_clears_cache(self, registry):
        """reload() should clear cache and return count."""
        registry.get_prompt("code")
        assert "code" in registry._cache
        count = registry.reload()
        assert count >= 1

    def test_real_prompt_library(self):
        """The actual prompt_library/ directory should have 17 .md files."""
        from sovereign_titan.prompts.registry import _DEFAULT_LIBRARY_DIR
        if _DEFAULT_LIBRARY_DIR.is_dir():
            md_files = list(_DEFAULT_LIBRARY_DIR.glob("*.md"))
            assert len(md_files) == 17, f"Expected 17 .md files, found {len(md_files)}: {[f.name for f in md_files]}"

    def test_classifier_extended_categories(self):
        """TaskClassifier should have the new category patterns."""
        from sovereign_titan.routing.classifier import TaskClassifier
        patterns = TaskClassifier.TASK_PATTERNS
        assert "medical" in patterns
        assert "legal" in patterns
        assert "professional_doc" in patterns
        assert "email" in patterns
        assert "research" in patterns
        assert "education" in patterns
        assert "technical_writing" in patterns


# =====================================================================
# Improvement 7 — Micro-Agent Context Distiller
# =====================================================================

class TestObservationDistiller:
    def test_below_threshold_passthrough(self):
        """Short observations should pass through unchanged."""
        from sovereign_titan.agents.distiller import ObservationDistiller

        distiller = ObservationDistiller(model=None)
        short_text = "Result: 42"
        result = distiller.distill(short_text, tool_name="calculator", task="compute")
        assert result == short_text

    def test_above_threshold_calls_model(self):
        """Long observations should invoke the model."""
        from sovereign_titan.agents.distiller import ObservationDistiller

        mock_model = MagicMock()
        mock_model.generate.return_value = "Extracted: key findings here."

        distiller = ObservationDistiller(model=mock_model)
        long_text = "x" * 5000
        result = distiller.distill(long_text, tool_name="web_search", task="find info")

        assert result == "Extracted: key findings here."
        mock_model.generate.assert_called_once()

    def test_fallback_on_model_failure(self):
        """Should return None when model raises an exception."""
        from sovereign_titan.agents.distiller import ObservationDistiller

        mock_model = MagicMock()
        mock_model.generate.side_effect = RuntimeError("Model unavailable")

        distiller = ObservationDistiller(model=mock_model)
        long_text = "x" * 5000
        result = distiller.distill(long_text, tool_name="shell", task="list files")

        assert result is None

    def test_no_model_returns_none(self):
        """Without a model, long observations should return None."""
        from sovereign_titan.agents.distiller import ObservationDistiller

        distiller = ObservationDistiller(model=None)
        long_text = "x" * 5000
        result = distiller.distill(long_text)

        assert result is None

    def test_truncate_observation_tries_distiller(self, react_agent):
        """_truncate_observation should try the distiller for long text."""
        mock_distiller = MagicMock()
        mock_distiller.distill.return_value = "Distilled result."
        react_agent.distiller = mock_distiller

        long_text = "x" * 5000
        result = react_agent._truncate_observation(long_text, tool_name="shell", task="test")
        assert result == "Distilled result."
        mock_distiller.distill.assert_called_once()

    def test_truncate_observation_falls_back(self, react_agent):
        """_truncate_observation should fall back to truncation on distiller failure."""
        mock_distiller = MagicMock()
        mock_distiller.distill.side_effect = RuntimeError("fail")
        react_agent.distiller = mock_distiller

        long_text = "x" * 5000
        result = react_agent._truncate_observation(long_text, tool_name="shell", task="test")
        assert "truncated" in result.lower()
