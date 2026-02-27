"""Tests for tool timeouts, per-tool failure budget, and external AI tool."""
from __future__ import annotations

import time
import pytest

from sovereign_titan.tools.base import BaseTool, ToolResult


# ── Timeout tests ────────────────────────────────────────────────────────


class TestToolTimeouts:
    """Tool execution timeout enforcement."""

    def test_get_timeout_default(self):
        """get_timeout returns DEFAULT_TOOL_TIMEOUT for unknown tools."""
        from sovereign_titan.tools.preflight import get_timeout, DEFAULT_TOOL_TIMEOUT
        assert get_timeout("nonexistent_tool") == DEFAULT_TOOL_TIMEOUT

    def test_get_timeout_configured(self):
        """get_timeout returns the configured value for a known tool."""
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("external_ai") == 120
        assert get_timeout("shell") == 60
        assert get_timeout("screen_interact") == 10

    def test_slow_tool_times_out(self):
        """A tool that sleeps longer than its timeout returns a timeout error."""

        class SlowTool(BaseTool):
            name = "screen_interact"  # timeout = 10s, but we'll patch lower
            description = "slow"

            def execute(self, **kwargs):
                time.sleep(5)
                return ToolResult(True, "done")

        tool = SlowTool()
        # Patch get_timeout to return 1s for this test
        import sovereign_titan.tools.preflight as pf
        original = pf.RESOURCE_BOUNDS.get("screen_interact", {}).get("timeout")
        pf.RESOURCE_BOUNDS["screen_interact"]["timeout"] = 1
        try:
            result = tool()
            assert not result.success
            assert "timed out" in result.error
        finally:
            pf.RESOURCE_BOUNDS["screen_interact"]["timeout"] = original

    def test_fast_tool_succeeds(self):
        """A tool that finishes quickly is not affected by timeout."""

        class FastTool(BaseTool):
            name = "calculator"
            description = "fast"

            def execute(self, **kwargs):
                return ToolResult(True, "42")

        tool = FastTool()
        result = tool()
        assert result.success
        assert result.output == "42"


# ── Per-tool failure budget tests ────────────────────────────────────────


class TestFailureBudget:
    """Per-tool failure budget on ReActAgent."""

    def test_max_tool_failures_exists(self):
        """MAX_TOOL_FAILURES is defined as a class constant."""
        from sovereign_titan.agents.react import ReActAgent
        assert hasattr(ReActAgent, "MAX_TOOL_FAILURES")
        assert isinstance(ReActAgent.MAX_TOOL_FAILURES, int)
        assert ReActAgent.MAX_TOOL_FAILURES >= 1

    def test_max_tool_failures_value(self):
        """MAX_TOOL_FAILURES is 2."""
        from sovereign_titan.agents.react import ReActAgent
        assert ReActAgent.MAX_TOOL_FAILURES == 2


# ── External AI tool tests ───────────────────────────────────────────────


class TestExternalAI:
    """ExternalAITool registration, schema, and error handling."""

    def test_registered_in_registry(self):
        """external_ai is in the default tool registry."""
        from sovereign_titan.tools.registry import ToolRegistry
        reg = ToolRegistry()
        assert "external_ai" in reg.list_tools()

    def test_missing_key_error(self):
        """Calling with no API key configured gives a clear error."""
        from sovereign_titan.tools.external_ai import ExternalAITool
        import sovereign_titan.settings as s

        # Ensure key is None
        original = s.TITAN_GEMINI_API_KEY
        s.TITAN_GEMINI_API_KEY = None
        try:
            tool = ExternalAITool()
            result = tool.execute(provider="gemini", prompt="hello")
            assert not result.success
            assert "TITAN_GEMINI_API_KEY" in result.error
        finally:
            s.TITAN_GEMINI_API_KEY = original

    def test_unknown_provider_error(self):
        """Unknown provider gives a clear error."""
        from sovereign_titan.tools.external_ai import ExternalAITool
        tool = ExternalAITool()
        result = tool.execute(provider="deepseek", prompt="hello")
        assert not result.success
        assert "Unknown provider" in result.error

    def test_schema_in_tool_schemas(self):
        """ExternalAIParams is in TOOL_SCHEMAS."""
        from sovereign_titan.tools.schemas import TOOL_SCHEMAS
        assert "external_ai" in TOOL_SCHEMAS

    def test_schema_validation_passes(self):
        """Valid params pass schema validation."""
        from sovereign_titan.tools.schemas import validate_tool_params
        result = validate_tool_params("external_ai", {
            "provider": "gemini",
            "prompt": "hello world",
        })
        assert result["provider"] == "gemini"
        assert result["prompt"] == "hello world"

    def test_schema_rejects_bad_provider(self):
        """Invalid provider value is rejected by schema."""
        from sovereign_titan.tools.schemas import validate_tool_params
        with pytest.raises(Exception):
            validate_tool_params("external_ai", {
                "provider": "deepseek",
                "prompt": "hello",
            })


