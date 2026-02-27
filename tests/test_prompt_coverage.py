"""Phase 1C — Verify all TaskClassifier categories have PromptRegistry entries."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.prompts.registry import PromptRegistry, _CATEGORY_FILES


class TestPromptCoverage:
    """Every category in _CATEGORY_FILES should have a matching .md file."""

    def test_all_categories_have_files(self):
        registry = PromptRegistry()
        missing = []
        for category, filename in _CATEGORY_FILES.items():
            content = registry.get_prompt(category)
            if not content:
                missing.append(f"{category} -> {filename}")
        assert not missing, f"Missing prompt files: {missing}"

    def test_category_file_count(self):
        assert len(_CATEGORY_FILES) >= 17, (
            f"Expected at least 17 categories, got {len(_CATEGORY_FILES)}"
        )

    def test_opinion_category_exists(self):
        assert "opinion" in _CATEGORY_FILES

    def test_external_ai_category_exists(self):
        assert "external_ai" in _CATEGORY_FILES

    def test_all_core_categories_present(self):
        core = {"tool_use", "code", "creative", "analysis", "math", "simple", "general"}
        for cat in core:
            assert cat in _CATEGORY_FILES, f"Core category '{cat}' missing"

    def test_registry_get_prompt_returns_string(self):
        registry = PromptRegistry()
        result = registry.get_prompt("general")
        assert isinstance(result, str)

    def test_unknown_category_falls_back_to_general(self):
        registry = PromptRegistry()
        result = registry.get_prompt("nonexistent_xyz_category")
        general = registry.get_prompt("general")
        assert result == general

    def test_reload_returns_count(self):
        registry = PromptRegistry()
        count = registry.reload()
        assert count >= 1
