"""DAG-Based Task Executor — parallel step execution with dependency tracking.

Uses the existing StepGraph infrastructure for dependency resolution and
asyncio for bounded-concurrency parallel execution.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Coroutine, Dict, Optional

from sovereign_titan.agents.step_graph import StepGraph, StepNode
from sovereign_titan import settings

logger = logging.getLogger("DAGExecutor")


class DAGExecutor:
    """Execute a StepGraph with bounded-concurrency parallelism.

    Steps whose dependencies are satisfied run concurrently, bounded by
    a configurable semaphore (default: TITAN_DAG_MAX_PARALLEL).

    Optionally auto-dumps step results to a ContextLedger and distills
    them via an ObservationDistiller before storage.
    """

    def __init__(self, max_parallel: Optional[int] = None) -> None:
        self._max_parallel = max_parallel or settings.TITAN_DAG_MAX_PARALLEL
        self._ledger = None     # Optional ContextLedger
        self._distiller = None  # Optional ObservationDistiller

    def set_ledger(self, ledger: Any) -> None:
        self._ledger = ledger

    def set_distiller(self, distiller: Any) -> None:
        self._distiller = distiller

    async def run(
        self,
        graph: StepGraph,
        step_fn: Callable[[StepNode, Dict[str, Any]], Coroutine[Any, Any, Any]],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute the DAG, running ready steps in parallel.

        Args:
            graph: The StepGraph to execute.
            step_fn: Async callable ``step_fn(node, context) -> result``.
            context: Shared mutable context dict (step results stored here).

        Returns:
            Dict with 'success', 'results', 'failed_steps', 'completed_steps'.
        """
        ctx = context if context is not None else {}
        semaphore = asyncio.Semaphore(self._max_parallel)
        results: Dict[str, Any] = {}
        failed_steps: list = []

        async def _run_step(node: StepNode) -> None:
            async with semaphore:
                graph.mark_running(node.id)
                logger.info("Running step %s: %s", node.id, node.description)
                try:
                    result = await step_fn(node, ctx)
                    graph.mark_completed(node.id, result)
                    results[node.id] = result
                    # Store result in context under each provided variable
                    for var in node.provides:
                        ctx[var] = result
                    # Auto-dump to ledger if available
                    self._dump_to_ledger(node, result)
                except Exception as exc:
                    error_msg = str(exc)
                    graph.mark_failed(node.id, error_msg)
                    failed_steps.append(node.id)
                    logger.error("Step %s failed: %s", node.id, error_msg)

        # Main scheduling loop
        pending_tasks: Dict[str, asyncio.Task] = {}
        max_iterations = len(graph.nodes) * 2 + 10  # safety bound

        for _ in range(max_iterations):
            # Launch all ready steps
            ready = graph.get_ready_steps()
            for step_id in ready:
                if step_id not in pending_tasks:
                    node = graph.get_step(step_id)
                    if node:
                        task = asyncio.create_task(_run_step(node))
                        pending_tasks[step_id] = task

            # If no tasks running and no ready steps, we're done or stuck
            active = [t for t in pending_tasks.values() if not t.done()]
            if not active:
                break

            # Wait for at least one task to complete
            done, _ = await asyncio.wait(active, return_when=asyncio.FIRST_COMPLETED)

            # Check if failed steps block all progress
            if failed_steps:
                remaining_ready = graph.get_ready_steps()
                active_count = sum(1 for t in pending_tasks.values() if not t.done())
                if not remaining_ready and active_count == 0:
                    logger.warning(
                        "DAG execution stalled: %d failed steps blocking progress",
                        len(failed_steps),
                    )
                    break

            if graph.all_completed():
                break

        completed_steps = [
            sid for sid, node in graph.nodes.items()
            if node.status == "completed"
        ]

        n_parallel = sum(
            1 for node in graph.nodes.values()
            if not node.requires
        )
        logger.info(
            "DAG execution complete: %d/%d steps completed (%d parallelizable)",
            len(completed_steps), len(graph.nodes), n_parallel,
        )

        # Update ledger status
        if self._ledger:
            status = f"{len(completed_steps)}/{len(graph.nodes)} steps completed"
            if failed_steps:
                status += f" ({len(failed_steps)} failed)"
            self._ledger.set_status(status)

        return {
            "success": len(failed_steps) == 0,
            "results": results,
            "context": ctx,
            "completed_steps": completed_steps,
            "failed_steps": failed_steps,
        }

    def _dump_to_ledger(self, node: StepNode, result: Any) -> None:
        """Optionally distill and dump a step result to the Context Ledger."""
        if not self._ledger:
            return
        try:
            text = str(result.output if hasattr(result, "output") else result)

            # Distill if available and content is long
            if self._distiller and len(text) > 1000:
                distilled = self._distiller.distill(
                    text,
                    tool_name=node.tool,
                    task=node.description,
                )
                if distilled:
                    text = distilled

            # Truncate to prevent huge ledger entries
            if len(text) > 2000:
                text = text[:1997] + "..."

            heading = f"Step {node.id}: {node.description}"
            self._ledger.append_filtered_data(heading, text)
        except Exception as exc:
            logger.debug("Ledger dump failed for step %s: %s", node.id, exc)
