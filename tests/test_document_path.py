"""Phase 2E — Tests for create_document execution path."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.agents.execution_paths import (
    ExecutionPathRouter,
    _extract_document_create,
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


class TestDocumentPathMatching:
    """Verify create_document execution path matches correct queries."""

    @pytest.mark.parametrize("task", [
        "create a Word document about quantum computing",
        "write a report on AI trends",
        "generate a memo about the budget",
        "make an Excel spreadsheet of expenses",
        "create a PDF proposal for the project",
        "draft a Word document about sales",
        "build a report about market analysis",
    ])
    def test_matches_document_tasks(self, path_router, task):
        result = path_router.match(task)
        assert result is not None, f"No match for: {task}"
        path, params = result
        assert path.name == "create_document", f"Wrong path for '{task}': {path.name}"

    @pytest.mark.parametrize("task", [
        "open YouTube",
        "search for weather",
        "play music on YouTube",
        "what time is it",
        "kill the chrome process",
    ])
    def test_does_not_match_non_document_tasks(self, path_router, task):
        result = path_router.match(task)
        if result is not None:
            path, _ = result
            assert path.name != "create_document", (
                f"Incorrectly matched create_document for: {task}"
            )


class TestDocumentExtractor:
    """Verify _extract_document_create correctly extracts params."""

    def test_extracts_word_type(self):
        params = _extract_document_create("create a Word document about AI")
        assert params["action"] == "word"

    def test_extracts_excel_type(self):
        params = _extract_document_create("make an Excel spreadsheet of expenses")
        assert params["action"] == "excel"

    def test_extracts_pdf_type(self):
        params = _extract_document_create("generate a PDF report")
        assert params["action"] == "pdf"

    def test_extracts_title(self):
        params = _extract_document_create("create a report about quantum computing")
        assert "quantum computing" in params.get("title", "").lower()

    def test_default_to_word(self):
        params = _extract_document_create("create a report about sales")
        assert params["action"] == "word"
