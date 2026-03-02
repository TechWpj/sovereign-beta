# Sovereign Titan v101 — Architecture Document

> **Purpose**: This document describes the real architecture of Sovereign Titan.
> Claude Code agents MUST read this file before making any changes.
> Last updated: 2026-03-01

---

## 1. Overview

Sovereign Titan is a **locally-hosted autonomous AI operating system**. It is:

- **NOT a cloud service** — runs entirely on local hardware
- **NOT a Mixture-of-Experts (MoE)** — uses 3 separate specialist GGUF models
- **NOT using Vulkan** — uses HIP/ROCm exclusively for GPU acceleration

It runs on an AMD Radeon RX 7900 XT (20GB VRAM, gfx1100 / RDNA 3) with ROCm 7.1.

---

## 2. Critical Architecture Facts

### 2.1 Three Separate Specialist Models (NOT MoE)

Titan uses a **ModelFleet** of 3 independently-loaded GGUF models:

| Role | Model | Params | Context | Purpose |
|------|-------|--------|---------|---------|
| **tool_calling** | Qwen2.5-3B-Instruct | 3B | 16K | Action selection, tool invocation |
| **reasoning** | Phi-4-mini-instruct | 3.8B | 32K | Planning, analysis, synthesis |
| **coding** | Qwen2.5-Coder-3B-Instruct | 3B | 16K | Code generation, debugging |

These are NOT MoE experts. They are **separate models** loaded into separate `Llama` instances via `llama-cpp-python`. The `ModelFleet` manages them; the `ModelRouter` selects which one handles a query.

When `TITAN_FLEET_ENABLED=false`, a single larger model (Qwen2.5-14B) handles everything.

### 2.2 Inference Stack

```
Query → ModelRouter → ModelFleet.get_model(role) → LlamaCppBackend
                                                       ↓
                                                  Llama(model_path,
                                                    n_gpu_layers=-1,
                                                    n_ctx=context_length,
                                                    flash_attn=...,
                                                    offload_kqv=...)
                                                       ↓
                                                  create_chat_completion(
                                                    messages, grammar=GBNF)
```

- `LlamaCppBackend` (`cognitive/model_nexus.py`) wraps `llama-cpp-python`
- Grammar constraints via GBNF (`cognitive/grammar.py`) enforce ReAct output format
- KV cache managed per-backend instance
- All GPU offload via HIP (never Vulkan)

### 2.3 GPU / Build

- **GPU**: AMD Radeon RX 7900 XT (gfx1100, 20GB VRAM)
- **Backend**: HIP/ROCm 7.1 at `C:/Program Files/AMD/ROCm/7.1/`
- **Build flag**: `-DGGML_HIP=ON` (NEVER `-DGGML_VULKAN=ON`)
- **Target arch**: `-DAMDGPU_TARGETS=gfx1100`

---

## 3. Package Map

39 packages under `sovereign_titan/`:

