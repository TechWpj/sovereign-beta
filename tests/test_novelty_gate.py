"""Tests for NoveltyGate — LLM-powered novelty + hallucination filter."""
from __future__ import annotations

import asyncio
import os
from unittest.mock import MagicMock, patch

import pytest

# Ensure simulation mode
os.environ.setdefault("TITAN_BACKEND", "simulation")

from sovereign_titan.cognitive.novelty_gate import (
    NoveltyGate,
    _has_ungrounded_specifics,
    _jaccard_tokens,
)


# --------------------------------------------------------------------------- #
# Helper: event loop fixture
# --------------------------------------------------------------------------- #


@pytest.fixture
def loop():
    """Provide an event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def gate():
    return NoveltyGate()


# --------------------------------------------------------------------------- #
# Heuristic unit tests
# --------------------------------------------------------------------------- #


class TestJaccardTokens:
    def test_identical(self):
        assert _jaccard_tokens("hello world", "hello world") == 1.0

    def test_no_overlap(self):
        assert _jaccard_tokens("alpha beta", "gamma delta") == 0.0

    def test_partial_overlap(self):
        score = _jaccard_tokens("hello world foo", "hello world bar")
        assert 0.4 < score < 0.6  # 2/4 = 0.5

    def test_empty_string(self):
        assert _jaccard_tokens("", "hello") == 0.0
        assert _jaccard_tokens("hello", "") == 0.0

    def test_case_insensitive(self):
        assert _jaccard_tokens("Hello World", "hello world") == 1.0


class TestHasUngroundedSpecifics:
    def test_no_specifics(self):
        assert not _has_ungrounded_specifics(
            "The network is secure.", "scan output here"
        )

    def test_cve_in_evidence(self):
        assert not _has_ungrounded_specifics(
            "CVE-2024-1234 is critical.",
            "Found CVE-2024-1234 in scan results.",
        )

    def test_cve_not_in_evidence(self):
        assert _has_ungrounded_specifics(
            "CVE-2024-9999 is critical.",
            "No CVEs found in scan.",
        )

    def test_malware_family_hallucinated(self):
        assert _has_ungrounded_specifics(
            "Detected DarkCrypt ransomware activity.",
            "Normal DNS traffic observed to cloudflare.com.",
        )

    def test_malware_family_in_evidence(self):
        assert not _has_ungrounded_specifics(
            "DarkCrypt ransomware detected.",
            "Signature match: DarkCrypt variant found in traffic.",
        )


# --------------------------------------------------------------------------- #
# NoveltyGate.check_novelty
# --------------------------------------------------------------------------- #


class TestCheckNovelty:
    def test_feature_flag_disabled(self, gate, loop):
        """When gate is disabled, always returns NOVEL."""
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = False
            result = loop.run_until_complete(
                gate.check_novelty("some fact", [], None, loop)
            )
            assert result == "NOVEL"

    def test_duplicate_by_jaccard(self, gate, loop):
        """Tier 0: Jaccard > 0.95 triggers DUPLICATE before LLM call."""
        recent = ["ransomware uses encryption to lock files"]
        # Near-identical string (only whitespace variant) — Jaccard > 0.95
        candidate = "ransomware uses encryption to lock files"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            result = loop.run_until_complete(
                gate.check_novelty(candidate, recent, None, loop)
            )
            assert result == "DUPLICATE"

    def test_moderate_overlap_not_duplicate(self, gate, loop):
        """Tier 0: Moderate Jaccard overlap (< 0.95) does NOT trigger DUPLICATE at Tier 0."""
        recent = ["ransomware uses encryption to lock files"]
        candidate = "ransomware uses encryption to lock user files"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            # Without model or vector store, moderate overlap falls through to NOVEL
            result = loop.run_until_complete(
                gate.check_novelty(candidate, recent, None, loop)
            )
            assert result == "NOVEL"

    def test_novel_no_model(self, gate, loop):
        """Without model, non-duplicate returns NOVEL."""
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            result = loop.run_until_complete(
                gate.check_novelty("quantum computing uses qubits", [], None, loop)
            )
            assert result == "NOVEL"

    def test_model_returns_known(self, gate, loop):
        """Model classifying as KNOWN is respected."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "KNOWN"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_novelty("HTTP uses TCP port 80", [], mock_model, loop)
                )
                assert result == "KNOWN"

    def test_model_returns_novel(self, gate, loop):
        """Model classifying as NOVEL is respected."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "NOVEL"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_novelty("Newly discovered CVE-2026-0001", [], mock_model, loop)
                )
                assert result == "NOVEL"

    def test_model_failure_fallback(self, gate, loop):
        """When model raises, falls back to NOVEL."""
        mock_model = MagicMock()
        mock_model.generate.side_effect = RuntimeError("GPU OOM")
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_novelty("some fact", [], mock_model, loop)
                )
                assert result == "NOVEL"

    def test_model_garbage_response(self, gate, loop):
        """Unrecognized model output falls back to NOVEL."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "I think this is interesting because..."
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_novelty("some fact", [], mock_model, loop)
                )
                assert result == "NOVEL"


