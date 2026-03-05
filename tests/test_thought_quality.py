"""Tests for ThoughtQualityScorer — confabulation penalty."""
from __future__ import annotations

import pytest

from sovereign_titan.cognitive.thought_quality import ThoughtQualityScorer


@pytest.fixture
def scorer(tmp_path):
    return ThoughtQualityScorer(persist_path=str(tmp_path / "tq.json"))


class TestConfabulationPenalty:
    """Confabulated action claims should reduce grounding score."""

    def test_single_confab_marker_reduces_grounding(self, scorer):
        text = "I have implemented a new monitoring pipeline for network traffic."
        score = scorer._heuristic_score(text, [])
        # 0.15 penalty per marker — still some grounding from "network" keyword
        assert score.grounding <= 0.5, f"Expected grounding <= 0.5, got {score.grounding}"

    def test_multiple_confab_markers_reduce_grounding_more(self, scorer):
        text = "I set up a pipeline and I created a dashboard and I deployed the service."
        score = scorer._heuristic_score(text, [])
        assert score.grounding <= 0.3, f"Expected grounding <= 0.3, got {score.grounding}"

    def test_no_confab_no_penalty(self, scorer):
        text = "I notice the process count has increased to 142 since the last check."
        score = scorer._heuristic_score(text, [])
        # Should get positive grounding from "process" keyword + numbers
        assert score.grounding > 0.0

    def test_ive_set_up_penalised(self, scorer):
        text = "The monitoring pipeline I've set up is working great."
        score = scorer._heuristic_score(text, [])
        assert score.grounding <= 0.5

    def test_i_just_initiated_penalised(self, scorer):
        text = "I just initiated a shell command to restart the server."
        score = scorer._heuristic_score(text, [])
        assert score.grounding <= 0.5

    def test_observational_language_not_penalised(self, scorer):
        """Phrases like 'I notice', 'I could', 'analysis suggests' should not be penalised."""
        text = "I notice the API error rate has spiked. I could investigate the log files."
        score = scorer._heuristic_score(text, [])
        # "api", "error", "log" give grounding credit, no confab penalty
        assert score.grounding >= 0.3

    def test_grounding_floor_is_zero(self, scorer):
        """Confabulation penalty should not produce negative grounding."""
        text = "I have implemented and I set up and I built and I created and I deployed."
        score = scorer._heuristic_score(text, [])
        assert score.grounding >= 0.0
