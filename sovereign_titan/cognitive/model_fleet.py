"""Multi-model specialist fleet for simultaneous local inference.

Loads three GGUF models on the same GPU for instant role-based routing:
  - tool_calling  (Qwen2.5-3B)   — ReAct / tool use
  - reasoning     (Phi-4-mini)    — general chat, analysis, math
  - coding        (DeepSeek-Coder 1.3B) — code generation, debugging
"""
from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Deque, Dict, List, Optional

from sovereign_titan import settings
from sovereign_titan.cognitive.prompt_templates import PromptFormatter, get_formatter
from sovereign_titan.routing.classifier import TaskClassifier
from sovereign_titan.utils import INTERNAL_LOG

if TYPE_CHECKING:
    from sovereign_titan.routing.router import ModelRouter


# ---------------------------------------------------------------------------
# Config / data classes
# ---------------------------------------------------------------------------

@dataclass
class SpecialistConfig:
    """Configuration for a single specialist model."""
    role: str
    model_path: Optional[str]
    model_name: str
    model_file: str
    context_length: int
    gpu_layers: int
    template_name: str


@dataclass
class SpecialistModel:
    """A loaded specialist with its backend, formatter, and stats."""
    role: str
    config: SpecialistConfig
    backend: Any  # LlamaCppBackend instance
    formatter: PromptFormatter
    stats: Dict[str, Any] = field(default_factory=lambda: {
        "generations": 0,
        "tokens": 0,
        "total_time": 0.0,
        "errors": 0,
    })


# Task-type → fleet role mapping
_ROLE_MAP: Dict[str, str] = {
    "code": "coding",
    "math": "reasoning",
    "creative": "reasoning",
    "analysis": "reasoning",
    "simple": "reasoning",
    "general": "reasoning",
    "tool_use": "tool_calling",
}


def _classify_to_role(query: str, router: Optional["ModelRouter"] = None) -> str:
    """Classify a query and map to a fleet role.

    If a ModelRouter is provided, routing decisions flow through it
    (which uses TaskClassifier internally). Otherwise falls back to
    direct TaskClassifier → role mapping.
    """
    if router is not None:
        try:
            profile = router.route(query)
            # Fleet profile names are "fleet-{role}" e.g. "fleet-coding"
            if profile.name.startswith("fleet-"):
                return profile.name[len("fleet-"):]
        except Exception:
            pass  # fall through to direct classification

    task_type = TaskClassifier.classify(query)
    return _ROLE_MAP.get(task_type, "reasoning")


# ---------------------------------------------------------------------------
# ModelFleet
# ---------------------------------------------------------------------------

