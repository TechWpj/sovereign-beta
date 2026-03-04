# Sovereign Titan v101 — Architecture Document

> **Purpose**: This document describes the real architecture of Sovereign Titan.
> Claude Code agents MUST read this file before making any changes.
> Last updated: 2026-03-01

---

## 1. Overview

Sovereign Titan is a **locally-hosted autonomous AI operating system**. It is:

- **NOT a cloud service** — runs entirely on local hardware
- **NOT a Mixture-of-Experts (MoE)** — uses a single GGUF model (Qwen2.5-14B-Instruct)
- **NOT using Vulkan** — uses HIP/ROCm exclusively for GPU acceleration

It runs on an AMD Radeon RX 7900 XT (20GB VRAM, gfx1100 / RDNA 3) with ROCm 7.1.

---

## 2. Critical Architecture Facts

### 2.1 Single Unified Model

Titan uses a single **Qwen2.5-14B-Instruct** GGUF model for all tasks. Role-specific system prompts (tool calling, reasoning, coding) guide behavior based on the task type — the same model handles everything.

The model is loaded via `LlamaCppBackend` (`llama-cpp-python`) with full GPU offload.

> **Legacy:** A `ModelFleet` mode (`TITAN_FLEET_ENABLED=true`) exists that loads 3 smaller specialist models instead. This is disabled by default and not the recommended configuration.

### 2.2 Inference Stack

