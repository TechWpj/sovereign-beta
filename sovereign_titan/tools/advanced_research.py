"""Advanced Research Tool — clean web article extraction via trafilatura."""
from __future__ import annotations

import logging
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class AdvancedResearchTool(BaseTool):
    """Extract clean article text from any URL, stripping all HTML boilerplate."""

    name = "advanced_research"
    description = (
        "Extract the core article text from a webpage URL, removing all ads, "
        "navigation, and boilerplate HTML. Actions: 'extract_article'."
    )
    parameters = {
        "url": {
            "type": "string",
            "description": "The URL to extract article content from",
            "required": True,
        },
        "action": {
            "type": "string",
            "description": "Action to perform: 'extract_article'",
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("AdvancedResearch")

    def execute(self, url: str, action: str = "extract_article", **kwargs) -> ToolResult:
        action = action.lower().strip()

        if action == "extract_article":
            return self._extract_article(url)

        return ToolResult(False, None, f"Unknown action '{action}'. Use: extract_article")

    def _extract_article(self, url: str) -> ToolResult:
        try:
            import trafilatura
        except ImportError:
            return ToolResult(
                False, None,
                "trafilatura is not installed. Run: pip install trafilatura",
            )

        try:
            downloaded = trafilatura.fetch_url(url)
            if not downloaded:
                return ToolResult(False, None, f"Failed to fetch URL: {url}")

            text = trafilatura.extract(
                downloaded,
                include_comments=False,
                include_tables=True,
                favor_precision=True,
            )
            if not text:
                return ToolResult(False, None, "No article content could be extracted from the page.")

            return ToolResult(True, text, metadata={"url": url, "chars": len(text)})
        except Exception as exc:
            return ToolResult(False, None, f"Article extraction failed: {exc}")
