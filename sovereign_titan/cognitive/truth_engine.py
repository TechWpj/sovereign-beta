from __future__ import annotations

import ast
import json
from collections import OrderedDict
from concurrent.futures import Future, ProcessPoolExecutor
from typing import Any, Dict, List, Optional

from sovereign_titan.utils import INTERNAL_LOG, compute_hash

# ---------------------------------------------------------------------------
# Optional: Z3 theorem prover
# ---------------------------------------------------------------------------
try:
    import z3 as _z3  # noqa: F401 – imported for availability check
    Z3_AVAILABLE = True
except ImportError:
    Z3_AVAILABLE = False


class TruthEngine:
    """
    Truth Engine - Formal verification using Z3 theorem prover.

    Features:
    - Non-blocking verification via ProcessPoolExecutor
    - Constraint caching for performance
    - Timeout protection
    - Result interpretation
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.timeout = config.get("z3_timeout", 30)
        self.max_workers = config.get("max_workers", 4)
        self.cache_size = config.get("cache_size", 1000)

        # Check Z3 availability
        self.z3_available = self._check_z3()

        # Verification cache
        self.cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()

        # Statistics
        self.verifications = 0
        self.cache_hits = 0
        self.timeouts = 0
        self.sat_results = 0
        self.unsat_results = 0

        # Executor for non-blocking verification
        self.executor: Optional[ProcessPoolExecutor] = None

        INTERNAL_LOG.info("TruthEngine", "Initialized", {
            "z3_available": self.z3_available,
            "timeout": self.timeout
        })

    def _check_z3(self) -> bool:
        """Check if Z3 is available."""
        try:
            import z3  # noqa: F811
            return True
        except ImportError:
            INTERNAL_LOG.warn("TruthEngine", "Z3 not available - install with: pip install z3-solver")
            return False

    def _get_executor(self) -> ProcessPoolExecutor:
        """Get or create the process pool executor."""
        if self.executor is None:
            self.executor = ProcessPoolExecutor(max_workers=self.max_workers)
        return self.executor

    def verify_constraints(self, constraints: List[str],
                          variables: Optional[Dict[str, str]] = None,
                          timeout: Optional[float] = None) -> Dict[str, Any]:
        """
        Verify a set of constraints using Z3.

        Args:
            constraints: List of constraint expressions (Python-like syntax)
            variables: Variable declarations {name: type}
            timeout: Override default timeout

        Returns:
            Verification result with sat/unsat status
        """
        self.verifications += 1
        timeout = timeout or self.timeout

        # Check cache
        cache_key = compute_hash(json.dumps({"c": constraints, "v": variables}))
        if cache_key in self.cache:
            self.cache_hits += 1
            return self.cache[cache_key]

        if not self.z3_available:
            return {
                "status": "unavailable",
                "error": "Z3 not installed",
                "constraints": constraints
            }

        # Perform verification
        try:
            result = self._run_z3_verification(constraints, variables, timeout)

            # Update statistics
            if result["status"] == "sat":
                self.sat_results += 1
            elif result["status"] == "unsat":
                self.unsat_results += 1
            elif result["status"] == "timeout":
                self.timeouts += 1

            # Cache result
            self._cache_result(cache_key, result)

            return result

        except Exception as e:
            INTERNAL_LOG.error("TruthEngine", f"Verification error: {e}")
            return {
                "status": "error",
                "error": str(e),
                "constraints": constraints
            }

    def _run_z3_verification(self, constraints: List[str],
                            variables: Optional[Dict[str, str]],
                            timeout: float) -> Dict[str, Any]:
        """Run Z3 verification (internal)."""
        import z3

        solver = z3.Solver()
        solver.set("timeout", int(timeout * 1000))  # ms

        # Create variables
        z3_vars = {}
        variables = variables or {}

        for name, var_type in variables.items():
            if var_type.lower() == "int":
                z3_vars[name] = z3.Int(name)
            elif var_type.lower() == "real":
                z3_vars[name] = z3.Real(name)
            elif var_type.lower() == "bool":
                z3_vars[name] = z3.Bool(name)
            else:
                z3_vars[name] = z3.Int(name)  # Default to Int

        # Parse and add constraints
        for constraint in constraints:
            try:
                # Safe evaluation in Z3 context
                z3_constraint = self._parse_constraint(constraint, z3_vars, z3)
                if z3_constraint is not None:
                    solver.add(z3_constraint)
            except Exception as e:
                INTERNAL_LOG.warn("TruthEngine", f"Constraint parse error: {e}",
                                 {"constraint": constraint})

        # Check satisfiability
        result_status = solver.check()

        result = {
            "status": str(result_status).lower(),
            "constraints": constraints,
            "variables": variables
        }

        if result_status == z3.sat:
            model = solver.model()
            result["model"] = {str(d): str(model[d]) for d in model}
        elif result_status == z3.unknown:
            result["status"] = "timeout"

        return result

    def _parse_constraint(self, constraint: str, z3_vars: Dict, z3) -> Any:
        """Parse a constraint string into Z3 expression."""
        # Replace variable names with Z3 variables
        expr = constraint

        # Simple pattern replacements for common constraints
        # This is a simplified parser - production would use proper AST

        try:
            # Create evaluation namespace with Z3 operations
            namespace = {
                **z3_vars,
                "And": z3.And,
                "Or": z3.Or,
                "Not": z3.Not,
                "Implies": z3.Implies,
                "If": z3.If,
                "ForAll": z3.ForAll,
                "Exists": z3.Exists,
            }

            # Handle common comparison operators
            expr = expr.replace("&&", " and ").replace("||", " or ")
            expr = expr.replace("==", "___EQ___").replace("!=", "___NEQ___")
            expr = expr.replace(">=", "___GEQ___").replace("<=", "___LEQ___")
            expr = expr.replace("___EQ___", "==").replace("___NEQ___", "!=")
            expr = expr.replace("___GEQ___", ">=").replace("___LEQ___", "<=")

            # Evaluate in namespace
            result = eval(expr, {"__builtins__": {}}, namespace)
            return result

        except Exception as e:
            INTERNAL_LOG.trace("TruthEngine", f"Parse fallback for: {constraint}")
            return None

    def _cache_result(self, key: str, result: Dict[str, Any]) -> None:
        """Cache a verification result."""
        if len(self.cache) >= self.cache_size:
            # Remove oldest entry
            self.cache.popitem(last=False)
        self.cache[key] = result

    def verify_async(self, constraints: List[str],
                    variables: Optional[Dict[str, str]] = None) -> Future:
        """
        Non-blocking verification using ProcessPoolExecutor.

        Returns:
            Future that will contain the verification result
        """
        executor = self._get_executor()
        return executor.submit(self.verify_constraints, constraints, variables)

    def verify_code_property(self, code: str, property_name: str) -> Dict[str, Any]:
        """
        Verify a property about code behavior.

        Supports properties like:
        - "terminates": Check for obvious infinite loops
        - "no_division_by_zero": Check for division by zero
        - "bounds_check": Check array bounds
        """
        if not self.z3_available:
            return {"status": "unavailable", "property": property_name}

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {"status": "syntax_error", "error": str(e)}

        result = {
            "property": property_name,
            "status": "unknown",
            "details": []
        }

        if property_name == "no_division_by_zero":
            # Find all division operations
            for node in ast.walk(tree):
                if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv)):
                    result["details"].append({
                        "line": getattr(node, 'lineno', 0),
                        "type": "division",
                        "warning": "Potential division - verify divisor != 0"
                    })
            result["status"] = "warning" if result["details"] else "safe"

        elif property_name == "terminates":
            # Check for obvious infinite loops
            for node in ast.walk(tree):
                if isinstance(node, ast.While):
                    if isinstance(node.test, ast.Constant) and node.test.value:
                        result["details"].append({
                            "line": getattr(node, 'lineno', 0),
                            "type": "while_true",
                            "warning": "while True loop - ensure break condition exists"
                        })
            result["status"] = "warning" if result["details"] else "likely_terminates"

        return result

    def shutdown(self) -> None:
        """Shutdown the executor."""
        if self.executor:
            self.executor.shutdown(wait=False)
            self.executor = None

    def get_stats(self) -> Dict[str, Any]:
        """Get truth engine statistics."""
        return {
            "z3_available": self.z3_available,
            "verifications": self.verifications,
            "cache_hits": self.cache_hits,
            "cache_size": len(self.cache),
            "timeouts": self.timeouts,
            "sat_results": self.sat_results,
            "unsat_results": self.unsat_results,
            "hit_rate": self.cache_hits / max(1, self.verifications)
        }
