from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

try:
    from vllm import LLM, SamplingParams
    VLLM_AVAILABLE = True
except ImportError:
    VLLM_AVAILABLE = False
    LLM = None  # type: ignore[assignment,misc]
    SamplingParams = None  # type: ignore[assignment,misc]

try:
    from transformers import AutoTokenizer
except ImportError:
    AutoTokenizer = None  # type: ignore[assignment]


class SpeculativeDecoder:
    """
    Speculative decoding for faster inference.

    Uses a small, fast "draft" model to generate candidate tokens,
    then verifies them in parallel with the large "target" model.

    Can achieve 2-3x speedup with 70-80% acceptance rate.
    """

    def __init__(self,
                 target_model: str = "neuralmagic/Meta-Llama-3.1-405B-Instruct-FP8",
                 draft_model: str = "meta-llama/Llama-3.1-8B-Instruct",
                 num_speculative_tokens: int = 5,
                 target_tp: int = 8,
                 draft_tp: int = 1):
        """
        Initialize speculative decoder.

        Args:
            target_model: Large model for verification
            draft_model: Small model for drafting
            num_speculative_tokens: Tokens to draft before verification
            target_tp: Tensor parallelism for target model
            draft_tp: Tensor parallelism for draft model
        """
        self.target_model_name = target_model
        self.draft_model_name = draft_model
        self.num_speculative_tokens = num_speculative_tokens
        self.target_tp = target_tp
        self.draft_tp = draft_tp
        self.logger = logging.getLogger("SpeculativeDecoding")

        self.target_model: Optional[Any] = None
        self.draft_model: Optional[Any] = None
        self.tokenizer: Optional[Any] = None

        # Statistics
        self._stats: Dict[str, Any] = {
            "total_tokens_generated": 0,
            "tokens_accepted": 0,
            "tokens_rejected": 0,
            "acceptance_rate": 0.0,
            "speedup": 0.0,
            "generations": 0
        }

        self._initialized = False

    def initialize(self) -> Dict[str, Any]:
        """Initialize both models."""
        if not VLLM_AVAILABLE:
            return {
                "success": False,
                "error": "vLLM not available. Install: pip install vllm"
            }

        try:
            self.logger.info(f"Loading draft model: {self.draft_model_name}")

            # Load draft model (smaller, on fewer GPUs)
            self.draft_model = LLM(
                model=self.draft_model_name,
                tensor_parallel_size=self.draft_tp,
                gpu_memory_utilization=0.3,  # Use less memory
                max_model_len=4096
            )

            self.logger.info(f"Loading target model: {self.target_model_name}")

            # Load target model (larger, on more GPUs)
            self.target_model = LLM(
                model=self.target_model_name,
                tensor_parallel_size=self.target_tp,
                gpu_memory_utilization=0.7,
                max_model_len=8192,
                speculative_model=self.draft_model_name,
                num_speculative_tokens=self.num_speculative_tokens
            )

            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(self.target_model_name)

            self._initialized = True
            self.logger.info("Speculative decoding initialized")

            return {
                "success": True,
                "target_model": self.target_model_name,
                "draft_model": self.draft_model_name,
                "speculative_tokens": self.num_speculative_tokens
            }

        except Exception as e:
            self.logger.error(f"Failed to initialize: {e}")
            return {"success": False, "error": str(e)}

    def generate(self, prompt: str, max_tokens: int = 512,
                 temperature: float = 0.7, top_p: float = 0.95) -> Dict[str, Any]:
        """
        Generate text using speculative decoding.

        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Top-p (nucleus) sampling

        Returns:
            Dictionary with 'text', 'tokens_generated', 'acceptance_rate'
        """
        if not self._initialized:
            result = self.initialize()
            if not result["success"]:
                return result

        try:
            start_time = time.time()

            sampling_params = SamplingParams(
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p
            )

            # Generate with speculative decoding (handled by vLLM)
            outputs = self.target_model.generate([prompt], sampling_params)

            end_time = time.time()

            generated_text = outputs[0].outputs[0].text
            tokens_generated = len(outputs[0].outputs[0].token_ids)

            # Update statistics
            self._stats["total_tokens_generated"] += tokens_generated
            self._stats["generations"] += 1

            # Calculate tokens per second
            elapsed = end_time - start_time
            tokens_per_second = tokens_generated / elapsed if elapsed > 0 else 0

            return {
                "success": True,
                "text": generated_text,
                "tokens_generated": tokens_generated,
                "time": elapsed,
                "tokens_per_second": tokens_per_second
            }

        except Exception as e:
            self.logger.error(f"Generation failed: {e}")
            return {"success": False, "error": str(e)}

    def get_stats(self) -> Dict[str, Any]:
        """Get speculative decoding statistics."""
        if self._stats["total_tokens_generated"] > 0:
            self._stats["acceptance_rate"] = (
                self._stats["tokens_accepted"] / self._stats["total_tokens_generated"]
            )

        return {
            **self._stats,
            "initialized": self._initialized,
            "target_model": self.target_model_name,
            "draft_model": self.draft_model_name
        }
