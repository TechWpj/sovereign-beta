"""Sequential MCTS Sandboxing — time-sliced code verification via TTC paths.

When Titan generates multiple Test-Time Compute (TTC) paths to solve a
code-verification problem, this module executes them **sequentially** in
isolated sandbox processes.  Each path's execution trace is completely
cleared from the active KV cache before moving to the next path,
preventing KV cache explosion on the 20GB GPU.

Flow:
  1. Model proposes N candidate code solutions (paths).
  2. For each path (A, B, C …):
     a. Execute the code in a sandboxed subprocess.
     b. Record stdout/stderr/success.
     c. Clear the path's prompt+response from the KV window.
  3. Evaluate all results — pick the mathematically/logically correct path.
  4. Return ONLY the winning path's answer to the main conversation.

Dependencies:
  - sovereign_titan.cognitive.sandbox.Sandbox  (subprocess isolation)
  - sovereign_titan.cognitive.model_nexus.ModelNexus  (LLM generation)
  - sovereign_titan.cognitive.gpu_scheduler.gpu_scheduler  (GPU access)
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("MCTSSandbox")


# ── Data structures ─────────────────────────────────────────────────

@dataclass
class MCTSPath:
    """A single candidate solution path."""
    id: str                          # "A", "B", "C", …
    code: str                        # The code solution
    reasoning: str = ""              # Model's reasoning for this path
    stdout: str = ""                 # Sandbox stdout
    stderr: str = ""                 # Sandbox stderr
    success: bool = False            # Did execution succeed?
    score: float = 0.0               # Evaluation score (0.0–1.0)
    execution_time: float = 0.0      # Wall-clock seconds


@dataclass
class MCTSResult:
    """Result of a full MCTS evaluation run."""
    winning_path: Optional[MCTSPath] = None
    all_paths: List[MCTSPath] = field(default_factory=list)
    total_time: float = 0.0
    paths_evaluated: int = 0
    paths_succeeded: int = 0


# ── Constants ────────────────────────────────────────────────────────

_DEFAULT_NUM_PATHS = 3
_SANDBOX_TIMEOUT = 30          # seconds per path execution
_MAX_CODE_LENGTH = 8192        # chars — reject absurdly long solutions
_PATH_LABELS = "ABCDEFGHIJ"


# ── Path generation prompt ───────────────────────────────────────────

_PATH_GEN_PROMPT = """\
You are solving a code-verification problem. Generate exactly {n} \
DISTINCT solution approaches.

Problem:
{problem}

For each approach, output in this exact format:

[PATH A]
REASONING: <brief explanation of approach>
```python
<code>
```

[PATH B]
REASONING: <brief explanation of approach>
```python
<code>
```

Rules:
- Each path MUST be a complete, runnable Python script.
- Each path MUST print its final answer to stdout.
- Use DIFFERENT algorithms or strategies for each path.
- Do NOT import os, sys, subprocess, or any system modules.
"""


# ── Evaluation prompt ────────────────────────────────────────────────

_EVAL_PROMPT = """\
You are evaluating {n} solution paths for correctness.

Problem: {problem}

{results_block}

Which path produced the CORRECT answer? Consider:
1. Did the code execute without errors?
2. Is the output mathematically/logically correct?
3. Is the reasoning sound?

Reply with ONLY the path letter (A, B, C, etc.) of the best solution, \
or NONE if all paths failed.

