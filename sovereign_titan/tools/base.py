from __future__ import annotations

import concurrent.futures
import inspect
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
            return f"Success: {str(self.output)[:2000]}"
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

    def _sanitize_kwargs(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Filter and remap kwargs so they match the execute() signature.

        Handles two common LLM mistakes:
        1. Extra parameters the tool doesn't accept (e.g. site= on web_search)
        2. Wrong parameter names for a required arg (e.g. cmd= instead of command=)
        """
        sig = inspect.signature(self.execute)
        accepted = set(sig.parameters.keys())
        has_var_keyword = any(
            p.kind == inspect.Parameter.VAR_KEYWORD
            for p in sig.parameters.values()
        )

        # If execute() accepts **kwargs, pass everything through
        if has_var_keyword:
            return kwargs

        known = {k: v for k, v in kwargs.items() if k in accepted}
        extra = {k: v for k, v in kwargs.items() if k not in accepted}

        if extra:
            # Find required params that are still missing
            missing_required = []
            for name, param in sig.parameters.items():
                if param.default is inspect.Parameter.empty and name not in known:
                    missing_required.append(name)

            # If exactly one required param is missing and there is exactly one
            # extra value, assume the LLM used the wrong key name and remap it.
            if len(missing_required) == 1 and len(extra) >= 1:
                remap_key = missing_required[0]
                # Pick the first extra value (most likely the mis-named arg)
                donor_key = next(iter(extra))
                self.logger.warning(
                    "Remapping LLM kwarg '%s' -> '%s' for tool %s",
                    donor_key, remap_key, self.name,
                )
                known[remap_key] = extra.pop(donor_key)

            if extra:
                self.logger.warning(
                    "Dropping unknown kwargs %s for tool %s",
                    list(extra.keys()), self.name,
                )

        return known

    def __call__(self, **kwargs) -> ToolResult:
        """Execute with timing, kwarg sanitization, timeout, resource bounds, and error handling."""
        start = time.time()
        self.call_count += 1

        # Resolve timeout
        try:
            from sovereign_titan.tools.preflight import get_timeout
            timeout = get_timeout(self.name)
        except ImportError:
            timeout = 30

        try:
            clean_kwargs = self._sanitize_kwargs(kwargs)

            # Run execute() in a thread with timeout enforcement
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(self.execute, **clean_kwargs)
                result = future.result(timeout=timeout)

            elapsed = time.time() - start
            self.total_time += elapsed

            # Truncate output if resource bounds apply
            try:
                from sovereign_titan.tools.preflight import get_max_output
                max_chars = get_max_output(self.name)
                if max_chars and result.success and isinstance(result.output, str):
                    if len(result.output) > max_chars:
                        result.output = result.output[:max_chars] + f"\n... [truncated at {max_chars} chars]"
            except ImportError:
                pass

            return result
        except (concurrent.futures.TimeoutError, TimeoutError):
            self.errors += 1
            self.total_time += time.time() - start
            self.logger.error(f"Tool '{self.name}' timed out after {timeout}s")
            return ToolResult(False, None, f"Tool '{self.name}' timed out after {timeout}s")
        except Exception as e:
            self.errors += 1
            self.total_time += time.time() - start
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