# --------------------------------------------------------------------------- #
# NoveltyGate.check_hallucination
# --------------------------------------------------------------------------- #


class TestCheckHallucination:
    def test_feature_flag_disabled(self, gate, loop):
        """When gate is disabled, always returns GROUNDED."""
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = False
            result = loop.run_until_complete(
                gate.check_hallucination("claim", "evidence", None, loop)
            )
            assert result == "GROUNDED"

    def test_heuristic_catches_hallucinated_cve(self, gate, loop):
        """Heuristic catches CVE references not in evidence."""
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            result = loop.run_until_complete(
                gate.check_hallucination(
                    "CVE-2024-5678 allows remote code execution",
                    "Normal traffic observed. No vulnerabilities found.",
                    None,
                    loop,
                )
            )
            assert result == "HALLUCINATED"

    def test_heuristic_catches_hallucinated_malware(self, gate, loop):
        """Heuristic catches malware family names not in evidence."""
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            result = loop.run_until_complete(
                gate.check_hallucination(
                    "DarkLocker ransomware detected on port 443",
                    "Port 443 open, serving HTTPS to cloudflare.com.",
                    None,
                    loop,
                )
            )
            assert result == "HALLUCINATED"

    def test_grounded_no_model(self, gate, loop):
        """Without model and no heuristic trigger, returns GROUNDED."""
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            result = loop.run_until_complete(
                gate.check_hallucination(
                    "Port 443 is open for HTTPS traffic.",
                    "Port 443 open, serving HTTPS.",
                    None,
                    loop,
                )
            )
            assert result == "GROUNDED"

    def test_model_returns_hallucinated(self, gate, loop):
        """Model classifying as HALLUCINATED is respected."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "HALLUCINATED"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_hallucination(
                        "Detected C2 beacon to evil.com",
                        "Normal browsing traffic.",
                        mock_model,
                        loop,
                    )
                )
                assert result == "HALLUCINATED"

    def test_model_returns_grounded(self, gate, loop):
        """Model classifying as GROUNDED is respected."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "GROUNDED"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_hallucination(
                        "Port 80 open.",
                        "Scan shows port 80 open.",
                        mock_model,
                        loop,
                    )
                )
                assert result == "GROUNDED"

    def test_model_failure_fallback(self, gate, loop):
        """When model raises, falls back to GROUNDED (heuristic passed)."""
        mock_model = MagicMock()
        mock_model.generate.side_effect = RuntimeError("timeout")
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_hallucination(
                        "Port 443 is open.",
                        "Port 443 open.",
                        mock_model,
                        loop,
                    )
                )
                assert result == "GROUNDED"

    def test_model_returns_uncertain(self, gate, loop):
        """Model classifying as UNCERTAIN is respected."""
        mock_model = MagicMock()
        mock_model.generate.return_value = "UNCERTAIN"
        with patch("sovereign_titan.cognitive.novelty_gate.settings") as mock_settings:
            mock_settings.TITAN_NOVELTY_GATE_ENABLED = True
            with patch("sovereign_titan.cognitive.novelty_gate.gpu_scheduler") as mock_sched:
                mock_sched.acquire.return_value.__aenter__ = asyncio.coroutine(lambda s: None)
                mock_sched.acquire.return_value.__aexit__ = asyncio.coroutine(lambda s, *a: None)
                result = loop.run_until_complete(
                    gate.check_hallucination(
                        "Possible anomaly detected.",
                        "Some scan data.",
                        mock_model,
                        loop,
                    )
                )
                assert result == "UNCERTAIN"


# --------------------------------------------------------------------------- #
# Integration-style: NoveltyGate in wiring
# --------------------------------------------------------------------------- #


class TestNoveltyGateWiring:
    def test_instantiation(self):
        gate = NoveltyGate()
        assert hasattr(gate, "check_novelty")
        assert hasattr(gate, "check_hallucination")

    def test_settings_flag_exists(self):
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_NOVELTY_GATE_ENABLED")
        assert isinstance(settings.TITAN_NOVELTY_GATE_ENABLED, bool)