| Package | Purpose | Key Files |
|---------|---------|-----------|
| `agents/` | ReAct agent, DAG executor, deep analysis, orchestration | `react.py`, `execution_paths.py`, `dag_executor.py`, `task_planner.py`, `distiller.py`, `tool_memory.py` |
| `api/` | FastAPI server, OpenAI-compatible endpoints | `server.py`, `routes.py` |
| `autodidactic/` | Embedded training data loading | `loader.py` |
| `automation/` | Deterministic browser automation engine | `engine.py` (~2900 lines) |
| `autonomous/` | Autonomy + background task management | `runner.py`, `manager.py` |
| `cli/` | CLI entry points, interactive shell | `entry.py` (create_enhanced_titan), `shell.py` |
| `cognitive/` | Inference engines, consciousness, inner monologue | `model_fleet.py`, `model_nexus.py`, `inner_monologue.py`, `consciousness.py`, `grammar.py`, `thought_quality.py`, `cognitive_threading.py`, `ndr_baseline.py` |
| `computer_use/` | Desktop + browser automation interfaces | `ui_automation.py`, `desktop.py`, `browser.py` |
| `database/` | Database manager | `manager.py` |
| `documents/` | Document ingestion pipeline | `ingest.py` |
| `email_calendar/` | Email & calendar assistant | `assistant.py` |
| `finetuning/` | Training pipeline (data gen, augmentation, GGUF export) | `pipeline.py`, `data_gen.py` |
| `image_gen/` | Image generation (DALL-E integration) | `generator.py` |
| `kernel/` | Core kernel (v100 + v101) — DO NOT MODIFY | `v100.py`, `v101.py` |
| `knowledge/` | Knowledge graph (entity-relation store) | `graph.py`, `types.py` |
| `legacy_bridge/` | Backward compatibility bridge | `bridge.py` |
| `mcp/` | MCP (Model Context Protocol) client | `client.py` |
| `memory/` | Vector store, RAG, conversation memory, context ledger | `vector_store.py`, `rag.py`, `conversation.py`, `ledger.py`, `ledger_workspace.py`, `session.py`, `embedder.py` |
| `models/` | Model nexus + backend abstractions | `nexus.py` |
| `observability/` | Metrics, logging, health checks | `stack.py`, `metrics.py`, `health.py` |
| `persona/` | Persona engine | `engine.py` |
| `physics/` | Physics simulation layer | `engine.py` |
| `plugins/` | Plugin manager | `manager.py` |
| `prompts/` | Prompt registry & skill definitions | `registry.py` |
| `routing/` | Semantic routing, task classification, model routing | `embeddings.py`, `classifier.py`, `router.py` |
| `safety/` | Adversarial defense, immune system | `immune.py`, `adversarial.py` |
| `security/` | Security kernel, trade execution, policies | `kernel.py`, `trade.py` |
| `self_improvement/` | Self-improvement engine + proposal system | `engine.py`, `proposals.py` |
| `sources/` | Data sources integration | `manager.py` |
| `system/` | Hardware map, app discovery | `hardware.py`, `app_discovery.py` |
| `tools/` | Tool registry + 28 tool implementations | `registry.py`, `base.py`, `schemas.py`, `preflight.py`, + individual tool files |
| `user/` | User profile manager (encrypted credentials) | `profile.py` |
| `utils/` | Utilities & logging | `helpers.py`, `logging.py` |
| `vision/` | Vision engine (OCR, VLM) | `engine.py` |
| `voice/` | Voice interface (Whisper STT + TTS) | `interface.py` |
| `web_ui/` | Web UI server | `server.py` |
| `workflows/` | Workflow engine with triggers/actions | `engine.py` |

---

## 4. Inference Architecture

### 4.1 ModelFleet (`cognitive/model_fleet.py`)

Manages 3 specialist GGUF models. Each is an independent `LlamaCppBackend` instance.

- `get_model(role)` → returns the appropriate backend
- Roles: `tool_calling`, `reasoning`, `coding`
- Feature-flagged: `TITAN_FLEET_ENABLED` (default: false, falls back to single 14B model)

### 4.2 LlamaCppBackend (`cognitive/model_nexus.py`)

Wraps `llama-cpp-python` `Llama` class:

- Loads GGUF model with full GPU offload (`n_gpu_layers=-1`)
- KV cache management (type configurable: f16/q8_0/q4_0)
- Thread count auto-detection
- Grammar parameter threaded through to `create_chat_completion()`

### 4.3 GBNF Grammar (`cognitive/grammar.py`)

Phase 2 feature (feature-flagged via `TITAN_GRAMMAR_ENABLED`):

- Constrains ReAct output to valid `THOUGHT:` / `ACTION:` / `OBSERVATION:` / `ANSWER:` format
- Prevents malformed tool calls and hallucinated actions
- Grammar string built dynamically from registered tool names

---

## 5. Agent Architecture

### 5.1 ReAct Agent (`agents/react.py`)

The main agent loop (~7800 lines). Processes queries through a 5-tier routing priority:

1. **`_try_fast_launch()`** — "open Discord" → direct `system_control` via AppDiscovery
2. **`_try_execution_path()`** — deterministic multi-step workflows (search+open, play media, open website, search-only)
3. **`_try_dag_execution()`** — DAG decomposition for complex multi-step tasks (Phase 5)
4. **`_try_fast_answer()`** — instant answers: time, screen, processes, installed apps
5. **Normal ReAct loop** — model-driven THOUGHT→ACTION→OBSERVATION cycle (max 15 iterations)

Key subsystems wired into the agent:
- `ToolOutcomeMemory` — tracks per-tool success/failure rates
- `ObservationDistiller` — compresses tool output via reasoning model
- `SemanticToolMatcher` — embedding-based tool suggestion (Phase 4)
- `SemanticTaskClassifier` — hybrid semantic+regex classification (Phase 4)
- `TaskPlanner` + `DAGExecutor` — parallel task decomposition (Phase 5)
- `SelfImprovementEngine` — feedback collection

