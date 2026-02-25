from __future__ import annotations

import ast
import math
import operator
from typing import Any, Callable, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


# ---------------------------------------------------------------------------
# Safe AST-based math evaluator (no eval/exec)
# ---------------------------------------------------------------------------

_UNARY_OPS: Dict[type, Callable] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_BIN_OPS: Dict[type, Callable] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_CMP_OPS: Dict[type, Callable] = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}

# Allowed names — math constants and functions
_ALLOWED_NAMES: Dict[str, Any] = {
    # Constants
    'pi': math.pi, 'e': math.e, 'tau': math.tau, 'inf': math.inf,
    # Basic
    'abs': abs, 'round': round, 'min': min, 'max': max, 'pow': pow,
    # Trig
    'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
    'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
    'sinh': math.sinh, 'cosh': math.cosh, 'tanh': math.tanh,
    # Powers / logs
    'sqrt': math.sqrt, 'log': math.log, 'log10': math.log10,
    'log2': math.log2, 'exp': math.exp,
    # Rounding
    'floor': math.floor, 'ceil': math.ceil,
    # Combinatorics
    'factorial': math.factorial, 'gcd': math.gcd,
    # Conversion
    'degrees': math.degrees, 'radians': math.radians,
}


def _safe_eval_node(node: ast.AST) -> Any:
    """Recursively evaluate an AST node using only safe operations."""

    # Numeric / boolean / string literals
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float, complex, bool)):
            return node.value
        raise ValueError(f"Unsupported literal type: {type(node.value).__name__}")

    # Named constants and functions (pi, sin, etc.)
    if isinstance(node, ast.Name):
        if node.id in _ALLOWED_NAMES:
            return _ALLOWED_NAMES[node.id]
        raise ValueError(f"Unknown name: '{node.id}'")

    # Unary operators: -x, +x
    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
        return op_fn(_safe_eval_node(node.operand))

    # Binary operators: x + y, x ** y, etc.
    if isinstance(node, ast.BinOp):
        op_fn = _BIN_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Unsupported operator: {type(node.op).__name__}")
        left = _safe_eval_node(node.left)
        right = _safe_eval_node(node.right)
        # Guard against absurd exponents (DoS)
        if isinstance(node.op, ast.Pow):
            if isinstance(right, (int, float)) and abs(right) > 10000:
                raise ValueError("Exponent too large (max 10000)")
        return op_fn(left, right)

    # Comparisons: x < y, x == y
    if isinstance(node, ast.Compare):
        left = _safe_eval_node(node.left)
        for op, comparator in zip(node.ops, node.comparators):
            op_fn = _CMP_OPS.get(type(op))
            if op_fn is None:
                raise ValueError(f"Unsupported comparison: {type(op).__name__}")
            right = _safe_eval_node(comparator)
            if not op_fn(left, right):
                return False
            left = right
        return True

    # Function calls: sin(x), log(x, 10), max(a, b)
    if isinstance(node, ast.Call):
        func = _safe_eval_node(node.func)
        if not callable(func):
            raise ValueError(f"'{func}' is not callable")
        args = [_safe_eval_node(a) for a in node.args]
        if node.keywords:
            raise ValueError("Keyword arguments not supported")
        return func(*args)

    # Tuple: used for multi-arg calls like max(1, 2, 3)
    if isinstance(node, ast.Tuple):
        return tuple(_safe_eval_node(elt) for elt in node.elts)

    # Expression wrapper
    if isinstance(node, ast.Expression):
        return _safe_eval_node(node.body)

    raise ValueError(f"Unsupported expression: {type(node).__name__}")


class CalculatorTool(BaseTool):
    """Perform mathematical calculations."""

    name = "calculator"
    description = "Perform mathematical calculations. Supports basic arithmetic, powers, roots, trig functions, etc."
    parameters = {
        "expression": {"type": "string", "description": "Mathematical expression to evaluate", "required": True}
    }

    def execute(self, expression: str) -> ToolResult:
        # Block excessively long expressions (potential DoS)
        if len(expression) > 500:
            return ToolResult(False, None, "Expression too long (max 500 characters)")

        try:
            # Sanitize: ^ → ** (unless hex literal)
            if '0x' not in expression.lower():
                expression = expression.replace('^', '**')

            # Parse into AST and evaluate safely — no eval() used
            tree = ast.parse(expression, mode='eval')
            result = _safe_eval_node(tree)

            return ToolResult(True, result, metadata={"expression": expression})
        except SyntaxError as e:
            return ToolResult(False, None, f"Invalid expression: {e}")
        except Exception as e:
            return ToolResult(False, None, f"Calculation error: {e}")
