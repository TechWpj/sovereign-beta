from __future__ import annotations

import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class ToolResult:
    """Result from a tool execution."""

    def __init__(self, success: bool, output: Any, error: Optional[str] = None,
                 metadata: Optional[Dict] = None):
        self.success = success
        self.output = output
        self.error = error
        self.metadata = metadata or {}
        self.timestamp = time.time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "metadata": self.metadata,
            "timestamp": self.timestamp
        }

    def __str__(self) -> str:
        if self.success:
            return f"Success: {str(self.output)[:500]}"
        return f"Error: {self.error}"


class BaseTool(ABC):
    """Base class for all tools."""

    name: str = "base_tool"
    description: str = "Base tool description"
    parameters: Dict[str, Any] = {}

    def __init__(self):
        self.logger = logging.getLogger(f"Tool.{self.name}")
        self.call_count = 0
        self.total_time = 0.0
        self.errors = 0

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """Execute the tool with given parameters."""
        pass

    def __call__(self, **kwargs) -> ToolResult:
        """Execute with timing and error handling."""
        start = time.time()
        self.call_count += 1

        try:
            result = self.execute(**kwargs)
            self.total_time += time.time() - start
            return result
        except Exception as e:
            self.errors += 1
            self.logger.error(f"Tool execution error: {e}")
            return ToolResult(False, None, str(e))

    def get_schema(self) -> Dict[str, Any]:
        """Get OpenAI-compatible function schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": [k for k, v in self.parameters.items() if v.get("required", False)]
                }
            }
        }

    def get_stats(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "call_count": self.call_count,
            "total_time": self.total_time,
            "avg_time": self.total_time / self.call_count if self.call_count > 0 else 0,
            "errors": self.errors
        }
