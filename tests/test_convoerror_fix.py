"""Tests for the convoerror.txt fix — media query sanitization.

The play_media_on_youtube execution path must append music-context keywords
to search queries so search engines auto-correct phonetic misspellings
(e.g. "ever bean by yebbs" → "Evergreen by Yebba").
"""
from __future__ import annotations

import os
from unittest.mock import patch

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
    """Verify media search queries are clean and site-restricted."""

    def test_youtube_api_provides_found_url(self):
        """When YouTube Data API is available, found_url is set directly."""
        params = _extract_play_media("play Cradles by Sub Urban on YouTube")
        # Either YouTube API gave us a direct URL, or we fall back to site:youtube.com
        if params.get("found_url"):
            assert "youtube.com/watch?v=" in params["found_url"]
        else:
            assert "site:youtube.com" in params["query"].lower()

    def test_fallback_uses_site_youtube(self):
        """When YouTube API is unavailable, query uses site:youtube.com."""
        with patch("sovereign_titan.sources.clients.search_youtube", return_value=[]):
            params = _extract_play_media("play ever bean by yebbs on youtube")
            assert "site:youtube.com" in params["query"].lower()

    def test_query_does_not_add_noise_words(self):
        """Queries should NOT contain filler like 'official song audio'
        which confuses search engines on typos / lesser-known tracks."""
        with patch("sovereign_titan.sources.clients.search_youtube", return_value=[]):
            params = _extract_play_media("play ever bean by yebbs on youtube")
            query = params["query"].lower()
            for noise in ("official", "audio"):
                assert noise not in query, f"Query should not contain '{noise}': {query}"

    def test_query_preserves_media_name(self):
        params = _extract_play_media("play ever bean by yebbs on youtube")
        assert "ever bean by yebbs" in params["media_name"].lower()

    def test_media_name_preserved(self):
        params = _extract_play_media("play Cradles by Sub Urban on YouTube")
        assert "Cradles by Sub Urban" in params["media_name"]

    def test_misspelled_query_stays_clean(self):
        """Misspelled media names should be passed through as-is so the
        search engine (or YouTube fallback) can auto-correct them."""
        with patch("sovereign_titan.sources.clients.search_youtube", return_value=[]):
            params = _extract_play_media("play importd by blak on youtube")
            assert "importd by blak" in params["query"].lower()
            assert "site:youtube.com" in params["query"]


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
