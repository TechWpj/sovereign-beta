"""Centralized settings loaded from environment and .env file."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional


def _load_dotenv(path: Optional[Path] = None) -> None:
    """Load .env file into os.environ (simple parser, no dependency)."""
    if path is None:
        # Walk up from this file to find .env
        candidate = Path(__file__).resolve().parent.parent / ".env"
        if not candidate.exists():
            return
        path = candidate
    elif not path.exists():
        return

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            # Strip surrounding quotes
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            os.environ.setdefault(key, value)


# Load .env on import
_load_dotenv()


def _bool(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------------------
# Inference
# ---------------------------------------------------------------------------
TITAN_BACKEND: str = os.environ.get("TITAN_BACKEND", "auto")
"""Backend selection: auto | llama_cpp | transformers | vllm | simulation"""

TITAN_MODEL_PATH: Optional[str] = os.environ.get("TITAN_MODEL_PATH")
"""Explicit path to a GGUF / model directory. Overrides auto-download."""

TITAN_MODEL_NAME: str = os.environ.get(
    "TITAN_MODEL_NAME",
    "bartowski/Qwen2.5-14B-Instruct-GGUF",
)
"""HuggingFace repo id for auto-download (llama-cpp backend)."""

TITAN_MODEL_FILE: str = os.environ.get(
    "TITAN_MODEL_FILE",
    "Qwen2.5-14B-Instruct-Q4_K_M.gguf",
)
"""Specific GGUF filename within the repo."""

TITAN_GPU_LAYERS: int = int(os.environ.get("TITAN_GPU_LAYERS", "-1"))
"""Number of layers to offload to GPU (-1 = all)."""

TITAN_CONTEXT_LENGTH: int = int(os.environ.get("TITAN_CONTEXT_LENGTH", "32768"))
"""Context window size for the model. Uses ~6GB VRAM on f16 KV cache, native training length."""

TITAN_SESSION_CONTEXT_CHARS: int = int(os.environ.get("TITAN_SESSION_CONTEXT_CHARS", "6000"))
"""Hard cap in characters for the conversation session context block."""

# ---------------------------------------------------------------------------
# Fleet: Legacy Multi-Model Mode (disabled by default)
# ---------------------------------------------------------------------------
TITAN_FLEET_ENABLED: bool = _bool(os.environ.get("TITAN_FLEET_ENABLED", "false"))
"""Enable legacy multi-model fleet. Default is single Qwen2.5-14B model."""

# Tool Calling Specialist (Qwen2.5-3B-Instruct)
TITAN_TOOL_MODEL_PATH: Optional[str] = os.environ.get("TITAN_TOOL_MODEL_PATH")
TITAN_TOOL_MODEL_NAME: str = os.environ.get("TITAN_TOOL_MODEL_NAME", "bartowski/Qwen2.5-3B-Instruct-GGUF")
TITAN_TOOL_MODEL_FILE: str = os.environ.get("TITAN_TOOL_MODEL_FILE", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")
TITAN_TOOL_CONTEXT_LENGTH: int = int(os.environ.get("TITAN_TOOL_CONTEXT_LENGTH", "16384"))
TITAN_TOOL_GPU_LAYERS: int = int(os.environ.get("TITAN_TOOL_GPU_LAYERS", "-1"))

# Reasoning Specialist (Phi-4-mini-instruct)
TITAN_REASONING_MODEL_PATH: Optional[str] = os.environ.get("TITAN_REASONING_MODEL_PATH")
TITAN_REASONING_MODEL_NAME: str = os.environ.get("TITAN_REASONING_MODEL_NAME", "bartowski/microsoft_Phi-4-mini-instruct-GGUF")
TITAN_REASONING_MODEL_FILE: str = os.environ.get("TITAN_REASONING_MODEL_FILE", "microsoft_Phi-4-mini-instruct-Q4_K_M.gguf")
TITAN_REASONING_CONTEXT_LENGTH: int = int(os.environ.get("TITAN_REASONING_CONTEXT_LENGTH", "32768"))
TITAN_REASONING_GPU_LAYERS: int = int(os.environ.get("TITAN_REASONING_GPU_LAYERS", "-1"))

# Coding Specialist (Qwen2.5-Coder-3B-Instruct)
TITAN_CODING_MODEL_PATH: Optional[str] = os.environ.get("TITAN_CODING_MODEL_PATH")
TITAN_CODING_MODEL_NAME: str = os.environ.get("TITAN_CODING_MODEL_NAME", "Qwen/Qwen2.5-Coder-3B-Instruct-GGUF")
TITAN_CODING_MODEL_FILE: str = os.environ.get("TITAN_CODING_MODEL_FILE", "qwen2.5-coder-3b-instruct-q4_k_m.gguf")
TITAN_CODING_CONTEXT_LENGTH: int = int(os.environ.get("TITAN_CODING_CONTEXT_LENGTH", "16384"))
TITAN_CODING_GPU_LAYERS: int = int(os.environ.get("TITAN_CODING_GPU_LAYERS", "-1"))

# ---------------------------------------------------------------------------
# Swarm: Local Agentic Swarm (MoE) — 3 model profiles
# ---------------------------------------------------------------------------
TITAN_SWARM_ENABLED: bool = _bool(os.environ.get("TITAN_SWARM_ENABLED", "true"))
"""Enable local swarm with Titan-Prime (14B GPU) + Titan-Worker (3B CPU) + Vision-Cortex (2B swap)."""

# Titan-Worker (CPU-only helper for background tasks and speculative drafting).
# Default: 0.5B model — maximizes speculative decoding throughput on CPU without
# bottlenecking the 14B GPU model.  The 0.5B drafts tokens ~6x faster than the
# 3B on CPU, and the 14B verifier catches any quality drift in batch.
TITAN_WORKER_MODEL_PATH: Optional[str] = os.environ.get("TITAN_WORKER_MODEL_PATH")
TITAN_WORKER_MODEL_NAME: str = os.environ.get(
    "TITAN_WORKER_MODEL_NAME", "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
)
TITAN_WORKER_MODEL_FILE: str = os.environ.get(
    "TITAN_WORKER_MODEL_FILE", "qwen2.5-0.5b-instruct-q8_0.gguf",
)
TITAN_WORKER_CONTEXT_LENGTH: int = int(os.environ.get("TITAN_WORKER_CONTEXT_LENGTH", "32768"))
# Maximized for CPU draft/background tasks.
TITAN_WORKER_GPU_LAYERS: int = int(os.environ.get("TITAN_WORKER_GPU_LAYERS", "0"))
"""Worker runs on CPU only (n_gpu_layers=0) to preserve VRAM for Prime."""

# Vision-Cortex (2B VLM for visual inspection — dynamically swapped into GPU)
TITAN_VISION_MODEL_PATH: Optional[str] = os.environ.get("TITAN_VISION_MODEL_PATH")
TITAN_VISION_MODEL_NAME: str = os.environ.get(
    "TITAN_VISION_MODEL_NAME", "vikhyatk/moondream2",
)
TITAN_VISION_GPU_SWAP: bool = _bool(os.environ.get("TITAN_VISION_GPU_SWAP", "true"))
"""Enable Vision-Cortex visual inference."""
TITAN_VISION_CORESIDENT: bool = _bool(os.environ.get("TITAN_VISION_CORESIDENT", "true"))
"""When true, keep VLM loaded alongside Prime (needs ~5GB headroom).
When false, suspend Prime before loading VLM (swap mode)."""

# ---------------------------------------------------------------------------
# MCTS Sandboxing (Sequential code verification)
# ---------------------------------------------------------------------------
TITAN_MCTS_ENABLED: bool = _bool(os.environ.get("TITAN_MCTS_ENABLED", "true"))
"""Enable sequential MCTS sandbox for code verification problems."""
TITAN_MCTS_NUM_PATHS: int = int(os.environ.get("TITAN_MCTS_NUM_PATHS", "3"))
"""Number of candidate solution paths to generate (1–10)."""
TITAN_MCTS_SANDBOX_TIMEOUT: int = int(os.environ.get("TITAN_MCTS_SANDBOX_TIMEOUT", "30"))
"""Per-path sandbox execution timeout in seconds."""

# ---------------------------------------------------------------------------
# KV Cache / Inference Tuning (Phase 1)
# ---------------------------------------------------------------------------
TITAN_FLASH_ATTN: bool = _bool(os.environ.get("TITAN_FLASH_ATTN", "true"))
"""Flash attention — reduces memory during inference on RDNA3 (gfx1100). Requires f16 KV cache."""

TITAN_N_THREADS: int = int(os.environ.get("TITAN_N_THREADS", "0"))
"""Number of CPU threads for inference (0 = auto-detect)."""

TITAN_N_THREADS_BATCH: int = int(os.environ.get("TITAN_N_THREADS_BATCH", "0"))
"""Number of CPU threads for batch processing (0 = auto-detect: full cpu_count)."""

TITAN_N_UBATCH: int = int(os.environ.get("TITAN_N_UBATCH", "512"))
"""Micro-batch size for token generation. Keeps GPU compute units saturated during prompt eval."""

TITAN_USE_MLOCK: bool = _bool(os.environ.get("TITAN_USE_MLOCK", "true"))
"""Lock model weights in RAM to prevent OS paging stalls."""

TITAN_OP_OFFLOAD: bool = _bool(os.environ.get("TITAN_OP_OFFLOAD", "true"))
"""Offload all eligible operations to GPU, preventing unnecessary CPU↔GPU round-trips."""

TITAN_NO_PERF: bool = _bool(os.environ.get("TITAN_NO_PERF", "true"))
"""Disable internal llama.cpp perf timing overhead (we track our own timing)."""

TITAN_SPECULATIVE_DECODING: bool = _bool(os.environ.get("TITAN_SPECULATIVE_DECODING", "true"))
"""Enable speculative decoding: 3B worker drafts tokens, 14B prime verifies in batch.
Requires TITAN_SWARM_ENABLED=true and a loaded worker model."""

TITAN_SPECULATIVE_N_DRAFT: int = int(os.environ.get("TITAN_SPECULATIVE_N_DRAFT", "5"))
"""Number of draft tokens per speculative decoding cycle (3-8 recommended)."""

TITAN_OFFLOAD_KQV: bool = _bool(os.environ.get("TITAN_OFFLOAD_KQV", "true"))
"""Offload KQV operations to GPU."""

TITAN_KV_CACHE_TYPE: str = os.environ.get("TITAN_KV_CACHE_TYPE", "f16")
"""KV cache quantization type: f16 | q8_0 | q4_0."""

# ---------------------------------------------------------------------------
# Semantic Routing (Phase 4)
# ---------------------------------------------------------------------------
TITAN_SEMANTIC_ROUTING: bool = _bool(os.environ.get("TITAN_SEMANTIC_ROUTING", "true"))
"""Enable semantic tool matching and task classification via embeddings."""

TITAN_EMBEDDING_MODEL: str = os.environ.get("TITAN_EMBEDDING_MODEL", "all-MiniLM-L6-v2")
"""Sentence-transformers model for semantic routing."""

# ---------------------------------------------------------------------------
# DAG Task Execution (Phase 5)
# ---------------------------------------------------------------------------
TITAN_DAG_ENABLED: bool = _bool(os.environ.get("TITAN_DAG_ENABLED", "true"))
"""Enable DAG-based parallel task decomposition and execution."""

TITAN_DAG_MAX_PARALLEL: int = int(os.environ.get("TITAN_DAG_MAX_PARALLEL", "3"))
"""Maximum parallel steps in DAG execution."""

# ---------------------------------------------------------------------------
# UI Automation / VLM (Phase 6)
# ---------------------------------------------------------------------------
TITAN_UI_AUTOMATION: bool = _bool(os.environ.get("TITAN_UI_AUTOMATION", "true"))
"""Enable pywinauto-based UI automation tools."""

TITAN_VLM_ENABLED: bool = _bool(os.environ.get("TITAN_VLM_ENABLED", "true"))
"""Enable Vision Language Model for screen verification."""

TITAN_VLM_NAME: str = os.environ.get("TITAN_VLM_NAME", "vikhyatk/moondream2")
"""HuggingFace model name for VLM."""

TITAN_VLM_PATH: Optional[str] = os.environ.get("TITAN_VLM_PATH")
"""Local path override for VLM model."""

TITAN_VLM_DEVICE: str = os.environ.get("TITAN_VLM_DEVICE", "cpu")
"""Device for VLM inference (cpu | cuda | hip)."""

# ---------------------------------------------------------------------------
# API / Security
# ---------------------------------------------------------------------------
TITAN_API_KEY: Optional[str] = os.environ.get("TITAN_API_KEY")
"""API bearer-token key. If set, all API requests (except /health) require it."""

TITAN_ADMIN_KEY: Optional[str] = os.environ.get("TITAN_ADMIN_KEY")
"""Admin key for CLI authentication. Generated at runtime if not set."""

TITAN_REQUIRE_AUTH: bool = _bool(os.environ.get("TITAN_REQUIRE_AUTH", "true"))
"""Whether the API server requires authentication."""

TITAN_CORS_ORIGINS: List[str] = [
    o.strip()
    for o in os.environ.get("TITAN_CORS_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")
    if o.strip()
]
"""Allowed CORS origins (comma-separated in env)."""

# ---------------------------------------------------------------------------
# Network
# ---------------------------------------------------------------------------
TITAN_API_HOST: str = os.environ.get("TITAN_API_HOST", "127.0.0.1")
"""API server bind address."""

TITAN_API_PORT: int = int(os.environ.get("TITAN_API_PORT", "8000"))
"""API server port."""

# ---------------------------------------------------------------------------
# Consciousness / Inner Monologue
# ---------------------------------------------------------------------------
TITAN_CONSCIOUSNESS_ENABLED: bool = _bool(os.environ.get("TITAN_CONSCIOUSNESS_ENABLED", "true"))
"""Enable autonomous inner monologue during idle periods."""

TITAN_CONSCIOUSNESS_INTERVAL: int = int(os.environ.get("TITAN_CONSCIOUSNESS_INTERVAL", "30"))
"""Seconds between consciousness thought attempts (default 30)."""

TITAN_CONSCIOUSNESS_WORKSPACE_BUDGET_GB: float = float(os.environ.get("TITAN_CONSCIOUSNESS_WORKSPACE_BUDGET_GB", "5.0"))
"""Maximum disk space in GB for consciousness sub-ledgers (persona, knowledge, security, goals)."""

TITAN_CONSCIOUSNESS_LEARN_COOLDOWN: int = int(os.environ.get("TITAN_CONSCIOUSNESS_LEARN_COOLDOWN", "300"))
"""Minimum seconds between LEARN consciousness cycles (default 5 min)."""

TITAN_CONSCIOUSNESS_REFLECT_COOLDOWN: int = int(os.environ.get("TITAN_CONSCIOUSNESS_REFLECT_COOLDOWN", "300"))
"""Minimum seconds between REFLECT consciousness cycles (default 5 min)."""

TITAN_CONSCIOUSNESS_ACT_COOLDOWN: int = int(os.environ.get("TITAN_CONSCIOUSNESS_ACT_COOLDOWN", "300"))
"""Minimum seconds between ACT consciousness cycles (default 5 min)."""

# ---------------------------------------------------------------------------
# Subconscious (3B CPU-bound model dedicated to the InnerMonologue)
# ---------------------------------------------------------------------------
TITAN_SUBCONSCIOUS_ENABLED: bool = _bool(os.environ.get("TITAN_SUBCONSCIOUS_ENABLED", "true"))
TITAN_SUBCONSCIOUS_MODEL_NAME: str = os.environ.get("TITAN_SUBCONSCIOUS_MODEL_NAME", "bartowski/Qwen2.5-3B-Instruct-GGUF")
TITAN_SUBCONSCIOUS_MODEL_FILE: str = os.environ.get("TITAN_SUBCONSCIOUS_MODEL_FILE", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")

# ---------------------------------------------------------------------------
# Security Warden (dedicated 3B CPU-bound model for threat assessment)
# ---------------------------------------------------------------------------
TITAN_WARDEN_ENABLED: bool = _bool(os.environ.get("TITAN_WARDEN_ENABLED", "true"))
TITAN_WARDEN_MODEL_NAME: str = os.environ.get("TITAN_WARDEN_MODEL_NAME", "bartowski/Qwen2.5-3B-Instruct-GGUF")
TITAN_WARDEN_MODEL_FILE: str = os.environ.get("TITAN_WARDEN_MODEL_FILE", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")

TITAN_KNOWLEDGE_PERSIST_PATH: str = os.environ.get("TITAN_KNOWLEDGE_PERSIST_PATH", "./titan_knowledge.json")
"""File path for knowledge graph persistence."""

TITAN_USER_PROFILE_PATH: str = os.environ.get("TITAN_USER_PROFILE_PATH", "./user_profile.enc")
"""File path for encrypted user profile persistence."""

TITAN_GOALS_PERSIST_PATH: str = os.environ.get("TITAN_GOALS_PERSIST_PATH", "./titan_goals.json")
"""File path for autonomy engine goal persistence."""

TITAN_MODE_WEIGHTS_PERSIST_PATH: str = os.environ.get("TITAN_MODE_WEIGHTS_PERSIST_PATH", "./titan_mode_weights.json")
"""File path for consciousness mode weight persistence."""

TITAN_CONSCIOUSNESS_CONSOLIDATE_COOLDOWN: int = int(os.environ.get("TITAN_CONSCIOUSNESS_CONSOLIDATE_COOLDOWN", "600"))
"""Minimum seconds between CONSOLIDATE consciousness cycles (default 10 min)."""

TITAN_CONSCIOUSNESS_PLAN_COOLDOWN: int = int(os.environ.get("TITAN_CONSCIOUSNESS_PLAN_COOLDOWN", "300"))
"""Minimum seconds between PLAN consciousness cycles (default 5 min)."""

TITAN_CONSCIOUSNESS_RESEARCH_COOLDOWN: int = int(os.environ.get("TITAN_CONSCIOUSNESS_RESEARCH_COOLDOWN", "600"))
"""Minimum seconds between RESEARCH consciousness cycles (default 10 min)."""

# ---------------------------------------------------------------------------
# Thought Quality Scoring (System B)
# ---------------------------------------------------------------------------
TITAN_THOUGHT_QUALITY_ENABLED: bool = _bool(os.environ.get("TITAN_THOUGHT_QUALITY_ENABLED", "true"))
"""Enable thought quality scoring and suppression gate."""

TITAN_THOUGHT_QUALITY_THRESHOLD: float = float(os.environ.get("TITAN_THOUGHT_QUALITY_THRESHOLD", "0.30"))
"""Minimum composite quality score to emit a thought (0.0-1.0)."""

TITAN_THOUGHT_QUALITY_PERSIST_PATH: str = os.environ.get("TITAN_THOUGHT_QUALITY_PERSIST_PATH", "./titan_thought_quality.json")
"""File path for thought quality history persistence."""

# ---------------------------------------------------------------------------
# Transparent Thinking Display
# ---------------------------------------------------------------------------
TITAN_STREAM_THOUGHTS: bool = _bool(os.environ.get("TITAN_STREAM_THOUGHTS", "true"))
"""Stream internal reasoning (TTC, predictions, error deltas, quality gates) to the frontend."""

# ---------------------------------------------------------------------------
# Cognitive Threading (System A)
# ---------------------------------------------------------------------------
TITAN_COGNITIVE_THREADING_ENABLED: bool = _bool(os.environ.get("TITAN_COGNITIVE_THREADING_ENABLED", "true"))
"""Enable cognitive threads that build on thoughts across cycles."""

TITAN_COGNITIVE_THREADS_PERSIST_PATH: str = os.environ.get("TITAN_COGNITIVE_THREADS_PERSIST_PATH", "./titan_threads.json")
"""File path for cognitive thread persistence."""

TITAN_COGNITIVE_THREAD_MAX_ACTIVE: int = int(os.environ.get("TITAN_COGNITIVE_THREAD_MAX_ACTIVE", "4"))
"""Maximum number of active cognitive threads."""

TITAN_COGNITIVE_THREAD_MAX_DEPTH: int = int(os.environ.get("TITAN_COGNITIVE_THREAD_MAX_DEPTH", "7"))
"""Maximum chain depth per cognitive thread before auto-conclusion."""

# ---------------------------------------------------------------------------
# Goal-Aligned Consciousness (System D)
# ---------------------------------------------------------------------------
TITAN_GOAL_ALIGNMENT_ENABLED: bool = _bool(os.environ.get("TITAN_GOAL_ALIGNMENT_ENABLED", "true"))
"""Enable goal context injection and automatic progress tracking."""

TITAN_GROWTH_JOURNAL_INTERVAL_HOURS: int = int(os.environ.get("TITAN_GROWTH_JOURNAL_INTERVAL_HOURS", "168"))
"""Hours between growth journal entries (default 168 = 1 week)."""

# ---------------------------------------------------------------------------
# Structured NDR Baseline (System C)
# ---------------------------------------------------------------------------
TITAN_NDR_STRUCTURED_ENABLED: bool = _bool(os.environ.get("TITAN_NDR_STRUCTURED_ENABLED", "true"))
"""Enable structured NDR with behavioral learning."""

TITAN_NDR_BASELINE_PERSIST_PATH: str = os.environ.get("TITAN_NDR_BASELINE_PERSIST_PATH", "./workspace/security/ndr_baseline.json")
"""File path for NDR baseline persistence."""

# ---------------------------------------------------------------------------
# Ledger Workspace (Disk-Backed Context)
# ---------------------------------------------------------------------------
TITAN_WORKSPACE_ROOT: str = os.environ.get("TITAN_WORKSPACE_ROOT", "./workspace")
"""Root directory for all ledger workspace environments."""

TITAN_WORKSPACE_DISK_BUDGET_GB: float = float(os.environ.get("TITAN_WORKSPACE_DISK_BUDGET_GB", "30"))
"""Maximum disk space in GB for all workspace environments combined."""

TITAN_WORKSPACE_MAX_SECTION_SIZE: int = int(os.environ.get("TITAN_WORKSPACE_MAX_SECTION_SIZE", "50000"))
"""Maximum characters per ledger section (default 50K)."""

# ---------------------------------------------------------------------------
# Goal Management
# ---------------------------------------------------------------------------
TITAN_MAX_ACTIVE_GOALS: int = int(os.environ.get("TITAN_MAX_ACTIVE_GOALS", "5"))
"""Maximum number of active goals. New goals are rejected above this cap."""

TITAN_GOAL_STALE_SECONDS: int = int(os.environ.get("TITAN_GOAL_STALE_SECONDS", "3600"))
"""Prune goals older than this many seconds with no progress (default 1 hr)."""

TITAN_GOAL_SIMILARITY_THRESHOLD: float = float(os.environ.get("TITAN_GOAL_SIMILARITY_THRESHOLD", "0.85"))
"""Cosine similarity threshold for goal deduplication."""

# ---------------------------------------------------------------------------
# Thought Deduplication
# ---------------------------------------------------------------------------
TITAN_THOUGHT_DEDUP_THRESHOLD: float = float(os.environ.get("TITAN_THOUGHT_DEDUP_THRESHOLD", "0.85"))
"""Cosine similarity threshold for thought deduplication."""

TITAN_THOUGHT_DEDUP_WINDOW: int = int(os.environ.get("TITAN_THOUGHT_DEDUP_WINDOW", "5"))
"""Number of recent thoughts to check for deduplication."""

# ---------------------------------------------------------------------------
# Self-Model (persistent self-knowledge in KnowledgeGraph)
# ---------------------------------------------------------------------------
TITAN_SELF_MODEL_MAX_FACTS: int = int(os.environ.get("TITAN_SELF_MODEL_MAX_FACTS", "20"))
"""Maximum self-knowledge entities stored in the knowledge graph."""

TITAN_SELF_MODEL_STALE_DAYS: int = int(os.environ.get("TITAN_SELF_MODEL_STALE_DAYS", "7"))
"""Prune unreferenced self-facts after this many days."""

# ---------------------------------------------------------------------------
# Background Tasks
# ---------------------------------------------------------------------------
TITAN_BG_TASK_TIMEOUT: int = int(os.environ.get("TITAN_BG_TASK_TIMEOUT", "600"))
"""Maximum seconds per background task before timeout (default 10 min)."""

# ---------------------------------------------------------------------------
# Self-Improvement
# ---------------------------------------------------------------------------
TITAN_SELF_IMPROVE_NEUTRAL_LEARN: bool = _bool(os.environ.get("TITAN_SELF_IMPROVE_NEUTRAL_LEARN", "true"))
"""Learn from neutral feedback (not just negative). Enables faster pattern extraction."""

TITAN_SELF_IMPROVE_LEARN_THRESHOLD: int = int(os.environ.get("TITAN_SELF_IMPROVE_LEARN_THRESHOLD", "5"))
"""Minimum feedback entries before auto-learn triggers."""

# ---------------------------------------------------------------------------
# Self-Improvement Proposals (Claude Code Integration)
# ---------------------------------------------------------------------------
TITAN_PROPOSALS_DIR: str = os.environ.get("TITAN_PROPOSALS_DIR", "./.sovereign/proposals")
"""Directory for proposal JSON files."""

TITAN_PROPOSALS_WORKTREE_BASE: str = os.environ.get("TITAN_PROPOSALS_WORKTREE_BASE", "./.sovereign/worktrees")
"""Temporary directory for git worktrees during proposal creation."""

TITAN_PROPOSALS_MAX_PENDING: int = int(os.environ.get("TITAN_PROPOSALS_MAX_PENDING", "10"))
"""Maximum number of pending proposals before rejecting new ones."""

TITAN_PROPOSALS_CLAUDE_TIMEOUT: int = int(os.environ.get("TITAN_PROPOSALS_CLAUDE_TIMEOUT", "900"))
"""Timeout in seconds for Claude Code subprocess during proposals (default 15 min)."""

TITAN_SELF_IMPROVE_ACT_COOLDOWN: int = int(os.environ.get("TITAN_SELF_IMPROVE_ACT_COOLDOWN", "1800"))
"""Minimum seconds between autonomous self-improvement proposals (default 30 min)."""

# ---------------------------------------------------------------------------
# Fine-Tuning
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Conversational Layer
# ---------------------------------------------------------------------------
TITAN_VERBOSITY_MODE: str = os.environ.get("TITAN_VERBOSITY_MODE", "assistant")
"""Verbosity mode: terminal | assistant | debug. Controls response style."""

TITAN_PROMPT_BUDGET_RESERVE: int = int(os.environ.get("TITAN_PROMPT_BUDGET_RESERVE", "4096"))
"""Tokens reserved for user prompt + model output in the prompt compiler budget."""

# ---------------------------------------------------------------------------
# Rate Limiting
# ---------------------------------------------------------------------------
TITAN_RATE_LIMIT_PER_IP: int = int(os.environ.get("TITAN_RATE_LIMIT_PER_IP", "60"))
"""Maximum requests per minute per IP address."""

TITAN_RATE_LIMIT_PER_KEY: int = int(os.environ.get("TITAN_RATE_LIMIT_PER_KEY", "120"))
"""Maximum requests per minute per API key."""

TITAN_TRAINING_DATA_DIR: str = os.environ.get("TITAN_TRAINING_DATA_DIR", "./training_data")
"""Directory for generated training data (JSONL files)."""

TITAN_FINETUNED_MODEL_DIR: str = os.environ.get("TITAN_FINETUNED_MODEL_DIR", "./finetuned_model")
"""Directory for fine-tuned model output (LoRA adapters, merged weights, GGUF)."""

TITAN_VALIDATION_THRESHOLD: float = float(os.environ.get("TITAN_VALIDATION_THRESHOLD", "0.8"))
"""Minimum accuracy (0-1) required for a fine-tuned model to be approved for deployment."""

# ---------------------------------------------------------------------------
# Academic Source Integration (Phase 7)
# ---------------------------------------------------------------------------
TITAN_ACADEMIC_SOURCES_ENABLED: bool = _bool(os.environ.get("TITAN_ACADEMIC_SOURCES_ENABLED", "true"))
"""Enable academic source search (Semantic Scholar, arXiv, PubMed, etc.)."""

TITAN_GOOGLE_API_KEY: Optional[str] = os.environ.get("TITAN_GOOGLE_API_KEY")
"""Google Custom Search API key. If set, web_search uses Google first."""

TITAN_GOOGLE_CSE_ID: Optional[str] = os.environ.get("TITAN_GOOGLE_CSE_ID")
"""Google Custom Search Engine ID. Required alongside TITAN_GOOGLE_API_KEY."""

TITAN_NCBI_API_KEY: Optional[str] = os.environ.get("TITAN_NCBI_API_KEY")
"""Optional NCBI API key — increases PubMed rate limit from 3/s to 10/s."""

TITAN_CORE_API_KEY: Optional[str] = os.environ.get("TITAN_CORE_API_KEY")
"""Optional API key for CORE.ac.uk academic search."""

# ---------------------------------------------------------------------------
# External AI Provider Keys
# ---------------------------------------------------------------------------
TITAN_GEMINI_API_KEY: Optional[str] = os.environ.get("TITAN_GEMINI_API_KEY")
TITAN_CLAUDE_API_KEY: Optional[str] = os.environ.get("TITAN_CLAUDE_API_KEY")
TITAN_OPENAI_API_KEY: Optional[str] = os.environ.get("TITAN_OPENAI_API_KEY")

# ---------------------------------------------------------------------------
# Voice
# ---------------------------------------------------------------------------
TITAN_VOICE_ENABLED: bool = _bool(os.environ.get("TITAN_VOICE_ENABLED", "true"))
"""Enable voice interface (STT + TTS)."""

TITAN_VOICE_CONTINUOUS_LISTENING: bool = _bool(os.environ.get("TITAN_VOICE_CONTINUOUS_LISTENING", "false"))
"""Start continuous listening on boot."""

TITAN_VOICE_AUTO_RESPOND: bool = _bool(os.environ.get("TITAN_VOICE_AUTO_RESPOND", "false"))
"""Automatically speak agent replies via TTS."""

TITAN_VOICE_WHISPER_MODEL: str = os.environ.get("TITAN_VOICE_WHISPER_MODEL", "base")
"""Whisper model size: tiny | base | small | medium | large."""

TITAN_VOICE_WAKE_WORD: str = os.environ.get("TITAN_VOICE_WAKE_WORD", "titan")
"""Wake word that must prefix voice input (empty string disables)."""

TITAN_VOICE_LISTEN_DURATION: float = float(os.environ.get("TITAN_VOICE_LISTEN_DURATION", "5"))
"""Seconds to record per listening cycle."""

TITAN_VOICE_INPUT_DEVICE: str = os.environ.get("TITAN_VOICE_INPUT_DEVICE", "3")
"""Audio input device index or name (empty = system default). Default: 3 = Yeti Stereo Microphone."""

TITAN_VOICE_ENERGY_THRESHOLD: float = float(os.environ.get("TITAN_VOICE_ENERGY_THRESHOLD", "80"))
"""RMS energy threshold for voice activity detection. Chunks below this are silence."""

# ---------------------------------------------------------------------------
# Active Security Response (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_SECURITY_RESPONSE_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_RESPONSE_ENABLED", "true"))
"""Enable active security response ladder (notable → concerning → critical)."""

TITAN_SECURITY_AUTO_KILL_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_AUTO_KILL_ENABLED", "true"))
"""Enable auto-block (firewall rule) for critical anomalies."""

TITAN_SECURITY_EVENT_LOG_PATH: str = os.environ.get("TITAN_SECURITY_EVENT_LOG_PATH", "./workspace/security/events.json")
"""Persistent security event log (JSON)."""

TITAN_SECURITY_SAFE_PROCESSES: str = os.environ.get("TITAN_SECURITY_SAFE_PROCESSES", "")
"""Comma-separated list of additional never-kill safe process names."""

# ---------------------------------------------------------------------------
# Advanced Security Abilities (Phase 7)
# ---------------------------------------------------------------------------
TITAN_SECURITY_NETWORK_MONITOR_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_NETWORK_MONITOR_ENABLED", "true"))
"""Enable real-time network traffic monitor (replaces PowerShell gathering)."""

TITAN_SECURITY_GEOIP_CACHE_TTL: int = int(os.environ.get("TITAN_SECURITY_GEOIP_CACHE_TTL", "3600"))
"""GeoIP cache TTL in seconds."""

TITAN_SECURITY_ENCRYPTED_TRAFFIC_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_ENCRYPTED_TRAFFIC_ENABLED", "true"))
"""Enable encrypted traffic analyzer (TLS/SSL pattern analysis)."""

TITAN_SECURITY_CERT_CHECK_TIMEOUT: int = int(os.environ.get("TITAN_SECURITY_CERT_CHECK_TIMEOUT", "5"))
"""Timeout in seconds for TLS certificate validation checks."""

TITAN_SECURITY_DNS_INTEL_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_DNS_INTEL_ENABLED", "true"))
"""Enable DNS intelligence and threat detection."""

TITAN_SECURITY_THREAT_FEED_PATH: str = os.environ.get("TITAN_SECURITY_THREAT_FEED_PATH", "./workspace/security/threat_domains.txt")
"""Path to user-expandable threat domain list file."""

TITAN_SECURITY_PORT_SCANNER_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_PORT_SCANNER_ENABLED", "true"))
"""Enable port scanner and service fingerprinting."""

TITAN_SECURITY_PORT_BASELINE_PATH: str = os.environ.get("TITAN_SECURITY_PORT_BASELINE_PATH", "./workspace/security/port_baseline.json")
"""Path for port scan baseline persistence."""

TITAN_SECURITY_PORT_SCANNER_MAX_THREADS: int = int(os.environ.get("TITAN_SECURITY_PORT_SCANNER_MAX_THREADS", "50"))
"""Maximum threads for remote port scanning."""

TITAN_SECURITY_PORT_SCANNER_TIMEOUT: float = float(os.environ.get("TITAN_SECURITY_PORT_SCANNER_TIMEOUT", "2.0"))
"""Per-port connect timeout in seconds for remote scanning."""

TITAN_SECURITY_IDS_ENABLED: bool = _bool(os.environ.get("TITAN_SECURITY_IDS_ENABLED", "true"))
"""Enable IDS rules engine (behavioral + signature intrusion detection)."""

TITAN_SECURITY_IDS_RULES_PATH: str = os.environ.get("TITAN_SECURITY_IDS_RULES_PATH", "")
"""Optional path to custom IDS rules file (JSON)."""

TITAN_SECURITY_ALERT_COOLDOWN: int = int(os.environ.get("TITAN_SECURITY_ALERT_COOLDOWN", "600"))
"""Seconds to suppress duplicate security alerts for the same indicator (default 10 min)."""

# ---------------------------------------------------------------------------
# Thompson Sampling Mode Selection (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_THOMPSON_SAMPLING_ENABLED: bool = _bool(os.environ.get("TITAN_THOMPSON_SAMPLING_ENABLED", "false"))
"""Enable Thompson Sampling for consciousness mode selection (replaces deterministic rules)."""

TITAN_THOMPSON_PERSIST_PATH: str = os.environ.get("TITAN_THOMPSON_PERSIST_PATH", "./titan_thompson.json")
"""File path for Thompson Sampling state persistence."""

# ---------------------------------------------------------------------------
# Working Memory Buffer (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_WORKING_MEMORY_ENABLED: bool = _bool(os.environ.get("TITAN_WORKING_MEMORY_ENABLED", "true"))
"""Enable cross-cycle working memory buffer for consciousness."""

TITAN_WORKING_MEMORY_SIZE: int = int(os.environ.get("TITAN_WORKING_MEMORY_SIZE", "7"))
"""Maximum items in working memory buffer."""

TITAN_WORKING_MEMORY_STALE_SECONDS: int = int(os.environ.get("TITAN_WORKING_MEMORY_STALE_SECONDS", "1800"))
"""Eviction age in seconds for stale working memory items."""

# ---------------------------------------------------------------------------
# Temporal Patterns (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_TEMPORAL_PATTERNS_ENABLED: bool = _bool(os.environ.get("TITAN_TEMPORAL_PATTERNS_ENABLED", "true"))
"""Enable temporal pattern learning from user interactions."""

TITAN_TEMPORAL_PERSIST_PATH: str = os.environ.get("TITAN_TEMPORAL_PERSIST_PATH", "./titan_temporal.json")
"""File path for temporal pattern data persistence."""

# ---------------------------------------------------------------------------
# Metacognitive Self-Monitoring (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_METACOGNITIVE_ENABLED: bool = _bool(os.environ.get("TITAN_METACOGNITIVE_ENABLED", "true"))
"""Enable metacognitive self-monitoring (repetition, loop, stagnation detection)."""

# ---------------------------------------------------------------------------
# Proactive Self-Improvement (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_PROACTIVE_SELF_IMPROVE: bool = _bool(os.environ.get("TITAN_PROACTIVE_SELF_IMPROVE", "true"))
"""Scan REFLECT outputs for actionable improvement ideas."""

TITAN_SELF_IMPROVE_VERIFY_TESTS: bool = _bool(os.environ.get("TITAN_SELF_IMPROVE_VERIFY_TESTS", "true"))
"""Run full test suite to verify self-improvement proposals."""

TITAN_SELF_IMPROVE_MIN_TEST_COUNT: int = int(os.environ.get("TITAN_SELF_IMPROVE_MIN_TEST_COUNT", "960"))
"""Minimum passing tests required for a proposal to be accepted."""

TITAN_SELF_IMPROVE_MAX_RETRIES: int = int(os.environ.get("TITAN_SELF_IMPROVE_MAX_RETRIES", "2"))
"""Maximum auto-retry attempts when a self-improvement proposal fails test verification."""

TITAN_SELF_IMPROVE_POST_MERGE_VERIFY: bool = _bool(os.environ.get("TITAN_SELF_IMPROVE_POST_MERGE_VERIFY", "true"))
"""Run full test suite after merging a proposal; auto-revert on failure."""

# ---------------------------------------------------------------------------
# Consciousness Response Priming (Consciousness Overhaul)
# ---------------------------------------------------------------------------
TITAN_CONSCIOUSNESS_PRIMING_ENABLED: bool = _bool(os.environ.get("TITAN_CONSCIOUSNESS_PRIMING_ENABLED", "true"))
"""Enable consciousness-driven response priming (injects working memory, alerts, threads into context)."""

# ---------------------------------------------------------------------------
# Consciousness Token Budget
# ---------------------------------------------------------------------------
TITAN_CONSCIOUSNESS_MAX_TOKENS: int = int(os.environ.get("TITAN_CONSCIOUSNESS_MAX_TOKENS", "2048"))
TITAN_CONSCIOUSNESS_MAX_TOKENS = max(TITAN_CONSCIOUSNESS_MAX_TOKENS, 1536)  # Minimum required for TTC loops
"""Maximum tokens for consciousness thought generation (default 2048, min 1536)."""

# ---------------------------------------------------------------------------
# Quantum Entanglement Layer
# ---------------------------------------------------------------------------
TITAN_QUANTUM_ENABLED: bool = _bool(os.environ.get("TITAN_QUANTUM_ENABLED", "true"))
"""Enable quantum-inspired entanglement layer for cross-subsystem cognitive correlation."""

TITAN_QUANTUM_DECOHERENCE_RATE: float = float(os.environ.get("TITAN_QUANTUM_DECOHERENCE_RATE", "0.02"))
"""Decoherence rate — controls how fast quantum amplitudes decay toward uniform."""

TITAN_QUANTUM_ENTANGLEMENT_STRENGTH: float = float(os.environ.get("TITAN_QUANTUM_ENTANGLEMENT_STRENGTH", "0.5"))
"""Default entanglement strength between concepts."""

TITAN_QUANTUM_PERSIST_PATH: str = os.environ.get("TITAN_QUANTUM_PERSIST_PATH", "./titan_quantum.json")
"""File path for quantum state persistence."""

TITAN_QUANTUM_EVOLVE_INTERVAL: int = int(os.environ.get("TITAN_QUANTUM_EVOLVE_INTERVAL", "1"))
"""Consciousness cycles between full quantum evolutions (1 = every cycle)."""

TITAN_QUANTUM_LEARNING_RATE: float = float(os.environ.get("TITAN_QUANTUM_LEARNING_RATE", "0.01"))
"""Hebbian learning rate for entanglement updates from co-activation."""

TITAN_QUANTUM_EVOLVE_DT: float = float(os.environ.get("TITAN_QUANTUM_EVOLVE_DT", "1.0"))
"""Default time step (seconds) for Lindblad evolution when explicit dt not provided."""

TITAN_QUANTUM_CIRCUIT_ENABLED: bool = _bool(os.environ.get("TITAN_QUANTUM_CIRCUIT_ENABLED", "true"))
"""Enable PennyLane quantum circuit layer (angle embedding + entanglement ansatz). Requires pennylane."""

TITAN_QUANTUM_NUM_QUBITS: int = int(os.environ.get("TITAN_QUANTUM_NUM_QUBITS", "20"))
"""Number of qubits in the quantum circuit (default 20 = ~16 MB state vector)."""

TITAN_QUANTUM_CIRCUIT_LAYERS: int = int(os.environ.get("TITAN_QUANTUM_CIRCUIT_LAYERS", "3"))
"""Number of entanglement layers in the quantum circuit ansatz."""

TITAN_QUANTUM_CIRCUIT_PERSIST_PATH: str = os.environ.get("TITAN_QUANTUM_CIRCUIT_PERSIST_PATH", "./titan_quantum_circuit.json")
"""File path for quantum circuit weight persistence."""

# ---------------------------------------------------------------------------
# Novelty Gate (LLM-powered novelty + hallucination filter)
# ---------------------------------------------------------------------------
TITAN_NOVELTY_GATE_ENABLED: bool = _bool(os.environ.get("TITAN_NOVELTY_GATE_ENABLED", "true"))
"""Enable LLM-powered novelty/hallucination gate for KG ingestion and consciousness loops."""

# ---------------------------------------------------------------------------
# Epistemic Triage (post-novelty KG filter)
# ---------------------------------------------------------------------------
TITAN_EPISTEMIC_TRIAGE_ENABLED: bool = _bool(os.environ.get("TITAN_EPISTEMIC_TRIAGE_ENABLED", "true"))
"""Enable epistemic triage filter — blocks parametric-redundant facts from KG storage."""

# ---------------------------------------------------------------------------
# Cold Start Interview Gate
# ---------------------------------------------------------------------------
TITAN_COLD_START_THRESHOLD: int = int(os.environ.get("TITAN_COLD_START_THRESHOLD", "15"))
"""Minimum user-domain entities before cold start interview mode deactivates."""

# ---------------------------------------------------------------------------
# Failed Predictions Pipeline (Parametric Evolution)
# ---------------------------------------------------------------------------
TITAN_FAILED_PREDICTIONS_PATH: str = os.environ.get("TITAN_FAILED_PREDICTIONS_PATH", "./failed_predictions.jsonl")
"""JSONL file for blindspot extractions from CONSOLIDATE cycles."""
