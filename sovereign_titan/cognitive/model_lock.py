"""Backward-compatible model_lock using GPUScheduler.

The original ``model_lock = asyncio.Lock()`` is replaced by the
GPUScheduler's default P0 (user request) context manager. Existing code
that does ``async with model_lock:`` continues to work unchanged, but
now goes through the priority scheduler.

For priority-aware access, import gpu_scheduler directly:
    from sovereign_titan.cognitive.gpu_scheduler import gpu_scheduler, P0_CRITICAL, P1_NORMAL, P2_LOW
"""
from sovereign_titan.cognitive.gpu_scheduler import gpu_scheduler, P0_CRITICAL


class _SchedulerLockAdapter:
    """Adapter that makes GPUScheduler look like an asyncio.Lock.

    ``async with model_lock:`` acquires the scheduler at P0 (user) priority.
    """

    async def __aenter__(self):
        self._cm = gpu_scheduler.acquire(P0_CRITICAL)
        await self._cm.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return await self._cm.__aexit__(exc_type, exc_val, exc_tb)

    async def acquire(self):
        """Compatibility with asyncio.Lock.acquire()."""
        self._cm = gpu_scheduler.acquire(P0_CRITICAL)
        await self._cm.__aenter__()

    def release(self):
        """Compatibility with asyncio.Lock.release().

        Note: This is synchronous but the actual release is async.
        For proper cleanup, use the context manager form.
        """
        pass

    def locked(self) -> bool:
        """Return True if the GPU is currently held."""
        return gpu_scheduler.skip_if_busy()


model_lock = _SchedulerLockAdapter()
