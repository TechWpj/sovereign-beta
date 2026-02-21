from __future__ import annotations

from typing import Any, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from sovereign_titan.mcp.client import MCPClient


class MCPTool:
    """Represents a tool exposed by an MCP server."""

    def __init__(self, name: str, description: str, parameters: Dict[str, Any],
                 server: MCPClient):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.server = server

    async def execute(self, **kwargs: Any) -> Dict[str, Any]:
        """Execute the tool via MCP."""
        return await self.server.call_tool(self.name, kwargs)

    def to_schema(self) -> Dict[str, Any]:
        """Get OpenAI-compatible function schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }
