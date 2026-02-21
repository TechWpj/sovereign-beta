from __future__ import annotations

from typing import Dict, Any, Optional, TYPE_CHECKING

from sovereign_titan.tools.base import BaseTool, ToolResult

if TYPE_CHECKING:
    from sovereign_titan.memory import VectorMemoryStore


class RAGQueryTool(BaseTool):
    """Query the RAG memory system."""

    name = "memory_search"
    description = "Search through stored memories and documents. Use to recall past conversations or find relevant information."
    parameters = {
        "query": {"type": "string", "description": "Search query", "required": True},
        "n_results": {"type": "integer", "description": "Number of results (default 5)", "required": False},
        "collection": {"type": "string", "description": "Memory collection to search", "required": False}
    }

    def __init__(self, memory_store: Optional['VectorMemoryStore'] = None):
        super().__init__()
        self.memory_store = memory_store

    def set_memory_store(self, store: 'VectorMemoryStore'):
        self.memory_store = store

    def execute(self, query: str, n_results: int = 5, collection: str = "default") -> ToolResult:
        if not self.memory_store:
            return ToolResult(False, None, "Memory store not initialized")

        try:
            results = self.memory_store.search(query, n_results=n_results, collection=collection)
            return ToolResult(True, results, metadata={"query": query, "count": len(results)})
        except Exception as e:
            return ToolResult(False, None, f"Memory search error: {e}")
