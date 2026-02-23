from __future__ import annotations

from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult


class CalculatorTool(BaseTool):
    """Perform mathematical calculations."""

    name = "calculator"
    description = "Perform mathematical calculations. Supports basic arithmetic, powers, roots, trig functions, etc."
    parameters = {
        "expression": {"type": "string", "description": "Mathematical expression to evaluate", "required": True}
    }

    # Patterns that indicate dangerous expressions
    _BLOCKED_PATTERNS = (
        '__', 'import', 'eval', 'exec', 'compile', 'open',
        'getattr', 'setattr', 'delattr', 'globals', 'locals',
        'vars', 'dir', 'type', 'class', 'lambda',
    )

    def execute(self, expression: str) -> ToolResult:
        import math

        # Block dangerous patterns before eval
        expr_lower = expression.lower().replace(' ', '')
        for pattern in self._BLOCKED_PATTERNS:
            if pattern in expr_lower:
                return ToolResult(False, None, f"Expression contains blocked pattern: '{pattern}'")

        # Block excessively long expressions (potential DoS)
        if len(expression) > 500:
            return ToolResult(False, None, "Expression too long (max 500 characters)")

        # Allowed names for evaluation
        allowed_names = {
            'abs': abs, 'round': round, 'min': min, 'max': max,
            'sum': sum, 'pow': pow,
            'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
            'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
            'sinh': math.sinh, 'cosh': math.cosh, 'tanh': math.tanh,
            'sqrt': math.sqrt, 'log': math.log, 'log10': math.log10,
            'log2': math.log2, 'exp': math.exp,
            'pi': math.pi, 'e': math.e, 'tau': math.tau,
            'floor': math.floor, 'ceil': math.ceil,
            'factorial': math.factorial, 'gcd': math.gcd,
            'degrees': math.degrees, 'radians': math.radians,
        }

        try:
            # Sanitize expression — only replace ^ when not part of hex literal
            if '0x' not in expression.lower():
                expression = expression.replace('^', '**')

            # Evaluate safely with restricted builtins
            result = eval(expression, {"__builtins__": {}}, allowed_names)

            return ToolResult(True, result, metadata={"expression": expression})
        except Exception as e:
            return ToolResult(False, None, f"Calculation error: {e}")
