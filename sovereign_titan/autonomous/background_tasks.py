"""Background Task Manager — queue and execute multi-step tasks asynchronously.

Tasks run via ReActAgent in the background, serialized with model_lock so
user chat and consciousness can interleave.
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan import settings
from sovereign_titan.cognitive.gpu_scheduler import gpu_scheduler, P1_NORMAL

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.cognitive.inner_monologue import InnerMonologue

logger = logging.getLogger("BackgroundTasks")


@dataclass
class BGTask:
    """A background task with its lifecycle state."""

    id: str
    description: str
    status: str = "queued"  # queued | running | completed | failed | cancelled
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[str] = None
    error: Optional[str] = None
    progress: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "result": self.result,
            "error": self.error,
            "progress": self.progress,
        }


class BackgroundTaskManager:
    """Queue and execute background tasks using ReActAgent.

    Risk Fix (Phase 3 — Concurrency Safety):
        Uses asyncio.Lock for all file I/O and shared-state mutations to
        prevent state collisions when background tasks run parallel to
        inline tasks.  A semaphore caps concurrent task execution.
    """

    def __init__(self, max_concurrent: int = 2) -> None:
        self._queue: asyncio.Queue[BGTask] = asyncio.Queue()
        self._tasks: Dict[str, BGTask] = {}
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._max_concurrent = max_concurrent

        self._model: Optional[ModelNexus] = None
        self._tool_registry: Optional[ToolRegistry] = None
        self._inner_monologue: Optional[InnerMonologue] = None

        self._progress_callbacks: List[Callable] = []
        self._completion_callbacks: List[Callable] = []

        # Concurrency safety primitives
        self._io_lock: asyncio.Lock = asyncio.Lock()
        self._semaphore: Optional[asyncio.Semaphore] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def start(
        self,
        model_nexus: ModelNexus,
        tool_registry: ToolRegistry,
        inner_monologue: Optional[InnerMonologue] = None,
    ) -> None:
        """Start the background task processor."""
        self._model = model_nexus
        self._tool_registry = tool_registry
        self._inner_monologue = inner_monologue
        self._running = True
        self._semaphore = asyncio.Semaphore(self._max_concurrent)
        self._task = asyncio.create_task(self._process_loop())
        logger.info(
            "Background task manager started (max_concurrent=%d)",
            self._max_concurrent,
        )

    async def stop(self) -> None:
        """Stop the processor."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Background task manager stopped")

    def submit(self, description: str) -> BGTask:
        """Submit a new background task. Returns the BGTask immediately."""
        task = BGTask(
            id=f"bg_{uuid.uuid4().hex[:12]}",
            description=description,
        )
        self._tasks[task.id] = task
        self._queue.put_nowait(task)
        logger.info("Task submitted: %s (%s)", task.id, description[:60])

        # Notify callbacks
        for cb in self._progress_callbacks:
            try:
                cb(task.id, {"type": "queued", "description": description})
            except Exception:
                pass

        return task

    def cancel(self, task_id: str) -> bool:
        """Cancel a queued task. Returns True if cancelled."""
        task = self._tasks.get(task_id)
        if not task or task.status != "queued":
            return False
        task.status = "cancelled"
        task.completed_at = time.time()
        return True

    def get(self, task_id: str) -> Optional[BGTask]:
        """Get a task by ID."""
        return self._tasks.get(task_id)

    def list_tasks(self, status_filter: Optional[str] = None) -> List[BGTask]:
        """List all tasks, optionally filtered by status."""
        tasks = list(self._tasks.values())
        if status_filter:
            tasks = [t for t in tasks if t.status == status_filter]
        return sorted(tasks, key=lambda t: t.created_at, reverse=True)

    def get_stats(self) -> Dict[str, Any]:
        """Return summary statistics."""
        statuses = {}
        for t in self._tasks.values():
            statuses[t.status] = statuses.get(t.status, 0) + 1
        return {
            "total": len(self._tasks),
            "queued": statuses.get("queued", 0),
            "running": statuses.get("running", 0),
            "completed": statuses.get("completed", 0),
            "failed": statuses.get("failed", 0),
        }

    def register_progress_callback(self, fn: Callable) -> None:
        """Register callback called with (task_id, step_event) for each step."""
        self._progress_callbacks.append(fn)

    def register_completion_callback(self, fn: Callable) -> None:
        """Register callback called with BGTask on complete/fail."""
        self._completion_callbacks.append(fn)

    # ------------------------------------------------------------------
    # Internal processor
    # ------------------------------------------------------------------

    async def _process_loop(self) -> None:
        """Process queued tasks with semaphore-controlled concurrency.

        Risk Fix (Phase 3): Instead of serial one-at-a-time processing,
        each task gets its own asyncio.Task guarded by a Semaphore so up
        to max_concurrent tasks run simultaneously without overwhelming
        the GPU or causing file I/O collisions.
        """
        while self._running:
            try:
                try:
                    task = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue

                if task.status == "cancelled":
                    continue

                # Launch task under semaphore — won't exceed max_concurrent
                asyncio.create_task(self._guarded_execute(task))

            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Process loop error: %s", exc)
                await asyncio.sleep(2)

    async def _guarded_execute(self, task: BGTask) -> None:
        """Execute a task under the concurrency semaphore."""
        async with self._semaphore:
            await self._execute_task(task)

    def _build_task_context(self) -> Optional[str]:
        """Gather recent thoughts and time context to pass to the agent."""
        parts: List[str] = []

        if self._inner_monologue:
            tc = self._inner_monologue.get_time_context()
            parts.append(
                f"Time: {tc['current_time']} ({tc['time_of_day']}, {tc['day_of_week']}). "
                f"Session uptime: {tc['session_uptime']}."
            )
            recent = self._inner_monologue.get_recent_thoughts(3)
            if recent:
                thought_lines = [f"- {t['text'][:100]}" for t in recent]
                parts.append("Recent thoughts:\n" + "\n".join(thought_lines))

        return "\n".join(parts) if parts else None

    async def _execute_task(self, task: BGTask) -> None:
        """Execute a single task using a fresh ReActAgent with timeout.

        Risk Fix (Phase 3 — Concurrency Safety):
            Shared-state mutations (task status, progress) and file I/O
            are guarded by _io_lock to prevent corruption when multiple
            background tasks run concurrently.  Synchronous agent work
            is offloaded via run_in_executor to avoid blocking the loop.
        """
        from sovereign_titan.agents.react import ReActAgent

        async with self._io_lock:
            task.status = "running"
            task.started_at = time.time()
        logger.info("Executing task %s: %s", task.id, task.description[:60])

        # Notify progress
        for cb in self._progress_callbacks:
            try:
                cb(task.id, {"type": "running", "description": task.description})
            except Exception:
                pass

        loop = asyncio.get_event_loop()
        timeout = settings.TITAN_BG_TASK_TIMEOUT

        try:
            agent = ReActAgent(
                self._model,
                self._tool_registry,
                max_iterations=15,
                inner_monologue=self._inner_monologue,
            )

            # Build context from recent thoughts + time
            context = self._build_task_context()
            gen = agent.run_streaming(task.description, context=context)

            def _next(g):
                try:
                    return next(g)
                except StopIteration:
                    return None

            async def _run_agent():
                answer_text = ""
                while True:
                    # Acquire GPU at P1 (normal) priority for background tasks
                    async with gpu_scheduler.acquire(P1_NORMAL):
                        step = await loop.run_in_executor(None, _next, gen)

                    if step is None:
                        break

                    # Guard shared-state mutation with lock
                    async with self._io_lock:
                        task.progress.append(step)

                    # Broadcast progress
                    for cb in self._progress_callbacks:
                        try:
                            cb(task.id, step)
                        except Exception:
                            pass

                    if step["type"] == "answer":
                        answer_text = step["content"]
                        break

                return answer_text

            # Apply timeout
            answer_text = await asyncio.wait_for(_run_agent(), timeout=timeout)

            async with self._io_lock:
                task.status = "completed"
                task.completed_at = time.time()
                task.result = answer_text
            logger.info("Task %s completed", task.id)

        except asyncio.TimeoutError:
            async with self._io_lock:
                task.status = "failed"
                task.completed_at = time.time()
                task.error = f"Timed out after {timeout}s"
            logger.error("Task %s timed out after %ds", task.id, timeout)

        except Exception as exc:
            async with self._io_lock:
                task.status = "failed"
                task.completed_at = time.time()
                task.error = str(exc)
            logger.error("Task %s failed: %s", task.id, exc)

        # Notify completion
        for cb in self._completion_callbacks:
            try:
                cb(task)
            except Exception:
                pass
