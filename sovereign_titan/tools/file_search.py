"""Native file search tool — scans common directories for files matching a query."""
from __future__ import annotations

import os
import logging
from pathlib import Path
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult

logger = logging.getLogger(__name__)

_MAX_RESULTS = 20


class FileSearchTool(BaseTool):
    """Search local filesystem for files matching a query string."""

    name = "file_search"
    description = (
        "Search common directories (Desktop, Documents, Downloads, OneDrive, "
        "Program Files) for files and folders whose name contains the query string. "
        "Returns up to 20 absolute paths."
    )
    parameters: Dict[str, Any] = {
        "query": {
            "type": "string",
            "description": "Filename substring to search for",
            "required": True,
        },
        "search_path": {
            "type": "string",
            "description": "Optional specific directory to search (defaults to common locations)",
            "required": False,
        },
    }

    def execute(self, query: str = "", search_path: str | None = None, **kwargs) -> ToolResult:
        if not query:
            return ToolResult(False, None, "query parameter is required")

        query_lower = query.lower()

        if search_path:
            roots = [Path(search_path)]
        else:
            home = Path.home()
            roots = [
                home / "Desktop",
                home / "Documents",
                home / "Downloads",
                home / "OneDrive",
                Path("C:/Program Files"),
                Path("C:/Program Files (x86)"),
                home / "AppData" / "Local" / "Programs",
            ]

        results: list[str] = []

        for root in roots:
            if not root.exists():
                continue
            try:
                for dirpath, dirnames, filenames in os.walk(root):
                    # Search files
                    for fname in filenames:
                        if query_lower in fname.lower():
                            results.append(os.path.join(dirpath, fname))
                            if len(results) >= _MAX_RESULTS:
                                break
                    if len(results) >= _MAX_RESULTS:
                        break
                    # Search directories (folders)
                    for dname in dirnames:
                        if query_lower in dname.lower():
                            results.append(os.path.join(dirpath, dname))
                            if len(results) >= _MAX_RESULTS:
                                break
                    if len(results) >= _MAX_RESULTS:
                        break
            except (PermissionError, OSError):
                continue
            if len(results) >= _MAX_RESULTS:
                break

        if results:
            return ToolResult(True, "\n".join(results))
        return ToolResult(False, None, f"No files or folders found matching '{query}'")
