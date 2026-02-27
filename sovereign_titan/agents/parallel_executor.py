"""Parallel Step Executor — runs independent StepGraph nodes concurrently.

Uses StepGraph.get_ready_steps() to identify independent steps and executes
them concurrently via asyncio.gather.  Python controls all parallelism;
the LLM is never involved in flow control during parallel execution.
"""
from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

from sovereign_titan.agents.step_graph import StepGraph

if TYPE_CHECKING:
    from sovereign_titan.tools.registry import ToolRegistry

logger = logging.getLogger("ParallelExecutor")


class ParallelStepExecutor:
    """Execute StepGraph nodes in parallel where dependencies allow.

    Independent steps (no unmet dependencies) are run concurrently using
    asyncio.gather.  Steps with dependencies wait until their prerequisites
    complete.  All flow control is deterministic — Python handles ordering.

    Usage::

        executor = ParallelStepExecutor(tool_registry)
        results = await executor.execute(graph, variables)
    """

    def __init__(
        self,
        tool_registry: ToolRegistry,
        max_concurrent: int = 4,
    ):
        self.tools = tool_registry
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def _execute_step(
        self,
        graph: StepGraph,
        step_id: str,
        variables: Dict[str, Any],
        param_builder: Optional[Callable] = None,
    ) -> Dict[str, Any]:
        """Execute a single step, respecting the concurrency semaphore."""
        node = graph.get_step(step_id)
        if node is None:
            return {"step_id": step_id, "success": False, "error": "Unknown step"}

        async with self._semaphore:
            graph.mark_running(step_id)
            logger.info("Executing step '%s' (tool=%s)", step_id, node.tool)

            # Build params from template + variables
            params = dict(node.params_template)
            for key, val in params.items():
                if isinstance(val, str) and val.startswith("$"):
                    var_name = val[1:]
                    if var_name in variables:
                        params[key] = variables[var_name]

            # Allow custom param builder
            if param_builder:
                try:
                    params = param_builder(step_id, params, variables)
                except Exception as exc:
                    graph.mark_failed(step_id, str(exc))
                    return {"step_id": step_id, "success": False, "error": str(exc)}

            try:
                result = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: self.tools.execute(node.tool, **params)
                )
            except Exception as exc:
                graph.mark_failed(step_id, str(exc))
                logger.error("Step '%s' failed: %s", step_id, exc)
                return {"step_id": step_id, "success": False, "error": str(exc)}

            if result.success:
                graph.mark_completed(step_id, result.output)
                # Store provided variables
                for var_name in node.provides:
                    variables[var_name] = result.output
                return {
                    "step_id": step_id,
                    "success": True,
                    "output": result.output,
                }
            else:
                graph.mark_failed(step_id, result.error)
                return {
                    "step_id": step_id,
                    "success": False,
                    "error": result.error,
                }

    async def execute(
        self,
        graph: StepGraph,
        variables: Optional[Dict[str, Any]] = None,
        param_builder: Optional[Callable] = None,
    ) -> List[Dict[str, Any]]:
        """Execute all steps in the graph, parallelizing where possible.

        Steps with no unmet dependencies run concurrently.  After each
        batch completes, newly unblocked steps are identified and launched.

        Args:
            graph: The StepGraph to execute.
            variables: Shared variable dict for inter-step data passing.
            param_builder: Optional callable(step_id, params, variables)
                that returns final params for a step.

        Returns:
            List of result dicts, one per step executed.
        """
        if variables is None:
            variables = {}

        all_results: List[Dict[str, Any]] = []
        max_rounds = len(graph.nodes) + 1  # Safety bound

        for _ in range(max_rounds):
            ready = graph.get_ready_steps()
            if not ready:
                break

            logger.info("Launching %d parallel steps: %s", len(ready), ready)

            tasks = [
                self._execute_step(graph, sid, variables, param_builder)
                for sid in ready
            ]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)

            for r in batch_results:
                if isinstance(r, Exception):
                    all_results.append({"success": False, "error": str(r)})
                else:
                    all_results.append(r)

            if graph.all_completed():
                break

        return all_results
