"""Ledger tools — let the ReAct agent read/write the Context Ledger.

Three tools:
  ledger_read_toc  — returns headings of all recorded sections
  ledger_read      — returns the content of a specific section
  ledger_write     — save research findings under a heading
"""
from __future__ import annotations

from typing import Any, Dict, Optional, TYPE_CHECKING

from sovereign_titan.tools.base import BaseTool, ToolResult

if TYPE_CHECKING:
    from sovereign_titan.memory.ledger import ContextLedger


class LedgerReadTocTool(BaseTool):
    """Return the Table of Contents of the active context ledger."""

    name = "ledger_read_toc"
    description = (
        "List all headings in the context ledger (scratchpad). "
        "Use this to see what information has been saved from previous steps."
    )
    parameters: Dict[str, Any] = {}

    def __init__(self, ledger: Optional["ContextLedger"] = None) -> None:
        super().__init__()
        self._ledger = ledger

    def set_ledger(self, ledger: "ContextLedger") -> None:
        self._ledger = ledger

    def execute(self, **kwargs: Any) -> ToolResult:
        if not self._ledger:
            return ToolResult(False, None, "Context ledger not initialized")
        toc = self._ledger.read_toc()
        return ToolResult(True, toc)


class LedgerReadSectionTool(BaseTool):
    """Read a specific section from the context ledger."""

    name = "ledger_read"
    description = (
        "Read a specific section from the context ledger by heading name. "
        "Use this to recall distilled results from earlier steps."
    )
    parameters: Dict[str, Any] = {
        "heading": {
            "type": "string",
            "description": "The section heading to read (from ledger_read_toc)",
            "required": True,
        },
    }

    def __init__(self, ledger: Optional["ContextLedger"] = None) -> None:
        super().__init__()
        self._ledger = ledger

    def set_ledger(self, ledger: "ContextLedger") -> None:
        self._ledger = ledger

    def execute(self, heading: str = "", **kwargs: Any) -> ToolResult:
        if not self._ledger:
            return ToolResult(False, None, "Context ledger not initialized")
        if not heading:
            available = list(self._ledger.sections.keys()) if self._ledger.sections else []
            if available:
                return ToolResult(
                    False, None,
                    f"No heading specified. Available headings: {available}. "
                    f"Pass one of these as the 'heading' parameter.",
                )
            return ToolResult(
                False, None,
                "No heading specified and ledger is empty. "
                "Use ledger_write first to save data, then ledger_read to retrieve it.",
            )
        content = self._ledger.read_section(heading)
        if content is None or content == "":
            available = list(self._ledger.sections.keys()) if self._ledger.sections else []
            return ToolResult(
                False, None,
                f"Heading '{heading}' not found. Available headings: {available}",
            )
        return ToolResult(True, content)


class LedgerWriteTool(BaseTool):
    """Save research findings to the context ledger under a heading."""

    name = "ledger_write"
    description = (
        "Save important research findings to the context ledger. "
        "Use this to record key facts, data points, statistics, and quotes "
        "found during research so they are preserved for the final document. "
        "Each call creates or replaces a section with the given heading."
    )
    parameters: Dict[str, Any] = {
        "heading": {
            "type": "string",
            "description": "Section heading (e.g. 'Key Statistics', 'Historical Timeline')",
            "required": True,
        },
        "content": {
            "type": "string",
            "description": "The research data to save (facts, quotes, statistics)",
            "required": True,
        },
    }

    def __init__(self, ledger: Optional["ContextLedger"] = None) -> None:
        super().__init__()
        self._ledger = ledger

    def set_ledger(self, ledger: "ContextLedger") -> None:
        self._ledger = ledger

    def execute(self, heading: str = "", content: str = "", **kwargs: Any) -> ToolResult:
        if not self._ledger:
            return ToolResult(False, None, "Context ledger not initialized")
        if not heading:
            return ToolResult(
                False, None,
                "No heading specified. Provide a descriptive heading like 'Key Statistics' or 'Historical Timeline'.",
            )
        if not content or not content.strip():
            return ToolResult(
                False, None,
                "No content specified. You must include the actual text to save — "
                "extract the key facts, statistics, or data points from the tool "
                "result and pass them as the 'content' parameter.",
            )
        self._ledger.append_filtered_data(heading, content[:8000])
        return ToolResult(
            True,
            f"Saved {len(content)} chars under '{heading}'. "
            f"Ledger now has {len(self._ledger.sections)} sections.",
        )
