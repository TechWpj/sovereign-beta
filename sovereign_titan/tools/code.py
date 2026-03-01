from __future__ import annotations

import ast
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult
from sovereign_titan.cognitive.sandbox import Sandbox


class CodeExecutionTool(BaseTool):
    """Execute Python code in a sandboxed subprocess."""

    name = "code_execute"
    description = "Execute Python code and return the output. Use for calculations, data processing, or testing code."
    parameters = {
        "code": {"type": "string", "description": "Python code to execute", "required": True},
        "timeout": {"type": "integer", "description": "Timeout in seconds (default 30)", "required": False}
    }

    def __init__(self):
        super().__init__()
        self._sandbox = Sandbox({
            "sandbox_timeout": 30,
            "max_memory_mb": 512,
            "max_cpu_time": 30,
            "allowed_imports": [
                "math", "random", "datetime", "json", "re", "collections",
                "itertools", "functools", "statistics", "decimal", "fractions",
                "hashlib", "base64", "string", "textwrap", "typing",
                "dataclasses",
            ],
        })

    # Blocked import roots
    _BLOCKED_IMPORTS = frozenset((
        "os", "sys", "subprocess", "shutil", "socket",
        "ctypes", "signal", "importlib", "pickle",
        "marshal", "threading", "multiprocessing",
        "concurrent", "asyncio", "http", "urllib",
        "requests", "pathlib", "tempfile", "glob",
        "io", "builtins",
    ))

    # Blocked built-in function calls
    _BLOCKED_CALLS = frozenset((
        'eval', 'exec', 'compile', 'open', '__import__',
        'getattr', 'setattr', 'delattr', 'globals', 'locals',
        'vars', 'dir', 'type', 'breakpoint', 'input',
    ))

    # Blocked dunder attribute names (sandbox escape via attribute chaining)
    _BLOCKED_ATTRS = frozenset((
        '__class__', '__bases__', '__subclasses__', '__mro__',
        '__globals__', '__builtins__', '__import__',
        '__dict__', '__init__', '__new__', '__del__',
        '__getattr__', '__setattr__', '__delattr__',
        '__getattribute__', '__reduce__', '__reduce_ex__',
        '__code__', '__func__', '__self__', '__module__',
        '__qualname__', '__wrapped__', '__loader__',
        '__spec__', '__path__', '__file__',
    ))

    def execute(self, code: str, timeout: int = 30, language: str = "python") -> ToolResult:
        # Pre-check: block dangerous AST patterns before handing to sandbox
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split('.')[0]
                        if root in self._BLOCKED_IMPORTS:
                            return ToolResult(False, None, f"Import of '{alias.name}' not allowed")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        root = node.module.split('.')[0]
                        if root in self._BLOCKED_IMPORTS:
                            return ToolResult(False, None, f"Import from '{node.module}' not allowed")
                elif isinstance(node, ast.Attribute):
                    # Block dunder attribute access — prevents sandbox
                    # escapes like ().__class__.__bases__[0].__subclasses__()
                    if node.attr in self._BLOCKED_ATTRS:
                        return ToolResult(False, None, f"Access to '{node.attr}' not allowed")
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        if node.func.id in self._BLOCKED_CALLS:
                            return ToolResult(False, None, f"Function '{node.func.id}' not allowed")
        except SyntaxError as e:
            return ToolResult(False, None, f"Syntax error: {e}")

        # Execute in sandbox subprocess
        result = self._sandbox.execute(code, timeout=timeout)

        if result.get("blocked"):
            return ToolResult(False, None, f"Code blocked: {result.get('issues', result.get('error'))}")

        if result["success"]:
            output = result.get("output")
            if isinstance(output, dict):
                # Filter out builtins/internals
                filtered = {k: v for k, v in output.items()
                            if not k.startswith('__')}
                display = "\n".join(f"{k} = {v}" for k, v in filtered.items())
                return ToolResult(True, display if display else "Code executed successfully (no output)")
            return ToolResult(True, str(output) if output else "Code executed successfully (no output)")

        return ToolResult(False, None, result.get("error", "Unknown execution error"))
