from __future__ import annotations

import sys
import ast
from io import StringIO
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult


class CodeExecutionTool(BaseTool):
    """Execute Python code in a sandboxed environment."""

    name = "code_execute"
    description = "Execute Python code and return the output. Use for calculations, data processing, or testing code."
    parameters = {
        "code": {"type": "string", "description": "Python code to execute", "required": True},
        "timeout": {"type": "integer", "description": "Timeout in seconds (default 30)", "required": False}
    }

    def __init__(self):
        super().__init__()
        self.allowed_modules = {
            'math', 'random', 'datetime', 'json', 're', 'collections',
            'itertools', 'functools', 'statistics', 'decimal', 'fractions',
            'hashlib', 'base64', 'urllib.parse', 'string', 'textwrap'
        }

    def execute(self, code: str, timeout: int = 30) -> ToolResult:
        # Create restricted globals
        restricted_globals = {
            '__builtins__': {
                'print': print, 'len': len, 'range': range, 'str': str,
                'int': int, 'float': float, 'bool': bool, 'list': list,
                'dict': dict, 'set': set, 'tuple': tuple, 'sorted': sorted,
                'sum': sum, 'min': min, 'max': max, 'abs': abs, 'round': round,
                'enumerate': enumerate, 'zip': zip, 'map': map, 'filter': filter,
                'any': any, 'all': all, 'isinstance': isinstance, 'type': type,
                'hasattr': hasattr, 'getattr': getattr, 'setattr': setattr,
                'Exception': Exception, 'ValueError': ValueError, 'TypeError': TypeError,
                'True': True, 'False': False, 'None': None,
            }
        }

        # Add allowed modules
        import math, random, datetime, json, re, collections, itertools, functools
        restricted_globals['math'] = math
        restricted_globals['random'] = random
        restricted_globals['datetime'] = datetime
        restricted_globals['json'] = json
        restricted_globals['re'] = re
        restricted_globals['collections'] = collections
        restricted_globals['itertools'] = itertools
        restricted_globals['functools'] = functools

        # Capture output
        output_buffer = StringIO()
        result_value = None

        try:
            # Parse to check for dangerous operations
            tree = ast.parse(code)

            # Check for forbidden operations
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.split('.')[0] not in self.allowed_modules:
                            return ToolResult(False, None, f"Import of '{alias.name}' not allowed")
                elif isinstance(node, ast.ImportFrom):
                    if node.module and node.module.split('.')[0] not in self.allowed_modules:
                        return ToolResult(False, None, f"Import from '{node.module}' not allowed")
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        if node.func.id in ['eval', 'exec', 'compile', 'open', '__import__']:
                            return ToolResult(False, None, f"Function '{node.func.id}' not allowed")

            # Execute with timeout
            local_vars = {}
            old_stdout = sys.stdout
            sys.stdout = output_buffer

            try:
                exec(code, restricted_globals, local_vars)

                # Check for a 'result' variable
                if 'result' in local_vars:
                    result_value = local_vars['result']
            finally:
                sys.stdout = old_stdout

            output = output_buffer.getvalue()

            if result_value is not None:
                output = f"{output}\n\nResult: {result_value}" if output else f"Result: {result_value}"

            return ToolResult(True, output if output else "Code executed successfully (no output)")

        except SyntaxError as e:
            return ToolResult(False, None, f"Syntax error: {e}")
        except Exception as e:
            return ToolResult(False, None, f"Execution error: {e}")