```
Query → TaskClassifier → role prompt selection → LlamaCppBackend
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

### 4.1 Model Configuration

**Default (single model):** A single Qwen2.5-14B-Instruct model loaded as one `LlamaCppBackend` instance handles all inference. Role-specific system prompts from `agents/prompts.py` adapt its behavior.

**Legacy fleet mode** (`cognitive/model_fleet.py`): When `TITAN_FLEET_ENABLED=true`, loads 3 smaller specialist GGUF models instead. Disabled by default.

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
4. **`_try_fast_answer()`** / **`_try_fast_answer_detailed()`** — instant answers with thought/tool metadata for streaming UI: time, screen, processes, installed apps, current info
5. **Normal ReAct loop** — model-driven THOUGHT→ACTION→OBSERVATION cycle (max 15 iterations)

Key subsystems wired into the agent:
- `ToolOutcomeMemory` — tracks per-tool success/failure rates
- `ObservationDistiller` — compresses tool output via reasoning model
- `SemanticToolMatcher` — embedding-based tool suggestion (Phase 4)
- `SemanticTaskClassifier` — hybrid semantic+regex classification (Phase 4)
- `TaskPlanner` + `DAGExecutor` — parallel task decomposition (Phase 5)
- `SelfImprovementEngine` — feedback collection

#### 5.1.1 Prose Tool-Call Detection & Recovery

The 3B GGUF models frequently output prose descriptions of tool usage ("I'll search for that", "Let me use web_search") instead of the required `ACTION:` / `ACTION_INPUT:` format. When GBNF grammar is active this is prevented at the C++ level, but grammar can silently fail to compile. Three-tier error recovery handles this:

1. **Prose-specific correction** (`_detect_prose_tool_call()` + `_build_prose_correction_prompt()`):
   - Regex patterns detect phrases like "I'll use X", "Let me search", "using the X tool"
   - A verb→tool mapping converts verbs ("search" → web_search, "open" → system_control)
   - Guard: only fires when no THOUGHT/ACTION/ANSWER markers are present
   - On first detection: sends a targeted re-prompt with the correct format and a realistic ACTION_INPUT example

2. **Auto-conversion fallback** (`_auto_convert_prose_to_action()`):
   - Fires after 2 failed re-prompts
   - Uses `_infer_empty_input()` to build params from the task text
   - Falls back to extracting quoted strings from the model's response
   - Constructs and executes a valid tool call directly

3. **Improved generic re-prompt**:
   - Echoes back the model's output (first 100 chars) so it can see what it wrote wrong
   - Includes the exact format template with THOUGHT/ACTION/ACTION_INPUT

**Grammar engagement verification**: Both `run()` and `run_streaming()` log a WARNING if `TITAN_GRAMMAR_ENABLED=true` but the grammar object is None (compilation failure or missing llama_cpp).

**Prompt hardening**: Both `TOOL_CALLING_PROMPT` (prompts.py) and `REACT_SYSTEM_PROMPT` (react.py) include "HOW YOUR OUTPUT IS PROCESSED" blocks and WRONG/RIGHT examples showing that prose descriptions do nothing.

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
| `network_monitor` | Real-time network traffic monitoring (Phase 7) |
| `encrypted_traffic` | TLS/SSL traffic analysis and cert validation (Phase 7) |
| `dns_intel` | DNS intelligence and threat detection (Phase 7) |
| `port_scanner` | Port scanning and service fingerprinting (Phase 7) |
| `ids_scan` | Intrusion detection system rules engine (Phase 7) |
| `ledger_read_toc` | Read context ledger table of contents |
| `ledger_read_section` | Read context ledger section by heading |
| `ledger_write` | Append/update context ledger sections |

---

## 7. Consciousness System

### 7.1 InnerMonologue (`cognitive/inner_monologue.py`)

Generates autonomous thoughts during idle periods. 7 consciousness modes:

| Mode | Weight | Description |
|------|--------|-------------|
| **THINK** | 40% | Ambient introspection across 9 categories with 4-step reasoning chain (OBSERVE→ANALYZE→SYNTHESIZE→CONCLUDE) |
| **LEARN** | 15% | Extract insights from conversations + high-quality THINK outputs → KnowledgeGraph |
| **REFLECT** | 10% | Review performance via SelfImprovementEngine + thought quality metrics |
| **ACT** | 15% | Proactively execute background tasks (8 templates) |
| **PLAN** | 10% | Set/review goals via AutonomyEngine, informed by REFLECT suggestions |
| **CONSOLIDATE** | 5% | Consolidate scattered memory entries |
| **RESEARCH** | 5% | Web research for new knowledge |

**Key features:**
- Token budget: `TITAN_CONSCIOUSNESS_MAX_TOKENS` (default 600)
- Category-adaptive temperature: security=0.3 → curiosity=0.8
- Cross-mode data flywheel: THINK discovers → LEARN extracts → REFLECT evaluates → PLAN sets goals
- 9 THINK categories each have domain-specific cognitive reasoning frameworks

### 7.2 Thought Quality (`cognitive/thought_quality.py`)

Suppression gate that filters low-value thoughts:
- 4 axes: novelty (0.25), depth (0.35), actionability (0.20), grounding (0.20)
- Calibration-anchored scoring prompt (0.2/0.5/0.8 examples per axis)
- Threshold: `TITAN_THOUGHT_QUALITY_THRESHOLD` (default 0.4)
- Persists quality history to track trends

### 7.3 Cognitive Threading (`cognitive/cognitive_threading.py`)

Persistent reasoning threads that build across cycles:
- Max 4 active threads (`TITAN_COGNITIVE_THREAD_MAX_ACTIVE`)
- Max depth 7 before auto-conclusion (`TITAN_COGNITIVE_THREAD_MAX_DEPTH`)
- 3-phase depth system: DEEPEN (early) → CHALLENGE (penultimate) → SYNTHESIZE (final)
- Auto-conclude uses final chain entry (generated with synthesis instruction) as conclusion

### 7.4 Consciousness Engine (`cognitive/consciousness.py`)

Global Workspace Theory implementation:
- Workspace size: 7±2 items
- Broadcast threshold: 0.6 (attention weight)
- Attention decay: 0.1 per cycle

### 7.5 NDR Baseline (`cognitive/ndr_baseline.py`)

Structured network detection & response — establishes behavioral baseline, detects anomalies.

### 7.6 Thompson Sampling (`cognitive/thompson_sampling.py`)

Beta-distribution mode selector replacing vestigial weight-based selection:
- Each consciousness mode has a Beta(alpha, beta) distribution, starting at (2.0, 2.0)
- `select(eligible_modes)` — draws from each Beta, picks the highest sample
- `update(mode, success)` — alpha += 1 on success, beta += 1 on failure
- Decay every 50 cycles (multiply both params by 0.95) to stay responsive
- Atomic JSON persistence to `TITAN_THOMPSON_PERSIST_PATH`
- **Depends on**: settings, inner_monologue (called from `_select_mode()`)
- **Depended on by**: inner_monologue mode selection
- **Feature flag**: `TITAN_THOMPSON_SAMPLING_ENABLED` (default: false)
- **Future integration**: Could incorporate temporal patterns (time-of-day success rates) as Bayesian priors. Could track per-mode token cost to optimize GPU budget allocation.

### 7.7 Working Memory (`cognitive/working_memory.py`)

Cross-cycle scratchpad that persists high-importance items across consciousness cycles:
- `WorkingMemoryItem` dataclass: content (max 500 chars), source, importance, timestamps, access_count
- `add(content, source, importance)` — Jaccard dedup (>0.85 threshold), stale eviction (1800s), capacity eviction (least important)
- `get_prompt_block()` — formats as `WORKING MEMORY:\n  [source] content` for LLM prompt injection
- Max 7 items (`TITAN_WORKING_MEMORY_SIZE`)
- **Depends on**: settings
- **Depended on by**: inner_monologue (prompt building for all 7 modes), `get_cognitive_context()` (response priming)
- **Feature flag**: `TITAN_WORKING_MEMORY_ENABLED` (default: true)
- **Future integration**: Could weight items by access_count for relevance ranking. Could persist across server restarts via JSON. Could integrate with ContextLedger for overflow storage.

### 7.8 Metacognitive Monitor (`cognitive/metacognitive.py`)

Self-monitoring system that detects thought pathologies:
- **Repetition**: Jaccard >0.7 against last 30 thoughts
- **Loop detection**: Same mode 4+ consecutive times
- **Stagnation**: 300+ seconds with no new insight AND repetition_count >= 5
- Recommendations: `force_mode_change`, `randomize_mode`, `increase_temperature`
- `get_health()` — returns score 0.0–1.0 with repetition count and unique mode diversity
- **Depends on**: settings
- **Depended on by**: inner_monologue (`_monologue_loop()` applies recommendations), API server (`/v1/consciousness/health`)
- **Feature flag**: `TITAN_METACOGNITIVE_ENABLED` (default: true)
- **Future integration**: Could feed health scores into Thompson Sampling as success signals. Could trigger automatic REFLECT cycles when health drops below 0.5.

### 7.9 Temporal Pattern Store (`cognitive/temporal_patterns.py`)

Learns user interaction patterns by time-of-day and day-of-week:
- Histogram of interaction counts per (day, hour) slot
- Mode success rates per time period
- `predict_idle_probability()` — 0.0–1.0 based on interaction frequency for current slot
- Atomic JSON persistence to `TITAN_TEMPORAL_PERSIST_PATH`
- **Depends on**: settings
- **Depended on by**: inner_monologue (`notify_user_interaction()` records, `_select_mode()` queries idle probability)
- **Feature flag**: `TITAN_TEMPORAL_PATTERNS_ENABLED` (default: true)
- **Future integration**: Could inform consciousness interval timing (think more when user is expected to be idle). Could feed into Thompson priors per time slot.

### 7.10 Security Event Log (`cognitive/security_events.py`)

Persistent event log for security anomalies:
- `SecurityEvent` dataclass: id, timestamp, level (notable/concerning/critical), event_type, process, remote, port, anomaly_score, action_taken
- `SecurityEventLog`: bounded to 500 events, atomic JSON persistence, filtered queries
- `to_frontend_format()` returns frontend-compatible field names: `timestamp` (epoch float), `process_name`, `remote_ip`, `remote_port`, `action` (mapped from internal `process`, `remote`, `port`, `action_taken`)
- `to_dict()` preserves internal field names for persistence round-trips
- **Depends on**: settings (`TITAN_SECURITY_EVENT_LOG_PATH`)
- **Depended on by**: SecurityResponseEngine, inner_monologue, API server (`/v1/security/events`, `/v1/security/scan`, `/v1/security/report`), frontend SecurityAlertPanel
- **Feature flag**: `TITAN_SECURITY_RESPONSE_ENABLED` (default: true)

### 7.11 Security Response Engine (`cognitive/security_response.py`)

Active response ladder for network anomalies:
- **Notable (0.3–0.6)**: Log to SecurityEventLog only
- **Concerning (0.6–0.8)**: Log + broadcast `security_alert` SSE event
- **Critical (0.8+)**: Log + SSE + auto-block remote IP via Windows Firewall (`New-NetFirewallRule`)
- 24 immune system processes (csrss, svchost, explorer, etc.) + user-configurable whitelist
- **Depends on**: SecurityEventLog, settings, inner_monologue (broadcast callbacks)
- **Depended on by**: inner_monologue (`_run_security_scan()`, `run_manual_scan()`), API server (SSE events, `/v1/security/scan`)
- **Feature flags**: `TITAN_SECURITY_RESPONSE_ENABLED`, `TITAN_SECURITY_AUTO_KILL_ENABLED`
- **Future integration**: Could integrate with Windows Event Log for forensic correlation. Could build an IP reputation database from repeated blocks.

### 7.12 Manual Security Scan (`cognitive/inner_monologue.py::run_manual_scan`)

On-demand security scan triggered via API, bypassing the consciousness loop rotation:
- `run_manual_scan()` — public async method returning a structured report dict
- `_gather_scan_data()` — shared helper extracting PowerShell data gathering (reused by `_run_security_scan`)
- `_generate_scan_summary()` — optional model-driven natural-language summary
- Report includes: timestamp, connection count, anomalies, security events, active windows, summary, baseline size
- **API endpoints**: `POST /v1/security/scan` (trigger scan), `GET /v1/security/report` (comprehensive report with event history)
- **Depends on**: NDRBaseline, SecurityResponseEngine, SecurityEventLog, GPU scheduler
- **Depended on by**: API server, frontend SecurityAlertPanel ("Scan Now" button)
- **Feature flags**: `TITAN_NDR_STRUCTURED_ENABLED`, `TITAN_SECURITY_RESPONSE_ENABLED`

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
- **Depends on**: ModelNexus, VectorMemoryStore
- **Depended on by**: inner_monologue (REFLECT mode), ReAct agent
- **Future integration**: Could weight feedback by recency. Could correlate with Thompson Sampling success signals.

### 9.2 ProposalManager (`self_improvement/proposals.py`)

Manages the proposal lifecycle for code changes:
- **Create**: Claude Code runs in isolated git worktree, produces diff + test results
- **Persist**: JSON files in `TITAN_PROPOSALS_DIR`
- **Approve**: `git merge --no-ff` into current branch
- **Reject**: Delete branch, mark rejected
- **Never auto-applied** — user must explicitly approve
- **Verification fields**: `verification_result` and `baseline_test_count` for audit trail
- **Depends on**: git CLI
- **Depended on by**: ClaudeCodeTool, inner_monologue (auto-reject on test failure)
- **Future integration**: Could track proposal success rate per category. Could auto-prioritize proposals that fix known test failures.

### 9.3 Claude Code Integration (`tools/claude_code.py`)

Two modes:
- **propose** (default): isolated worktree → diff → Proposal for review
- **direct**: applies changes to live codebase immediately
- `_PROPOSE_PROMPT_SUFFIX` injects architecture rules and change constraints
- **Depends on**: ProposalManager, claude CLI, git CLI
- **Depended on by**: inner_monologue (`_handle_self_improve()`)

### 9.4 Self-Improvement Guidelines (`self_improvement/guidelines.py`)

Structured guidance injected into the self-improvement pipeline:
- **`REFINEMENT_GUIDELINES`**: Teaches the local GGUF model how to structure a coding prompt. Requires WHAT, WHY, WHERE, HOW, TESTS, and SAFETY sections. Includes examples of good vs. bad prompts.
- **`EXECUTION_GUIDELINES`**: Appended to prompts sent to Claude Code. Covers protected files, testing requirements, common mistakes, and output format.
- **Depends on**: nothing (pure constants)
- **Depended on by**: inner_monologue (`_handle_self_improve()`)
- **Future integration**: Could be dynamically updated based on proposal success/failure rates. Could include recently rejected proposal patterns as "don't do this" examples.

### 9.5 Self-Improvement Pipeline (full data flow)

```
REFLECT mode generates thought
    ↓
