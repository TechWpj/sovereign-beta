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

    def execute(self, expression: str) -> ToolResult:
        import math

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
            # Sanitize expression
            expression = expression.replace('^', '**')

            # Evaluate safely
            result = eval(expression, {"__builtins__": {}}, allowed_names)

            return ToolResult(True, result, metadata={"expression": expression})
        except Exception as e:
            return ToolResult(False, None, f"Calculation error: {e}")
