"""Claude Code CLI tool — delegate coding tasks to Claude Code (claude -p).

Supports two modes:
- ``direct``: original behavior — runs Claude inline, applies changes to live codebase
- ``propose`` (default): creates an isolated git worktree, runs Claude there,
  captures the diff and test results, then stores a Proposal for user review.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from sovereign_titan import settings
from sovereign_titan.tools.base import BaseTool, ToolResult

logger = logging.getLogger("ClaudeCodeTool")

# Environment variable used as a recursion guard
_RECURSION_ENV_VAR = "SOVEREIGN_TITAN_CLAUDE_CODE_ACTIVE"

# Default CLI path (WinGet-installed location)
_DEFAULT_CLI_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", ""),
    "Microsoft", "WinGet", "Links", "claude.exe",
)

_VALID_MODELS = {"sonnet", "opus", "haiku"}

_BUDGET_MIN = 0.01
_BUDGET_MAX = 25.0

_TIMEOUT = 600  # 10 minutes (direct mode)
_MAX_OUTPUT_CHARS = 50_000

# Enhanced prompt suffix injected in propose mode
_PROPOSE_PROMPT_SUFFIX = (
    "\n\n--- RULES FOR SOVEREIGN TITAN CHANGES ---\n"
    "\n"
    "## Step 0 — Read the Architecture Doc\n"
    "Before making ANY changes, read `sovereign_titan/ARCHITECTURE.md`.\n"
    "It describes the real system architecture. Do NOT guess.\n"
    "\n"
    "## Architecture Understanding (must-know facts)\n"
    "- Titan uses 3 SEPARATE specialist GGUF models (tool_calling=Qwen2.5-3B, "
    "reasoning=Phi-4-mini, coding=Qwen2.5-Coder-3B) managed by ModelFleet.\n"
    "  This is NOT a Mixture-of-Experts. Do NOT add MoE layers or routing logic.\n"
    "- Inference runs on LlamaCppBackend via HIP/ROCm (AMD RX 7900 XT). Never Vulkan.\n"
    "- The ReAct agent has a 5-tier routing priority: fast_launch → execution_path "
    "→ dag_execution → fast_answer → normal ReAct loop.\n"
    "- GBNF grammar constrains ReAct output format (Phase 2, feature-flagged).\n"
    "- 28+ tools registered in ToolRegistry, each inheriting BaseTool.\n"
    "\n"
    "## Change Constraints\n"
    "1. Make minimal, focused changes — do not refactor unrelated code.\n"
    "2. Add or update tests for every change; run the full test suite "
    "(pytest tests/ -x -q) and ensure all 931+ tests pass.\n"
    "3. Follow existing import patterns: relative imports within packages, "
    "absolute imports from sovereign_titan.\n"
    "4. Follow existing class patterns: tools inherit BaseTool, backends "
    "inherit InferenceBackend, etc.\n"
    "5. Handle errors gracefully — never crash the server. Use try/except "
    "with logging, return ToolResult(success=False, error_msg=...) on failure.\n"
    "6. Feature-flag new behaviors with settings (TITAN_*) so they can be "
    "disabled without code changes.\n"
    "7. Add docstrings and type annotations to new public functions/classes.\n"
    "\n"
    "## DO NOT MODIFY (will break critical systems)\n"
    "- `kernel/v100.py`, `kernel/v101.py` — core kernel, carefully audited\n"
    "- `settings.py` default values — add NEW settings instead of changing defaults\n"
    "- `REACT_SYSTEM_PROMPT` in `agents/react.py` — carefully tuned prompt\n"
    "- The 3-specialist model architecture — no MoE layers, no ModelFleet "
    "routing changes, no model merging\n"
    "- Tool registry default tool list — unless adding a genuinely new tool\n"
    "\n"
    "## Architecture Documentation (MANDATORY)\n"
    "After making ANY code changes, you MUST update `sovereign_titan/ARCHITECTURE.md`:\n"
    "- New module → add subsection with: file path, purpose, API, depends on, "
    "depended on by, feature flag, future integration notes.\n"
    "- Modified module → update its description.\n"
    "- New settings/flags → add to Section 11.\n"
    "- Append to the Changelog at the bottom.\n"
    "\n"
    "## Information Sources\n"
    "- Read `sovereign_titan/ARCHITECTURE.md` FIRST — single source of truth.\n"
    "- Check `https://github.com/TechWpj/sovereign` for recent commits/issues "
    "using `gh` CLI or `git log`.\n"
    "- Do NOT web search for project information — everything is local.\n"
    "\n"
    "## Output Format\n"
    "After completing the task, output these blocks:\n"
    "SUMMARY: <one-line summary of what changed>\n"
    "ANALYSIS: <brief explanation of the approach and any trade-offs>\n"
    "TESTS: <list of new/modified test files and what they cover>\n"
)


class ClaudeCodeTool(BaseTool):
    """Delegate coding tasks to the Claude Code CLI (claude -p).

    Runs ``claude -p`` as a subprocess, passing the prompt via stdin.
    In propose mode, changes are made in an isolated git worktree and
    returned as a reviewable Proposal.
    """

    name = "claude_code"
    description = (
        "Delegate a coding task to Claude Code CLI. It can write, edit, "
        "debug, refactor, and test code autonomously. Changes are captured "
        "as a proposal for review (default) or applied directly. Provide a "
        "clear prompt describing what you want done."
    )
    parameters: Dict[str, Any] = {
        "prompt": {
            "type": "string",
            "description": "Coding task description to send to Claude Code",
            "required": True,
        },
        "working_dir": {
            "type": "string",
            "description": "Working directory for the task (default: current dir)",
        },
        "model": {
            "type": "string",
            "enum": ["sonnet", "opus", "haiku"],
            "description": "Claude model to use (default: sonnet)",
        },
        "max_budget": {
            "type": "number",
            "description": "Max spend in USD for this task (default: 5.00, range 0.01–25.00)",
        },
        "allowed_tools": {
            "type": "string",
            "description": "Comma-separated list of allowed tools (optional)",
        },
        "mode": {
            "type": "string",
            "enum": ["propose", "direct"],
            "description": "propose = isolated worktree + review (default), direct = apply immediately",
        },
        "trigger": {
            "type": "string",
            "enum": ["user", "autonomous"],
            "description": "Who triggered this request (default: user)",
        },
    }

    def __init__(self, cli_path: str = "", proposal_manager: Any = None):
        super().__init__()
        self.cli_path = cli_path or _DEFAULT_CLI_PATH
        self._proposal_manager = proposal_manager

    def set_proposal_manager(self, pm: Any) -> None:
        """Wire the ProposalManager after construction."""
        self._proposal_manager = pm

    def execute(
        self,
        prompt: str = "",
        working_dir: str = "",
        model: str = "sonnet",
        max_budget: float = 5.0,
        allowed_tools: str = "",
        mode: str = "propose",
        trigger: str = "user",
    ) -> ToolResult:
        # 1. Validate prompt
        if not prompt or not prompt.strip():
            return ToolResult(False, None, "No prompt provided for Claude Code.")

        # 2. Recursion guard
        if os.environ.get(_RECURSION_ENV_VAR):
            return ToolResult(
                False, None,
                "Recursion detected: Claude Code is already running in this "
                "process tree. Cannot nest Claude Code invocations.",
            )

        # 3. Validate model
        if model not in _VALID_MODELS:
            return ToolResult(
                False, None,
                f"Invalid model '{model}'. Choose from: {', '.join(sorted(_VALID_MODELS))}",
            )

        # 4. Validate and clamp budget
        max_budget = max(_BUDGET_MIN, min(_BUDGET_MAX, max_budget))

        # 5. Resolve working directory
        if working_dir:
            working_dir = os.path.expanduser(working_dir)
            if not os.path.isdir(working_dir):
                return ToolResult(
                    False, None,
                    f"Working directory does not exist: {working_dir}",
                )
        else:
            working_dir = os.getcwd()

        # 6. Route to the right mode
        if mode == "propose":
            return self._execute_propose(
                prompt=prompt,
                working_dir=working_dir,
                model=model,
                max_budget=max_budget,
                allowed_tools=allowed_tools,
                trigger=trigger,
            )
        else:
            return self._execute_direct(
                prompt=prompt,
                working_dir=working_dir,
                model=model,
                max_budget=max_budget,
                allowed_tools=allowed_tools,
            )

    # ------------------------------------------------------------------
    # Direct mode (original behavior)
    # ------------------------------------------------------------------

    def _execute_direct(
        self,
        prompt: str,
        working_dir: str,
        model: str,
        max_budget: float,
        allowed_tools: str,
    ) -> ToolResult:
        """Run Claude Code directly in the working directory."""
        cli = self._resolve_cli()
        cmd = self._build_cmd(cli, model, allowed_tools)
        child_env = os.environ.copy()
        child_env[_RECURSION_ENV_VAR] = "1"

        logger.info(
            "Invoking Claude Code (direct): model=%s budget=$%.2f cwd=%s",
            model, max_budget, working_dir,
        )
        try:
            proc = subprocess.run(
                cmd,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=_TIMEOUT,
                cwd=working_dir,
                env=child_env,
            )
        except FileNotFoundError:
            return ToolResult(
                False, None,
                "Claude Code CLI not found. Ensure 'claude' is installed and on PATH.",
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, None, f"Claude Code timed out after {_TIMEOUT}s.")
        except Exception as exc:
            return ToolResult(False, None, f"Claude Code invocation failed: {exc}")

        return self._parse_direct_output(proc, model, working_dir)

    # ------------------------------------------------------------------
    # Propose mode (worktree isolation)
    # ------------------------------------------------------------------

    def _execute_propose(
        self,
        prompt: str,
        working_dir: str,
        model: str,
        max_budget: float,
        allowed_tools: str,
        trigger: str,
    ) -> ToolResult:
        """Run Claude Code in a git worktree, capture diff and tests as a Proposal."""
        # Lazy import to avoid circular dependency
        from sovereign_titan.self_improvement.proposals import ProposalManager, Proposal

        pm = self._proposal_manager
        if pm is None:
            try:
                pm = ProposalManager(repo_root=working_dir)
                self._proposal_manager = pm
            except Exception as exc:
                return ToolResult(False, None, f"Cannot initialize ProposalManager: {exc}")

        # Check pending cap
        if pm.pending_count() >= settings.TITAN_PROPOSALS_MAX_PENDING:
            return ToolResult(
                False, None,
                f"Too many pending proposals ({pm.pending_count()}). "
                "Approve or reject some first.",
            )

        import uuid as _uuid
        proposal_id = _uuid.uuid4().hex[:12]
        branch_name = f"proposal/{proposal_id}"
        worktree_base = Path(settings.TITAN_PROPOSALS_WORKTREE_BASE)
        worktree_base.mkdir(parents=True, exist_ok=True)
        worktree_path = worktree_base / proposal_id

        start_time = time.time()

        # 1. Create worktree + branch
        try:
            subprocess.run(
                ["git", "worktree", "add", "-b", branch_name,
                 str(worktree_path)],
                cwd=working_dir,
                capture_output=True, text=True, check=True, timeout=30,
            )
        except subprocess.CalledProcessError as exc:
            return ToolResult(
                False, None,
                f"Failed to create git worktree: {exc.stderr[:500]}",
            )

        try:
            # 2. Run Claude in the worktree
            enhanced_prompt = prompt + _PROPOSE_PROMPT_SUFFIX
            cli = self._resolve_cli()
            cmd = self._build_cmd(cli, model, allowed_tools)
            child_env = os.environ.copy()
            child_env[_RECURSION_ENV_VAR] = "1"

            timeout = settings.TITAN_PROPOSALS_CLAUDE_TIMEOUT
            logger.info(
                "Invoking Claude Code (propose): model=%s branch=%s worktree=%s",
                model, branch_name, worktree_path,
            )

            try:
                proc = subprocess.run(
                    cmd,
                    input=enhanced_prompt,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=str(worktree_path),
                    env=child_env,
                )
            except FileNotFoundError:
                return ToolResult(
                    False, None,
                    "Claude Code CLI not found. Ensure 'claude' is installed and on PATH.",
                )
            except subprocess.TimeoutExpired:
                return ToolResult(
                    False, None,
                    f"Claude Code timed out after {timeout}s in propose mode.",
                )

            # Parse Claude output
            result_text, cost_usd, duration_ms = self._parse_claude_output(proc)
            summary, analysis = self._parse_claude_summary(result_text)

            # 3. Capture diff
            diff_proc = subprocess.run(
                ["git", "diff", "HEAD"],
                cwd=str(worktree_path),
                capture_output=True, text=True, timeout=15,
            )
            diff = diff_proc.stdout or ""

            # Get list of changed files
            files_proc = subprocess.run(
                ["git", "diff", "HEAD", "--name-only"],
                cwd=str(worktree_path),
                capture_output=True, text=True, timeout=15,
            )
            files_changed = [
                f.strip() for f in files_proc.stdout.splitlines() if f.strip()
            ]

            # 4. Run tests in worktree
            test_results = self._run_tests_in_worktree(str(worktree_path))

            # 5. Commit changes in worktree (so branch can be merged later)
            if diff:
                subprocess.run(
                    ["git", "add", "-A"],
                    cwd=str(worktree_path),
                    capture_output=True, timeout=10,
                )
                subprocess.run(
                    ["git", "commit", "-m",
                     f"proposal({proposal_id}): {summary or prompt[:60]}"],
                    cwd=str(worktree_path),
                    capture_output=True, text=True, timeout=15,
                )

            duration = time.time() - start_time

            # 6. Store proposal
            if not diff and not files_changed:
                # Claude made no changes
                description = summary or "No changes made"
                status = "failed"
            else:
                description = summary or prompt[:100]
                status = "pending"

            proposal = pm.create(
                id=proposal_id,
                prompt=prompt,
                description=description,
                diff=diff,
                test_results=test_results,
                analysis=analysis or result_text[:500],
                status=status,
                trigger=trigger,
                model=model,
                cost_usd=cost_usd,
                duration=duration,
                branch_name=branch_name,
                files_changed=files_changed,
            )

            # Build user-facing result
            test_summary = "not run"
            if test_results:
                passed = test_results.get("passed", 0)
                failed = test_results.get("failed", 0)
                test_summary = f"{passed} passed, {failed} failed"

            output = (
                f"Proposal {proposal_id} created ({status}).\n"
                f"Description: {description}\n"
                f"Files changed: {len(files_changed)}\n"
                f"Tests: {test_summary}\n"
                f"Cost: ${cost_usd:.2f} | Duration: {duration:.0f}s\n"
                f"Review at: GET /v1/proposals/{proposal_id}"
            )

            return ToolResult(
                success=True,
                output=output,
                metadata={
                    "provider": "claude_code_cli",
                    "mode": "propose",
                    "proposal_id": proposal_id,
                    "model": model,
                    "cost_usd": cost_usd,
                    "duration": duration,
                    "files_changed": files_changed,
                    "test_results": test_results,
                    "status": status,
                },
            )

        finally:
            # 7. Always clean up worktree
            self._cleanup_worktree_safe(worktree_path, working_dir)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _resolve_cli(self) -> str:
        cli = self.cli_path
        if not os.path.isfile(cli):
            cli = "claude"
        return cli

    def _build_cmd(self, cli: str, model: str, allowed_tools: str) -> List[str]:
        cmd = [
            cli, "-p",
            "--output-format", "json",
            "--model", model,
            "--max-turns", "50",
        ]
        if allowed_tools:
            cmd.extend(["--allowedTools", allowed_tools])
        return cmd

    def _parse_claude_output(self, proc: subprocess.CompletedProcess) -> tuple:
        """Parse JSON output from claude CLI, return (result_text, cost_usd, duration_ms)."""
        raw_output = proc.stdout or ""
        result_text = ""
        cost_usd = 0.0
        duration_ms = 0

        try:
            data = json.loads(raw_output)
            result_text = data.get("result", raw_output)
            cost_usd = data.get("cost_usd", 0.0)
            duration_ms = data.get("duration_ms", 0)
        except (json.JSONDecodeError, TypeError):
            result_text = raw_output

        if len(result_text) > _MAX_OUTPUT_CHARS:
            result_text = result_text[:_MAX_OUTPUT_CHARS] + \
                f"\n... [truncated at {_MAX_OUTPUT_CHARS} chars]"

        return result_text, cost_usd, duration_ms

    def _parse_claude_summary(self, text: str) -> tuple:
        """Extract SUMMARY and ANALYSIS from Claude's output."""
        summary = ""
        analysis = ""

        m = re.search(r'SUMMARY:\s*(.+?)(?:\n|$)', text)
        if m:
            summary = m.group(1).strip()

        m = re.search(r'ANALYSIS:\s*(.+?)(?:\n(?:SUMMARY|$)|$)', text, re.DOTALL)
        if m:
            analysis = m.group(1).strip()

        return summary, analysis

    def _run_tests_in_worktree(self, worktree_path: str) -> Dict[str, Any]:
        """Run pytest in the worktree and parse results."""
        tests_dir = os.path.join(worktree_path, "tests")
        if not os.path.isdir(tests_dir):
            return {"ran": False, "reason": "no tests/ directory"}

        try:
            proc = subprocess.run(
                ["python", "-m", "pytest", "tests/", "-x", "-q",
                 "--ignore=tests/test_automation_engine.py",
                 "--tb=short"],
                cwd=worktree_path,
                capture_output=True, text=True, timeout=300,
            )
        except subprocess.TimeoutExpired:
            return {"ran": True, "passed": 0, "failed": 0, "error": "timeout"}
        except Exception as exc:
            return {"ran": False, "reason": str(exc)}

        output = proc.stdout + proc.stderr
        passed = 0
        failed = 0

        # Parse pytest short summary: "815 passed, 2 failed"
        m = re.search(r'(\d+)\s+passed', output)
        if m:
            passed = int(m.group(1))
        m = re.search(r'(\d+)\s+failed', output)
        if m:
            failed = int(m.group(1))

        return {
            "ran": True,
            "passed": passed,
            "failed": failed,
            "exit_code": proc.returncode,
            "output_tail": output[-1000:] if output else "",
        }

    def _cleanup_worktree_safe(self, worktree_path: Path, repo_root: str) -> None:
        """Remove worktree directory (keep the branch for later merge)."""
        try:
            subprocess.run(
                ["git", "worktree", "remove", str(worktree_path), "--force"],
                cwd=repo_root,
                capture_output=True, text=True, timeout=15,
            )
        except Exception as exc:
            logger.debug("Worktree cleanup failed for %s: %s", worktree_path, exc)

    def _parse_direct_output(
        self, proc: subprocess.CompletedProcess, model: str, working_dir: str,
    ) -> ToolResult:
        """Parse output for direct mode (original behavior)."""
        raw_output = proc.stdout or ""
        stderr = proc.stderr or ""

        if proc.returncode != 0 and not raw_output:
            error_msg = stderr[:2000] if stderr else f"Exit code {proc.returncode}"
            return ToolResult(False, None, f"Claude Code failed: {error_msg}")

        result_text, cost_usd, duration_ms = self._parse_claude_output(proc)

        return ToolResult(
            success=True,
            output=result_text,
            metadata={
                "provider": "claude_code_cli",
                "mode": "direct",
                "model": model,
                "cost_usd": cost_usd,
                "duration_ms": duration_ms,
                "working_dir": working_dir,
                "exit_code": proc.returncode,
            },
        )
