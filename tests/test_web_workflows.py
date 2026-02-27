"""Phase 3F — Tests for web workflow execution paths."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.web_workflows import (
    get_web_workflow_paths,
    _extract_form_fill,
    _extract_research_report,
    _extract_monitor,
)


class TestWebWorkflowPaths:
    """Verify web workflow paths are created correctly."""

    def test_returns_list(self):
        paths = get_web_workflow_paths()
        assert isinstance(paths, list)
        assert len(paths) == 3

    def test_web_form_fill_path(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        assert "web_form_fill" in paths
        p = paths["web_form_fill"]
        assert len(p.steps) == 2
        assert p.steps[0].tool == "browser_interact"

    def test_research_and_report_path(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        assert "research_and_report" in paths
        p = paths["research_and_report"]
        assert len(p.steps) == 2
        assert p.steps[0].tool == "web_search"
        assert p.steps[1].tool == "document_create"

    def test_monitor_webpage_path(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        assert "monitor_webpage" in paths
        p = paths["monitor_webpage"]
        assert p.steps[0].tool == "web_search"

    def test_form_fill_has_retry(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        submit_step = paths["web_form_fill"].steps[1]
        assert submit_step.on_fail == "retry"
        assert submit_step.max_retries == 2

    def test_research_search_skippable(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        search_step = paths["research_and_report"].steps[0]
        assert search_step.on_fail == "skip"


class TestWebWorkflowExtractors:
    """Verify parameter extractors for web workflows."""

    def test_extract_form_url(self):
        params = _extract_form_fill("fill the form at https://example.com/signup")
        assert params["url"] == "https://example.com/signup"

    def test_extract_form_no_url(self):
        params = _extract_form_fill("fill the registration form")
        assert params["url"] == ""

    def test_extract_research_topic(self):
        params = _extract_research_report(
            "research quantum computing and write a report"
        )
        assert "quantum computing" in params["topic"].lower()

    def test_extract_research_query(self):
        params = _extract_research_report(
            "analyze AI trends and create a document"
        )
        assert params["query"]

    def test_extract_monitor_target(self):
        params = _extract_monitor("monitor Bitcoin price for changes")
        assert "bitcoin price" in params["monitor_target"].lower()


class TestWebWorkflowPathMatching:
    """Verify web workflow patterns match correct tasks."""

    def test_form_fill_matches(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        p = paths["web_form_fill"]
        assert p.pattern.search("fill the signup form")
        assert p.pattern.search("submit the application form")
        assert p.pattern.search("complete the registration form")

    def test_research_report_matches(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        p = paths["research_and_report"]
        assert p.pattern.search("research AI and write a report")
        assert p.pattern.search("investigate trends and create a summary")

    def test_monitor_matches(self):
        paths = {p.name: p for p in get_web_workflow_paths()}
        p = paths["monitor_webpage"]
        assert p.pattern.search("monitor stock price changes")
        assert p.pattern.search("track Bitcoin news updates")