# ── External AI resource bounds ──────────────────────────────────────────


class TestExternalAIBounds:
    """Resource bounds configured for external_ai."""

    def test_external_ai_timeout(self):
        """external_ai has a 120s timeout."""
        from sovereign_titan.tools.preflight import get_timeout
        assert get_timeout("external_ai") == 120

    def test_external_ai_max_output(self):
        """external_ai has max_output_chars configured."""
        from sovereign_titan.tools.preflight import get_max_output
        assert get_max_output("external_ai") == 50000


# ── Math regex expansion tests ─────────────────────────────────────────


class TestMathRegex:
    """Expanded _MATH_RE catches natural language math."""

    def test_square_root(self):
        from sovereign_titan.agents.execution_paths import _MATH_RE
        assert _MATH_RE.search("what is the square root of 144")

    def test_factorial(self):
        from sovereign_titan.agents.execution_paths import _MATH_RE
        assert _MATH_RE.search("compute the factorial of 10")

    def test_natural_language_arithmetic(self):
        from sovereign_titan.agents.execution_paths import _MATH_RE
        assert _MATH_RE.search("5 plus 3")
        assert _MATH_RE.search("10 times 7")
        assert _MATH_RE.search("100 minus 42")

    def test_multiply_verb(self):
        from sovereign_titan.agents.execution_paths import _MATH_RE
        assert _MATH_RE.search("multiply 5 by 3")

    def test_original_still_works(self):
        from sovereign_titan.agents.execution_paths import _MATH_RE
        assert _MATH_RE.search("1547 * 382")
        assert _MATH_RE.search("calculate 2+2")
        assert _MATH_RE.search("sqrt(16)")

    def test_non_math_no_match(self):
        from sovereign_titan.agents.execution_paths import _MATH_RE
        assert not _MATH_RE.search("what is quantum computing")
        assert not _MATH_RE.search("who is the president")


# ── Search-only exclusion tests ────────────────────────────────────────


class TestSearchOnlyExclusion:
    """_SEARCH_ONLY_EXCLUSION_RE blocks tool-specific queries."""

    def test_clipboard_excluded(self):
        from sovereign_titan.agents.execution_paths import _SEARCH_ONLY_EXCLUSION_RE
        assert _SEARCH_ONLY_EXCLUSION_RE.search("what is on my clipboard")

    def test_volume_excluded(self):
        from sovereign_titan.agents.execution_paths import _SEARCH_ONLY_EXCLUSION_RE
        assert _SEARCH_ONLY_EXCLUSION_RE.search("how to mute the volume")

    def test_calculator_excluded(self):
        from sovereign_titan.agents.execution_paths import _SEARCH_ONLY_EXCLUSION_RE
        assert _SEARCH_ONLY_EXCLUSION_RE.search("calculate 15 factorial")

    def test_external_ai_excluded(self):
        from sovereign_titan.agents.execution_paths import _SEARCH_ONLY_EXCLUSION_RE
        assert _SEARCH_ONLY_EXCLUSION_RE.search("ask gemini about quantum physics")

    def test_app_launch_excluded(self):
        from sovereign_titan.agents.execution_paths import _SEARCH_ONLY_EXCLUSION_RE
        assert _SEARCH_ONLY_EXCLUSION_RE.search("open notepad")

    def test_normal_search_not_excluded(self):
        from sovereign_titan.agents.execution_paths import _SEARCH_ONLY_EXCLUSION_RE
        assert not _SEARCH_ONLY_EXCLUSION_RE.search("what is quantum computing")
        assert not _SEARCH_ONLY_EXCLUSION_RE.search("who is the president of France")


