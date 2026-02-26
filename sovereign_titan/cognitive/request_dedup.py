"""RequestDeduplicator — coalesce identical in-flight inference requests.

When multiple coroutines submit the same prompt while one is already being
processed (holding the model lock), the deduplicator makes the later
callers wait for the first result instead of queuing separate GPU runs.

This is especially valuable for:
  - Rapid repeated queries from the frontend (double-clicks, retries)
  - Background tasks that happen to request the same context
  - Consciousness cycles that overlap with user requests
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("RequestDeduplicator")


class RequestDeduplicator:
    """Coalesce identical in-flight inference requests.

    Usage::

        async with dedup.acquire(prompt, system, temp, max_tokens) as slot:
            if slot.is_leader:
                result = await run_inference(...)
                slot.set_result(result)
            return slot.result
    """

    def __init__(self):
        self._inflight: Dict[str, _InflightSlot] = {}
        self._lock = asyncio.Lock()

        # Stats
        self._coalesced = 0
        self._total = 0

    @staticmethod
    def _make_key(
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
    ) -> str:
        sys_hash = hashlib.md5(
            (system_prompt or "").encode("utf-8", errors="replace")
        ).hexdigest()[:8]
        prompt_hash = hashlib.md5(
            prompt.encode("utf-8", errors="replace")
        ).hexdigest()
        return f"{sys_hash}:{prompt_hash}:{temperature}:{max_tokens}"

    def acquire(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> _DedupContext:
        """Return an async context manager for request deduplication."""
        key = self._make_key(prompt, system_prompt, temperature, max_tokens)
        return _DedupContext(self, key)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_requests": self._total,
            "coalesced": self._coalesced,
            "inflight": len(self._inflight),
        }


class _InflightSlot:
    """Represents a single in-flight request that others can wait on."""

    def __init__(self):
        self.event = asyncio.Event()
        self.result: Optional[Dict[str, Any]] = None
        self.waiters = 0

    def set_result(self, result: Dict[str, Any]) -> None:
        self.result = result
        self.event.set()


class _DedupContext:
    """Async context manager returned by RequestDeduplicator.acquire()."""

    def __init__(self, dedup: RequestDeduplicator, key: str):
        self._dedup = dedup
        self._key = key
        self.is_leader = False
        self.result: Optional[Dict[str, Any]] = None
        self._slot: Optional[_InflightSlot] = None

    def set_result(self, result: Dict[str, Any]) -> None:
        """Called by the leader to publish the result."""
        if self._slot:
            self._slot.set_result(result)
        self.result = result

    async def __aenter__(self) -> _DedupContext:
        self._dedup._total += 1

        async with self._dedup._lock:
            existing = self._dedup._inflight.get(self._key)
            if existing:
                # Another request with same key is in-flight — wait for it
                self._slot = existing
                existing.waiters += 1
                self.is_leader = False
                self._dedup._coalesced += 1
                logger.debug("Coalescing request (key=%s, waiters=%d)",
                             self._key[:16], existing.waiters)
            else:
                # First request — become the leader
                slot = _InflightSlot()
                self._dedup._inflight[self._key] = slot
                self._slot = slot
                self.is_leader = True

        if not self.is_leader:
            # Wait for the leader to finish
            await self._slot.event.wait()
            self.result = self._slot.result

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.is_leader:
            async with self._dedup._lock:
                self._dedup._inflight.pop(self._key, None)
        return None
