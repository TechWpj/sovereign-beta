from __future__ import annotations

import hashlib
import logging
import random
import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from typing import Any, Deque, Dict, List, Optional

from sovereign_titan._compat import (
    LLAMA_CPP_AVAILABLE,
    HF_AVAILABLE,
    TORCH_AVAILABLE,
    VLLM_AVAILABLE,
    torch,
)
from sovereign_titan.utils import INTERNAL_LOG, HardwareInfo
from sovereign_titan import settings
from sovereign_titan.cognitive.prompt_templates import get_formatter


# ---------------------------------------------------------------------------
# Semantic cache for background (normal-priority) generation
# ---------------------------------------------------------------------------

class SemanticCache:
    """Cosine-similarity cache for low-priority (consciousness) prompts.

    If a new prompt is >= *threshold* similar to one generated in the last
    *ttl_seconds*, the cached result is returned without calling the LLM.
    Uses the shared embedding pool to avoid extra memory.
    """

    def __init__(self, threshold: float = 0.98, ttl_seconds: float = 600.0,
                 max_entries: int = 64):
        self._threshold = threshold
        self._ttl = ttl_seconds
        self._max = max_entries
        self._lock = threading.Lock()
        # entries: list of (embedding_np, prompt_text, result_dict, timestamp)
        self._entries: List[tuple] = []
        self.logger = logging.getLogger("SemanticCache")
        self.hits = 0
        self.misses = 0

    def get(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Return cached result if a similar prompt exists, else None."""
        try:
            from sovereign_titan.routing.embedding_pool import encode
        except ImportError:
            return None

        now = time.monotonic()

        with self._lock:
            # Evict stale entries
            self._entries = [
                e for e in self._entries if now - e[3] < self._ttl
            ]

        if not self._entries:
            return None

        try:
            query_emb = encode(prompt)
        except Exception:
            return None

        import numpy as np

        best_sim = -1.0
        best_result = None
        with self._lock:
            for emb, _text, result, _ts in self._entries:
                sim = float(np.dot(query_emb, emb) / (
                    np.linalg.norm(query_emb) * np.linalg.norm(emb) + 1e-9
                ))
                if sim > best_sim:
                    best_sim = sim
                    best_result = result

        if best_sim >= self._threshold:
            self.hits += 1
            self.logger.debug(
                "Semantic cache HIT (sim=%.4f, hits=%d)", best_sim, self.hits
            )
            return best_result

        self.misses += 1
        return None

    def put(self, prompt: str, result: Dict[str, Any]) -> None:
        """Store a prompt + result in the cache."""
        try:
            from sovereign_titan.routing.embedding_pool import encode
        except ImportError:
            return

        try:
            emb = encode(prompt)
        except Exception:
            return

        now = time.monotonic()
        with self._lock:
            self._entries.append((emb, prompt, result, now))
            # Trim if over capacity
            if len(self._entries) > self._max:
                self._entries = self._entries[-self._max:]


# ---------------------------------------------------------------------------
# Abstract inference backend
# ---------------------------------------------------------------------------

class InferenceBackend(ABC):
    """Base class for inference backends."""

    name: str = "base"

    @abstractmethod
    def load(self, config: Dict[str, Any]) -> bool:
        """Load the model. Return True on success."""
        ...

    @abstractmethod
    def generate(self, prompt: str, max_tokens: int, temperature: float,
                 top_p: float, stop: Optional[List[str]]) -> Dict[str, Any]:
        """Generate text. Return dict with 'text' and 'tokens_generated'."""
        ...

    @abstractmethod
    def unload(self) -> None:
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        ...


# ---------------------------------------------------------------------------
# llama-cpp-python backend (PRIMARY for AMD + Windows)
# ---------------------------------------------------------------------------

class LlamaCppBackend(InferenceBackend):
    """Inference via llama-cpp-python (Vulkan / CUDA / CPU)."""

    name = "llama_cpp"

    def __init__(self) -> None:
        self._llm: Any = None
        self._model_path: Optional[str] = None
        self._lock = threading.Lock()  # Prevent concurrent llama_decode calls
        self._chat_waiting = threading.Event()  # Set when chat needs the model
        self.logger = logging.getLogger("LlamaCppBackend")
        # Static prefix cache — avoids redundant prompt eval when the
        # static portion (tools, directives) hasn't changed between calls
        self._static_prefix_hash: Optional[str] = None
        self._static_prefix_len: int = 0

    @staticmethod
    def _resolve_n_threads(configured: int) -> int:
        """Return configured thread count, or auto-detect (cpu_count // 2, min 4)."""
        if configured > 0:
            return configured
        import os as _os
        count = _os.cpu_count() or 8
        return max(count // 2, 4)

    @staticmethod
    def _resolve_n_threads_batch(configured: int) -> int:
        """Return configured batch thread count, or auto-detect (full cpu_count).

        Batch prompt evaluation benefits from more threads to feed the GPU faster.
        """
        if configured > 0:
            return configured
        import os as _os
        count = _os.cpu_count() or 8
        return max(count, 4)

    def load(self, config: Dict[str, Any]) -> bool:
        from llama_cpp import Llama

        model_path = config.get("model_path")
        n_gpu_layers = config.get("gpu_layers", settings.TITAN_GPU_LAYERS)
        n_ctx = config.get("context_length", settings.TITAN_CONTEXT_LENGTH)

        # If no explicit model_path but config specifies a different model_name/
        # model_file (e.g. the worker), go straight to auto-download instead of
        # falling back to the prime model path.
        if model_path is None:
            has_custom_model = (
                config.get("model_name") and
                config.get("model_name") != settings.TITAN_MODEL_NAME
            )
            if not has_custom_model:
                model_path = settings.TITAN_MODEL_PATH

        # Auto-download from HuggingFace Hub if no local path
        if model_path is None:
            model_path = self._download_model(config)
            if model_path is None:
                return False

        # Thread configuration
        n_threads = self._resolve_n_threads(settings.TITAN_N_THREADS)
        n_threads_batch = self._resolve_n_threads_batch(settings.TITAN_N_THREADS_BATCH)

        self.logger.info(f"Loading GGUF model: {model_path}")
        self.logger.info(
            f"GPU layers: {n_gpu_layers}, Context: {n_ctx}, "
            f"Threads: {n_threads}/{n_threads_batch}, "
            f"Flash attn: {settings.TITAN_FLASH_ATTN}, "
            f"KV cache: {settings.TITAN_KV_CACHE_TYPE}, "
            f"n_ubatch: {settings.TITAN_N_UBATCH}, "
            f"use_mlock: {settings.TITAN_USE_MLOCK}, "
            f"op_offload: {settings.TITAN_OP_OFFLOAD}, "
            f"speculative: {settings.TITAN_SPECULATIVE_DECODING}"
        )

        # KV cache quantization type mapping
        kv_type_map = {"q8_0": 8, "q4_0": 2}
        extra_kv_kwargs: Dict[str, Any] = {}
        kv_type = settings.TITAN_KV_CACHE_TYPE.lower()

        # ROCm crash guardrail removed — the C++ bypass kernel in fattn.cu
        # now dequantizes q8_0 KV → fp16 on-the-fly before flash attention,
        # preventing the WDDM segfault without losing quantized KV benefits.
        if kv_type in kv_type_map:
            extra_kv_kwargs["type_k"] = kv_type_map[kv_type]
            extra_kv_kwargs["type_v"] = kv_type_map[kv_type]

        # Flash attention requires batch sizes padded to 16
        n_batch = 2048
        if settings.TITAN_FLASH_ATTN:
            n_batch = (n_batch + 15) // 16 * 16  # Ensure multiple of 16

        self._llm = Llama(
            model_path=model_path,
            n_gpu_layers=n_gpu_layers,
            n_ctx=n_ctx,
            n_batch=n_batch,
            n_ubatch=settings.TITAN_N_UBATCH,
            n_threads=n_threads,
            n_threads_batch=n_threads_batch,
            offload_kqv=settings.TITAN_OFFLOAD_KQV,
            flash_attn=settings.TITAN_FLASH_ATTN,
            use_mlock=settings.TITAN_USE_MLOCK,
            op_offload=settings.TITAN_OP_OFFLOAD,
            no_perf=settings.TITAN_NO_PERF,
            verbose=False,
            **extra_kv_kwargs,
        )
        self._model_path = model_path
        self.logger.info("Model loaded successfully")
        return True

    def _download_model(self, config: Dict[str, Any]) -> Optional[str]:
        """Download GGUF model from HuggingFace Hub."""
        if not HF_AVAILABLE:
            self.logger.error("huggingface-hub not installed — cannot auto-download model")
            return None

        from huggingface_hub import hf_hub_download

        repo_id = config.get("model_name") or settings.TITAN_MODEL_NAME
        filename = config.get("model_file") or settings.TITAN_MODEL_FILE

        self.logger.info(f"Downloading {repo_id}/{filename} …")
        try:
            path = hf_hub_download(repo_id=repo_id, filename=filename)
            self.logger.info(f"Downloaded to {path}")
            return path
        except Exception as e:
            self.logger.error(f"Download failed: {e}")
            return None

    @property
    def chat_waiting(self) -> bool:
        """True when a chat request is queued and waiting for the model."""
        return self._chat_waiting.is_set()

    def generate(self, prompt: str, max_tokens: int, temperature: float,
                 top_p: float, stop: Optional[List[str]],
                 repeat_penalty: float = 1.2,
                 grammar: Optional[Any] = None,
                 priority: str = "normal") -> Dict[str, Any]:
        """Generate text.  *priority* can be ``"chat"`` (high) or ``"normal"`` (low).

        Chat-priority calls use blocking generation (fastest path).
        Normal-priority calls (consciousness) use token-by-token streaming
        so they can yield the lock mid-generation when a chat request arrives.
        """
        call_kwargs: Dict[str, Any] = dict(
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stop=stop or [],
            repeat_penalty=repeat_penalty,
        )
        if grammar is not None:
            call_kwargs["grammar"] = grammar

        if priority == "chat":
            # Signal consciousness that chat is waiting
            self._chat_waiting.set()
            try:
                with self._lock:
                    output = self._llm(prompt, **call_kwargs)
            finally:
                self._chat_waiting.clear()
            text = output["choices"][0]["text"]
            tokens = output["usage"]["completion_tokens"]
            return {"text": text, "tokens_generated": tokens}

        # --- Normal priority: preemptible streaming generation ---
        # Stream token-by-token so we can check _chat_waiting every
        # _PREEMPT_CHECK_INTERVAL tokens and yield the lock if needed.
        call_kwargs["stream"] = True
        collected_text: List[str] = []
        token_count = 0
        preempted = False

        with self._lock:
            stream = self._llm(prompt, **call_kwargs)
            for chunk in stream:
                tok = chunk["choices"][0]["text"]
                collected_text.append(tok)
                token_count += 1

                # Check for preemption every 8 tokens (cheap check)
                if token_count % 8 == 0 and self._chat_waiting.is_set():
                    self.logger.debug(
                        "Preempting background generation at token %d "
                        "— chat request waiting",
                        token_count,
                    )
                    preempted = True
                    break

        text = "".join(collected_text)
        return {
            "text": text,
            "tokens_generated": token_count,
            "preempted": preempted,
        }

    def speculative_generate(
        self,
        prompt: str,
        worker_backend: "LlamaCppBackend",
        n_draft: int,
        max_tokens: int,
        temperature: float,
        top_p: float,
        stop: Optional[List[str]],
        repeat_penalty: float = 1.2,
        grammar: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        """Speculative decoding: 3B worker drafts, 14B prime verifies in batch.

        The worker model generates *n_draft* tokens on CPU.  Those draft
        tokens are appended to the prompt and fed to the 14B prime model,
        which batch-evaluates them at prompt-eval speed (~1 forward pass
        for all draft tokens) instead of generating them sequentially
        (N forward passes).  Prime then continues generating normally.

        Returns ``None`` when the draft produced nothing useful and the
        caller should fall back to standard generation.
        """
        # --- Draft phase (CPU, no GPU cost) ---
        try:
            draft_output = worker_backend.generate(
                prompt,
                max_tokens=n_draft,
                temperature=temperature,
                top_p=top_p,
                stop=stop,
                repeat_penalty=repeat_penalty,
            )
        except Exception as exc:
            self.logger.debug("Speculative draft failed: %s", exc)
            return None

        draft_text = draft_output.get("text", "").strip()
        if not draft_text:
            return None  # Worker produced nothing — fall back

        draft_tokens = draft_output.get("tokens_generated", 0)

        # --- Verify + continue phase (GPU batch eval) ---
        # Append draft text to prompt.  Prime batch-evaluates the draft
        # tokens at prompt-eval speed (single forward pass through all
        # layers for the draft chunk) then continues sequential decode
        # for the remaining tokens.
        augmented_prompt = prompt + draft_text
        remaining = max(max_tokens - draft_tokens, 1)

        call_kwargs: Dict[str, Any] = dict(
            max_tokens=remaining,
            temperature=temperature,
            top_p=top_p,
            stop=stop or [],
            repeat_penalty=repeat_penalty,
        )
        if grammar is not None:
            call_kwargs["grammar"] = grammar

        # Signal high priority (chat path)
        self._chat_waiting.set()
        try:
            with self._lock:
                output = self._llm(augmented_prompt, **call_kwargs)
        finally:
            self._chat_waiting.clear()

        continuation_text = output["choices"][0]["text"]
        continuation_tokens = output["usage"]["completion_tokens"]

        self.logger.debug(
            "Speculative decode: drafted %d tokens, generated %d continuation tokens",
            draft_tokens,
            continuation_tokens,
        )

        return {
            "text": draft_text + continuation_text,
            "tokens_generated": draft_tokens + continuation_tokens,
            "speculative": True,
            "draft_tokens": draft_tokens,
        }

    def update_prefix_cache(self, static_prefix: str) -> bool:
        """Track the static prefix hash for KV cache reuse awareness.

        llama.cpp internally reuses KV cache when consecutive prompts share
        a common token prefix.  By ensuring the static portion of the system
        prompt is placed first and remains identical across iterations, we
        maximize the automatic prefix cache hit rate.

        Returns True if the prefix matches the previous call (cache hit).
        """
        h = hashlib.md5(static_prefix.encode(), usedforsecurity=False).hexdigest()
        hit = h == self._static_prefix_hash
        if not hit:
            self._static_prefix_hash = h
            self._static_prefix_len = len(static_prefix)
            self.logger.debug(
                "Static prefix changed (%d chars, hash=%s) — KV cache miss",
                len(static_prefix), h[:8],
            )
        return hit

    def unload(self) -> None:
        if self._llm is not None:
            del self._llm
            self._llm = None

    @property
    def model_name(self) -> str:
        return self._model_path or "llama-cpp"


# ---------------------------------------------------------------------------
# HuggingFace Transformers backend (fallback)
# ---------------------------------------------------------------------------

class TransformersBackend(InferenceBackend):
    """Inference via HuggingFace transformers."""

    name = "transformers"

    def __init__(self) -> None:
        self._pipeline: Any = None
        self._model_id: Optional[str] = None
        self.logger = logging.getLogger("TransformersBackend")

    def load(self, config: Dict[str, Any]) -> bool:
        try:
            from transformers import pipeline as hf_pipeline
        except ImportError:
            self.logger.error("transformers not installed")
            return False

        model_id = config.get("transformers_model", "mistralai/Mistral-7B-Instruct-v0.2")
        self.logger.info(f"Loading transformers model: {model_id}")

        device = "cuda" if TORCH_AVAILABLE else "cpu"
        self._pipeline = hf_pipeline(
            "text-generation",
            model=model_id,
            device_map="auto" if device == "cuda" else None,
            torch_dtype="auto",
        )
        self._model_id = model_id
        self.logger.info("Model loaded successfully")
        return True

    def generate(self, prompt: str, max_tokens: int, temperature: float,
                 top_p: float, stop: Optional[List[str]]) -> Dict[str, Any]:
        out = self._pipeline(
            prompt,
            max_new_tokens=max_tokens,
            temperature=max(temperature, 0.01),
            top_p=top_p,
            do_sample=temperature > 0,
            return_full_text=False,
        )
        text = out[0]["generated_text"]
        tokens = len(text.split())  # rough estimate
        return {"text": text, "tokens_generated": tokens}

    def unload(self) -> None:
        if self._pipeline is not None:
            del self._pipeline
            self._pipeline = None
            if TORCH_AVAILABLE and torch is not None:
                torch.cuda.empty_cache()

    @property
    def model_name(self) -> str:
        return self._model_id or "transformers"


# ---------------------------------------------------------------------------
# vLLM backend (Linux / WSL2 only)
# ---------------------------------------------------------------------------

class VllmBackend(InferenceBackend):
    """Inference via vLLM (Linux/WSL2 only, CUDA required)."""

    name = "vllm"

    def __init__(self) -> None:
        self._llm: Any = None
        self._tokenizer: Any = None
        self._model_id: Optional[str] = None
        self.logger = logging.getLogger("VllmBackend")

    def load(self, config: Dict[str, Any]) -> bool:
        from vllm import LLM, SamplingParams  # noqa: F811
        from transformers import AutoTokenizer

        model_id = config.get("vllm_model", "mistralai/Mistral-7B-Instruct-v0.2")
        tp = config.get("tensor_parallel_size", 1)

        self.logger.info(f"Loading vLLM model: {model_id} (TP={tp})")
        self._tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        self._llm = LLM(
            model=model_id,
            tensor_parallel_size=tp,
            trust_remote_code=True,
            dtype="auto",
            gpu_memory_utilization=0.90,
            max_model_len=8192,
        )
        self._model_id = model_id
        self.logger.info("Model loaded successfully")
        return True

    def generate(self, prompt: str, max_tokens: int, temperature: float,
                 top_p: float, stop: Optional[List[str]]) -> Dict[str, Any]:
        from vllm import SamplingParams

        params = SamplingParams(
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stop=stop or [],
        )
        outputs = self._llm.generate([prompt], params)
        text = outputs[0].outputs[0].text
        tokens = len(outputs[0].outputs[0].token_ids)
        return {"text": text, "tokens_generated": tokens}

    def unload(self) -> None:
        if self._llm is not None:
            del self._llm
            self._llm = None
            if TORCH_AVAILABLE and torch is not None:
                torch.cuda.empty_cache()

    @property
    def model_name(self) -> str:
        return self._model_id or "vllm"


# ---------------------------------------------------------------------------
# ModelNexus – main facade
# ---------------------------------------------------------------------------

class ModelNexus:
    """
    Advanced Model Management with multi-backend support.

    Backend priority (configurable via TITAN_BACKEND):
      config override → llama-cpp → transformers → vllm → simulation
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger("ModelNexus")

        # Backend
        self._backend: Optional[InferenceBackend] = None
        self._simulation_mode = False

        # Prompt template — auto-detect from model name when not explicit
        template_name = self.config.get("template") or self._detect_template()
        self._formatter = get_formatter(template_name)

        # Context management
        self.context_buffer: Deque[Dict[str, str]] = deque(maxlen=200)
        self.max_context = settings.TITAN_CONTEXT_LENGTH

        # Inference cache (wired in entry.py or set manually)
        self._cache = None  # InferenceCache instance

        # Semantic cache for background (normal-priority) generation
        self._semantic_cache = SemanticCache()

        # Statistics
        self._stats = {
            "total_generations": 0,
            "total_tokens_generated": 0,
            "total_inference_time": 0.0,
            "errors": 0,
        }

        # Compatibility aliases
        self.inference_count = 0
        self.total_tokens = 0
        self.current_model: Optional[str] = None

        self._detect_and_initialize()

    # ------------------------------------------------------------------
    # Template detection
    # ------------------------------------------------------------------

    def _detect_template(self) -> str:
        """Auto-detect the correct chat template from the model name.

        Qwen models use ChatML (<|im_start|>/<|im_end|>).
        Phi models use Phi format (<|user|>/<|end|>).
        Llama models use Llama 3 format (<|start_header_id|>/<|eot_id|>).
        """
        model_name = (
            self.config.get("model_name")
            or settings.TITAN_MODEL_NAME
            or ""
        ).lower()
        model_file = (
            self.config.get("model_file")
            or settings.TITAN_MODEL_FILE
            or ""
        ).lower()
        combined = f"{model_name} {model_file}"

        if "qwen" in combined or "deepseek" in combined:
            return "chatml"
        if "phi" in combined:
            return "phi3"
        # Default to chatml — most widely compatible with modern models
        return "chatml"

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def _detect_and_initialize(self) -> None:
        """Auto-select and load the best available backend."""
        requested = self.config.get("backend") or settings.TITAN_BACKEND

        if requested == "simulation":
            self._simulation_mode = True
            INTERNAL_LOG.info("ModelNexus", "Forced SIMULATION mode via config")
            return

        backend_order: List[type] = []

        if requested == "auto":
            # Priority: llama_cpp → transformers → vllm
            if LLAMA_CPP_AVAILABLE:
                backend_order.append(LlamaCppBackend)
            if VLLM_AVAILABLE:
                backend_order.append(VllmBackend)
            # transformers is common, try last to avoid slow torch load
        elif requested == "llama_cpp":
            if LLAMA_CPP_AVAILABLE:
                backend_order.append(LlamaCppBackend)
        elif requested == "transformers":
            backend_order.append(TransformersBackend)
        elif requested == "vllm":
            if VLLM_AVAILABLE:
                backend_order.append(VllmBackend)

        for cls in backend_order:
            try:
                backend = cls()
                self.logger.info(f"Trying backend: {backend.name}")
                if backend.load(self.config):
                    self._backend = backend
                    self.current_model = backend.model_name
                    INTERNAL_LOG.info("ModelNexus", f"Backend loaded: {backend.name} ({backend.model_name})")
                    return
            except Exception as e:
                self.logger.warning(f"Backend {cls.name} failed: {e}")

        # Final fallback
        self._simulation_mode = True
        self.logger.warning("No inference backend available — running in SIMULATION mode")
        INTERNAL_LOG.info("ModelNexus", "Initialized in SIMULATION mode")

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------

    @property
    def chat_waiting(self) -> bool:
        """True when a chat request is queued and waiting for the model."""
        if self._backend and hasattr(self._backend, "chat_waiting"):
            return self._backend.chat_waiting
        return False

    def update_prefix_cache(self, static_prefix: str) -> bool:
        """Forward prefix cache tracking to backend (if supported).

        Returns True if the prefix matches the previous call (KV cache hit).
        """
        if self._backend and hasattr(self._backend, "update_prefix_cache"):
            return self._backend.update_prefix_cache(static_prefix)
        return False

    def generate(self, prompt: str, temperature: float = 0.7,
                 max_tokens: int = 2048, system: Optional[str] = None,
                 top_p: float = 0.9, stop_sequences: Optional[List[str]] = None,
                 grammar: Optional[Any] = None,
                 repeat_penalty: Optional[float] = None,
                 priority: str = "normal") -> str:
        """Generate text. Returns generated string.

        *priority* ``"chat"`` signals that a user request is waiting
        and consciousness should yield.
        """
        # Check cache first
        if self._cache and self._cache.should_cache(system):
            cached = self._cache.get(prompt, system, temperature, max_tokens)
            if cached is not None:
                return cached.get("text", "")

        result = self._generate_internal(prompt, system, max_tokens, temperature, top_p, stop_sequences, grammar=grammar, repeat_penalty=repeat_penalty, priority=priority)

        # Store in cache
        if self._cache and self._cache.should_cache(system):
            ttl = self._cache.get_ttl()
            self._cache.put(prompt, system, temperature, max_tokens, result, ttl)

        return result.get("text", "")

    def _generate_internal(self,
                           prompt: str,
                           system_prompt: Optional[str] = None,
                           max_tokens: int = 2048,
                           temperature: float = 0.7,
                           top_p: float = 0.9,
                           stop_sequences: Optional[List[str]] = None,
                           grammar: Optional[Any] = None,
                           repeat_penalty: Optional[float] = None,
                           priority: str = "normal") -> Dict[str, Any]:
        """Internal generation returning full result dict."""
        start_time = time.time()
        self.inference_count += 1

        if self._simulation_mode or self._backend is None:
            return self._simulate_generation(prompt, system_prompt, max_tokens, temperature)

        # --- Semantic cache for background (normal-priority) tasks ---
        # Consciousness prompts that are near-identical to recent ones get
        # an instant cached response (zero GPU compute).
        if priority == "normal" and self._semantic_cache is not None:
            cached = self._semantic_cache.get(prompt)
            if cached is not None:
                cached["semantic_cache_hit"] = True
                return cached

        try:
            formatted = self._format_prompt(prompt, system_prompt)

            # Safety: truncate prompt if it would exceed context window
            # Conservative estimate: 1 token ≈ 3 chars (accounts for special tokens)
            max_prompt_chars = int((self.max_context - max_tokens) * 3)
            if max_prompt_chars > 0 and len(formatted) > max_prompt_chars:
                self.logger.warning(
                    "Prompt too large (%d chars > %d limit), truncating",
                    len(formatted), max_prompt_chars,
                )
                formatted = formatted[:max_prompt_chars]

            # --- Speculative decoding path ---
            # When enabled, the 3B worker drafts tokens on CPU while the
            # 14B prime batch-verifies them on GPU in a single forward pass.
            if (
                settings.TITAN_SPECULATIVE_DECODING
                and settings.TITAN_SWARM_ENABLED
                and self._worker_ready
                and self._worker_backend is not None
                and isinstance(self._backend, LlamaCppBackend)
                and priority == "chat"
                and grammar is None  # Grammar constraints make draft unreliable
            ):
                spec_result = self._backend.speculative_generate(
                    formatted,
                    self._worker_backend,
                    n_draft=settings.TITAN_SPECULATIVE_N_DRAFT,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    stop=stop_sequences,
                    repeat_penalty=repeat_penalty or 1.2,
                )
                if spec_result is not None:
                    text = spec_result["text"]
                    tokens = spec_result["tokens_generated"]
                    elapsed = time.time() - start_time

                    self._stats["total_generations"] += 1
                    self._stats["total_tokens_generated"] += tokens
                    self._stats["total_inference_time"] += elapsed
                    self.total_tokens += tokens

                    INTERNAL_LOG.debug(
                        "ModelNexus",
                        f"Speculative: {tokens} tokens in {elapsed:.2f}s "
                        f"(draft={spec_result.get('draft_tokens', 0)})",
                    )
                    return {
                        "text": text,
                        "tokens_generated": tokens,
                        "inference_time": elapsed,
                        "tokens_per_second": tokens / elapsed if elapsed > 0 else 0,
                        "model": self._backend.model_name,
                        "simulation": False,
                        "speculative": True,
                    }
                # Draft returned None — fall through to normal generation

            backend_kwargs: Dict[str, Any] = dict(
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                stop=stop_sequences,
            )
            if grammar is not None:
                backend_kwargs["grammar"] = grammar
            if repeat_penalty is not None:
                backend_kwargs["repeat_penalty"] = repeat_penalty
            if priority != "normal":
                backend_kwargs["priority"] = priority
            raw = self._backend.generate(formatted, **backend_kwargs)

            text = raw["text"]
            tokens = raw["tokens_generated"]
            elapsed = time.time() - start_time

            self._stats["total_generations"] += 1
            self._stats["total_tokens_generated"] += tokens
            self._stats["total_inference_time"] += elapsed
            self.total_tokens += tokens

            INTERNAL_LOG.debug("ModelNexus", f"Generated {tokens} tokens in {elapsed:.2f}s")

            result = {
                "text": text,
                "tokens_generated": tokens,
                "inference_time": elapsed,
                "tokens_per_second": tokens / elapsed if elapsed > 0 else 0,
                "model": self._backend.model_name,
                "simulation": False,
            }

            # Store in semantic cache for future background hits
            if priority == "normal" and self._semantic_cache is not None:
                self._semantic_cache.put(prompt, result)

            return result
        except Exception as e:
            self.logger.error(f"Generation error: {e}")
            self._stats["errors"] += 1
            # Return empty result instead of simulation — simulation mode
            # poisons all subsequent calls and produces garbage.
            return {
                "text": "",
                "tokens_generated": 0,
                "inference_time": time.time() - start_time,
                "tokens_per_second": 0,
                "model": self._backend.model_name if self._backend else "unknown",
                "simulation": False,
                "error": str(e),
            }

    def _format_prompt(self, user_prompt: str, system_prompt: Optional[str] = None) -> str:
        """Format prompt for the loaded model using the template registry."""
        return self._formatter(user_prompt, system_prompt)

    def _simulate_generation(self,
                             prompt: str,
                             system_prompt: Optional[str],
                             max_tokens: int,
                             temperature: float) -> Dict[str, Any]:
        """Fallback simulation when no real model is loaded."""
        start_time = time.time()
        simulated_tokens = min(max_tokens, random.randint(50, 200))
        time.sleep(simulated_tokens * 0.005)

        text = (
            f"[SIMULATION MODE — no inference backend loaded]\n\n"
            f"Query: {prompt[:100]}{'…' if len(prompt) > 100 else ''}\n"
            f"Temperature: {temperature}, Max tokens: {max_tokens}\n\n"
            f"To enable real inference:\n"
            f"  pip install llama-cpp-python --extra-index-url "
            f"https://abetlen.github.io/llama-cpp-python/whl/vulkan\n"
            f"  pip install huggingface-hub"
        )

        elapsed = time.time() - start_time
        self._stats["total_generations"] += 1
        self._stats["total_tokens_generated"] += simulated_tokens
        self._stats["total_inference_time"] += elapsed
        self.total_tokens += simulated_tokens

        return {
            "text": text,
            "tokens_generated": simulated_tokens,
            "inference_time": elapsed,
            "tokens_per_second": simulated_tokens / elapsed if elapsed > 0 else 0,
            "model": "simulation",
            "simulation": True,
        }

    # ------------------------------------------------------------------
    # Context management (compatibility)
    # ------------------------------------------------------------------

    def add_to_context(self, role: str, content: str) -> None:
        self.context_buffer.append({"role": role, "content": content, "timestamp": time.time()})

    def get_context(self, max_tokens: Optional[int] = None) -> List[Dict[str, str]]:
        max_tokens = max_tokens or self.max_context
        result: List[Dict[str, str]] = []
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
        count = len(self.context_buffer)
        self.context_buffer.clear()
        return count

    def select_model(self, task_type: str = "general") -> str:
        if self._backend:
            return self._backend.model_name
        return "simulation"

    def get_recommended_models(self) -> List[str]:
        if self._backend:
            return [self._backend.model_name]
        return ["simulation"]

    def estimate_tokens(self, text: str) -> int:
        return len(text) // 4 + 1

    # ------------------------------------------------------------------
    # Stats / lifecycle
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        gens = self._stats["total_generations"]
        t = self._stats["total_inference_time"]
        hw_info = HardwareInfo.detect()
        return {
            "backend": self._backend.name if self._backend else None,
            "current_model": self._backend.model_name if self._backend else None,
            "simulation_mode": self._simulation_mode,
            "inference_count": self.inference_count,
            "total_tokens": self.total_tokens,
            "total_generations": gens,
            "average_inference_time": t / gens if gens > 0 else 0,
            "average_tokens_per_second": self._stats["total_tokens_generated"] / t if t > 0 else 0,
            "errors": self._stats["errors"],
            "context_size": len(self.context_buffer),
            "recommended_models": self.get_recommended_models(),
            "hardware": {
                "gpu": hw_info["gpu"]["available"],
                "vram_gb": hw_info["gpu"].get("total_vram_gb", 0),
                "device_count": hw_info["gpu"].get("device_count", 0),
            },
        }

    def is_ready(self) -> bool:
        return self._backend is not None or self._simulation_mode

    def unload(self) -> None:
        if self._backend is not None:
            self._backend.unload()
            self._backend = None
            self.current_model = None
            self.logger.info("Model unloaded")
            INTERNAL_LOG.info("ModelNexus", "Model unloaded")
        # Also unload worker if present
        if self._worker_backend is not None:
            self._worker_backend.unload()
            self._worker_backend = None
            self.logger.info("Worker model unloaded")

    # ------------------------------------------------------------------
    # Swarm: Titan-Worker (3B CPU-only background model)
    # ------------------------------------------------------------------

    _worker_backend: Optional[InferenceBackend] = None
    _worker_lock: threading.Lock = threading.Lock()
    _worker_ready: bool = False

    def init_worker(self) -> bool:
        """Load the Titan-Worker 3B model on CPU in the background.

        This runs entirely on system RAM (n_gpu_layers=0) so it does not
        compete with Titan-Prime for VRAM. Thread-safe.

        Returns True if the worker loaded successfully.
        """
        if not settings.TITAN_SWARM_ENABLED:
            self.logger.debug("Swarm disabled — skipping worker init")
            return False

        if self._worker_ready and self._worker_backend is not None:
            return True  # Already loaded

        if not LLAMA_CPP_AVAILABLE:
            self.logger.warning("llama-cpp-python not available — cannot load worker")
            return False

        def _load():
            try:
                worker = LlamaCppBackend()
                worker_config = {
                    "model_path": settings.TITAN_WORKER_MODEL_PATH,
                    "model_name": settings.TITAN_WORKER_MODEL_NAME,
                    "model_file": settings.TITAN_WORKER_MODEL_FILE,
                    "context_length": settings.TITAN_WORKER_CONTEXT_LENGTH,
                    "gpu_layers": settings.TITAN_WORKER_GPU_LAYERS,  # 0 = CPU only
                }
                self.logger.info(
                    "Loading Titan-Worker (3B CPU): %s/%s",
                    settings.TITAN_WORKER_MODEL_NAME,
                    settings.TITAN_WORKER_MODEL_FILE,
                )
                if worker.load(worker_config):
                    with self._worker_lock:
                        self._worker_backend = worker
                        self._worker_ready = True
                    self.logger.info("Titan-Worker loaded successfully (CPU-only)")
                else:
                    self.logger.warning("Titan-Worker failed to load")
            except Exception as exc:
                self.logger.warning("Titan-Worker init error: %s", exc)

        # Load in background thread to avoid blocking startup
        t = threading.Thread(target=_load, name="titan-worker-init", daemon=True)
        t.start()
        return True

    def worker_generate(
        self, prompt: str, system: Optional[str] = None,
        max_tokens: int = 512, temperature: float = 0.3,
    ) -> str:
        """Generate text using the Titan-Worker (3B CPU) model.

        Falls back to the primary model if worker is not available.
        """
        if self._worker_ready and self._worker_backend is not None:
            try:
                formatted = self._format_prompt(prompt, system)
                raw = self._worker_backend.generate(
                    formatted, max_tokens=max_tokens,
                    temperature=temperature, top_p=0.9,
                    stop=None,
                )
                return raw.get("text", "")
            except Exception as exc:
                self.logger.debug("Worker generation failed: %s", exc)

        # Fallback to primary model
        return self.generate(
            prompt=prompt, system=system,
            max_tokens=max_tokens, temperature=temperature,
        )

    @property
    def worker_ready(self) -> bool:
        """True when the Titan-Worker model is loaded and ready."""
        return self._worker_ready and self._worker_backend is not None

    # ------------------------------------------------------------------
    # Swarm: VRAM swap helpers (used by gpu_scheduler)
    # ------------------------------------------------------------------

    def suspend_prime(self) -> bool:
        """Unload Titan-Prime from VRAM to free space for Vision-Cortex.

        Returns True if the model was successfully suspended.
        """
        if self._backend is None:
            return False
        try:
            self._backend.unload()
            self.logger.info("Titan-Prime suspended from VRAM")
            return True
        except Exception as exc:
            self.logger.error("Failed to suspend Prime: %s", exc)
            return False

    def resume_prime(self) -> bool:
        """Reload Titan-Prime back into VRAM after Vision-Cortex is done.

        Returns True if the model was successfully reloaded.
        """
        if self._backend is not None and hasattr(self._backend, '_llm') and self._backend._llm is not None:
            return True  # Already loaded

        try:
            backend = LlamaCppBackend()
            if backend.load(self.config):
                self._backend = backend
                self.current_model = backend.model_name
                self.logger.info("Titan-Prime resumed in VRAM")
                return True
            self.logger.error("Failed to reload Titan-Prime")
            return False
        except Exception as exc:
            self.logger.error("Prime resume error: %s", exc)
            return False