### 5.2 ExecutionPathRouter (`agents/execution_paths.py`)

Deterministic multi-step workflows (~3100 lines):
- **search+open**: web search → pick best result → open in browser
- **play media**: find media → launch player
- **open website**: resolve URL → open browser
- **search-only**: web search → format results

### 5.3 DAG Executor (`agents/dag_executor.py`)

Phase 5 feature (feature-flagged via `TITAN_DAG_ENABLED`):
- `TaskPlanner` decomposes complex queries into a dependency graph
- `DAGExecutor` runs independent steps in parallel (max `TITAN_DAG_MAX_PARALLEL=3`)
- Falls back to sequential ReAct if decomposition fails

### 5.4 Deep Analysis (`agents/deep_analysis.py`)

5-phase research pipeline (~1900 lines):
1. Decompose query into sub-questions
2. Research each sub-question (tools + web)
3. Analyze & cross-reference findings
4. Synthesize into coherent answer
5. Verify key claims

---

## 6. Tool System

### 6.1 ToolRegistry (`tools/registry.py`)

Central registry for all tools. Each tool inherits from `BaseTool` and implements `__call__(**kwargs) → ToolResult`.

### 6.2 Tool Execution Flow

```
ReAct agent selects tool → ToolRegistry.execute(name, **kwargs)
    → Pydantic validation (schemas.py)
    → Pre-flight checks (preflight.py: rate limits, state assertions)
    → Tool.__call__(**kwargs)
    → ToolResult(success, data, error_msg)
```

### 6.3 Registered Tools (28)

| Tool | Description |
|------|-------------|
| `web_search` | DuckDuckGo / Google Custom Search |
| `web_fetch` | Download & parse HTML from URLs |
| `code_execute` | Sandboxed Python execution |
| `calculator` | Math expressions (SymPy) |
| `file_read` | Read files (text, JSON, YAML, CSV) |
| `file_write` | Write/append files atomically |
| `file_delete` | Delete files/directories |
| `shell` | Shell command execution |
| `memory_search` (rag_tool) | Semantic search in vector memory |
| `system_map` | Hardware/software inventory |
| `screen_capture` | Take screenshots |
| `audio_control` | Volume, mute, TTS |
| `system_control` | Launch programs, manage services |
| `container_control` | Docker & WSL management |
| `software_control` | Install/uninstall programs |
| `screen_interact` | Click, type, scroll on screen |
| `browser_interact` | Web page automation (CSS selectors) |
| `window_control` | Manage windows (focus, minimize, snap) |
| `clipboard` | Read/write clipboard |
| `clock` | Current time/date/timezone |
| `external_ai` | Query external AI APIs |
| `document` | Create Word/Excel/PDF documents |
| `user_credentials` | Encrypted credential store |
| `claude_code` | Invoke Claude Code for proposals |
| `academic_search` | Academic databases (Semantic Scholar, arXiv, PubMed) |
| `ui_inspect` | Accessibility tree inspection (Phase 6) |
| `verify_screen` | VLM-based screen verification (Phase 6) |
| `ledger_read_toc` | Read context ledger table of contents |
| `ledger_read_section` | Read context ledger section by heading |
| `ledger_write` | Append/update context ledger sections |

---

## 7. Consciousness System

### 7.1 InnerMonologue (`cognitive/inner_monologue.py`)

Generates autonomous thoughts during idle periods. 7 consciousness modes:

| Mode | Weight | Description |
|------|--------|-------------|
| **THINK** | 40% | Ambient introspection across 8 categories |
| **LEARN** | 15% | Extract insights from conversations → KnowledgeGraph |
| **REFLECT** | 10% | Review performance via SelfImprovementEngine |
| **ACT** | 15% | Proactively execute background tasks (8 templates) |
| **PLAN** | 10% | Set/review goals via AutonomyEngine |
| **CONSOLIDATE** | 5% | Consolidate scattered memory entries |
| **RESEARCH** | 5% | Web research for new knowledge |

### 7.2 Thought Quality (`cognitive/thought_quality.py`)

Suppression gate that filters low-value thoughts:
- Scores: clarity, relevance, originality, grounding, temporal_awareness
- Threshold: `TITAN_THOUGHT_QUALITY_THRESHOLD` (default 0.3)
- Persists quality history to track trends

### 7.3 Cognitive Threading (`cognitive/cognitive_threading.py`)

