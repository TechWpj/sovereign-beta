from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
from typing import Any, Dict, List, Optional

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None  # type: ignore[assignment]

from sovereign_titan.mcp.types import MCPTool


class MCPClient:
    """
    MCP (Model Context Protocol) Client.

    Connects to MCP servers to access external tools and resources.

    Supports:
    - stdio transport (local processes)
    - SSE transport (HTTP servers)
    """

    def __init__(self, name: str, command: Optional[List[str]] = None,
                 url: Optional[str] = None, env: Optional[Dict[str, str]] = None):
        self.name = name
        self.command = command  # For stdio transport
        self.url = url  # For SSE transport
        self.env = env or {}
        self.logger = logging.getLogger(f"MCP.{name}")

        self.process: Optional[subprocess.Popen] = None
        self.tools: Dict[str, MCPTool] = {}
        self.resources: List[Dict] = []
        self.connected = False

        # Message handling
        self._message_id = 0
        self._pending_responses: Dict[int, asyncio.Future] = {}

        # SSE session
        self._http_client: Optional[Any] = None
        self._session_url: Optional[str] = None

    def _next_id(self) -> int:
        self._message_id += 1
        return self._message_id

    async def connect(self) -> Dict[str, Any]:
        """Connect to the MCP server."""
        try:
            if self.command:
                return await self._connect_stdio()
            elif self.url:
                return await self._connect_sse()
            else:
                return {"success": False, "error": "No transport configured"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _connect_stdio(self) -> Dict[str, Any]:
        """Connect via stdio transport."""
        try:
            env = {**os.environ, **self.env}

            self.process = subprocess.Popen(
                self.command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=0
            )

            # Send initialize request
            init_result = await self._send_request("initialize", {
                "protocolVersion": "0.1.0",
                "clientInfo": {
                    "name": "SovereignTitan",
                    "version": "101.0.0"
                }
            })

            if init_result.get("success"):
                self.connected = True

                # Get available tools
                await self._discover_tools()

                self.logger.info(f"Connected to MCP server: {self.name}")
                return {"success": True, "tools": list(self.tools.keys())}

            return init_result

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _connect_sse(self) -> Dict[str, Any]:
        """Connect via SSE transport."""
        if not HTTPX_AVAILABLE:
            return {"success": False, "error": "httpx not available for SSE transport"}

        try:
            self._http_client = httpx.AsyncClient(timeout=30.0)

            # Open SSE stream to discover session endpoint
            async with self._http_client.stream("GET", self.url) as response:
                if response.status_code != 200:
                    return {"success": False, "error": f"SSE connect returned {response.status_code}"}

                # Read SSE events until we get the session URL
                async for line in response.aiter_lines():
                    line = line.strip()
                    if line.startswith("event:"):
                        event_type = line[6:].strip()
                    elif line.startswith("data:"):
                        data = line[5:].strip()
                        if event_type == "endpoint":
                            # The server sends the session URL
                            self._session_url = data
                            if not self._session_url.startswith("http"):
                                # Relative URL — resolve against base
                                base = self.url.rsplit("/", 1)[0]
                                self._session_url = f"{base}/{self._session_url.lstrip('/')}"
                            break

            if not self._session_url:
                return {"success": False, "error": "No session endpoint received from SSE"}

            # Send initialize via HTTP POST
            init_result = await self._send_http_request("initialize", {
                "protocolVersion": "0.1.0",
                "clientInfo": {
                    "name": "SovereignTitan",
                    "version": "101.0.0",
                },
            })

            if init_result.get("success"):
                self.connected = True
                await self._discover_tools()
                self.logger.info(f"Connected to MCP server (SSE): {self.name}")
                return {"success": True, "tools": list(self.tools.keys())}

            return init_result

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _send_http_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Send a JSON-RPC request over HTTP (for SSE transport)."""
        if not self._http_client or not self._session_url:
            return {"success": False, "error": "SSE session not established"}

        msg_id = self._next_id()
        payload = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "method": method,
            "params": params,
        }

        try:
            resp = await self._http_client.post(
                self._session_url,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            if resp.status_code != 200:
                return {"success": False, "error": f"HTTP {resp.status_code}"}

            body = resp.json()
            if "error" in body:
                return {"success": False, "error": body["error"]}
            return {"success": True, "result": body.get("result")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _send_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Send a JSON-RPC request (stdio or HTTP)."""
        if self._session_url:
            return await self._send_http_request(method, params)

        if not self.process:
            return {"success": False, "error": "Not connected"}

        msg_id = self._next_id()
        request = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "method": method,
            "params": params
        }

        try:
            # Send request
            self.process.stdin.write(json.dumps(request) + "\n")
            self.process.stdin.flush()

            # Read response (simplified — production would use async)
            response_line = self.process.stdout.readline()

            if response_line:
                response = json.loads(response_line)

                if "error" in response:
                    return {"success": False, "error": response["error"]}

                return {"success": True, "result": response.get("result")}

            return {"success": False, "error": "No response"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _discover_tools(self) -> None:
        """Discover available tools from server."""
        result = await self._send_request("tools/list", {})

        if result.get("success") and result.get("result"):
            tools = result["result"].get("tools", [])

            for tool_def in tools:
                tool = MCPTool(
                    name=tool_def["name"],
                    description=tool_def.get("description", ""),
                    parameters=tool_def.get("inputSchema", {}),
                    server=self
                )
                self.tools[tool.name] = tool

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the MCP server."""
        if not self.connected:
            return {"success": False, "error": "Not connected"}

        if name not in self.tools:
            return {"success": False, "error": f"Unknown tool: {name}"}

        result = await self._send_request("tools/call", {
            "name": name,
            "arguments": arguments
        })

        return result

    def disconnect(self) -> None:
        """Disconnect from the server."""
        if self.process:
            self.process.terminate()
            self.process = None

        if self._http_client:
            # Schedule close if there's a running loop, otherwise ignore
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self._http_client.aclose())
            except RuntimeError:
                pass
            self._http_client = None

        self._session_url = None
        self.connected = False
        self.tools.clear()
        self.logger.info(f"Disconnected from MCP server: {self.name}")

    def list_tools(self) -> List[str]:
        """List available tools."""
        return list(self.tools.keys())

    def get_tool_schemas(self) -> List[Dict]:
        """Get OpenAI-compatible schemas for all tools."""
        return [tool.to_schema() for tool in self.tools.values()]