class ModelFleet:
    """Manages three specialist LlamaCppBackend instances simultaneously.

    Duck-types as ModelNexus for backward compatibility: callers can use
    ``fleet.generate(prompt, ...)`` and it auto-routes to the best specialist.
    """

    def __init__(self, router: Optional["ModelRouter"] = None) -> None:
        self.logger = logging.getLogger("ModelFleet")
        self._specialists: Dict[str, SpecialistModel] = {}
        self._simulation_mode = False
        self._router: Optional["ModelRouter"] = router

        # Context management (ModelNexus compat)
        self.context_buffer: Deque[Dict[str, str]] = deque(maxlen=100)
        self.max_context = settings.TITAN_CONTEXT_LENGTH

        # Global stats (ModelNexus compat)
        self.inference_count = 0
        self.total_tokens = 0
        self.current_model: Optional[str] = "fleet"

        self._load_all()

    def set_router(self, router: "ModelRouter") -> None:
        """Attach a ModelRouter for intelligent routing decisions."""
        self._router = router
        self.logger.info("ModelRouter connected to fleet")

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def _build_configs(self) -> List[SpecialistConfig]:
        """Build specialist configs from settings."""
        return [
            SpecialistConfig(
                role="tool_calling",
                model_path=settings.TITAN_TOOL_MODEL_PATH,
                model_name=settings.TITAN_TOOL_MODEL_NAME,
                model_file=settings.TITAN_TOOL_MODEL_FILE,
                context_length=settings.TITAN_TOOL_CONTEXT_LENGTH,
                gpu_layers=settings.TITAN_TOOL_GPU_LAYERS,
                template_name="chatml",
            ),
            SpecialistConfig(
                role="reasoning",
                model_path=settings.TITAN_REASONING_MODEL_PATH,
                model_name=settings.TITAN_REASONING_MODEL_NAME,
                model_file=settings.TITAN_REASONING_MODEL_FILE,
                context_length=settings.TITAN_REASONING_CONTEXT_LENGTH,
                gpu_layers=settings.TITAN_REASONING_GPU_LAYERS,
                template_name="phi3",
            ),
            SpecialistConfig(
                role="coding",
                model_path=settings.TITAN_CODING_MODEL_PATH,
                model_name=settings.TITAN_CODING_MODEL_NAME,
                model_file=settings.TITAN_CODING_MODEL_FILE,
                context_length=settings.TITAN_CODING_CONTEXT_LENGTH,
                gpu_layers=settings.TITAN_CODING_GPU_LAYERS,
                template_name="chatml",
            ),
        ]

    def _load_all(self) -> None:
        """Load all specialist models."""
        from sovereign_titan.cognitive.model_nexus import LlamaCppBackend

        configs = self._build_configs()
        loaded = 0

        for cfg in configs:
            try:
                backend = LlamaCppBackend()
                load_cfg = {
                    "model_path": cfg.model_path,
                    "model_name": cfg.model_name,
                    "model_file": cfg.model_file,
                    "context_length": cfg.context_length,
                    "gpu_layers": cfg.gpu_layers,
                }
                self.logger.info(
                    "Loading fleet specialist [%s]: %s/%s",
                    cfg.role, cfg.model_name, cfg.model_file,
                )
                if backend.load(load_cfg):
                    formatter = get_formatter(cfg.template_name)
                    self._specialists[cfg.role] = SpecialistModel(
                        role=cfg.role,
                        config=cfg,
                        backend=backend,
                        formatter=formatter,
                    )
                    loaded += 1
                    INTERNAL_LOG.info(
                        "ModelFleet",
                        f"Loaded specialist [{cfg.role}]: {backend.model_name}",
                    )
                else:
                    self.logger.error("Failed to load specialist [%s]", cfg.role)
            except Exception as e:
                self.logger.error("Error loading specialist [%s]: %s", cfg.role, e)

        if loaded == 0:
            self._simulation_mode = True
            self.logger.warning("No fleet specialists loaded — SIMULATION mode")
        else:
            self.logger.info("Fleet ready: %d/%d specialists loaded", loaded, len(configs))

    # ------------------------------------------------------------------
    # Generation (ModelNexus-compatible interface)
    # ------------------------------------------------------------------

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system: Optional[str] = None,
        top_p: float = 0.9,
        stop_sequences: Optional[List[str]] = None,
        role: Optional[str] = None,
        grammar: Optional[Any] = None,
    ) -> str:
        """Generate text, routing to the appropriate specialist.

        Args:
            prompt: User prompt text.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.
            system: Optional system prompt.
            top_p: Nucleus sampling threshold.
            stop_sequences: Stop sequences.
            role: Force a specific specialist role. If None, auto-routes.
            grammar: Optional GBNF grammar constraint object.

        Returns:
            Generated text string.
        """
        if self._simulation_mode:
            return (
                "[FLEET SIMULATION] No specialist models loaded.\n"
                f"Query: {prompt[:100]}"
            )

        # Determine role
        target_role = role or _classify_to_role(prompt, self._router)
        specialist = self._specialists.get(target_role)

        # Fallback chain: reasoning → tool_calling → coding → any
        if specialist is None:
            for fallback in ("reasoning", "tool_calling", "coding"):
                if fallback in self._specialists:
                    specialist = self._specialists[fallback]
                    break

        if specialist is None:
            return "[FLEET ERROR] No specialist available."

        # Format prompt using the specialist's template
        formatted = specialist.formatter(prompt, system)

        # Add role-specific stop sequences to prevent model quirks
        effective_stop = list(stop_sequences or [])
        if target_role == "reasoning":
            # Phi-4-mini generates "Think Think" loops and re-echoes user prompts
            effective_stop.extend(["\nuser", "\nUser", "<|im_end|>"])
        elif target_role == "coding":
            effective_stop.extend(["<|im_end|>", "\nuser"])
            # Coding model needs lower temperature and capped output to
            # prevent repetitive/verbose generation.
            temperature = min(temperature, 0.4)
            max_tokens = min(max_tokens, 768)

        start_time = time.time()
        self.inference_count += 1

        # Higher repeat_penalty for coding to suppress repetitive blocks
        extra_kwargs: Dict[str, Any] = {}
        if target_role == "coding":
            extra_kwargs["repeat_penalty"] = 1.5
        if grammar is not None:
            extra_kwargs["grammar"] = grammar

        try:
            raw = specialist.backend.generate(
                formatted,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                stop=effective_stop or None,
                **extra_kwargs,
            )
            text = raw["text"]
            tokens = raw["tokens_generated"]
            elapsed = time.time() - start_time

            # Update stats
            specialist.stats["generations"] += 1
            specialist.stats["tokens"] += tokens
            specialist.stats["total_time"] += elapsed
            self.total_tokens += tokens

            INTERNAL_LOG.debug(
                "ModelFleet",
                f"[{specialist.role}] {tokens} tokens in {elapsed:.2f}s",
            )

            # Strip reasoning artifacts (Phi-4-mini "Think Think" / meta-commentary)
            if target_role == "reasoning" and text:
                import re as _re
                # Cut at first "Think Think" or meta reasoning block
                text = _re.sub(r'Think Think\b.*', '', text, flags=_re.DOTALL).strip()
                text = _re.sub(
                    r'Thought Reasoning Checklist:.*', '', text, flags=_re.DOTALL,
                ).strip()
                # Cut "twin observations" / role-play tangents
                text = _re.sub(
                    r'\d+\s*twin observations\b.*', '', text, flags=_re.DOTALL,
                ).strip()
                # Cut meta-commentary about "my user role" / "my training"
                text = _re.sub(
                    r'(?:Relevant|Technical)\s+(?:technical\s+)?(?:details?|knowledge|observation).*?(?:perspective|expectations?|role)\s*[:.].*',
                    '', text, flags=_re.DOTALL,
                ).strip()

            return text

        except Exception as e:
            specialist.stats["errors"] += 1
            self.logger.error("Fleet generation error [%s]: %s", specialist.role, e)
            return f"[FLEET ERROR] Generation failed: {e}"

    # ------------------------------------------------------------------
    # FleetProxy factory
    # ------------------------------------------------------------------

    def get_model(self, role: str) -> "FleetProxy":
        """Return a ModelNexus-compatible proxy locked to a specific role.

        Args:
            role: One of 'tool_calling', 'reasoning', 'coding'.
        """
        return FleetProxy(self, role)

    # ------------------------------------------------------------------
    # Hot-swap
    # ------------------------------------------------------------------

    def swap_specialist(self, role: str, new_gguf_path: str) -> Dict[str, Any]:
        """Hot-swap a specialist model without restarting the server.

        Args:
            role: The specialist role to swap (e.g. 'tool_calling').
            new_gguf_path: Path to the new GGUF file.

        Returns:
            Dict with success status and details.
        """
        from sovereign_titan.cognitive.model_nexus import LlamaCppBackend

        old = self._specialists.get(role)
        if old is None:
            return {"success": False, "error": f"No specialist loaded for role '{role}'"}

        cfg = old.config
        self.logger.info("Hot-swapping specialist [%s] with %s", role, new_gguf_path)

        try:
            # Load new backend
            new_backend = LlamaCppBackend()
            load_cfg = {
                "model_path": new_gguf_path,
                "context_length": cfg.context_length,
                "gpu_layers": cfg.gpu_layers,
            }
            if not new_backend.load(load_cfg):
                return {"success": False, "error": "Failed to load new model"}

            # Unload old
            old.backend.unload()

            # Replace
            self._specialists[role] = SpecialistModel(
                role=role,
                config=cfg,
                backend=new_backend,
                formatter=old.formatter,
            )

            INTERNAL_LOG.info(
                "ModelFleet",
                f"Hot-swapped [{role}]: {new_gguf_path}",
            )
            return {
                "success": True,
                "role": role,
                "new_model": new_gguf_path,
            }

        except Exception as e:
            self.logger.error("Hot-swap failed for [%s]: %s", role, e)
            return {"success": False, "error": str(e)}

    # ------------------------------------------------------------------
    # ModelNexus compatibility methods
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
        role = _ROLE_MAP.get(task_type, "reasoning")
        s = self._specialists.get(role)
        return s.backend.model_name if s else "fleet-simulation"

    def get_recommended_models(self) -> List[str]:
        return [s.backend.model_name for s in self._specialists.values()]

    def estimate_tokens(self, text: str) -> int:
        return len(text) // 4 + 1

    def get_stats(self) -> Dict[str, Any]:
        from sovereign_titan.utils import HardwareInfo
        hw_info = HardwareInfo.detect()
        specialists_stats = {}
        for role, s in self._specialists.items():
            gens = s.stats["generations"]
            t = s.stats["total_time"]
            specialists_stats[role] = {
                "model": s.backend.model_name,
                "template": s.config.template_name,
                "generations": gens,
                "tokens": s.stats["tokens"],
                "errors": s.stats["errors"],
                "avg_tokens_per_second": s.stats["tokens"] / t if t > 0 else 0,
            }
        return {
            "backend": "fleet",
            "current_model": "fleet",
            "simulation_mode": self._simulation_mode,
            "inference_count": self.inference_count,
            "total_tokens": self.total_tokens,
            "specialists": specialists_stats,
            "specialists_loaded": len(self._specialists),
            "context_size": len(self.context_buffer),
            "hardware": {
                "gpu": hw_info["gpu"]["available"],
                "vram_gb": hw_info["gpu"].get("total_vram_gb", 0),
                "device_count": hw_info["gpu"].get("device_count", 0),
            },
        }

    def is_ready(self) -> bool:
        return len(self._specialists) > 0 or self._simulation_mode

    def unload(self) -> None:
        for role, s in self._specialists.items():
            self.logger.info("Unloading specialist [%s]", role)
            s.backend.unload()
        self._specialists.clear()
        self.current_model = None
        INTERNAL_LOG.info("ModelFleet", "All specialists unloaded")