Persistent reasoning threads that build across cycles:
- Max 4 active threads (`TITAN_COGNITIVE_THREAD_MAX_ACTIVE`)
- Max depth 5 before auto-conclusion (`TITAN_COGNITIVE_THREAD_MAX_DEPTH`)

### 7.4 Consciousness Engine (`cognitive/consciousness.py`)

Global Workspace Theory implementation:
- Workspace size: 7±2 items
- Broadcast threshold: 0.6 (attention weight)
- Attention decay: 0.1 per cycle

### 7.5 NDR Baseline (`cognitive/ndr_baseline.py`)

Structured network detection & response — establishes behavioral baseline, detects anomalies.

---

## 8. Memory System

### 8.1 VectorMemoryStore (`memory/vector_store.py`)

ChromaDB-backed semantic search (fallback: in-memory):
- **Collections**: conversations, feedback, knowledge, default, consciousness
- **TTL categories**: ephemeral (1h), session (24h), learned (7d), permanent
- **Similarity floor**: 0.78 (below = noise)
- **RAG budget**: 1800 chars (~450 tokens, ~15% of 3B context)

### 8.2 ConversationMemory (`memory/conversation.py`)

- In-memory deque (max 50 turns) + vector storage
- Auto-summarize when threshold reached
- Multi-turn context building for ReAct agent

### 8.3 RAG Pipeline (`memory/rag.py`)

Retrieval-augmented generation:
- Retrieves context docs from vector store
- Builds system prompt with retrieved context
- Generates answer via reasoning model

### 8.4 ContextLedger (`memory/ledger.py`)

Physical Markdown scratchpad for complex tasks:
- Table of Contents + sections + status footer
- Thread-safe, auto-persists to disk
- Max 50K chars per section (`TITAN_WORKSPACE_MAX_SECTION_SIZE`)
- Offloads context from KV cache to disk

### 8.5 LedgerWorkspace (`memory/ledger_workspace.py`)

Hierarchical environment manager:
- Root workspace + sub-environments (persona, knowledge, goals, security)
- Disk budget tracking (30GB default)

---

## 9. Self-Improvement System

### 9.1 SelfImprovementEngine (`self_improvement/engine.py`)

Collects user feedback and extracts improvement patterns:
- `add_feedback(query, response, rating, text)` — ratings 0.0 to 1.0
- Learns from ≥5 feedback entries (or 1 if `TITAN_SELF_IMPROVE_NEUTRAL_LEARN` enabled)
- Stores feedback in vector memory (collection: feedback)
- Extracts patterns via model analysis

### 9.2 ProposalManager (`self_improvement/proposals.py`)

Manages the proposal lifecycle for code changes:
- **Create**: Claude Code runs in isolated git worktree, produces diff + test results
- **Persist**: JSON files in `TITAN_PROPOSALS_DIR`
- **Approve**: `git merge --no-ff` into current branch
- **Reject**: Delete branch, mark rejected
- **Never auto-applied** — user must explicitly approve

### 9.3 Claude Code Integration (`tools/claude_code.py`)

Two modes:
- **propose** (default): isolated worktree → diff → Proposal for review
- **direct**: applies changes to live codebase immediately

---

## 10. Kernel

### v100 — SovereignTitan (`kernel/v100.py`) — DO NOT MODIFY

Base kernel with cognitive core, memory integration, basic tool registry.

### v101 — SovereignTitanV101Unified (`kernel/v101.py`) — DO NOT MODIFY

Extended unified kernel with phased initialization:
1. Cognitive Core (model loading)
2. Security Kernel (auth, policies)
3. Legacy Bridge (backward compat)
4. Trade Executor (secure execution)
5. Embedded Data Loader (training examples)

---

## 11. Settings (`settings.py`)

Configuration loaded from environment variables + `.env` file. Key groups:

### Inference
- `TITAN_BACKEND`: auto | llama_cpp | transformers | vllm | simulation
- `TITAN_MODEL_NAME`, `TITAN_MODEL_FILE`: default 14B model
- `TITAN_GPU_LAYERS`: -1 (all layers on GPU)
- `TITAN_CONTEXT_LENGTH`: 32768
- `TITAN_FLEET_ENABLED`: false (enable 3-model fleet)

### Fleet Models
- `TITAN_TOOL_MODEL_NAME` / `TITAN_TOOL_CONTEXT_LENGTH`
- `TITAN_REASONING_MODEL_NAME` / `TITAN_REASONING_CONTEXT_LENGTH`
- `TITAN_CODING_MODEL_NAME` / `TITAN_CODING_CONTEXT_LENGTH`

