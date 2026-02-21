from __future__ import annotations

import logging
import random
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional

from sovereign_titan._compat import TORCH_AVAILABLE, torch
from sovereign_titan.utils import INTERNAL_LOG, HardwareInfo

# ---------------------------------------------------------------------------
# Optional: vLLM + transformers
# ---------------------------------------------------------------------------
try:
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer
    VLLM_AVAILABLE = True
except ImportError:
    VLLM_AVAILABLE = False
    LLM = None  # type: ignore[assignment,misc]
    SamplingParams = None  # type: ignore[assignment,misc]
    AutoTokenizer = None  # type: ignore[assignment]


class ModelNexus:
    """
    Advanced Model Management with vLLM Multi-GPU Support.

    Supports:
    - Real inference via vLLM with tensor parallelism
    - Automatic model selection based on available VRAM
    - Graceful fallback to simulation mode
    - Chat template formatting
    """

    # Updated VRAM profiles for enterprise GPU clusters
    VRAM_PROFILES = {
        "enterprise_8xa100": {
            "min_vram": 600,  # 8x A100 80GB = 640GB
            "models": [
                "neuralmagic/Meta-Llama-3.1-405B-Instruct-FP8",
                "meta-llama/Meta-Llama-3.1-405B-Instruct"
            ],
            "tensor_parallel_size": 8
        },
        "enterprise_4xa100": {
            "min_vram": 300,  # 4x A100 80GB = 320GB
            "models": [
                "neuralmagic/Meta-Llama-3.1-70B-Instruct-FP8",
                "meta-llama/Meta-Llama-3.1-70B-Instruct"
            ],
            "tensor_parallel_size": 4
        },
        "enterprise": {
            "min_vram": 96,
            "models": ["meta-llama/Meta-Llama-3.1-70B-Instruct"],
            "tensor_parallel_size": 2
        },
        "enterprise_quantized": {
            "min_vram": 48,
            "models": ["neuralmagic/Meta-Llama-3.1-70B-Instruct-FP8"],
            "tensor_parallel_size": 1
        },
        "standard": {
            "min_vram": 24,
            "models": ["mistralai/Mixtral-8x7B-Instruct-v0.1"],
            "tensor_parallel_size": 1
        },
        "consumer": {
            "min_vram": 8,
            "models": ["mistralai/Mistral-7B-Instruct-v0.2"],
            "tensor_parallel_size": 1
        }
    }

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger("ModelNexus")

        # State
        self._llm: Optional[Any] = None  # vLLM LLM instance
        self._tokenizer: Optional[Any] = None
        self._current_model: Optional[str] = None
        self._profile: Optional[str] = None
        self._simulation_mode = False

        # Context management (for compatibility)
        self.context_buffer: Deque[Dict[str, str]] = deque(maxlen=100)
        self.max_context = 8192

        # Statistics
        self._stats = {
            "total_generations": 0,
            "total_tokens_generated": 0,
            "total_inference_time": 0.0,
            "errors": 0
        }

        # Compatibility aliases
        self.inference_count = 0
        self.total_tokens = 0
        self.current_model = None

        # Auto-detect and initialize
        self._detect_and_initialize()

    def _detect_and_initialize(self) -> None:
        """Detect hardware and initialize appropriate model."""
        # Check if vLLM is available
        if not VLLM_AVAILABLE:
            self.logger.warning("vLLM not installed - running in SIMULATION mode")
            self.logger.warning("Install with: pip install vllm transformers")
            self._simulation_mode = True
            INTERNAL_LOG.info("ModelNexus", "Initialized in SIMULATION mode (vLLM not available)")
            return

        # Detect GPU configuration
        hw_info = HardwareInfo.detect()
        total_vram = hw_info["gpu"].get("total_vram_gb", 0)
        gpu_count = hw_info["gpu"].get("device_count", 0)

        self.logger.info(f"Detected {gpu_count} GPUs with {total_vram:.1f}GB total VRAM")
        INTERNAL_LOG.info("ModelNexus", f"Detected {gpu_count} GPUs with {total_vram:.1f}GB VRAM")

        # Select appropriate profile
        self._profile = self._select_profile(total_vram, gpu_count)

        if self._profile:
            self.logger.info(f"Selected profile: {self._profile}")
            self._load_model()
        else:
            self.logger.warning("No suitable GPU profile found - running in SIMULATION mode")
            self._simulation_mode = True

    def _select_profile(self, total_vram: float, gpu_count: int) -> Optional[str]:
        """Select the best profile based on available resources."""
        if total_vram >= 600 and gpu_count >= 8:
            return "enterprise_8xa100"
        elif total_vram >= 300 and gpu_count >= 4:
            return "enterprise_4xa100"
        elif total_vram >= 96 and gpu_count >= 2:
            return "enterprise"
        elif total_vram >= 48:
            return "enterprise_quantized"
        elif total_vram >= 24:
            return "standard"
        elif total_vram >= 8:
            return "consumer"
        return None

    def _load_model(self) -> bool:
        """Load the model using vLLM."""
        if not self._profile or self._profile not in self.VRAM_PROFILES:
            return False

        profile = self.VRAM_PROFILES[self._profile]
        model_id = profile["models"][0]
        tensor_parallel = profile["tensor_parallel_size"]

        self.logger.info(f"Loading model: {model_id}")
        self.logger.info(f"Tensor parallel size: {tensor_parallel}")
        INTERNAL_LOG.info("ModelNexus", f"Loading {model_id} with TP={tensor_parallel}")

        try:
            # Load tokenizer first
            self._tokenizer = AutoTokenizer.from_pretrained(
                model_id,
                trust_remote_code=True
            )

            # Initialize vLLM with tensor parallelism
            self._llm = LLM(
                model=model_id,
                tensor_parallel_size=tensor_parallel,
                trust_remote_code=True,
                dtype="auto",
                gpu_memory_utilization=0.90,
                max_model_len=8192,
                enforce_eager=False,
            )

            self._current_model = model_id
            self.current_model = model_id
            self.logger.info(f"Model loaded successfully: {model_id}")
            INTERNAL_LOG.info("ModelNexus", f"Model loaded: {model_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            INTERNAL_LOG.error("ModelNexus", f"Model load failed: {e}")
            self.logger.warning("Falling back to SIMULATION mode")
            self._simulation_mode = True
            return False

    def generate(self, prompt: str, temperature: float = 0.7,
                max_tokens: int = 2048, system: Optional[str] = None,
                top_p: float = 0.9, stop_sequences: Optional[List[str]] = None) -> str:
        """
        Generate text using the loaded model.

        Args:
            prompt: User prompt/query
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            system: Optional system prompt
            top_p: Top-p sampling parameter
            stop_sequences: Optional stop sequences

        Returns:
            Generated text string
        """
        result = self._generate_internal(prompt, system, max_tokens, temperature, top_p, stop_sequences)
        return result.get("text", "")

    def _generate_internal(self,
                          prompt: str,
                          system_prompt: Optional[str] = None,
                          max_tokens: int = 2048,
                          temperature: float = 0.7,
                          top_p: float = 0.9,
                          stop_sequences: Optional[List[str]] = None) -> Dict[str, Any]:
        """Internal generation with full result dictionary."""
        start_time = time.time()

        # Update compatibility stats
        self.inference_count += 1

        # Use simulation mode if no real model
        if self._simulation_mode or self._llm is None:
            return self._simulate_generation(prompt, system_prompt, max_tokens, temperature)

        try:
            # Format prompt using chat template
            formatted_prompt = self._format_prompt(prompt, system_prompt)

            # Configure sampling parameters
            sampling_params = SamplingParams(
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                stop=stop_sequences or [],
            )

            # Generate
            outputs = self._llm.generate([formatted_prompt], sampling_params)

            # Extract result
            generated_text = outputs[0].outputs[0].text
            tokens_generated = len(outputs[0].outputs[0].token_ids)

            # Update stats
            inference_time = time.time() - start_time
            self._stats["total_generations"] += 1
            self._stats["total_tokens_generated"] += tokens_generated
            self._stats["total_inference_time"] += inference_time
            self.total_tokens += tokens_generated

            INTERNAL_LOG.debug("ModelNexus", f"Generated {tokens_generated} tokens in {inference_time:.2f}s")

            return {
                "text": generated_text,
                "tokens_generated": tokens_generated,
                "inference_time": inference_time,
                "tokens_per_second": tokens_generated / inference_time if inference_time > 0 else 0,
                "model": self._current_model,
                "simulation": False
            }

        except Exception as e:
            self.logger.error(f"Generation error: {e}")
            INTERNAL_LOG.error("ModelNexus", f"Generation error: {e}")
            self._stats["errors"] += 1
            return self._simulate_generation(prompt, system_prompt, max_tokens, temperature)

    def _format_prompt(self, user_prompt: str, system_prompt: Optional[str] = None) -> str:
        """Format prompt using the tokenizer's chat template."""
        if self._tokenizer is None:
            if system_prompt:
                return f"System: {system_prompt}\n\nUser: {user_prompt}\n\nAssistant:"
            return f"User: {user_prompt}\n\nAssistant:"

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})

        try:
            formatted = self._tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )
            return formatted
        except Exception as e:
            self.logger.warning(f"Chat template failed: {e}")
            if system_prompt:
                return f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n{user_prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
            return f"<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n{user_prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"

    def _simulate_generation(self,
                            prompt: str,
                            system_prompt: Optional[str],
                            max_tokens: int,
                            temperature: float) -> Dict[str, Any]:
        """Simulate generation when no real model is available."""
        start_time = time.time()

        simulated_tokens = min(max_tokens, random.randint(50, 200))
        time.sleep(simulated_tokens * 0.01)

        simulation_response = (
            f"[SIMULATION MODE - vLLM not loaded]\n\n"
            f"This simulates the system architecture. With vLLM and Llama-3.1-405B, "
            f"this would contain actual AI-generated content.\n\n"
            f"Query: {prompt[:100]}{'...' if len(prompt) > 100 else ''}\n"
            f"Temperature: {temperature}, Max tokens: {max_tokens}\n\n"
            f"To enable real inference: pip install vllm transformers"
        )

        inference_time = time.time() - start_time
        self._stats["total_generations"] += 1
        self._stats["total_tokens_generated"] += simulated_tokens
        self._stats["total_inference_time"] += inference_time
        self.total_tokens += simulated_tokens

        return {
            "text": simulation_response,
            "tokens_generated": simulated_tokens,
            "inference_time": inference_time,
            "tokens_per_second": simulated_tokens / inference_time if inference_time > 0 else 0,
            "model": "simulation",
            "simulation": True
        }

    # Compatibility methods for existing code
    def add_to_context(self, role: str, content: str) -> None:
        """Add message to context buffer."""
        self.context_buffer.append({
            "role": role,
            "content": content,
            "timestamp": time.time()
        })

    def get_context(self, max_tokens: Optional[int] = None) -> List[Dict[str, str]]:
        """Get context window up to max tokens."""
        max_tokens = max_tokens or self.max_context
        result = []
        total_chars = 0
        max_chars = max_tokens * 4

        for msg in reversed(list(self.context_buffer)):
            msg_chars = len(msg["content"])
            if total_chars + msg_chars > max_chars:
                break
            result.insert(0, {"role": msg["role"], "content": msg["content"]})
            total_chars += msg_chars

        return result

    def clear_context(self) -> int:
        """Clear context buffer."""
        count = len(self.context_buffer)
        self.context_buffer.clear()
        return count

    def select_model(self, task_type: str = "general") -> str:
        """Select model for task (compatibility method)."""
        return self._current_model or "simulation"

    def get_recommended_models(self) -> List[str]:
        """Get recommended models for current profile."""
        if self._profile and self._profile in self.VRAM_PROFILES:
            return self.VRAM_PROFILES[self._profile]["models"]
        return ["simulation"]

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count."""
        return len(text) // 4 + 1

    def get_stats(self) -> Dict[str, Any]:
        """Get model nexus statistics."""
        avg_time = (
            self._stats["total_inference_time"] / self._stats["total_generations"]
            if self._stats["total_generations"] > 0 else 0
        )
        avg_tps = (
            self._stats["total_tokens_generated"] / self._stats["total_inference_time"]
            if self._stats["total_inference_time"] > 0 else 0
        )

        hw_info = HardwareInfo.detect()

        return {
            "profile": self._profile,
            "current_model": self._current_model,
            "simulation_mode": self._simulation_mode,
            "vllm_available": VLLM_AVAILABLE,
            "inference_count": self.inference_count,
            "total_tokens": self.total_tokens,
            "total_generations": self._stats["total_generations"],
            "average_inference_time": avg_time,
            "average_tokens_per_second": avg_tps,
            "errors": self._stats["errors"],
            "context_size": len(self.context_buffer),
            "recommended_models": self.get_recommended_models(),
            "hardware": {
                "gpu": hw_info["gpu"]["available"],
                "vram_gb": hw_info["gpu"].get("total_vram_gb", 0),
                "device_count": hw_info["gpu"].get("device_count", 0)
            }
        }

    def is_ready(self) -> bool:
        """Check if model is ready."""
        return self._llm is not None or self._simulation_mode

    def unload(self) -> None:
        """Unload model to free VRAM."""
        if self._llm is not None:
            del self._llm
            self._llm = None
            self._current_model = None
            self.current_model = None

            if TORCH_AVAILABLE and torch is not None:
                torch.cuda.empty_cache()

            self.logger.info("Model unloaded")
            INTERNAL_LOG.info("ModelNexus", "Model unloaded")