WINNER: """


# ── MCTS Sandbox Engine ─────────────────────────────────────────────

class MCTSSandboxEngine:
    """Sequential MCTS sandbox for code verification.

    Usage::

        engine = MCTSSandboxEngine(model_nexus)
        result = engine.evaluate(
            problem="Find all primes below 100",
            num_paths=3,
        )
        if result.winning_path:
            print(result.winning_path.stdout)
    """

    def __init__(self, model: Any = None):
        """
        Args:
            model: ModelNexus instance for LLM generation.
        """
        self._model = model
        self._sandbox = self._create_sandbox()
        self._stats = {
            "total_evaluations": 0,
            "total_paths_run": 0,
            "total_successes": 0,
            "total_time": 0.0,
        }

    @staticmethod
    def _create_sandbox():
        """Create a fresh sandbox for code execution."""
        from sovereign_titan.cognitive.sandbox import Sandbox
        return Sandbox({
            "sandbox_timeout": _SANDBOX_TIMEOUT,
            "max_memory_mb": 256,
            "max_cpu_time": _SANDBOX_TIMEOUT,
            "allowed_imports": [
                "math", "random", "datetime", "json", "re",
                "collections", "itertools", "functools",
                "statistics", "decimal", "fractions",
                "hashlib", "base64", "string", "textwrap",
                "typing", "dataclasses",
            ],
        })

    # ── Public API ───────────────────────────────────────────────

    def evaluate(
        self,
        problem: str,
        num_paths: int = _DEFAULT_NUM_PATHS,
        system_prompt: Optional[str] = None,
    ) -> MCTSResult:
        """Run sequential MCTS evaluation on a code problem.

        Args:
            problem: The problem statement to solve.
            num_paths: Number of candidate paths to generate (1–10).
            system_prompt: Optional system prompt for path generation.

        Returns:
            MCTSResult with the winning path and all evaluated paths.
        """
        num_paths = max(1, min(num_paths, len(_PATH_LABELS)))
        start_time = time.time()
        self._stats["total_evaluations"] += 1

        logger.info(
            "MCTS evaluation starting: %d paths for: %s",
            num_paths, problem[:80],
        )

        # Phase 1: Generate candidate paths
        paths = self._generate_paths(problem, num_paths, system_prompt)
        if not paths:
            logger.warning("MCTS: No paths generated")
            return MCTSResult(total_time=time.time() - start_time)

        # Phase 2: Execute each path sequentially with KV isolation
        for path in paths:
            self._execute_path_isolated(path)
            self._stats["total_paths_run"] += 1
            if path.success:
                self._stats["total_successes"] += 1

        # Phase 3: Evaluate results and pick winner
        winner = self._evaluate_paths(paths, problem, system_prompt)

        elapsed = time.time() - start_time
        self._stats["total_time"] += elapsed

        result = MCTSResult(
            winning_path=winner,
            all_paths=paths,
            total_time=elapsed,
            paths_evaluated=len(paths),
            paths_succeeded=sum(1 for p in paths if p.success),
        )

        logger.info(
            "MCTS evaluation complete: %d/%d succeeded, winner=%s, %.1fs",
            result.paths_succeeded, result.paths_evaluated,
            winner.id if winner else "NONE",
            elapsed,
        )

        return result

    # ── Path Generation ──────────────────────────────────────────

    def _generate_paths(
        self,
        problem: str,
        num_paths: int,
        system_prompt: Optional[str],
    ) -> List[MCTSPath]:
        """Generate N candidate solution paths via the LLM.

        Each generation uses a fresh prompt — no accumulated KV state.
        """
        if self._model is None:
            logger.error("MCTS: No model available for path generation")
            return []

        prompt = _PATH_GEN_PROMPT.format(n=num_paths, problem=problem)

        try:
            response = self._model.generate(
                prompt=prompt,
                system=system_prompt,
                temperature=0.8,   # Higher temp for diversity
                max_tokens=4096,
                stop_sequences=None,
                priority="normal",
            )
        except Exception as exc:
            logger.error("MCTS path generation failed: %s", exc)
            return []

        # Parse the response into individual paths
        return self._parse_paths(response, num_paths)

    def _parse_paths(self, response: str, expected: int) -> List[MCTSPath]:
        """Extract code paths from the model's response."""
        paths: List[MCTSPath] = []

        # Match [PATH X] blocks
        pattern = re.compile(
            r'\[PATH\s+([A-J])\]\s*'
            r'(?:REASONING:\s*(.+?))?'
            r'```(?:python)?\s*\n(.+?)```',
            re.DOTALL | re.IGNORECASE,
        )

        for match in pattern.finditer(response):
            label = match.group(1).upper()
            reasoning = (match.group(2) or "").strip()
            code = match.group(3).strip()

            if len(code) > _MAX_CODE_LENGTH:
                logger.warning("MCTS: Path %s code too long (%d chars), skipping", label, len(code))
                continue

            paths.append(MCTSPath(
                id=label,
                code=code,
                reasoning=reasoning,
            ))

        # Fallback: if structured parsing failed, try to extract any
        # fenced code blocks and assign labels
        if not paths:
            code_blocks = re.findall(
                r'```(?:python)?\s*\n(.+?)```',
                response, re.DOTALL,
            )
            for i, code in enumerate(code_blocks[:expected]):
                code = code.strip()
                if code and len(code) <= _MAX_CODE_LENGTH:
                    paths.append(MCTSPath(
                        id=_PATH_LABELS[i],
                        code=code,
                    ))

        logger.info("MCTS: Parsed %d paths from model response", len(paths))
        return paths

    # ── Sequential Execution with KV Isolation ───────────────────

    def _execute_path_isolated(self, path: MCTSPath) -> None:
        """Execute a single path in the sandbox.

        This runs in a completely isolated subprocess — no shared KV
        state with previous paths or the main conversation context.
        The sandbox subprocess terminates after execution, automatically
        freeing all memory associated with this path's trace.
        """
        logger.debug("MCTS: Executing path %s (%d chars)", path.id, len(path.code))
        start = time.time()

        try:
            # Safety check
            is_safe, issues = self._sandbox.is_safe(path.code)
            if not is_safe:
                path.stderr = f"Safety check failed: {'; '.join(issues)}"
                path.success = False
                logger.warning("MCTS: Path %s failed safety: %s", path.id, issues)
                return

            # Execute in sandbox subprocess
            result = self._sandbox.execute(path.code)

            path.stdout = (result.get("output", "") or "").strip()
            path.stderr = (result.get("error", "") or "").strip()
            path.success = result.get("success", False)
            path.execution_time = time.time() - start

            logger.debug(
                "MCTS: Path %s %s in %.1fs | stdout=%s",
                path.id,
                "succeeded" if path.success else "failed",
                path.execution_time,
                path.stdout[:100] if path.stdout else "(empty)",
            )

        except Exception as exc:
            path.stderr = f"Execution error: {exc}"
            path.success = False
            path.execution_time = time.time() - start
            logger.error("MCTS: Path %s crashed: %s", path.id, exc)

        # KV Cache Isolation: The subprocess is now dead.
        # No tokens from this path's code or output remain in any
        # active KV cache.  The main model's KV state is untouched
        # because we never fed this path's code into the LLM context.

    # ── Evaluation ───────────────────────────────────────────────

    def _evaluate_paths(
        self,
        paths: List[MCTSPath],
        problem: str,
        system_prompt: Optional[str],
    ) -> Optional[MCTSPath]:
        """Evaluate all paths and select the winner.

        Uses a two-stage approach:
          1. Heuristic scoring (fast, no LLM call).
          2. LLM-based tie-breaking if multiple paths succeeded.
        """
        succeeded = [p for p in paths if p.success and p.stdout]

        if not succeeded:
            logger.warning("MCTS: All paths failed — no winner")
            return None

        if len(succeeded) == 1:
            succeeded[0].score = 1.0
            return succeeded[0]

        # Heuristic scoring
        for p in succeeded:
            p.score = self._heuristic_score(p)

        # Sort by score descending
        succeeded.sort(key=lambda p: p.score, reverse=True)

        # If clear winner (>0.2 gap), use heuristic
        if len(succeeded) >= 2 and (succeeded[0].score - succeeded[1].score) > 0.2:
            logger.info(
                "MCTS: Heuristic winner: Path %s (score=%.2f)",
                succeeded[0].id, succeeded[0].score,
            )
            return succeeded[0]

        # LLM tie-breaking — fresh prompt, no KV contamination
        return self._llm_evaluate(succeeded, problem, system_prompt)

    def _heuristic_score(self, path: MCTSPath) -> float:
        """Score a path without LLM calls.

        Higher is better. Considers:
          - Execution success (+0.4)
          - Has output (+0.2)
          - No stderr warnings (+0.1)
          - Output is numeric/concrete (+0.1)
          - Concise output (+0.1)
          - Fast execution (+0.1)
        """
        score = 0.0

        if path.success:
            score += 0.4

        if path.stdout:
            score += 0.2

        if not path.stderr:
            score += 0.1

        # Concrete output (numeric, list, structured)
        output = path.stdout.strip()
        if output and re.match(r'^[\d\.\-\+eE,\s\[\]\(\)]+$', output):
            score += 0.1

        # Concise (under 500 chars = likely a direct answer)
        if output and len(output) < 500:
            score += 0.1

        # Fast execution (under 5s)
        if path.execution_time < 5.0:
            score += 0.1

        return min(score, 1.0)

    def _llm_evaluate(
        self,
        paths: List[MCTSPath],
        problem: str,
        system_prompt: Optional[str],
    ) -> Optional[MCTSPath]:
        """Use LLM to break ties between successful paths.

        Uses a fresh, minimal prompt — no accumulated context.
        """
        if self._model is None:
            # Fall back to highest heuristic score
            return paths[0] if paths else None

        # Build results block
        results_lines = []
        for p in paths:
            results_lines.append(
                f"[PATH {p.id}]\n"
                f"Reasoning: {p.reasoning}\n"
                f"Output: {p.stdout[:500]}\n"
                f"Errors: {p.stderr[:200] if p.stderr else 'None'}\n"
            )
        results_block = "\n".join(results_lines)

        prompt = _EVAL_PROMPT.format(
            n=len(paths),
            problem=problem,
            results_block=results_block,
        )

        try:
            response = self._model.generate(
                prompt=prompt,
                system=system_prompt,
                temperature=0.1,   # Low temp for deterministic eval
                max_tokens=32,     # Just need a letter
                stop_sequences=["\n"],
                priority="normal",
            )
        except Exception as exc:
            logger.error("MCTS: LLM evaluation failed: %s", exc)
            return paths[0] if paths else None

        # Parse winner letter
        winner_letter = response.strip().upper()
        # Extract just the letter if there's extra text
        letter_match = re.search(r'([A-J])', winner_letter)
        if letter_match:
            winner_letter = letter_match.group(1)

        # Find matching path
        for p in paths:
            if p.id == winner_letter:
                p.score = 1.0
                logger.info("MCTS: LLM picked winner: Path %s", p.id)
                return p

        # LLM returned invalid — use heuristic fallback
        logger.warning(
            "MCTS: LLM returned invalid winner '%s', using heuristic",
            winner_letter,
        )
        return paths[0] if paths else None

    # ── Stats ────────────────────────────────────────────────────

    def get_stats(self) -> Dict[str, Any]:
        total = self._stats["total_paths_run"]
        return {
            **self._stats,
            "success_rate": (
                self._stats["total_successes"] / total if total > 0 else 0.0
            ),
            "avg_time_per_eval": (
                self._stats["total_time"] / self._stats["total_evaluations"]
                if self._stats["total_evaluations"] > 0 else 0.0
            ),
        }