### Feature Flags (Phased)
- Phase 2: `TITAN_GRAMMAR_ENABLED` (GBNF constraints)
- Phase 4: `TITAN_SEMANTIC_ROUTING` (embedding-based tool matching)
- Phase 5: `TITAN_DAG_ENABLED` (DAG decomposition), `TITAN_DAG_MAX_PARALLEL`
- Phase 6: `TITAN_UI_AUTOMATION` (pywinauto + VLM), `TITAN_VLM_ENABLED`

### Consciousness
- `TITAN_CONSCIOUSNESS_ENABLED`, `TITAN_CONSCIOUSNESS_INTERVAL` (30s)
- Mode cooldowns: LEARN/REFLECT/ACT/PLAN (300s), CONSOLIDATE/RESEARCH (600s)
- `TITAN_THOUGHT_QUALITY_ENABLED`, `TITAN_THOUGHT_QUALITY_THRESHOLD` (0.3)
- `TITAN_COGNITIVE_THREADING_ENABLED`, thread limits

### Self-Improvement
- `TITAN_SELF_IMPROVE_NEUTRAL_LEARN`: true
- `TITAN_SELF_IMPROVE_LEARN_THRESHOLD`: 5
- `TITAN_SELF_IMPROVE_ACT_COOLDOWN`: 1800s
- `TITAN_PROPOSALS_MAX_PENDING`: 10
- `TITAN_PROPOSALS_CLAUDE_TIMEOUT`: 900s

### API & Security
- `TITAN_API_HOST`: 127.0.0.1, `TITAN_API_PORT`: 8000
- `TITAN_API_KEY`, `TITAN_ADMIN_KEY`, `TITAN_REQUIRE_AUTH`

---

## 12. Wiring — `create_enhanced_titan()`

Located in `cli/entry.py`. Initialization order:

1. **Kernel**: `SovereignTitanV101Unified(config)` — cognitive core, security, legacy bridge, trade, autodidactic
2. **Core Components**: VectorMemoryStore, ToolRegistry (28 tools), ConversationMemory
3. **Model Wiring**: ModelFleet (if enabled) or single model via cognitive core
4. **Agents**: ReActAgent, DeepAnalysisPipeline, RAGPipeline, Orchestrator, AutonomousRunner
5. **Semantic Routing** (Phase 4): SemanticToolMatcher, SemanticTaskClassifier → wired to ReAct agent
6. **DAG Execution** (Phase 5): TaskPlanner, DAGExecutor → wired to ReAct agent
7. **UI Automation** (Phase 6): UIInspectTool, VerifyScreenTool → registered in ToolRegistry
8. **Memory Systems**: LedgerWorkspace, ContextLedger, ledger tools
9. **Interfaces**: VisionEngine, VoiceInterface, ComputerUseInterface, MCPManager
10. **Observability**: ObservabilityStack (metrics, logging, health)
11. **Consciousness**: InnerMonologue, KnowledgeGraph, AutonomyEngine, ConsciousnessEngine
12. **Self-Improvement**: SelfImprovementEngine → wired to ReAct agent
13. **Specialized Engines**: FineTuning, Database, Email/Calendar, ImageGen, Plugins, Workflows
14. **Subsystem Wiring**: InnerMonologue.wire_subsystems(...) — connects all consciousness dependencies
15. **API Server**: TitanAPIServer, WebUIServer

---

## 13. Execution Flow

```
User Query
    ↓
[CLI] interactive_shell()  OR  [API] POST /v1/chat/completions
    ↓
ReActAgent.run(query, context)
    ↓
1. _try_fast_launch()     → "open Discord" → AppDiscovery → system_control
2. _try_execution_path()  → deterministic multi-step workflows
3. _try_dag_execution()   → DAG decomposition (Phase 5)
4. _try_fast_answer()     → instant answers (time, screen, processes)
5. Normal ReAct loop      → THOUGHT → ACTION → OBSERVATION (max 15 iters)
    ↓
ANSWER → ConversationMemory.add_turn() → return to user
```

---

## Changelog

<!-- Append-only. New entries go at the bottom. Format:
### [YYYY-MM-DD HH:MM] Proposal {id}: {description}
- Files: file1.py, file2.py
-->

### [2026-03-01] Initial architecture document created
- Comprehensive documentation of all 39 packages, 28 tools, 7 consciousness modes
- Covers inference, agent, memory, self-improvement, and kernel architecture
