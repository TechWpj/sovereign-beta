from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

from sovereign_titan.mcp.client import MCPClient


class MCPManager:
    """
    Manages multiple MCP server connections.
    """

    # Well-known MCP servers
    KNOWN_SERVERS: Dict[str, Dict[str, Any]] = {
        "filesystem": {
            "command": ["npx", "-y", "@anthropic-ai/mcp-server-filesystem"],
            "description": "File system access"
        },
        "github": {
            "command": ["npx", "-y", "@anthropic-ai/mcp-server-github"],
            "description": "GitHub integration",
            "env_required": ["GITHUB_TOKEN"]
        },
        "slack": {
            "command": ["npx", "-y", "@anthropic-ai/mcp-server-slack"],
            "description": "Slack integration",
            "env_required": ["SLACK_TOKEN"]
        },
        "postgres": {
            "command": ["npx", "-y", "@anthropic-ai/mcp-server-postgres"],
            "description": "PostgreSQL access",
            "env_required": ["DATABASE_URL"]
        },
        "sqlite": {
            "command": ["npx", "-y", "@anthropic-ai/mcp-server-sqlite"],
            "description": "SQLite access"
        }
    }

    def __init__(self):
        self.clients: Dict[str, MCPClient] = {}
        self.logger = logging.getLogger("MCPManager")

    async def connect(self, name: str, command: Optional[List[str]] = None,
                      url: Optional[str] = None, env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Connect to an MCP server.

        Args:
            name: Server name (or known server identifier)
            command: Command to start server (optional if known server)
            url: SSE URL for HTTP servers
            env: Environment variables
        """
        # Check if it's a known server
        if name in self.KNOWN_SERVERS and not command:
            server_config = self.KNOWN_SERVERS[name]
            command = server_config["command"]

            # Check required env vars
            for env_var in server_config.get("env_required", []):
                if env_var not in os.environ and (not env or env_var not in env):
                    return {
                        "success": False,
                        "error": f"Required environment variable not set: {env_var}"
                    }

        if not command and not url:
            return {"success": False, "error": "No command or URL provided"}

        # Create client
        client = MCPClient(name, command=command, url=url, env=env)

        # Connect
        result = await client.connect()

        if result["success"]:
            self.clients[name] = client
            self.logger.info(f"Connected to MCP server: {name}")

        return result

    async def disconnect(self, name: str) -> bool:
        """Disconnect from an MCP server."""
        if name in self.clients:
            self.clients[name].disconnect()
            del self.clients[name]
            return True
        return False

    async def disconnect_all(self) -> None:
        """Disconnect from all servers."""
        for name in list(self.clients.keys()):
            await self.disconnect(name)

    def list_servers(self) -> List[str]:
        """List connected servers."""
        return list(self.clients.keys())

    def list_all_tools(self) -> Dict[str, List[str]]:
        """List all tools from all connected servers."""
        return {
            name: client.list_tools()
            for name, client in self.clients.items()
        }

    async def call_tool(self, server: str, tool: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on a specific server."""
        if server not in self.clients:
            return {"success": False, "error": f"Server not connected: {server}"}

        return await self.clients[server].call_tool(tool, arguments)

    def get_all_tool_schemas(self) -> List[Dict]:
        """Get schemas for all tools from all servers."""
        schemas: List[Dict] = []
        for client in self.clients.values():
            schemas.extend(client.get_tool_schemas())
        return schemas

    def get_known_servers(self) -> Dict[str, str]:
        """Get list of known servers with descriptions."""
        return {
            name: config["description"]
            for name, config in self.KNOWN_SERVERS.items()
        }
