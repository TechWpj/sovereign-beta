"""Tests for ModelNexus: generation, stats, context management."""
from __future__ import annotations

import pytest


class TestModelNexusSimulation:
    """Tests running in simulation mode (no real model needed)."""

    def test_generate_returns_string(self, model_nexus):
        result = model_nexus.generate("What is 2+2?")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_generate_simulation_flag(self, model_nexus):
        result = model_nexus._generate_internal("Hello")
        assert result["simulation"] is True
        assert result["model"] == "simulation"

    def test_stats_tracking(self, model_nexus):
        model_nexus.generate("First query")
        model_nexus.generate("Second query")
        stats = model_nexus.get_stats()
        assert stats["total_generations"] == 2
        assert stats["simulation_mode"] is True
        assert stats["inference_count"] == 2

    def test_context_management(self, model_nexus):
        model_nexus.add_to_context("user", "Hello")
        model_nexus.add_to_context("assistant", "Hi there")
        ctx = model_nexus.get_context()
        assert len(ctx) == 2
        assert ctx[0]["role"] == "user"
        assert ctx[1]["role"] == "assistant"

    def test_clear_context(self, model_nexus):
        model_nexus.add_to_context("user", "test")
        count = model_nexus.clear_context()
        assert count == 1
        assert len(model_nexus.get_context()) == 0

    def test_is_ready(self, model_nexus):
        assert model_nexus.is_ready() is True

    def test_select_model(self, model_nexus):
        assert model_nexus.select_model() == "simulation"

    def test_estimate_tokens(self, model_nexus):
        assert model_nexus.estimate_tokens("Hello world") > 0

    def test_unload(self, model_nexus):
        model_nexus.unload()
        assert model_nexus.current_model is None

    def test_generate_with_system_prompt(self, model_nexus):
        result = model_nexus.generate("Hello", system="Be helpful")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_format_prompt_with_system(self, model_nexus):
        formatted = model_nexus._format_prompt("Hi", "You are helpful")
        assert "system" in formatted
        assert "Hi" in formatted

    def test_format_prompt_without_system(self, model_nexus):
        formatted = model_nexus._format_prompt("Hi")
        assert "Hi" in formatted
        assert "user" in formatted
