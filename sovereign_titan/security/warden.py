"""Autonomous Security Warden — dedicated 3B model for real-time threat assessment."""
import asyncio
import logging
from typing import Callable, List

from sovereign_titan.cognitive.isolated_node import IsolatedCognitiveNode

logger = logging.getLogger("AutonomousWarden")


class AutonomousWarden:
    """Security warden with its own process-isolated 3B model.

    Provides dedicated security inference separate from the consciousness
    layer to prevent resource contention during simultaneous operation.
    """

    def __init__(self, model_path: str, n_ctx: int = 8192):
        """Load the warden's 3B model in an isolated OS process.

        Per Blueprint 21 Task 3: Uses IsolatedCognitiveNode to prevent
        GGML C-state collisions with Subconscious and Prime models.
        """
        self._node = IsolatedCognitiveNode(model_path=model_path, n_ctx=n_ctx)
        self._broadcast_callbacks: List[Callable] = []
        logger.info("AutonomousWarden initialized (isolated process, CPU-only)")

    async def generate(
        self,
        loop: asyncio.AbstractEventLoop,
        prompt: str,
        system: str = "",
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> str:
        """Generate security analysis using the warden's dedicated 3B model.

        Uses ChatML formatting for Qwen models, runs in executor to
        avoid blocking the event loop.
        """
        if system:
            full_prompt = (
                f"<|im_start|>system\n{system}<|im_end|>\n"
                f"<|im_start|>user\n{prompt}<|im_end|>\n"
                f"<|im_start|>assistant\n"
            )
        else:
            full_prompt = (
                f"<|im_start|>user\n{prompt}<|im_end|>\n"
                f"<|im_start|>assistant\n"
            )

        def _run():
            return self._node.generate(
                prompt=full_prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )

        return await loop.run_in_executor(None, _run)

    def shutdown(self):
        """Gracefully shut down the warden's isolated process."""
        try:
            self._node.shutdown()
            logger.info("AutonomousWarden shut down successfully")
        except Exception as exc:
            logger.error("Error shutting down warden: %s", exc)
