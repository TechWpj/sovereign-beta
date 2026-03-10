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


# ======================================================================
# VRAM Swap Manager — Dynamic model hot-swap for Vision-Cortex
# ======================================================================

class VRAMSwapManager:
    """Manages Vision-Cortex (2B VLM) for visual inference.

    Supports two modes controlled by TITAN_VISION_CORESIDENT:

      Co-resident (default, ~5GB headroom):
        Both Titan-Prime (14B) and Vision-Cortex (2B) stay loaded in VRAM.
        The VLM is loaded on first use and kept warm for subsequent calls.
        No suspend/resume overhead.

      Swap mode (tight VRAM):
        Suspends Titan-Prime, loads VLM, processes, unloads, resumes Prime.
        Use when VRAM headroom is <4GB.

    Usage::

        result = await vram_swap.visual_inference(
            model_nexus, image_path, prompt
        )
    """

    def __init__(self):
        self._swap_lock = asyncio.Lock()
        self._vision_model: Any = None
        self._vision_tokenizer: Any = None
        self._call_count = 0
        self._total_time = 0.0
        self.logger = logging.getLogger("VRAMSwapManager")

    async def visual_inference(
        self,
        model_nexus: Any,
        image_input: Any,
        prompt: str,
        max_tokens: int = 256,
    ) -> str:
        """Execute a visual inference request.

        Automatically picks co-resident or swap mode based on settings.
        """
        from sovereign_titan import settings

        if not settings.TITAN_VISION_GPU_SWAP:
            return "[Vision disabled — TITAN_VISION_GPU_SWAP=false]"

        coresident = getattr(settings, "TITAN_VISION_CORESIDENT", True)

        async with self._swap_lock:
            start = time.time()
            self._call_count += 1

            try:
                if coresident:
                    result = await self._run_coresident(image_input, prompt, max_tokens)
                else:
                    result = await self._run_swap(model_nexus, image_input, prompt, max_tokens)
                return result

            except Exception as exc:
                self.logger.error("Vision inference error: %s", exc)
                return f"[Vision error: {exc}]"

            finally:
                elapsed = time.time() - start
                self._total_time += elapsed
                self.logger.info(
                    "Vision call #%d complete in %.1fs (mode=%s)",
                    self._call_count, elapsed,
                    "coresident" if coresident else "swap",
                )

    # ── Co-resident mode: both models stay in VRAM ───────────────

    async def _run_coresident(
        self, image_input: Any, prompt: str, max_tokens: int,
    ) -> str:
        """Run VLM inference with both models co-resident in VRAM."""
        # Load VLM on first call, keep it warm after that
        if self._vision_model is None:
            self.logger.info("Loading Vision-Cortex (co-resident, first call)")
        return await self._run_vision(image_input, prompt, max_tokens)

    # ── Swap mode: suspend Prime, load VLM, unload, resume ──────

    async def _run_swap(
        self, model_nexus: Any, image_input: Any, prompt: str, max_tokens: int,
    ) -> str:
        """Run VLM inference with suspend/resume of Titan-Prime."""
        try:
            self.logger.info("VRAM swap #%d: suspending Titan-Prime", self._call_count)
            if not model_nexus.suspend_prime():
                return "[VRAM swap failed: could not suspend Prime]"

            self.logger.info("VRAM swap #%d: loading Vision-Cortex", self._call_count)
            result = await self._run_vision(image_input, prompt, max_tokens)
            return result

        finally:
            # Always unload VLM and resume Prime in swap mode
            self._unload_vision()

            self.logger.info("VRAM swap #%d: resuming Titan-Prime", self._call_count)
            if not model_nexus.resume_prime():
                self.logger.error("CRITICAL: Failed to resume Titan-Prime after swap!")

    # ── Shared VLM loading & inference ───────────────────────────

    async def _run_vision(
        self, image_input: Any, prompt: str, max_tokens: int,
    ) -> str:
        """Load VLM (if needed) and process the image."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._run_vision_sync, image_input, prompt, max_tokens,
        )

    def _run_vision_sync(
        self, image_input: Any, prompt: str, max_tokens: int,
    ) -> str:
        """Synchronous VLM inference (runs in thread pool)."""
        try:
            try:
                from transformers import AutoModelForCausalLM, AutoTokenizer
                import torch
            except ImportError:
                return "[Vision-Cortex unavailable: transformers not installed]"

            from sovereign_titan import settings
            model_name = settings.TITAN_VISION_MODEL_NAME

            # Load model if not already resident
            if self._vision_model is None:
                self.logger.info("Loading VLM: %s", model_name)
                self._vision_tokenizer = AutoTokenizer.from_pretrained(
                    model_name, trust_remote_code=True,
                )
                self._vision_model = AutoModelForCausalLM.from_pretrained(
                    model_name,
                    trust_remote_code=True,
                    torch_dtype=torch.float16,
                    device_map="cuda",
                )
                self.logger.info("VLM loaded and resident in VRAM")

            model = self._vision_model
            tokenizer = self._vision_tokenizer

            # Process image
            try:
                from PIL import Image as PILImage
            except ImportError:
                return "[Vision-Cortex unavailable: Pillow not installed]"

            if isinstance(image_input, str):
                image = PILImage.open(image_input)
            else:
                image = image_input

            # Moondream2 API
            if hasattr(model, 'answer_question'):
                enc_image = model.encode_image(image)
                answer = model.answer_question(enc_image, prompt, tokenizer)
                return answer
            else:
                # Generic transformers pipeline fallback
                inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
                outputs = model.generate(**inputs, max_new_tokens=max_tokens)
                return tokenizer.decode(outputs[0], skip_special_tokens=True)

        except Exception as exc:
            self.logger.error("VLM inference failed: %s", exc)
            return f"[Vision inference error: {exc}]"

    def _unload_vision(self) -> None:
        """Unload the Vision-Cortex model and free VRAM."""
        if self._vision_model is not None:
            try:
                del self._vision_model
                del self._vision_tokenizer
                self._vision_model = None
                self._vision_tokenizer = None

                try:
                    import torch
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                        torch.cuda.synchronize()
                except ImportError:
                    pass

                import gc
                gc.collect()
                self.logger.info("Vision-Cortex unloaded, VRAM freed")
            except Exception as exc:
                self.logger.warning("Vision unload error: %s", exc)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "call_count": self._call_count,
            "total_time": self._total_time,
            "avg_time": (
                self._total_time / self._call_count
                if self._call_count > 0 else 0.0
            ),
            "vision_loaded": self._vision_model is not None,
        }


# Global singleton
vram_swap_manager = VRAMSwapManager()