# ---------------------------------------------------------------------------
# FleetProxy — ModelNexus-compatible wrapper locked to a specific role
# ---------------------------------------------------------------------------

class FleetProxy:
    """Proxy that duck-types as ModelNexus but routes all calls to one fleet role.

    This lets existing consumers (ReActAgent, DeepAnalysis, RAGPipeline, etc.)
    work unchanged — they call ``proxy.generate(prompt, ...)`` and it always
    goes to the designated specialist.
    """

    def __init__(self, fleet: ModelFleet, role: str) -> None:
        self._fleet = fleet
        self._role = role

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system: Optional[str] = None,
        top_p: float = 0.9,
        stop_sequences: Optional[List[str]] = None,
        grammar: Optional[Any] = None,
    ) -> str:
        return self._fleet.generate(
            prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            system=system,
            top_p=top_p,
            stop_sequences=stop_sequences,
            role=self._role,
            grammar=grammar,
        )

    # Forward compatibility attributes
    @property
    def _simulation_mode(self) -> bool:
        return self._fleet._simulation_mode

    @property
    def inference_count(self) -> int:
        return self._fleet.inference_count

    @property
    def total_tokens(self) -> int:
        return self._fleet.total_tokens

    @property
    def current_model(self) -> Optional[str]:
        s = self._fleet._specialists.get(self._role)
        return s.backend.model_name if s else None

    def add_to_context(self, role: str, content: str) -> None:
        self._fleet.add_to_context(role, content)

    def get_context(self, max_tokens: Optional[int] = None) -> List[Dict[str, str]]:
        return self._fleet.get_context(max_tokens)

    def clear_context(self) -> int:
        return self._fleet.clear_context()

    def select_model(self, task_type: str = "general") -> str:
        return self._fleet.select_model(task_type)

    def get_recommended_models(self) -> List[str]:
        return self._fleet.get_recommended_models()

    def estimate_tokens(self, text: str) -> int:
        return self._fleet.estimate_tokens(text)

    def get_stats(self) -> Dict[str, Any]:
        return self._fleet.get_stats()

    def is_ready(self) -> bool:
        return self._fleet.is_ready()

    def unload(self) -> None:
        pass  # Don't unload the whole fleet from a proxy
