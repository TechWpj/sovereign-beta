"""Tests for the convoerror.txt fix — media query sanitization.

The play_media_on_youtube execution path must append music-context keywords
to search queries so search engines auto-correct phonetic misspellings
(e.g. "ever bean by yebbs" → "Evergreen by Yebba").
"""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.execution_paths import (
    ExecutionPathRouter,
    _extract_play_media,
)


@pytest.fixture
def tool_registry():
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


@pytest.fixture
def path_router(tmp_path, tool_registry):
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    model = ModelNexus({"backend": "simulation"})
    return ExecutionPathRouter(
        tool_registry=tool_registry,
        model_nexus=model,
        persist_dir=str(tmp_path),
    )


class TestMediaQuerySanitizer:
    """Verify music-context keywords are appended to media search queries."""

    def test_query_contains_song_keyword(self):
        params = _extract_play_media("play ever bean by yebbs on youtube")
        assert "song" in params["query"].lower()

    def test_query_contains_official_keyword(self):
        params = _extract_play_media("play ever bean by yebbs on youtube")
        assert "official" in params["query"].lower()

    def test_query_contains_audio_keyword(self):
        params = _extract_play_media("play ever bean by yebbs on youtube")
        assert "audio" in params["query"].lower()

    def test_query_contains_youtube(self):
        params = _extract_play_media("play Cradles by Sub Urban on YouTube")
        # Query uses site:youtube.com operator to force YouTube results
        assert "youtube" in params["query"].lower()

    def test_media_name_preserved(self):
        params = _extract_play_media("play Cradles by Sub Urban on YouTube")
        assert "Cradles by Sub Urban" in params["media_name"]

    def test_misspelled_query_has_context(self):
        """The misspelled 'ever bean by yebbs' should be surrounded by
        music-context words that help search engines auto-correct."""
        params = _extract_play_media("play ever bean by yebbs on youtube")
        query = params["query"].lower()
        # Must have at least 2 of: song, official, audio, music, video
        music_words = sum(1 for w in ["song", "official", "audio"] if w in query)
        assert music_words >= 2, f"Query lacks music context: {params['query']}"


class TestBarePlayByPattern:
    """Verify 'play X by Y' (without 'on youtube') also matches."""

    def test_matches_play_by_artist(self, path_router):
        result = path_router.match("play imported by 6lack")
        assert result is not None
        path, _ = result
        assert path.name == "play_media_on_youtube"

    def test_matches_listen_by_artist(self, path_router):
        result = path_router.match("listen to Evergreen by Yebba")
        assert result is not None
        path, _ = result
        assert path.name == "play_media_on_youtube"

    def test_matches_play_song_by_artist(self, path_router):
        result = path_router.match("play the song Runaway by Aurora")
        assert result is not None
        path, _ = result
        assert path.name == "play_media_on_youtube"

    def test_still_matches_with_youtube(self, path_router):
        result = path_router.match("play Cradles by Sub Urban on YouTube")
        assert result is not None
        path, _ = result
        assert path.name == "play_media_on_youtube"
