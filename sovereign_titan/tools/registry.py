from __future__ import annotations

import logging
from typing import Dict, List, Any, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult
from sovereign_titan.tools.web import WebSearchTool, WebFetchTool
from sovereign_titan.tools.code import CodeExecutionTool
from sovereign_titan.tools.calculator import CalculatorTool
from sovereign_titan.tools.file_ops import FileReadTool, FileWriteTool, FileDeleteTool
from sovereign_titan.tools.shell import ShellTool
from sovereign_titan.tools.rag_tool import RAGQueryTool
from sovereign_titan.tools.system_tools import SystemMapTool, ScreenCaptureTool, ClockTool
from sovereign_titan.tools.audio_tools import AudioControlTool
from sovereign_titan.tools.system_control import SystemControlTool
from sovereign_titan.tools.container_tools import ContainerControlTool
from sovereign_titan.tools.software_tools import SoftwareControlTool
from sovereign_titan.tools.screen_interact import ScreenInteractTool
from sovereign_titan.tools.browser_interact import BrowserInteractTool
from sovereign_titan.tools.window_control import WindowControlTool
from sovereign_titan.tools.clipboard_tool import ClipboardTool
from sovereign_titan.tools.external_ai import ExternalAITool
from sovereign_titan.tools.document import DocumentTool
from sovereign_titan.tools.user_credentials import UserCredentialsTool
from sovereign_titan.tools.claude_code import ClaudeCodeTool
from sovereign_titan.tools.academic_search import AcademicSearchTool
from sovereign_titan.tools.network_monitor import NetworkMonitorTool
from sovereign_titan.tools.encrypted_traffic import EncryptedTrafficTool
from sovereign_titan.tools.dns_intel import DNSIntelTool
from sovereign_titan.tools.port_scanner import PortScannerTool
from sovereign_titan.tools.ids_tool import IDSTool
from sovereign_titan.tools.ui_inspect import UIInspectTool
from sovereign_titan.tools.verify_screen import VerifyScreenTool
from sovereign_titan.tools.workspace_chunk import WorkspaceFlushChunkTool, WorkspacePatchTool
from sovereign_titan.tools.advanced_research import AdvancedResearchTool
from sovereign_titan.tools.pro_document import ProDocumentTool
from sovereign_titan.tools.media_processing import MediaProcessingTool
from sovereign_titan.tools.file_search import FileSearchTool


class ToolRegistry:
    """Registry and manager for all tools."""

    def __init__(self):
        self.tools: Dict[str, BaseTool] = {}
        self.logger = logging.getLogger("ToolRegistry")

        # Register default tools
        self._register_default_tools()

    def _register_default_tools(self):
        """Register the default set of tools."""
        default_tools = [
            WebSearchTool(),
            WebFetchTool(),
            CodeExecutionTool(),
            CalculatorTool(),
            FileReadTool(),
            FileWriteTool(),
            FileDeleteTool(),
            ShellTool(),
            RAGQueryTool(),
            SystemMapTool(),
            ScreenCaptureTool(),
            AudioControlTool(),
            SystemControlTool(),
            ContainerControlTool(),
            SoftwareControlTool(),
            ScreenInteractTool(),
            BrowserInteractTool(),
            WindowControlTool(),
            ClipboardTool(),
            ClockTool(),
            ExternalAITool(),
            DocumentTool(),
            UserCredentialsTool(),
            ClaudeCodeTool(),
            AcademicSearchTool(),
            NetworkMonitorTool(),
            EncryptedTrafficTool(),
            DNSIntelTool(),
            PortScannerTool(),
            IDSTool(),
            UIInspectTool(),
            VerifyScreenTool(),
            WorkspaceFlushChunkTool(),
            WorkspacePatchTool(),
            AdvancedResearchTool(),
            ProDocumentTool(),
            MediaProcessingTool(),
            FileSearchTool(),
        ]

        for tool in default_tools:
            self.register(tool)

    def register(self, tool: BaseTool) -> None:
        """Register a tool."""
        self.tools[tool.name] = tool
        self.logger.info(f"Registered tool: {tool.name}")

    def unregister(self, name: str) -> bool:
        """Unregister a tool."""
        if name in self.tools:
            del self.tools[name]
            return True
        return False

    def get(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name."""
        return self.tools.get(name)

    def execute(self, name: str, **kwargs) -> ToolResult:
        """Execute a tool by name with validation and preflight checks."""
        tool = self.get(name)
        if not tool:
            return ToolResult(False, None, f"Unknown tool: {name}")

        # 1. Pydantic validation (reject bad params)
        try:
            from sovereign_titan.tools.schemas import validate_tool_params
            kwargs = validate_tool_params(name, kwargs)
        except Exception as exc:
            self.logger.warning("Validation failed for %s: %s", name, exc)
            return ToolResult(False, None, f"Parameter validation error: {exc}")

        # 2. Pre-flight state assertion
        try:
            from sovereign_titan.tools.preflight import run_preflight, check_rate_limit
            rate_error = check_rate_limit(name)
            if rate_error:
                return ToolResult(False, None, rate_error)
            preflight_error = run_preflight(name, kwargs)
            if preflight_error:
                return ToolResult(False, None, preflight_error)
        except ImportError:
            pass  # preflight module not yet available

        # 3. Execute with resource bounds
        return tool(**kwargs)

    def list_tools(self) -> List[str]:
        """List all registered tool names."""
        return list(self.tools.keys())

    def get_schemas(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible function schemas for all tools."""
        return [tool.get_schema() for tool in self.tools.values()]

    def get_tools_description(self) -> str:
        """Get a formatted description of all tools for prompts."""
        lines = ["Available Tools:"]
        for name, tool in self.tools.items():
            param_parts = []
            for pname, pinfo in tool.parameters.items():
                desc = pinfo.get("description", pinfo.get("type", ""))
                required = pinfo.get("required", False)
                marker = " [required]" if required else ""
                param_parts.append(f"{pname}: {desc}{marker}")
            params_str = ", ".join(param_parts)
            lines.append(f"  - {name}({params_str}): {tool.description}")

        # Step ordering hints appended to tool descriptions
        lines.append("")
        lines.append("STEP ORDERING (when using multiple tools in sequence):")
        lines.append("  - SEARCH before OPEN: Get a URL from web_search BEFORE opening it with system_control")
        lines.append("  - FIND before USE: Obtain data (URL, path, name) BEFORE passing it to another tool")
        lines.append("  - FOCUS before INTERACT: Use window_control to focus BEFORE screen_interact click/type")
        lines.append("  - ACT before VERIFY: Perform the action BEFORE using screen_interact look to verify")
        lines.append("  - Ask yourself: 'Does this step have what it needs from a PREVIOUS step?'")
        return "\n".join(lines)

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics for all tools."""
        return {name: tool.get_stats() for name, tool in self.tools.items()}
