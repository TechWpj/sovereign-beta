"""Ledger tools — let the ReAct agent read from the Context Ledger.

Two tools:
  ledger_read_toc  — returns headings of all recorded sections
  ledger_read      — returns the content of a specific section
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
            return ToolResult(False, None, "No heading specified")
        content = self._ledger.read_section(heading)
        return ToolResult(True, content)
