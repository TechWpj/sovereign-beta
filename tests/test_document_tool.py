"""Phase 2E — Tests for DocumentTool creation."""
from __future__ import annotations

import os
import tempfile

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.tools.document import DocumentTool


@pytest.fixture
def doc_tool():
    return DocumentTool()


@pytest.fixture
def tmp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield d


class TestDocumentToolBasic:
    """Basic DocumentTool functionality."""

    def test_tool_name(self, doc_tool):
        assert doc_tool.name == "document_create"

    def test_tool_has_execute(self, doc_tool):
        assert hasattr(doc_tool, 'execute')

    def test_word_creation(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "test.docx")
        result = doc_tool.execute(
            action="word",
            path=path,
            title="Test Document",
            content="# Hello World\n\nThis is a test paragraph.\n\n- Item 1\n- Item 2",
        )
        assert result.success, f"Word creation failed: {result.error}"
        assert os.path.exists(path)

    def test_excel_creation(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "test.xlsx")
        result = doc_tool.execute(
            action="excel",
            path=path,
            title="Test Sheet",
            content="| Name | Age |\n| Alice | 30 |\n| Bob | 25 |",
        )
        assert result.success, f"Excel creation failed: {result.error}"
        assert os.path.exists(path)

    def test_pdf_creation(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "test.pdf")
        result = doc_tool.execute(
            action="pdf",
            path=path,
            title="Test PDF",
            content="# PDF Title\n\nA paragraph of text.",
        )
        assert result.success, f"PDF creation failed: {result.error}"
        assert os.path.exists(path)

    def test_docx_alias(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "test.docx")
        result = doc_tool.execute(
            action="docx",
            path=path,
            title="Alias Test",
            content="Test content",
        )
        assert result.success

    def test_xlsx_alias(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "test.xlsx")
        result = doc_tool.execute(
            action="xlsx",
            path=path,
            title="Alias Test",
            content="| A | B |\n| 1 | 2 |",
        )
        assert result.success

    def test_empty_content_fails(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "test.docx")
        result = doc_tool.execute(
            action="word",
            path=path,
            title="Empty",
            content="",
        )
        assert not result.success

    def test_default_path_generation(self, doc_tool):
        """When no path is given, tool should generate one."""
        result = doc_tool.execute(
            action="word",
            path="",
            title="Auto Path",
            content="Some content here",
        )
        assert result.success

    def test_word_with_headings_and_bullets(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "headings.docx")
        content = """# Main Title
## Section 1
Some introductory text.
- First bullet
- Second bullet
- Third bullet
## Section 2
More text here.
"""
        result = doc_tool.execute(action="word", path=path, title="", content=content)
        assert result.success
        assert os.path.exists(path)

    def test_word_with_table(self, doc_tool, tmp_dir):
        path = os.path.join(tmp_dir, "table.docx")
        content = """# Report
| Name | Score | Grade |
| Alice | 95 | A |
| Bob | 82 | B |
"""
        result = doc_tool.execute(action="word", path=path, title="", content=content)
        assert result.success
