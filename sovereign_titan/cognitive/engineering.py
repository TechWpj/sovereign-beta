from __future__ import annotations

import ast
from typing import Any, Dict, List, Optional

from sovereign_titan.utils import INTERNAL_LOG

from sovereign_titan.cognitive.sandbox import Sandbox
from sovereign_titan.cognitive.truth_engine import TruthEngine


class EngineeringEngine:
    """
    Engineering Engine - Code generation, analysis, and execution.

    Combines:
    - Code generation with safety checks
    - Static analysis (AST)
    - Sandboxed execution
    - Truth Engine verification
    """

    def __init__(self, config: Dict[str, Any], sandbox: Sandbox, truth_engine: TruthEngine):
        self.config = config
        self.sandbox = sandbox
        self.truth_engine = truth_engine

        # Code templates
        self.templates: Dict[str, str] = {}

        # Statistics
        self.generations = 0
        self.executions = 0
        self.verifications = 0

        INTERNAL_LOG.info("EngineeringEngine", "Initialized")

    def analyze_code(self, code: str) -> Dict[str, Any]:
        """Perform static analysis on code."""
        analysis = {
            "syntax_valid": False,
            "imports": [],
            "functions": [],
            "classes": [],
            "complexity": 0,
            "issues": []
        }

        try:
            tree = ast.parse(code)
            analysis["syntax_valid"] = True

            for node in ast.walk(tree):
                # Collect imports
                if isinstance(node, ast.Import):
                    analysis["imports"].extend([a.name for a in node.names])
                elif isinstance(node, ast.ImportFrom):
                    analysis["imports"].append(node.module)

                # Collect function definitions
                elif isinstance(node, ast.FunctionDef):
                    analysis["functions"].append({
                        "name": node.name,
                        "args": [a.arg for a in node.args.args],
                        "line": node.lineno
                    })

                # Collect class definitions
                elif isinstance(node, ast.ClassDef):
                    analysis["classes"].append({
                        "name": node.name,
                        "bases": [getattr(b, 'id', str(b)) for b in node.bases],
                        "line": node.lineno
                    })

                # Complexity estimation (count control flow)
                elif isinstance(node, (ast.If, ast.For, ast.While, ast.Try,
                                       ast.With, ast.ExceptHandler)):
                    analysis["complexity"] += 1

            # Safety check
            is_safe, issues = self.sandbox.is_safe(code)
            if not is_safe:
                analysis["issues"].extend(issues)

        except SyntaxError as e:
            analysis["issues"].append(f"Syntax error: {e}")

        return analysis

    def generate_code(self, specification: str, language: str = "python",
                       model=None) -> Dict[str, Any]:
        """Generate code from specification using LLM if available."""
        self.generations += 1

        if model is None:
            return {
                "success": False,
                "code": "# No model available for code generation",
                "language": language,
                "specification": specification,
            }

        prompt = (
            f"Generate {language} code for the following specification:\n"
            f"{specification}\n\n"
            f"Output ONLY the code, no explanations or markdown fences."
        )
        code = model.generate(prompt=prompt, temperature=0.3, max_tokens=2048)

        analysis = self.analyze_code(code)
        return {
            "success": analysis["syntax_valid"],
            "code": code,
            "language": language,
            "specification": specification,
            "analysis": analysis,
        }

    def execute_code(self, code: str, inputs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute code through sandbox."""
        self.executions += 1
        return self.sandbox.execute(code, inputs=inputs)

    def verify_code(self, code: str, properties: List[str] = None) -> Dict[str, Any]:
        """Verify code properties using Truth Engine."""
        self.verifications += 1
        properties = properties or ["terminates", "no_division_by_zero"]

        results = {}
        for prop in properties:
            results[prop] = self.truth_engine.verify_code_property(code, prop)

        return {
            "code_length": len(code),
            "properties_checked": properties,
            "results": results
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get engineering engine statistics."""
        return {
            "generations": self.generations,
            "executions": self.executions,
            "verifications": self.verifications,
            "sandbox_stats": self.sandbox.get_stats(),
            "truth_stats": self.truth_engine.get_stats()
        }
