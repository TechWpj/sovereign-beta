"""Tests for WorkingMemory — cross-cycle buffer used in consciousness loop."""
from __future__ import annotations

import time as _time_module

import pytest

from sovereign_titan import settings
from sovereign_titan.cognitive import working_memory as _wm_module
from sovereign_titan.cognitive.working_memory import WorkingMemory, WorkingMemoryItem


# ------------------------------------------------------------------ #
# 1. Basic operations                                                 #
# ------------------------------------------------------------------ #


class TestBasicOperations:
    """Verify core add / get / clear behaviour."""

    def test_add_returns_working_memory_item(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        result = wm.add("hello world", source="test")
        assert isinstance(result, WorkingMemoryItem)
        assert result.content == "hello world"
        assert result.source == "test"

    def test_add_truncates_content_to_500_chars(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        long_content = "x" * 800
        item = wm.add(long_content, source="test")
        assert len(item.content) == 500

    def test_get_items_returns_added_items(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        wm.add("alpha", source="s1")
        wm.add("bravo", source="s2")
        items = wm.get_items()
        assert len(items) == 2
        contents = {i.content for i in items}
        assert contents == {"alpha", "bravo"}

    def test_clear_removes_all_items(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        wm.add("one", source="s")
        wm.add("two", source="s")
        assert len(wm.get_items()) == 2
        wm.clear()
        assert wm.get_items() == []


# ------------------------------------------------------------------ #
# 2. Eviction                                                        #
# ------------------------------------------------------------------ #


class TestEviction:
    """Verify stale and capacity eviction policies."""

    def test_stale_eviction(self, monkeypatch):
        """An item older than stale_seconds is evicted when a new item is added."""
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 5)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 60)

        wm = WorkingMemory()
        wm.add("old item", source="s1", importance=0.9)

        # Manually backdate the item so it appears stale.
        wm._items[0].created_at = _time_module.time() - 120

        # Patch time.time inside the working_memory module so _evict_stale
        # computes the cutoff against "now".
        real_now = _time_module.time()
        monkeypatch.setattr(_wm_module.time, "time", lambda: real_now)

        wm.add("new item", source="s2", importance=0.5)

        items = wm.get_items()
        assert len(items) == 1
        assert items[0].content == "new item"

    def test_capacity_eviction_removes_lowest_importance(self, monkeypatch):
        """When buffer is full the lowest-importance item is evicted."""
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 3)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 99999)
        wm = WorkingMemory()

        wm.add("low", source="s", importance=0.1)
        wm.add("mid", source="s", importance=0.5)
        wm.add("high", source="s", importance=0.9)
        # Buffer full (3/3). Adding one more should evict "low".
        wm.add("extra", source="s", importance=0.6)

        contents = {i.content for i in wm.get_items()}
        assert "low" not in contents
        assert {"mid", "high", "extra"} == contents

    def test_capacity_eviction_tie_breaks_by_created_at(self, monkeypatch):
        """Among items with equal importance the tie-break uses -created_at.

        The eviction key is ``(importance, -created_at)``.  For equal
        importance, ``min()`` picks the item with the most-negative
        ``-created_at``, i.e. the *newest* item (largest ``created_at``).
        """
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 2)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 99999)

        now = _time_module.time()

        wm = WorkingMemory()
        wm.add("first", source="s", importance=0.5)
        wm.add("second", source="s", importance=0.5)

        # Manually assign distinct created_at values so the tie-break is
        # deterministic.  Both values must be recent enough to avoid stale
        # eviction (within stale_seconds of now).
        wm._items[0].created_at = now - 2.0  # older
        wm._items[1].created_at = now - 1.0  # newer

        # Buffer full (2/2). Adding a third triggers capacity eviction.
        # key(first)  = (0.5, -(now-2))
        # key(second) = (0.5, -(now-1))
        # -(now-1) < -(now-2), so min() picks "second" and evicts it.
        wm.add("third", source="s", importance=0.5)

        contents = {i.content for i in wm.get_items()}
        assert "second" not in contents
        assert {"first", "third"} == contents


# ------------------------------------------------------------------ #
# 3. Deduplication                                                    #
# ------------------------------------------------------------------ #


class TestDeduplication:
    """Verify Jaccard-based dedup on add()."""

    def test_duplicate_returns_none_and_updates_existing(self, monkeypatch):
        """Adding content with >0.85 Jaccard overlap returns None."""
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()

        original = wm.add(
            "the quick brown fox jumps over the lazy dog",
            source="s",
            importance=0.3,
        )
        assert original is not None

        # Exact duplicate -- Jaccard = 1.0.
        result = wm.add(
            "the quick brown fox jumps over the lazy dog",
            source="s",
            importance=0.7,
        )
        assert result is None

        # Should still only be one item, with importance boosted.
        items = wm.get_items()
        assert len(items) == 1
        assert items[0].importance == 0.7

    def test_non_duplicate_adds_successfully(self, monkeypatch):
        """Adding sufficiently different content creates a new item."""
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()

        wm.add("the quick brown fox", source="s")
        result = wm.add("completely different sentence here", source="s")
        assert result is not None
        assert len(wm.get_items()) == 2


# ------------------------------------------------------------------ #
# 4. Prompt block                                                     #
# ------------------------------------------------------------------ #


class TestPromptBlock:
    """Verify get_prompt_block() formatting and side-effects."""

    def test_empty_returns_empty_string(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        assert wm.get_prompt_block() == ""

    def test_format_matches_expected_layout(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        wm.add("item one", source="alpha")
        wm.add("item two", source="beta")

        block = wm.get_prompt_block()
        lines = block.split("\n")
        assert lines[0] == "WORKING MEMORY:"
        assert lines[1] == "  [alpha] item one"
        assert lines[2] == "  [beta] item two"

    def test_get_prompt_block_increments_access_count(self, monkeypatch):
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_SIZE", 7)
        monkeypatch.setattr(settings, "TITAN_WORKING_MEMORY_STALE_SECONDS", 1800)
        wm = WorkingMemory()
        wm.add("content", source="src")

        assert wm.get_items()[0].access_count == 0

        wm.get_prompt_block()
        assert wm.get_items()[0].access_count == 1

        wm.get_prompt_block()
        assert wm.get_items()[0].access_count == 2