Thought matches improvement markers ("should add", "need to fix", etc.)
    ↓
Stored as _latest_improvement_idea (text + timestamp, max 500 chars)
    ↓
ACT mode selects self_improve template (if idea exists, cooldown elapsed)
    ↓
_handle_self_improve():
    1. Load REFINEMENT_GUIDELINES
    2. Local GGUF model refines idea into structured coding prompt (800 tokens)
    3. Load EXECUTION_GUIDELINES + GitHub repo reference
    4. Send full prompt to claude_code tool (propose mode)
    ↓
Claude Code (in isolated git worktree):
    1. Reads ARCHITECTURE.md and source files
    2. Implements changes
    3. Runs pytest (full suite)
    4. Captures diff + test results
    ↓
_verify_proposal() — strict gates:
    - tests.ran == True
    - tests.failed == 0
    - tests.passed >= TITAN_SELF_IMPROVE_MIN_TEST_COUNT (960)
    - tests.exit_code == 0
    ↓
Pass → Proposal stored for user review
Fail → Auto-rejected via ProposalManager.reject()
```

### 9.6 Architecture Update Requirement

**Every self-improvement proposal MUST update this file (`ARCHITECTURE.md`).**

The Claude Code prompt includes instructions to:
1. Read this file before making changes
2. Update relevant sections after making changes
3. Append to the Changelog at the bottom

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
- Phase 7: `TITAN_SECURITY_NETWORK_MONITOR_ENABLED`, `TITAN_SECURITY_ENCRYPTED_TRAFFIC_ENABLED`, `TITAN_SECURITY_DNS_INTEL_ENABLED`, `TITAN_SECURITY_PORT_SCANNER_ENABLED`, `TITAN_SECURITY_IDS_ENABLED`

### Consciousness
- `TITAN_CONSCIOUSNESS_ENABLED`, `TITAN_CONSCIOUSNESS_INTERVAL` (30s)
- Mode cooldowns: LEARN/REFLECT/ACT/PLAN (300s), CONSOLIDATE/RESEARCH (600s)
- `TITAN_THOUGHT_QUALITY_ENABLED`, `TITAN_THOUGHT_QUALITY_THRESHOLD` (0.3)
- `TITAN_COGNITIVE_THREADING_ENABLED`, thread limits
- `TITAN_THOMPSON_SAMPLING_ENABLED` (false): Beta-distribution mode selection
- `TITAN_THOMPSON_PERSIST_PATH`: Thompson state persistence file
- `TITAN_WORKING_MEMORY_ENABLED` (true): Cross-cycle working memory buffer
- `TITAN_WORKING_MEMORY_SIZE` (7): Max items in working memory
- `TITAN_WORKING_MEMORY_STALE_SECONDS` (1800): Eviction age for stale items
- `TITAN_METACOGNITIVE_ENABLED` (true): Repetition/loop/stagnation detection
- `TITAN_TEMPORAL_PATTERNS_ENABLED` (true): Time-of-day interaction learning
- `TITAN_TEMPORAL_PERSIST_PATH`: Temporal data persistence file
- `TITAN_CONSCIOUSNESS_PRIMING_ENABLED` (true): Inject working memory + security into response context

### Security Response
- `TITAN_SECURITY_RESPONSE_ENABLED` (true): Active security response ladder
- `TITAN_SECURITY_AUTO_KILL_ENABLED` (true): Auto-block critical anomaly IPs via firewall
- `TITAN_SECURITY_EVENT_LOG_PATH`: Persistent security event log (JSON)
- `TITAN_SECURITY_SAFE_PROCESSES`: Comma-separated never-kill whitelist

### Self-Improvement
- `TITAN_SELF_IMPROVE_NEUTRAL_LEARN`: true
- `TITAN_SELF_IMPROVE_LEARN_THRESHOLD`: 5
- `TITAN_SELF_IMPROVE_ACT_COOLDOWN`: 1800s
- `TITAN_PROACTIVE_SELF_IMPROVE` (true): Scan REFLECT thoughts for improvement ideas
- `TITAN_SELF_IMPROVE_VERIFY_TESTS` (true): Run full test suite on proposals
- `TITAN_SELF_IMPROVE_MIN_TEST_COUNT` (960): Minimum passing tests for approval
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
7b. **Advanced Security** (Phase 7): NetworkMonitor, EncryptedTrafficAnalyzer, DNSIntelligenceEngine, IDSEngine → tools registered in ToolRegistry, instances wired into InnerMonologue consciousness pipeline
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

### [2026-03-04 02:00] Phase 7: Advanced Security Abilities (5 new capabilities)
- **Ability 1 — Real-Time Network Monitor**: `security/network_monitor.py` + `tools/network_monitor.py` — psutil-native connection tracking, bandwidth trending, protocol classification, GeoIP, replaces PowerShell gathering
- **Ability 2 — Encrypted Traffic Analyzer**: `security/encrypted_traffic.py` + `tools/encrypted_traffic.py` — TLS/cleartext classification, cert validation, Shannon entropy, per-process encryption ratios, risk flags
- **Ability 3 — DNS Intelligence**: `security/dns_intel.py` + `tools/dns_intel.py` — Windows DNS cache parsing, threat feed matching, DGA detection, DNS tunneling, DoH bypass detection
- **Ability 4 — Port Scanner**: `security/port_scanner.py` + `tools/port_scanner.py` — local psutil LISTEN scan, remote TCP connect scan, banner grabbing, service fingerprinting, vulnerability check, baseline drift
- **Ability 5 — IDS Engine**: `security/ids_engine.py` + `tools/ids_tool.py` — 6 built-in rules (port scan, brute force, exfiltration, rate spike, lateral movement, DNS signature), IDSAlert.to_anomaly() feeds SecurityResponseEngine
- **Integration**: settings.py (12 new settings), tools/registry.py (+5 tools), tools/schemas.py (+5 param schemas), tools/preflight.py (+5 timeouts), cognitive/inner_monologue.py (enhanced _run_security_scan with full pipeline), cli/entry.py (instantiation + wiring)
- **Tests**: 123 new tests across 5 test files (test_network_monitor.py, test_encrypted_traffic.py, test_dns_intel.py, test_port_scanner.py, test_ids_engine.py)
- **Data flow**: NetworkMonitor.take_snapshot() → EncryptedTrafficAnalyzer.analyze() → DNSIntelligenceEngine.analyze() → IDSEngine.analyze() → NDRBaseline.update_baseline() → merge anomalies → SecurityResponseEngine.handle_anomalies()
- Files: security/network_monitor.py, security/encrypted_traffic.py, security/dns_intel.py, security/port_scanner.py, security/ids_engine.py, tools/network_monitor.py, tools/encrypted_traffic.py, tools/dns_intel.py, tools/port_scanner.py, tools/ids_tool.py, tools/registry.py, tools/schemas.py, tools/preflight.py, settings.py, cognitive/inner_monologue.py, cli/entry.py, workspace/security/threat_domains.txt

### [2026-03-01] Initial architecture document created
- Comprehensive documentation of all 39 packages, 28 tools, 7 consciousness modes
- Covers inference, agent, memory, self-improvement, and kernel architecture

### [2026-03-02] Consciousness loop overhaul — 7 major improvements
- Added: Thompson Sampling (7.6), Working Memory (7.7), Metacognitive Monitor (7.8), Temporal Patterns (7.9), Security Event Log (7.10), Security Response Engine (7.11)
- Added: Self-improvement guidelines (9.4), full pipeline documentation (9.5), architecture update requirement (9.6)
- Updated: Settings (11) with 16 new feature flags across consciousness, security, and self-improvement
- Files: cognitive/thompson_sampling.py, cognitive/working_memory.py, cognitive/metacognitive.py, cognitive/temporal_patterns.py, cognitive/security_events.py, cognitive/security_response.py, self_improvement/guidelines.py, cognitive/inner_monologue.py, api/server.py, cli/entry.py

### [2026-03-02] Manual security scan + UI fixes
- Fixed: `to_frontend_format()` field names to match frontend expectations (timestamp, process_name, remote_ip, remote_port, action)
- Fixed: `securityAlerts` prop not passed from App.jsx to ConsciousnessView
- Added: `run_manual_scan()` public method on InnerMonologue for on-demand scans
- Added: `_gather_scan_data()` shared helper (extracted from `_run_security_scan`)
- Added: `_generate_scan_summary()` model-driven summary generation
- Added: `POST /v1/security/scan` and `GET /v1/security/report` API endpoints
- Added: `triggerSecurityScan()` and `getSecurityReport()` frontend API client functions
- Added: "Scan Now" button and collapsible report section in SecurityAlertPanel
- Added: Section 7.12 (Manual Security Scan) to architecture doc
- Files: cognitive/security_events.py, cognitive/inner_monologue.py, api/server.py, frontend/src/App.jsx, frontend/src/api/client.js, frontend/src/components/SecurityAlertPanel.jsx, tests/test_security_response.py

### [2026-03-02] Prose tool-call detection & error recovery pipeline
- Added: `_detect_prose_tool_call()` — regex-based detection of prose tool descriptions (3 patterns + verb→tool mapping)
- Added: `_build_prose_correction_prompt()` — targeted re-prompt with tool-specific ACTION_INPUT examples
- Added: `_auto_convert_prose_to_action()` — last-resort fallback that constructs and executes a tool call from context
- Modified: `run()` and `run_streaming()` else branches — inserted prose detection after hallucinated-OBSERVATION check, improved generic re-prompt to echo model output
- Added: Grammar engagement warning — logs WARNING when `TITAN_GRAMMAR_ENABLED=true` but grammar compilation failed
- Added: "HOW YOUR OUTPUT IS PROCESSED" + WRONG/RIGHT examples to both TOOL_CALLING_PROMPT and REACT_SYSTEM_PROMPT
- Improved: GBNF compilation failure log message in grammar.py
- Added: Section 5.1.1 (Prose Tool-Call Detection & Recovery) to architecture doc
- Files: agents/react.py, agents/prompts.py, cognitive/grammar.py, tests/test_prose_detection.py

### [2026-03-03] 10x Consciousness Quality Upgrade
- Rewritten: THOUGHT_PROMPT with 4-step reasoning chain (OBSERVE→ANALYZE→SYNTHESIZE→CONCLUDE), 5-8 sentences
- Rewritten: All 9 CATEGORY_INSTRUCTIONS with domain-specific cognitive reasoning frameworks
- Added: Category-adaptive temperature map (security=0.3 → curiosity=0.8)
- Added: `TITAN_CONSCIOUSNESS_MAX_TOKENS` setting (default 600, was hardcoded 300)
- Upgraded: Quality scoring prompt with calibration anchors (0.2/0.5/0.8 per axis), rebalanced weights (depth=0.35)
- Raised: `TITAN_THOUGHT_QUALITY_THRESHOLD` default 0.3 → 0.4
- Raised: `TITAN_COGNITIVE_THREAD_MAX_DEPTH` default 5 → 7
- Upgraded: Cognitive thread continuation with 3-phase depth (DEEPEN→CHALLENGE→SYNTHESIZE)
- Upgraded: `_auto_conclude` uses final synthesis entry instead of mechanical concatenation
- Added: Cross-mode data flywheel — LEARN ingests high-quality THINK outputs, REFLECT sees quality metrics, PLAN sees REFLECT suggestions
- Files: cognitive/inner_monologue.py, cognitive/thought_quality.py, cognitive/cognitive_threading.py, settings.py, cli/entry.py

### [2026-03-04] Conversational improvements — 6 large upgrades
- Expanded: Context window 32K → 131K (`TITAN_CONTEXT_LENGTH`), context_buffer maxlen 100 → 200
- Added: `TITAN_SESSION_CONTEXT_CHARS` setting (default 6000) for configurable session context cap
- Expanded: Conversation session — window 6→12 turns, relevance_k 3→5, min 0.45→0.35, snippets 100→200/80→150 chars
- Added: Adaptive response temperature — `_classify_temperature()` with 5 query types (factual=0.2, technical=0.25, general=0.3, conversation=0.5, creative=0.7)
- Added: Tone detection — `_detect_tone()` with 5 emotional patterns (frustrated/excited/confused/urgent/casual), directive injected into system prompt
- Added: Anti-repetition post-processing — `_deduplicate_answer()` with Jaccard sentence dedup + repeated phrase removal, chained into `_sanitize_answer()`
- Added: Response quality gate — `_check_answer_quality()` checks length, duplicates, filler ratio; max 1 retry via `quality_retried` flag in both `run()` and `run_streaming()`
- Files: settings.py, cognitive/model_nexus.py, memory/session.py, agents/react.py
- Tests: tests/test_conversational_v2.py (30+ tests covering all 6 improvements)

### [2026-03-04] Response quality — web search triggering + structured formatting
- Expanded: `_CURRENT_INFO_RE` with forward-looking/geopolitical patterns (what's going to happen, future of, situation in, conflict in, etc.)
- Expanded: `_SEARCH_BENEFICIAL_RE` with analysis patterns (what will happen, pros and cons, impact of, what's happening in, etc.)
- Fixed: `_pre_search_current_info()` now synthesizes structured answers for complex current-info queries instead of returning None
- Upgraded: Assistant verbosity mode scales response depth with question complexity (analysis questions get markdown headers, bullets, specifics)
- Added: ANSWER FORMATTING section to REACT_SYSTEM_PROMPT (headers, bold, bullets for complex topics)
- Added: 3 new web search directives for predictions, geopolitical situations, and real-world analysis
- Upgraded: `_synthesize_search_answer()` non-concise mode uses structured markdown format, max_tokens 250→600
- Expanded: `_REFUSAL_RE` catches "without real-time data", "as an AI system...cannot", "predictive algorithms"
- Files: agents/react.py

### [2026-03-04] IDS false positive reduction + whitelisting
- Added: `SAFE_PROCESS_STEMS`, `LOOPBACK_ADDRS`, `EPHEMERAL_PORT_MIN` constants to IDS engine
- Added: `_is_loopback()`, `_is_safe_process()` static methods
- Fixed: All 5 behavioral rules skip safe processes, loopback, ephemeral ports
- Files: security/ids_engine.py, tests/test_ids_engine.py

### [2026-03-04] SSE streaming markdown preservation
- Fixed: `text.split()` destroyed newlines/formatting in streamed responses
- Added: `_tokenize_preserving_format()` preserves markdown structure during SSE streaming
- Files: api/server.py

### [2026-03-04] Consciousness thought formatting upgrade
- Changed: THOUGHT_PROMPT now encourages markdown (## headlines, **bold**, bullets, blockquotes)
- Files: cognitive/inner_monologue.py

### [2026-03-04] Auto-search inversion + forced ReAct routing
- Inverted: `_auto_search_context` from narrow allowlist to broad blocklist (`_NO_SEARCH_RE`)
- Fixed: server.py always routes through ReAct agent (removed TaskClassifier bypass to raw model)
- Broadened: `_REFUSAL_RE` catches more refusal phrasings
- Files: agents/react.py, api/server.py

### [2026-03-04] Fast-path thought process in streaming UI
- Added: `_try_fast_answer_detailed()` returns answer + thought/tool metadata
- Fixed: Fast-path streaming now yields thought, tool_call, tool_result events before answer
- Files: agents/react.py
