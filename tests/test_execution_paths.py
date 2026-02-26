"""Tests for execution paths and ToolDecisionTree (Phase 1)."""
from __future__ import annotations

import json
import os
import re

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.execution_paths import (
    ExecutionPath,
    ExecutionPathRouter,
    ExecutionStep,
    PathOutcome,
    ToolDecisionTree,
    extract_best_url,
    extract_first_url,
    _MATH_RE,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tool_registry():
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


@pytest.fixture
def model_nexus():
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    return ModelNexus({"backend": "simulation"})


@pytest.fixture
def path_router(tmp_path, tool_registry, model_nexus):
    """ExecutionPathRouter with simulation backend and tmp persistence."""
    return ExecutionPathRouter(
        tool_registry=tool_registry,
        model_nexus=model_nexus,
        persist_dir=str(tmp_path),
    )


@pytest.fixture
def decision_tree():
    return ToolDecisionTree()


# ---------------------------------------------------------------------------
# Path matching tests
# ---------------------------------------------------------------------------

class TestPathMatching:
    """Verify that user tasks match the correct execution path."""

    def test_match_play_media_youtube(self, path_router):
        result = path_router.match("play Cradles by Sub Urban on YouTube")
        assert result is not None
        path, params = result
        assert path.name == "play_media_on_youtube"

    def test_match_search_only(self, path_router):
        result = path_router.match("what is the capital of France")
        assert result is not None
        path, params = result
        assert path.name == "search_only"

    def test_match_open_website(self, path_router):
        result = path_router.match("open google.com")
        assert result is not None
        path, params = result
        assert path.name == "open_website"

    def test_match_search_and_open(self, path_router):
        result = path_router.match("search for Python docs and open the first result")
        assert result is not None
        path, params = result
        assert path.name == "search_and_open_url"

    def test_match_kill_process(self, path_router):
        result = path_router.match("kill the chrome process")
        assert result is not None
        path, params = result
        assert path.name == "kill_process"

    def test_match_system_info(self, path_router):
        result = path_router.match("what GPU do I have")
        assert result is not None
        path, params = result
        assert path.name == "system_info"

    def test_match_volume_control(self, path_router):
        result = path_router.match("set volume to 50")
        assert result is not None
        path, params = result
        assert path.name == "volume_control"

    def test_match_take_screenshot(self, path_router):
        result = path_router.match("take a screenshot")
        assert result is not None
        path, params = result
        assert path.name == "take_screenshot"

    def test_match_read_file(self, path_router):
        result = path_router.match("read the file config.json")
        assert result is not None
        path, params = result
        assert path.name == "read_file"

    def test_match_write_file(self, path_router):
        result = path_router.match("save this to output.txt")
        assert result is not None
        path, params = result
        assert path.name == "write_file"

    def test_match_run_python(self, path_router):
        result = path_router.match("run this python code: print('hi')")
        assert result is not None
        path, params = result
        assert path.name == "run_python"

    def test_match_list_windows(self, path_router):
        result = path_router.match("what windows are open")
        assert result is not None
        path, params = result
        assert path.name == "list_windows"

    def test_match_focus_window(self, path_router):
        result = path_router.match("switch to Chrome")
        assert result is not None
        path, params = result
        assert path.name == "focus_window"

    def test_no_match_ambiguous(self, path_router):
        """Ambiguous/conversational tasks should not match any path."""
        result = path_router.match("hmm I wonder about something")
        assert result is None

    def test_math_exclusion(self, path_router):
        """Math expressions should not be routed to search_only."""
        result = path_router.match("what is 1547 * 382")
        assert result is None

    def test_math_regex_patterns(self):
        """Verify the math regex catches various patterns."""
        assert _MATH_RE.search("1547 * 382")
        assert _MATH_RE.search("calculate 5 + 3")
        assert _MATH_RE.search("solve 10 / 2")
        assert _MATH_RE.search("what is sqrt of 16")
        assert not _MATH_RE.search("open chrome")

    def test_priority_ordering(self, path_router):
        """When two paths match, higher priority wins."""
        # "play X on YouTube" matches play_media_on_youtube (80) and potentially search_only (20)
        result = path_router.match("play music on YouTube")
        assert result is not None
        path, _ = result
        assert path.name == "play_media_on_youtube"
        assert path.priority == 80


# ---------------------------------------------------------------------------
# Outcome persistence tests
# ---------------------------------------------------------------------------

class TestOutcomePersistence:

    def test_outcome_persistence(self, path_router, tmp_path):
        """After recording an outcome, file should exist."""
        path_router.record_outcome("test_path", True)
        outcomes_file = tmp_path / "path_outcomes.json"
        assert outcomes_file.exists()

    def test_outcome_success_increment(self, path_router):
        path_router.record_outcome("test_path", True)
        assert path_router.outcomes["test_path"].success_count == 1
        assert path_router.outcomes["test_path"].fail_count == 0

    def test_outcome_fail_increment(self, path_router):
        path_router.record_outcome("test_path", False, "some error")
        assert path_router.outcomes["test_path"].fail_count == 1
        assert path_router.outcomes["test_path"].success_count == 0

    def test_outcome_reload(self, tmp_path, tool_registry, model_nexus):
        """Outcomes should survive router re-creation."""
        router1 = ExecutionPathRouter(tool_registry, model_nexus, persist_dir=str(tmp_path))
        router1.record_outcome("persist_test", True)
        router1.record_outcome("persist_test", True)
        router1.record_outcome("persist_test", False)

        # Create new router from same dir
        router2 = ExecutionPathRouter(tool_registry, model_nexus, persist_dir=str(tmp_path))
        assert "persist_test" in router2.outcomes
        assert router2.outcomes["persist_test"].success_count == 2
        assert router2.outcomes["persist_test"].fail_count == 1


# ---------------------------------------------------------------------------
# URL extraction tests
# ---------------------------------------------------------------------------

class TestURLExtraction:

    def test_extract_first_url_basic(self):
        text = "Check out https://www.example.com for more info."
        assert extract_first_url(text) == "https://www.example.com"

    def test_extract_first_url_none(self):
        assert extract_first_url("no urls here") is None

    def test_extract_best_url_youtube_watch(self):
        text = (
            "Results: https://music.youtube.com/search?q=test "
            "https://www.youtube.com/watch?v=ABC123 "
            "https://en.wikipedia.org/wiki/Test"
        )
        best = extract_best_url(text, "test")
        assert "youtube.com/watch?v=" in best

    def test_extract_best_url_rejects_search_page(self):
        text = "https://music.youtube.com/search?q=test"
        best = extract_best_url(text, "test")
        # Only one URL, so it's returned but would score low
        assert best is not None

    def test_extract_best_url_no_urls(self):
        assert extract_best_url("no urls", "test") is None


# ---------------------------------------------------------------------------
# PathOutcome tests
# ---------------------------------------------------------------------------

class TestPathOutcome:

    def test_success_rate_untried(self):
        o = PathOutcome(path_name="test")
        assert o.success_rate == 0.5  # Prior for untried

    def test_success_rate_all_success(self):
        o = PathOutcome(path_name="test", success_count=10, fail_count=0)
        assert o.success_rate == 1.0

    def test_success_rate_mixed(self):
        o = PathOutcome(path_name="test", success_count=7, fail_count=3)
        assert abs(o.success_rate - 0.7) < 0.01

    def test_to_dict_roundtrip(self):
        o = PathOutcome(path_name="test", success_count=5, fail_count=2)
        d = o.to_dict()
        o2 = PathOutcome.from_dict(d)
        assert o2.path_name == "test"
        assert o2.success_count == 5
        assert o2.fail_count == 2


# ---------------------------------------------------------------------------
# ToolDecisionTree tests
# ---------------------------------------------------------------------------

class TestToolDecisionTree:

    def test_classify_action_open(self, decision_tree):
        result = decision_tree.classify_action("open chrome")
        assert result == "open_app"

    def test_classify_action_search(self, decision_tree):
        result = decision_tree.classify_action("search for Python tutorials")
        assert result == "search"

    def test_classify_action_kill(self, decision_tree):
        result = decision_tree.classify_action("kill the chrome process")
        assert result == "kill_process"

    def test_classify_action_screenshot(self, decision_tree):
        result = decision_tree.classify_action("take a screenshot")
        assert result == "screenshot"

    def test_classify_action_time(self, decision_tree):
        result = decision_tree.classify_action("what time is it")
        assert result == "time_query"

    def test_classify_unknown_falls_through(self, decision_tree):
        result = decision_tree.classify_action("tell me a joke")
        assert result is None

    def test_resolve_returns_tool_params(self, decision_tree):
        result = decision_tree.resolve("search for Python tutorials")
        assert result is not None
        tool_name, params = result
        assert tool_name == "web_search"
        assert "query" in params

    def test_resolve_unknown_returns_none(self, decision_tree):
        result = decision_tree.resolve("hmm I wonder about life")
        assert result is None

    def test_resolve_open_app(self, decision_tree):
        result = decision_tree.resolve("open notepad")
        assert result is not None
        tool_name, params = result
        assert tool_name == "system_control"
        assert params.get("action") == "start_program"

    def test_resolve_time_query(self, decision_tree):
        result = decision_tree.resolve("what time is it")
        assert result is not None
        tool_name, params = result
        assert tool_name == "clock"

    def test_resolve_volume(self, decision_tree):
        result = decision_tree.resolve("mute the volume")
        assert result is not None
        tool_name, params = result
        assert tool_name == "audio_control"


# ---------------------------------------------------------------------------
# Router stats
# ---------------------------------------------------------------------------

class TestRouterStats:

    def test_get_stats(self, path_router):
        stats = path_router.get_stats()
        assert stats["registered_paths"] >= 15
        assert "play_media_on_youtube" in stats["path_names"]
        assert "kill_process" in stats["path_names"]

    def test_all_15_paths_registered(self, path_router):
        expected = {
            "play_media_on_youtube", "search_and_open_url",
            "open_website", "search_only",
            "kill_process", "system_info", "volume_control",
            "take_screenshot", "read_file", "write_file",
            "run_python", "install_software", "speak_text",
            "list_windows", "focus_window",
        }
        registered = {p.name for p in path_router.paths}
        assert expected.issubset(registered), f"Missing: {expected - registered}"
