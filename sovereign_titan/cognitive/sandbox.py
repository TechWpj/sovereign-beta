from __future__ import annotations

import ast
import json
import platform
import re
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan._compat import RESOURCE_AVAILABLE
from sovereign_titan.utils import INTERNAL_LOG


class Sandbox:
    """
    Secure Sandbox for code execution.

    Features:
    - Resource limits (CPU, memory, file descriptors) on Unix
    - Timeout protection (all platforms)
    - Import restrictions
    - Output capture via subprocess isolation
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.timeout = config.get("sandbox_timeout", 60)
        self.max_memory_mb = config.get("max_memory_mb", 512)
        self.max_cpu_time = config.get("max_cpu_time", 30)
        self.allowed_imports = set(config.get("allowed_imports", [
            "math", "json", "re", "datetime", "collections",
            "itertools", "functools", "typing", "dataclasses"
        ]))

        # Dangerous built-in function names
        self._blocked_calls = frozenset((
            'eval', 'exec', 'compile', 'open', '__import__',
            'getattr', 'setattr', 'delattr', 'globals', 'locals',
            'vars', 'breakpoint', 'input',
        ))

        # Dunder attributes used for sandbox escape
        self._blocked_attrs = frozenset((
            '__class__', '__bases__', '__subclasses__', '__mro__',
            '__globals__', '__builtins__', '__import__',
            '__dict__', '__init__', '__new__', '__del__',
            '__getattr__', '__setattr__', '__delattr__',
            '__getattribute__', '__reduce__', '__reduce_ex__',
            '__code__', '__func__', '__self__',
            '__loader__', '__spec__', '__path__', '__file__',
        ))

        # Execution statistics
        self.executions = 0
        self.successful = 0
        self.blocked = 0
        self.timeouts = 0

        INTERNAL_LOG.info("Sandbox", "Initialized", {
            "timeout": self.timeout,
            "max_memory_mb": self.max_memory_mb,
            "allowed_imports": len(self.allowed_imports)
        })

    def is_safe(self, code: str) -> Tuple[bool, List[str]]:
        """
        Check if code is safe to execute using AST validation.

        Walks the parsed syntax tree to catch dangerous operations
        regardless of source-level obfuscation (string concat, encoding, etc.).

        Returns:
            (is_safe, list_of_issues)
        """
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            issues.append(f"Syntax error: {e}")
            return False, issues

        for node in ast.walk(tree):
            # Block disallowed imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split('.')[0]
                    if root not in self.allowed_imports:
                        issues.append(f"Blocked import: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split('.')[0]
                    if root not in self.allowed_imports:
                        issues.append(f"Blocked import from: {node.module}")

            # Block dangerous function calls
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in self._blocked_calls:
                        issues.append(f"Blocked call: {node.func.id}()")
                # Block calls on dangerous module names (e.g. os.system())
                elif isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name):
                        mod_name = node.func.value.id
                        if mod_name not in self.allowed_imports:
                            issues.append(f"Blocked call: {mod_name}.{node.func.attr}()")

            # Block dunder attribute access (sandbox escape via chaining)
            elif isinstance(node, ast.Attribute):
                if node.attr in self._blocked_attrs:
                    issues.append(f"Blocked attribute access: .{node.attr}")
                # Block attribute access on disallowed module names
                elif isinstance(node.value, ast.Name):
                    mod_name = node.value.id
                    if mod_name not in self.allowed_imports and mod_name not in (
                        # Allow common safe variable names
                        'self', 'cls', 'result', 'data', 'x', 'y', 'z',
                        'i', 'j', 'k', 'n', 'm', 'v', 'obj', 'item',
                        'str', 'int', 'float', 'list', 'dict', 'set', 'tuple',
                        'True', 'False', 'None', 'print', 'len', 'range',
                        'enumerate', 'zip', 'map', 'filter', 'sorted',
                    ):
                        # Only flag if the name looks like a module (not blocked via
                        # allowed_imports means it could be a dangerous module)
                        pass  # We catch the call case above; bare attr access is less risky

        return len(issues) == 0, issues

    def execute(self, code: str, timeout: Optional[float] = None,
                inputs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute code in sandboxed environment.

        Args:
            code: Python code to execute
            timeout: Execution timeout
            inputs: Variables to inject into namespace

        Returns:
            Execution result with output, errors, and execution time
        """
        self.executions += 1
        timeout = timeout or self.timeout
        inputs = inputs or {}

        # Safety check
        is_safe, issues = self.is_safe(code)
        if not is_safe:
            self.blocked += 1
            return {
                "success": False,
                "blocked": True,
                "issues": issues,
                "output": None,
                "error": "Code blocked by safety check"
            }

        # Execute in subprocess with resource limits
        result = self._execute_sandboxed(code, timeout, inputs)

        if result["success"]:
            self.successful += 1
        elif result.get("timeout"):
            self.timeouts += 1

        return result

    def _execute_sandboxed(self, code: str, timeout: float,
                           inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute code in an isolated subprocess."""
        start_time = time.time()

        # Build a wrapper that sets resource limits on Unix
        escaped_code = code.replace("\\", "\\\\").replace('"', '\\"')
        inputs_json = json.dumps(inputs)

        if RESOURCE_AVAILABLE:
            resource_limits = f"""
import resource
resource.setrlimit(resource.RLIMIT_CPU, ({self.max_cpu_time}, {self.max_cpu_time}))
resource.setrlimit(resource.RLIMIT_AS, ({self.max_memory_mb * 1024 * 1024}, {self.max_memory_mb * 1024 * 1024}))
resource.setrlimit(resource.RLIMIT_NOFILE, (50, 50))
"""
        else:
            # Windows: no resource module; rely on subprocess timeout only
            resource_limits = "# Resource limits unavailable on this platform\n"

        wrapper_code = f'''
import sys
import json
{resource_limits}
_inputs = json.loads('{inputs_json}')
_output = None
_error = None

try:
    _namespace = {{**_inputs}}
    exec("""{escaped_code}""", _namespace)
    _output = {{k: str(v) for k, v in _namespace.items() if not k.startswith('_')}}
except Exception as e:
    _error = str(e)

print(json.dumps({{"output": _output, "error": _error}}))
'''

        try:
            proc = subprocess.Popen(
                [sys.executable, "-c", wrapper_code],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            stdout, stderr = proc.communicate(timeout=timeout)
            elapsed = time.time() - start_time

            try:
                result_data = json.loads(stdout.strip().split('\n')[-1])
                return {
                    "success": result_data["error"] is None,
                    "output": result_data["output"],
                    "error": result_data["error"],
                    "stderr": stderr,
                    "elapsed": elapsed,
                    "blocked": False,
                }
            except (json.JSONDecodeError, KeyError, IndexError):
                return {
                    "success": False,
                    "output": stdout,
                    "error": stderr or "Failed to parse execution result",
                    "elapsed": elapsed,
                    "blocked": False,
                }

        except subprocess.TimeoutExpired:
            proc.kill()
            return {
                "success": False,
                "timeout": True,
                "error": f"Execution timed out after {timeout}s",
                "elapsed": timeout,
                "blocked": False,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "elapsed": time.time() - start_time,
                "blocked": False,
            }

    def get_stats(self) -> Dict[str, Any]:
        """Get sandbox statistics."""
        return {
            "executions": self.executions,
            "successful": self.successful,
            "blocked": self.blocked,
            "timeouts": self.timeouts,
            "success_rate": self.successful / max(1, self.executions),
            "config": {
                "timeout": self.timeout,
                "max_memory_mb": self.max_memory_mb,
                "allowed_imports": len(self.allowed_imports),
            },
        }
