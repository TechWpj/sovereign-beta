"""GPUScheduler — priority-based GPU access replacing the single model_lock.

Instead of a single asyncio.Lock where user requests, background tasks,
and consciousness all compete equally, the scheduler uses a priority queue:

  P0 (CRITICAL) — User chat requests (lowest latency)
  P1 (NORMAL)   — Background tasks
  P2 (LOW)      — Consciousness / inner monologue cycles

Starvation prevention: P2 requests are promoted to P1 after 60s of waiting.

Backward-compatible: exports ``model_lock`` as an alias for default P0 access.
"""
from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, Optional

logger = logging.getLogger("GPUScheduler")

# Priority levels
P0_CRITICAL = 0   # User requests
P1_NORMAL = 1     # Background tasks
P2_LOW = 2        # Consciousness

# Starvation promotion: P2 requests waiting longer than this are promoted
_STARVATION_TIMEOUT = 60.0  # seconds


@dataclass(order=True)
class _QueueEntry:
    """Priority queue entry. Lower priority value = higher priority."""
    priority: int
    enqueued_at: float = field(compare=False)
    event: asyncio.Event = field(compare=False, default_factory=asyncio.Event)
    id: int = field(compare=False, default=0)

    @property
    def wait_time(self) -> float:
        return time.time() - self.enqueued_at


class GPUScheduler:
    """Priority-based GPU access scheduler.

    Usage::

        async with scheduler.acquire(priority=P0_CRITICAL):
            result = model.generate(...)
    """

    def __init__(self):
        self._current_holder: Optional[_QueueEntry] = None
        self._queue: list[_QueueEntry] = []  # Maintained as a sorted list
        self._lock = asyncio.Lock()
        self._counter = 0

        # Stats
        self._stats = {
            "total_acquires": 0,
            "p0_acquires": 0,
            "p1_acquires": 0,
            "p2_acquires": 0,
            "promotions": 0,
            "total_wait_time": 0.0,
        }

    @asynccontextmanager
    async def acquire(self, priority: int = P0_CRITICAL) -> AsyncIterator[None]:
        """Acquire GPU access with the given priority.

        Args:
            priority: P0_CRITICAL (user), P1_NORMAL (bg tasks), P2_LOW (consciousness)
        """
        entry = _QueueEntry(
            priority=priority,
            enqueued_at=time.time(),
        )

        async with self._lock:
            self._counter += 1
            entry.id = self._counter

            if self._current_holder is None:
                # GPU is free — acquire immediately
                self._current_holder = entry
                self._stats["total_acquires"] += 1
                self._record_priority(priority)
                logger.debug("GPU acquired immediately (P%d, #%d)", priority, entry.id)
            else:
                # GPU is busy — enqueue
                self._queue.append(entry)
                self._queue.sort()

        if self._current_holder is not entry:
            # Wait for our turn
            try:
                await asyncio.wait_for(
                    entry.event.wait(),
                    timeout=max(_STARVATION_TIMEOUT * 3, 300),
                )
            except asyncio.TimeoutError:
                # Remove from queue on timeout
                async with self._lock:
                    if entry in self._queue:
                        self._queue.remove(entry)
                raise asyncio.TimeoutError(
                    f"GPU scheduler timeout for P{priority} request #{entry.id}"
                )

            wait_time = time.time() - entry.enqueued_at
            self._stats["total_wait_time"] += wait_time
            logger.debug(
                "GPU acquired after %.1fs wait (P%d, #%d)",
                wait_time, priority, entry.id,
            )

        try:
            yield
        finally:
            await self._release()

    async def _release(self) -> None:
        """Release GPU and wake the next highest-priority waiter."""
        async with self._lock:
            # Promote starved P2 entries
            self._promote_starved()

            if self._queue:
                # Wake the highest-priority (lowest number) waiter
                next_entry = self._queue.pop(0)
                self._current_holder = next_entry
                self._stats["total_acquires"] += 1
                self._record_priority(next_entry.priority)
                next_entry.event.set()
            else:
                self._current_holder = None

    def _promote_starved(self) -> None:
        """Promote P2 entries that have waited too long."""
        now = time.time()
        promoted = False
        for entry in self._queue:
            if entry.priority == P2_LOW and (now - entry.enqueued_at) > _STARVATION_TIMEOUT:
                entry.priority = P1_NORMAL
                promoted = True
                self._stats["promotions"] += 1
                logger.debug(
                    "Promoted P2→P1 for request #%d (waited %.1fs)",
                    entry.id, now - entry.enqueued_at,
                )
        if promoted:
            self._queue.sort()

    def _record_priority(self, priority: int) -> None:
        if priority == P0_CRITICAL:
            self._stats["p0_acquires"] += 1
        elif priority == P1_NORMAL:
            self._stats["p1_acquires"] += 1
        elif priority == P2_LOW:
            self._stats["p2_acquires"] += 1

    def skip_if_busy(self) -> bool:
        """Check if the GPU is currently held. Used by consciousness to skip cycles."""
        return self._current_holder is not None

    def get_stats(self) -> Dict[str, Any]:
        total = self._stats["total_acquires"]
        return {
            **self._stats,
            "queue_depth": len(self._queue),
            "gpu_busy": self._current_holder is not None,
            "avg_wait_time": (
                self._stats["total_wait_time"] / total if total > 0 else 0.0
            ),
        }


# Global singleton (backward-compatible with model_lock usage)
gpu_scheduler = GPUScheduler()