# ── YouTube URL scoring tests ──────────────────────────────────────────


class TestYouTubeURLScoring:
    """extract_best_url() penalizes channel/playlist URLs."""

    def test_video_preferred_over_channel(self):
        from sovereign_titan.agents.execution_paths import extract_best_url
        text = (
            "Results:\n"
            "1. Kelly Clarkson Channel https://www.youtube.com/channel/UCoRUmyNL8KEYftmxRA2n3SQ\n"
            "2. Since U Been Gone https://www.youtube.com/watch?v=R7UrFYvl5TE\n"
        )
        best = extract_best_url(text, "kelly clarkson")
        assert "watch?v=" in best

    def test_video_preferred_over_at_handle(self):
        from sovereign_titan.agents.execution_paths import extract_best_url
        text = (
            "1. @someartist https://www.youtube.com/@someartist\n"
            "2. Song https://www.youtube.com/watch?v=abc123\n"
        )
        best = extract_best_url(text, "some artist")
        assert "watch?v=" in best

    def test_video_preferred_over_playlist(self):
        from sovereign_titan.agents.execution_paths import extract_best_url
        text = (
            "1. Playlist https://www.youtube.com/playlist?list=PLrAXtmErZgOeiKm4sgNOknGvNjby9efdf\n"
            "2. Song https://www.youtube.com/watch?v=xyz789\n"
        )
        best = extract_best_url(text, "song name")
        assert "watch?v=" in best


# ── Classifier external_ai tests ──────────────────────────────────────


class TestClassifierExternalAI:
    """TaskClassifier routes external AI queries correctly."""

    def test_ask_gemini(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        assert TaskClassifier.classify("ask gemini what is 2+2") == "external_ai"

    def test_use_claude(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        assert TaskClassifier.classify("use claude to write a poem") == "external_ai"

    def test_query_chatgpt(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        assert TaskClassifier.classify("query chatgpt about quantum physics") == "external_ai"

    def test_generate_image_dalle(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        assert TaskClassifier.classify("generate image with dall-e of a sunset") == "external_ai"

    def test_normal_query_not_external(self):
        from sovereign_titan.routing.classifier import TaskClassifier
        result = TaskClassifier.classify("what is the weather today")
        assert result != "external_ai"


# ── External AI fast-path regex tests ──────────────────────────────────


class TestExternalAIFastPath:
    """ReActAgent._EXTERNAL_AI_RE matches delegation requests."""

    def test_ask_gemini_match(self):
        from sovereign_titan.agents.react import ReActAgent
        m = ReActAgent._EXTERNAL_AI_RE.search("ask gemini what is quantum computing")
        assert m is not None
        assert m.group("provider") == "gemini"
        assert "quantum computing" in m.group("prompt")

    def test_use_claude_match(self):
        from sovereign_titan.agents.react import ReActAgent
        m = ReActAgent._EXTERNAL_AI_RE.search("use claude to write a haiku")
        assert m is not None
        assert m.group("provider") == "claude"

    def test_call_chatgpt_match(self):
        from sovereign_titan.agents.react import ReActAgent
        m = ReActAgent._EXTERNAL_AI_RE.search("call chatgpt about AI safety")
        assert m is not None
        assert m.group("provider") == "chatgpt"

    def test_no_match_normal_query(self):
        from sovereign_titan.agents.react import ReActAgent
        m = ReActAgent._EXTERNAL_AI_RE.search("what is the weather today")
        assert m is None
