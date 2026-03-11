# Sovereign Titan v101 — Architecture Document

> **Purpose**: This document describes the real architecture of Sovereign Titan.
> Claude Code agents MUST read this file before making any changes.
> Last updated: 2026-03-04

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
                                                    messages)
```

- `LlamaCppBackend` (`cognitive/model_nexus.py`) wraps `llama-cpp-python`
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
| `cognitive/` | Inference engines, consciousness, inner monologue | `model_fleet.py`, `model_nexus.py`, `inner_monologue.py`, `consciousness.py`, `thought_quality.py`, `cognitive_threading.py`, `ndr_baseline.py` |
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
| `security/` | Security kernel, trade execution, policies, autonomous warden | `kernel.py`, `trade.py`, `warden.py` |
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

The model may occasionally output prose descriptions of tool usage ("I'll search for that", "Let me use web_search") instead of the required `ACTION:` / `ACTION_INPUT:` format. Three-tier error recovery handles this:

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
- **Homeostatic starvation boost**: Modes idle > 5 cycles get sample × 1.5^(cycles-5), capped at ~7.59×. Prevents THINK/LEARN dominance
- `update(mode, success)` — alpha += 1 on success, beta += 1 on failure
- `record_selection(mode)` — resets mode's starvation counter, increments all others. Called from inner_monologue after each cycle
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

### 7.9 Quantum Entanglement Layer (`cognitive/quantum_layer.py`)

27 quantum-inspired entangled concepts organized as a 3x3x3 cube (Domain x Modality x Temporal). Uses **Lindblad master equation dynamics** for open quantum system evolution — density matrix is the primary state, evolved via a Liouvillian superoperator.

**Axes:**
- Domain: Cognitive (0-8), Operational (9-17), Environmental (18-26)
- Modality: Analytical, Creative, Integrative
- Temporal: Reactive, Deliberative, Prospective

**Core State:**
- `_density_matrix` (27x27, complex128): primary state — Hermitian, positive semi-definite, trace 1
- `_correlation` (27x27, float64): pairwise entanglement strengths (Hebbian-learned)
- `_frequencies` (27, float64): concept-specific Hamiltonian rotation frequencies
- `_gamma` (27, float64): per-concept decoherence rates

**Lindblad Dynamics:**
- **Liouvillian** (729x729 complex128): L(rho) = -i[H,rho] + Σ(L_k ρ L_k† - ½{L_k†L_k, ρ})
  - Hamiltonian H = diag(frequencies) — phase rotation
  - Lindblad operators L_k = √γ_k |uniform><k| — decoherence toward mixed state
  - Correlation-based exchange operators for entangled pairs
- **Propagator**: exp(L*dt) cached per time step via scipy.linalg.expm
- `evolve(dt)`: vectorize rho → apply propagator → reshape → enforce Hermiticity/trace/positivity

**Key Operations:**
- `evolve(dt)`: Lindblad evolution with decoherence + Hamiltonian rotation + entanglement coupling
- `measure(concept_id)`: Born rule (p_k = rho[k,k]) with Lüders collapse (rho → P_k ρ P_k / p_k) + entangled partner excitation
- `excite(concept_id, energy)`: Adjust diagonal population, propagate to entangled partners, re-normalize
- `interfere(concept_ids)`: Density matrix coherences (off-diagonal real parts) between concepts
- `get_entropy()`: Von Neumann entropy S = -Tr(ρ log ρ). Range: [0, ln(27)≈3.30]
- `partial_trace(keep)`: 3-qutrit decomposition → 3x3 reduced density matrix for domain/modality/temporal subsystem
- `_update_entanglement(a, b, co_activation)`: Hebbian learning — strengthens correlation from co-activation

**Default Entanglement Topology:**
- Same Domain: strength 0.3
- Same Modality: strength 0.2
- Same Temporal: strength 0.15
- Adjacent (share 2 of 3 axes): strength 0.5

**Subsystem Callbacks (all trigger Hebbian learning on co-activated concepts):**
- `on_thought_scored(category, score)` ← ThoughtQualityScorer (wired in _generate_thought)
- `on_mode_selected(mode, success)` ← Thompson/mode selection in monologue loop
- `on_security_event(severity)` ← Security scan handler in consciousness (wired in _do_security_scan)
- `on_tool_outcome(tool_name, success)` ← Tool execution in _tool_augmented_generate
- `on_metacognitive_health(score)` ← MetacognitiveMonitor (low health → stronger entanglement)

**Integration Points (in InnerMonologue):**
1. **Category selection**: Quantum dominant concepts bias THINK category choice via `THOUGHT_CATEGORY_MAP` overlap scoring
2. **Temperature modulation**: Quantum coherence adjusts generation temperature — high coherence → lower temp (focused), low coherence → higher temp (exploratory)
3. **Mode selection prompt**: Quantum focus/diffuse state injected as natural language context into model-driven mode selection
4. **Thought prompt context**: Natural language cognitive state description (coherence, entropy, dominant concepts) replaces cryptic metadata injection
5. After each mode execution: `evolve()`, feed mode outcome via `on_mode_selected()`
6. After thought quality scoring: `on_thought_scored()` (in `_generate_thought`)
7. After tool execution: `on_tool_outcome()` (in `_tool_augmented_generate`)
8. After security scan: `on_security_event()` (in `_do_security_scan`)
9. Inject dominant concepts into ConsciousnessEngine workspace (salience-gated, natural language)
10. Inject dominant concept into WorkingMemory (fidelity-gated, natural language)
11. Feed MetacognitiveMonitor health to modulate entanglement strength
12. Persist high-coherence events to KnowledgeGraph

**Tool Access:** `QuantumStateTool` (`tools/quantum_state.py`) — actions: summary, dominant, measure, excite, coherence, entropy, partial_trace, entanglement_graph.

- **Depends on**: numpy, scipy.linalg.expm, pennylane (optional), settings.py (`TITAN_QUANTUM_*` flags)
- **Depended on by**: InnerMonologue (category selection, temperature modulation, mode selection, thought prompts), QuantumStateTool
- **Feature flag**: `TITAN_QUANTUM_ENABLED` (default: true)
- **Persistence**: JSON file at `TITAN_QUANTUM_PERSIST_PATH` (density matrix format, backward-compatible with legacy amplitude format)
- **Tests**: `tests/test_quantum_layer.py` (78 tests, 14 classes)

### 7.9b PennyLane Quantum Circuit (`cognitive/quantum_circuit.py`)

Real quantum circuit simulation using PennyLane's `lightning.qubit` state-vector simulator. Implements the hybrid classical-quantum pipeline: classical consciousness features → angle embedding on qubits → CNOT entanglement ansatz → parameterized rotations → PauliZ measurement → concept population adjustments.

**Architecture:**
- **20 qubits** = 2^20 = 1,048,576 probability amplitudes (~16 MB state vector)
- **3 entanglement layers**: CNOT chain (0→1→...→19→0) + RX/RY/RZ parameterized rotations per qubit
- **180 trainable parameters** (3 layers × 20 qubits × 3 rotation angles)
- **Angle Embedding**: classical features in [-1, 1] → rotation angles [0, π] on Bloch spheres

**20 Classical Features (extracted from consciousness state):**
1. Mode success rates (7): think, learn, reflect, act, plan, consolidate, research
2. Consciousness metrics (6): avg thought quality, security level, metacognitive health, working memory load, idle probability, goal progress
3. Temporal/session (5): conversation recency, uptime, time-of-day sin/cos, cycle count
4. Self-referential (2): previous coherence, previous entropy

**Qubit-to-Concept Mapping:** Each of the 20 qubit outputs maps to specific concept IDs via `QUBIT_CONCEPT_MAP`. Multiple qubits can influence the same concept (overlapping influences accumulate and average). All 27 concepts are covered.

**Hebbian Weight Update:** Instead of gradient-based backpropagation (which requires O(params) circuit evaluations and would blow up RAM), weights are updated via Hebbian learning: successful consciousness cycles strengthen the weights that produced the current outputs. Learning rate: `TITAN_QUANTUM_LEARNING_RATE`.

**Hybrid Evolution Flow (in `QuantumConceptLayer.evolve_circuit()`):**
1. Lindblad evolution (physics-based decoherence/entanglement)
2. PennyLane circuit forward pass on extracted features
3. Map 20 outputs → 27 concept population deltas (scale 0.05)
4. Apply deltas to density matrix diagonal
5. Re-normalize, enforce Hermiticity, enforce PSD (eigenvalue clipping)
6. Feed Hebbian reward signal (+0.5 success, -0.3 failure)

**Fallback:** If PennyLane is not installed or circuit init fails, the system falls back to pure Lindblad evolution transparently.

- **Depends on**: pennylane, numpy, settings.py (`TITAN_QUANTUM_CIRCUIT_*` flags)
- **Depended on by**: QuantumConceptLayer (via `attach_circuit()`)
- **Feature flag**: `TITAN_QUANTUM_CIRCUIT_ENABLED` (default: true)
- **Persistence**: JSON file at `TITAN_QUANTUM_CIRCUIT_PERSIST_PATH` (weights, history)
- **Tests**: `tests/test_quantum_circuit.py` (46 tests, 10 classes)

### 7.14 Consciousness Dialogue (`cognitive/consciousness_dialogue.py`)

Persistent, undeletable conversation thread between the consciousness system and the user. Messages are disk-backed via ContextLedger and cannot be deleted through the API.

**Core API:**
- `ask(question, context)`: Consciousness posts a question for the user → persists + broadcasts via SSE
- `reply(text)`: User replies → persists, clears pending question
- `get_history(limit)`: Return recent messages (append-only, no deletion)
- `has_pending_question()`: Check if there's an unanswered question
- `wait_for_response(timeout)`: Blocking wait for user reply (used by consciousness loop)
- `register_broadcast(callback)`: SSE delivery registration

**SSE Event:** `consciousness_question` — emitted when consciousness asks a question

**Dialogue Activation (in InnerMonologue):**
After successful LEARN, ACT, RESEARCH, or REFLECT cycles, `_maybe_engage_user()` asks the model whether its recent thoughts warrant a user-facing question. 5-minute cooldown between checks. The model outputs JSON `{"engage": true, "question": "..."}` to trigger `_ask_user()`. When the user replies via the API, `on_dialogue_reply()` injects the reply into working memory and emits an observation thought.

**API Endpoints:**
- `POST /v1/consciousness/dialogue` — user replies (text in body); also calls `inner_monologue.on_dialogue_reply()` to feed reply into consciousness
- `GET /v1/consciousness/dialogue` — retrieve history (limit query param)
- DELETE is explicitly NOT implemented — thread is undeletable

**Persistence:** Ledger at `workspace/consciousness/dialogue/ledger.md` (append-only)

- **Depends on**: ContextLedger, threading
- **Depended on by**: InnerMonologue (via `_ask_user()`), TitanAPIServer
- **Wired in**: `cli/entry.py` (creates from workspace), passed to `wire_subsystems`
- **Tests**: `tests/test_consciousness_dialogue.py` (11 tests, 4 classes)

### 7.13 Truthful Self-Improvement Pipeline

Ensures the self-improvement loop is honest about outcomes, recoverable via save states, and self-healing via auto-retry.

**Problem**: The previous anti-confabulation gate was too aggressive — it blocked Sovereign from reporting real actions. The actual issues are narrower: THINK-mode ambient thoughts hallucinate actions, ACT/LEARN emissions claim success without checking tool outcomes, and no mechanism exists for save states, auto-retry on failure, or post-merge verification.

**Approach — lighter touch**:

1. **Prompt-level framing** — CAPABILITIES and PLANNING category instructions use analysis-only framing ("do NOT claim you have executed or set up anything"). No global suffix appended to all categories — only categories prone to confabulation are constrained.

2. **Quality scoring penalty** — `ThoughtQualityScorer._heuristic_score()` applies a -0.15 grounding penalty per confabulation marker (reduced from -0.3 to avoid over-suppression).

3. **Emission message fixes** (kept from previous implementation):
   - ACT cycle: outcome-aware "Executed task" / "Attempted task" / "no tool output"
   - ACT cycle: "Queued background task" instead of "I submitted"
   - LEARN cycle: "Stored goal-relevant triple" / "Extracted and stored N knowledge triple(s)"

**Save states** (`self_improvement/proposals.py`):
- `Proposal` dataclass gains `save_state_tag` and `merge_commit` fields
- `approve()` creates a `save/{proposal_id}` git tag before merge, captures merge commit hash after
- `detect_rollbacks()` scans approved proposals whose merge commits are missing from `git log`
- `revert()` programmatically reverts a proposal's merge commit

**Auto-retry on failure** (`cognitive/inner_monologue.py`):
- When `_handle_self_improve()` verification fails, builds a failure diagnosis prompt with test output
- Re-invokes Claude Code with failure context (up to `TITAN_SELF_IMPROVE_MAX_RETRIES` attempts, default 2)
- Re-verifies the retry; rejects only after all retries exhausted

**Post-merge verification** (`self_improvement/proposals.py`):
- After `approve()` merges, runs `pytest tests/ -x -q` if `TITAN_SELF_IMPROVE_POST_MERGE_VERIFY` is true
- Auto-reverts via `git revert --no-edit HEAD` on test failure, marks proposal as `rolled_back`

**Rollback detection** (`cognitive/inner_monologue.py`):
- `_check_rollbacks()` called every 20 consciousness cycles
- Detects rolled-back proposals, emits awareness thought, feeds improvement idea for retry
- Updates change log status to `rolled_back`

**Settings**:
- `TITAN_SELF_IMPROVE_MAX_RETRIES` (default 2) — max auto-retry attempts
- `TITAN_SELF_IMPROVE_POST_MERGE_VERIFY` (default true) — run tests after merge

- **Depends on**: `ProposalManager`, `SelfImprovementLog`, `ThoughtQualityScorer`, `claude_code` tool
- **Depended on by**: `InnerMonologue._handle_self_improve()`, `InnerMonologue._check_rollbacks()`
- **Tests**: `tests/test_inner_monologue.py`, `tests/test_thought_quality.py`, `tests/test_self_improve_save_states.py`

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
- Phase 4: `TITAN_SEMANTIC_ROUTING` (embedding-based tool matching)
- Phase 5: `TITAN_DAG_ENABLED` (DAG decomposition), `TITAN_DAG_MAX_PARALLEL`
- Phase 6: `TITAN_UI_AUTOMATION` (pywinauto + VLM), `TITAN_VLM_ENABLED`
- Phase 7: `TITAN_SECURITY_NETWORK_MONITOR_ENABLED`, `TITAN_SECURITY_ENCRYPTED_TRAFFIC_ENABLED`, `TITAN_SECURITY_DNS_INTEL_ENABLED`, `TITAN_SECURITY_PORT_SCANNER_ENABLED`, `TITAN_SECURITY_IDS_ENABLED`
- Acceleration: `TITAN_SPECULATIVE_DECODING` (false), `TITAN_SPECULATIVE_N_DRAFT` (5) — 3B worker drafts tokens on CPU, 14B prime batch-verifies on GPU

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
- `TITAN_EPISTEMIC_TRIAGE_ENABLED` (true): Post-novelty KG filter — blocks parametric-redundant facts
- `TITAN_COLD_START_THRESHOLD` (15): Min user-domain entities before cold start interview deactivates
- `TITAN_FAILED_PREDICTIONS_PATH` (./failed_predictions.jsonl): JSONL file for blindspot extractions

### Quantum Entanglement Layer
- `TITAN_QUANTUM_ENABLED` (true): Enable 27-concept quantum Lindblad entanglement layer
- `TITAN_QUANTUM_DECOHERENCE_RATE` (0.02): Per-concept decoherence rate (Lindblad operator strength)
- `TITAN_QUANTUM_ENTANGLEMENT_STRENGTH` (0.5): Default inter-concept correlation strength
- `TITAN_QUANTUM_PERSIST_PATH` (./titan_quantum.json): State persistence file (density matrix format)
- `TITAN_QUANTUM_EVOLVE_INTERVAL` (1): Consciousness cycles between full evolutions
- `TITAN_QUANTUM_LEARNING_RATE` (0.01): Hebbian learning rate for entanglement from co-activation
- `TITAN_QUANTUM_EVOLVE_DT` (1.0): Default time step for Lindblad evolution
- `TITAN_QUANTUM_CIRCUIT_ENABLED` (true): Enable PennyLane quantum circuit (angle embedding + entanglement ansatz)
- `TITAN_QUANTUM_NUM_QUBITS` (20): Number of qubits in PennyLane circuit (2^N amplitudes, ~16MB at 20)
- `TITAN_QUANTUM_CIRCUIT_LAYERS` (3): Entanglement layers in the circuit ansatz
- `TITAN_QUANTUM_CIRCUIT_PERSIST_PATH` (./titan_quantum_circuit.json): Circuit weight persistence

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
13b. **Quantum Layer** (if `TITAN_QUANTUM_ENABLED`): QuantumConceptLayer → loads state from disk; if `TITAN_QUANTUM_CIRCUIT_ENABLED`, attaches PennyLane QuantumCircuitLayer (20 qubits, 3 layers, ~1M amplitudes); registers QuantumStateTool in ToolRegistry
13c. **Consciousness Dialogue**: ConsciousnessDialogue → created from workspace dialogue ledger, stored on titan instance
14. **Subsystem Wiring**: InnerMonologue.wire_subsystems(...) — connects all consciousness dependencies (including quantum_layer, consciousness_dialogue)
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
- Added: "HOW YOUR OUTPUT IS PROCESSED" + WRONG/RIGHT examples to both TOOL_CALLING_PROMPT and REACT_SYSTEM_PROMPT
- Added: Section 5.1.1 (Prose Tool-Call Detection & Recovery) to architecture doc
- Files: agents/react.py, agents/prompts.py, tests/test_prose_detection.py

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

### [2026-03-04] Quantum Entanglement Layer (27 concepts)
- Added: `cognitive/quantum_layer.py` — QuantumConceptLayer: 27 entangled concepts in a 3x3x3 cube (Domain x Modality x Temporal), density matrices, amplitude evolution, phase interference, decoherence, measurement collapse, entanglement topology, persistence
- Added: `tools/quantum_state.py` — QuantumStateTool: ReAct agent access (summary, dominant, measure, excite, coherence, entanglement_graph)
- Added: `tests/test_quantum_layer.py` — 57 tests across 9 test classes
- Modified: `settings.py` — 5 new `TITAN_QUANTUM_*` settings (ENABLED, DECOHERENCE_RATE, ENTANGLEMENT_STRENGTH, PERSIST_PATH, EVOLVE_INTERVAL)
- Modified: `tools/schemas.py` — QuantumStateParams validation model
- Modified: `tools/preflight.py` — quantum_state timeout in RESOURCE_BOUNDS
- Modified: `cognitive/inner_monologue.py` — wire_subsystems accepts quantum_layer; monologue loop evolves quantum state, feeds mode outcomes, biases weights via interference, injects into workspace/memory; thought prompts include quantum state summary
- Modified: `cli/entry.py` — QuantumConceptLayer init block (feature-flagged), QuantumStateTool registration, quantum_layer passed to wire_subsystems
- Files: cognitive/quantum_layer.py, tools/quantum_state.py, tests/test_quantum_layer.py, settings.py, tools/schemas.py, tools/preflight.py, cognitive/inner_monologue.py, cli/entry.py, ARCHITECTURE.md

### [2026-03-04] Anti-confabulation gate for consciousness system
- Rewritten: CAPABILITIES prompt (analysis-only framing, no action claims)
- Rewritten: PLANNING prompt (analysis-only framing, no action claims)
- Fixed: ACT cycle emissions — "I directly completed" → outcome-aware "Executed task" / "Attempted task"
- Fixed: ACT cycle emissions — "I submitted a proactive task" → "Queued background task"
- Fixed: LEARN cycle emissions — "I learned something relevant" → "Stored goal-relevant triple"
- Fixed: LEARN cycle emissions — "I just learned N new fact(s)" → "Extracted and stored N knowledge triple(s)"
- Added: Confabulation penalty in `ThoughtQualityScorer._heuristic_score()` — -0.15 grounding per marker
- Files: cognitive/inner_monologue.py, cognitive/thought_quality.py, tests/test_inner_monologue.py, tests/test_thought_quality.py, ARCHITECTURE.md

### [2026-03-04] Truthful Self-Improvement Pipeline with Save States & Auto-Retry
- Removed: `_CONFABULATION_PATTERNS`, `_ANTI_CONFABULATION`, `_reality_check()`, global suffix on CATEGORY_INSTRUCTIONS (overly aggressive)
- Reduced: Confabulation penalty 0.3 → 0.15 per marker in `ThoughtQualityScorer._heuristic_score()`
- Added: `save_state_tag` and `merge_commit` fields to `Proposal` dataclass
- Added: `save_state_tag` and `merge_commit` fields to `ChangeEntry` dataclass
- Modified: `ProposalManager.approve()` — creates `save/{id}` git tag before merge, captures merge commit hash after
- Added: `ProposalManager.detect_rollbacks()` — scans approved proposals for missing merge commits in git history
- Added: `ProposalManager.revert()` — programmatic `git revert` of a proposal's merge commit
- Added: Post-merge test verification in `approve()` — runs `pytest tests/ -x -q`, auto-reverts on failure
- Added: `_check_rollbacks()` method in `InnerMonologue` — detects rollbacks every 20 cycles, emits awareness thought, feeds retry idea
- Modified: `_handle_self_improve()` — auto-retry with failure diagnosis prompt (up to `TITAN_SELF_IMPROVE_MAX_RETRIES` attempts)
- Added: `proposal_manager` parameter to `wire_subsystems()`
- Modified: `cli/entry.py` — creates `ProposalManager` instance, passes to `wire_subsystems()`
- Added: `TITAN_SELF_IMPROVE_MAX_RETRIES` setting (default 2)
- Added: `TITAN_SELF_IMPROVE_POST_MERGE_VERIFY` setting (default true)
- Added: `rolled_back` status in `SelfImprovementLog.get_summary()`
- Updated: Section 7.13 in architecture doc (Anti-Confabulation Gate → Truthful Self-Improvement Pipeline)
- Added: `tests/test_self_improve_save_states.py` — 12 tests for save states, rollback detection, auto-retry, post-merge verification
- Updated: `tests/test_inner_monologue.py` — removed `_reality_check`/`_CONFABULATION_PATTERNS` tests, kept prompt framing tests
- Updated: `tests/test_thought_quality.py` — adjusted thresholds for 0.15 penalty
- Files: cognitive/inner_monologue.py, cognitive/thought_quality.py, self_improvement/proposals.py, self_improvement/change_log.py, settings.py, cli/entry.py, tests/test_inner_monologue.py, tests/test_thought_quality.py, tests/test_self_improve_save_states.py, tests/test_claude_code_proposals.py, ARCHITECTURE.md

### [2026-03-04] Quantum Lindblad Rewrite + Consciousness Attribution Fix + Persistent Dialogue Thread

**Feature 1: Quantum Lindblad Rewrite** — replaced ad-hoc amplitude/phase dynamics with mathematically principled open quantum system evolution.
- Rewritten: `cognitive/quantum_layer.py` — Lindblad master equation dynamics via Liouvillian superoperator (729x729), Von Neumann entropy, partial trace over 3-qutrit decomposition, Born rule measurement with Lüders collapse, Hebbian entanglement learning from co-activation, density matrix coherences for interference
- Added: `get_entropy()` — Von Neumann entropy [0, ln(27)]
- Added: `partial_trace(keep)` — 3x3 reduced density matrix for domain/modality/temporal subsystem
- Added: `_update_entanglement(a, b, co_activation)` — Hebbian learning on entanglement topology
- Changed: Density matrix is now primary state (not amplitudes+phases). Persistence saves/loads density matrix.
- Changed: `evolve()` uses Liouvillian superoperator with scipy.linalg.expm (cached propagator)
- Changed: `measure()` uses Born rule probabilities with Lüders collapse instead of fidelity boost
- Changed: `interfere()` reads density matrix coherences instead of cos(phase_diff)
- Changed: All callbacks (`on_thought_scored`, `on_mode_selected`, `on_security_event`, `on_tool_outcome`) now trigger Hebbian learning
- Added: Backward-compatible load() that handles legacy amplitude format
- Updated: `tools/quantum_state.py` — new actions: entropy, partial_trace (with axis labels and subsystem entropy)
- Added: `TITAN_QUANTUM_LEARNING_RATE` (0.01), `TITAN_QUANTUM_EVOLVE_DT` (1.0) settings
- Updated: `tests/test_quantum_layer.py` — 78 tests across 14 classes (Liouvillian, Von Neumann entropy, partial trace, Born rule, Hebbian learning)

**Feature 2: Consciousness Thought Attribution Fix** — consciousness thoughts now carry explicit `role: "consciousness"` marker.
- Modified: `cognitive/inner_monologue.py` — thought dict now includes `role: "consciousness"`
- Modified: Vector memory metadata includes `role: "consciousness"`
- Modified: Consciousness ledger entries prefixed with `[SELF/CATEGORY]` instead of `[CATEGORY]`
- Modified: Sub-ledger headings prefixed with `[SELF]` (Identity, Goal, Insight, Activity)
- SSE broadcast data automatically carries the new `role` field

**Feature 3: Persistent Consciousness-to-User Dialogue Thread** — undeletable, disk-backed conversation channel.
- Added: `cognitive/consciousness_dialogue.py` — ConsciousnessDialogue class (ask/reply, persistence, broadcast, history)
- Added: `memory/ledger_workspace.py` — `get_consciousness_dialogue()` accessor
- Modified: `cognitive/inner_monologue.py` — `_ask_user()` method, `consciousness_dialogue` in wire_subsystems
- Modified: `api/server.py` — POST/GET `/v1/consciousness/dialogue` endpoints, `consciousness_question` SSE event
- Modified: `cli/entry.py` — creates ConsciousnessDialogue from workspace, passes to wire_subsystems, stores on titan
- Added: `frontend/src/components/ConsciousnessDialogue.jsx` — undeletable dialogue thread component
- Modified: `frontend/src/hooks/useEventStream.js` — `consciousness_question` SSE listener, `dialogueMessages` state

**Quantum callback wiring in InnerMonologue:**
- Added: `on_thought_scored()` call in `_generate_thought()` after quality scoring
- Added: `on_security_event()` call in `_do_security_scan()` after anomaly detection
- Added: `on_tool_outcome()` call in `_tool_augmented_generate()` after tool execution

- Files: cognitive/quantum_layer.py, cognitive/consciousness_dialogue.py, cognitive/inner_monologue.py, tools/quantum_state.py, memory/ledger_workspace.py, api/server.py, cli/entry.py, settings.py, frontend/src/components/ConsciousnessDialogue.jsx, frontend/src/hooks/useEventStream.js, tests/test_quantum_layer.py, tests/test_consciousness_dialogue.py, ARCHITECTURE.md

### [2026-03-04] Wire Quantum Layer into Behavior + Activate Consciousness Dialogue

**Feature 1: Quantum → Behavior Integration** — connected the quantum Lindblad dynamics to actual consciousness behavior instead of writing to unused state.
- Changed: `settings.py` — `TITAN_QUANTUM_ENABLED` default from `false` to `true`
- Changed: `cognitive/inner_monologue.py` — Quantum-biased THINK category selection using `THOUGHT_CATEGORY_MAP` overlap scoring with dominant quantum concepts
- Added: Quantum coherence temperature modulation — high coherence → lower temperature (focused), low coherence → higher temperature (exploratory)
- Changed: Replaced cryptic `[Quantum State]: Coherence: 0.02 | Entropy: 3.28` injection with natural language `COGNITIVE STATE:` description the model can actually use
- Added: Quantum focus context in mode selection prompt — model sees cognitive focus labels when deciding next mode
- Removed: Dead `_mode_weights` interference multiplication code (wrote to dict nothing read)
- Improved: Working memory and consciousness workspace injections now use natural language instead of metadata

**Feature 2: Consciousness Dialogue Activation** — the consciousness can now initiate conversations with the user.
- Added: `_maybe_engage_user()` — after LEARN/ACT/RESEARCH/REFLECT cycles, model decides if it has something worth sharing (5-min cooldown, JSON decision protocol)
- Added: `on_dialogue_reply()` — injects user's dialogue reply into working memory (importance=0.9) and emits observation thought
- Added: Post-cycle dialogue check wiring in consciousness loop (gated on success, non-THINK mode, no pending question)
- Changed: `api/server.py` — `POST /v1/consciousness/dialogue` now calls `inner_monologue.on_dialogue_reply()` to feed user replies into consciousness

- Files: settings.py, cognitive/inner_monologue.py, api/server.py, ARCHITECTURE.md

### [2026-03-04] PennyLane Quantum Circuit Upgrade (Hybrid Classical-Quantum)

Upgraded from pure Lindblad density matrix dynamics to a hybrid system with a real PennyLane quantum circuit simulation — implementing the QML pipeline from the quantum specification.

**New module**: `cognitive/quantum_circuit.py`
- PennyLane `lightning.qubit` state-vector simulator: 20 qubits = 2^20 = 1,048,576 probability amplitudes (~16 MB)
- AngleEmbedding: 20 classical features → qubit rotations on Bloch spheres
- CNOT entanglement chain (0→1→...→19→0) + 3 layers of parameterized RX/RY/RZ rotations
- 180 trainable parameters, Hebbian weight updates (no gradient backprop — avoids RAM explosion)
- Feature extraction: 7 mode success rates + 6 consciousness metrics + 5 temporal/session + 2 self-referential quantum metrics
- Qubit-to-concept mapping: 20 outputs → 27 concept population adjustments via QUBIT_CONCEPT_MAP

**Modified**: `cognitive/quantum_layer.py`
- Added: `attach_circuit(circuit)` — attaches PennyLane circuit to QuantumConceptLayer
- Added: `evolve_circuit(features)` — hybrid evolution: Lindblad + circuit forward pass + density matrix adjustment + PSD enforcement
- Added: `circuit_hebbian_update(reward)` — passes reward signal to circuit
- Save/load now includes circuit weight persistence

**Modified**: `cognitive/inner_monologue.py`
- Added: `_extract_quantum_features()` — extracts 20 features from consciousness state (mode outcomes, thought quality, security, metacognition, working memory, temporal, goals, self-referential)
- Consciousness loop: when circuit is attached, calls `evolve_circuit(features)` instead of plain `evolve()`; feeds Hebbian reward (+0.5 success, -0.3 failure) after each cycle

**Modified**: `cli/entry.py`
- Quantum init block: creates QuantumCircuitLayer (if `TITAN_QUANTUM_CIRCUIT_ENABLED`), loads persisted weights, attaches to QuantumConceptLayer

**Modified**: `settings.py`
- Added: `TITAN_QUANTUM_CIRCUIT_ENABLED` (true), `TITAN_QUANTUM_NUM_QUBITS` (20), `TITAN_QUANTUM_CIRCUIT_LAYERS` (3), `TITAN_QUANTUM_CIRCUIT_PERSIST_PATH`

**New tests**: `tests/test_quantum_circuit.py` — 46 tests across 10 classes: feature extraction, circuit creation, forward pass, concept mapping, Hebbian learning, persistence, hybrid integration, feature name consistency

- Files: cognitive/quantum_circuit.py, cognitive/quantum_layer.py, cognitive/inner_monologue.py, cli/entry.py, settings.py, tests/test_quantum_circuit.py, ARCHITECTURE.md

### [2026-03-05] Performance: lightning.qubit + Shared Embedding Pool

**PennyLane simulator upgrade**: Swapped `default.qubit` (pure Python/NumPy) to `lightning.qubit` (C++/OpenMP). Benchmarked ~9x faster circuit evaluation (233ms vs 2076ms per forward pass on 20 qubits). Falls back to `default.qubit` if `pennylane-lightning` is not installed.

**Shared embedding singleton + query cache**: Created `routing/embedding_pool.py` — a thread-safe singleton that ensures all components (SemanticToolMatcher, SemanticTaskClassifier, VectorMemoryStore, ExecutionPathRouter) share one SentenceTransformer instance (~90 MB) instead of loading 3 separate copies (~270 MB). Added a 30-second LRU cache for query embeddings so the same user query isn't re-encoded when multiple subsystems process it on the same request (cache hit: <0.01ms vs encode: ~18ms).

**Modified**: `cognitive/quantum_circuit.py` — device creation tries `lightning.qubit` first, falls back to `default.qubit`
**New**: `routing/embedding_pool.py` — `get_shared_model()` singleton, `encode()` with TTL cache (128 entries, 30s TTL)
**Modified**: `routing/embeddings.py` — SemanticToolMatcher and SemanticTaskClassifier use shared model + cached encode
**Modified**: `memory/vector_store.py` — VectorMemoryStore uses shared model singleton + cached encode
**Modified**: `agents/execution_paths.py` — ExecutionPathRouter uses cached encode for semantic intent matching
- Files: cognitive/quantum_circuit.py, routing/embedding_pool.py, routing/embeddings.py, memory/vector_store.py, agents/execution_paths.py, ARCHITECTURE.md

### [2026-03-05] Fix: Execution path misclassifying conversational queries as system commands

Fixed execution path router incorrectly matching questions and pasted text to system action paths:
- **"what do you think is going to be the end result of the ukraine situation?"** was routed to `kill_process` (word "end" triggered the pattern)
- Long pasted text containing the word "Install" was routed to `install_software`

**Fixes applied:**
1. `kill_process` pattern: removed "end" from the catch-all alternative, added `^` anchor so only explicit commands like "kill chrome" match
2. `install_software` pattern: added `^` anchor so only commands starting with "install" match, not mentions mid-text
3. Added **conversational intent guard** in `match()`: queries starting with question words (what/who/why/how/etc.) or containing opinion/analysis keywords, plus any text >300 chars, are blocked from matching system action paths (kill_process, install_software, open_app, open_url)
4. Removed "end" from `_ACTION_PATTERNS` kill_process entry in LegacyTaskClassifier

- Files: agents/execution_paths.py, ARCHITECTURE.md

### [2026-03-05] Wire mode weights into model-driven selection + fix stale tests

The `_mode_weights` system (adaptive weight adjustment based on success rates, efficiency, and thought quality) was being computed, saved, and persisted but never actually read by `_select_mode()`, which is now fully model-driven.

**Changes:**
1. **Mode effectiveness context** injected into `_select_mode()` prompt — the model now sees which modes have been most effective from past outcomes (e.g. "learn is strongest, act needs improvement"), informing its mode choice
2. **Updated stale tests** in `test_deterministic_state.py` and `test_consciousness_fixes.py` — tests assumed old deterministic priority-based mode selection; updated to verify eligibility (modes are offered to the model) rather than asserting exact selection outcomes

- Files: cognitive/inner_monologue.py, tests/test_deterministic_state.py, tests/test_consciousness_fixes.py, ARCHITECTURE.md

### [2026-03-05] Training Regime Parser + Diagnostic Training Runner

**New scripts** for parsing the comprehensive training regime document and running diagnostic fine-tuning:

1. **`parse_training_regime.py`** — Parses `newtrainingregime.txt` (270 execution traces across 19 categories) into JSONL training data. Classifies each example by role (tool_calling/reasoning/coding), prepends the appropriate system prompt from `get_role_prompt()`, and outputs per-role + combined JSONL files with parse statistics. Parsed 255/270 examples (15 skipped due to incomplete traces).

2. **`train_with_diagnostics.py`** — Diagnostic training runner for the unified Qwen2.5-14B-Instruct model using QLoRA via DirectML. Collects per-step metrics (loss, LR, grad norm, memory, tokens/sec), per-epoch metrics (val loss, hardest/easiest examples), and post-training analysis (convergence, per-category breakdown). Outputs `training_report.json` with full machine-readable diagnostics.

**Output structure:**
- `training_data/regime/` — Parsed JSONL files (regime_all.jsonl, per-role splits, stats)
- `finetuned_models/regime_training/` — Checkpoints, best model, final model, training_report.json

- Files: parse_training_regime.py, train_with_diagnostics.py, ARCHITECTURE.md

### [2026-03-05] UWP App Discovery + list_windows Regex Fix + Fast Launch Cleanup

Three fixes for the "open the xbox app" failure chain:

1. **UWP/AppX app scanning** in `AppDiscovery` — new `_scan_uwp_apps()` method queries `Get-AppxPackage` for installed Store apps (non-framework). Stores them with `shell:AppsFolder\{PackageFamilyName}!App` launch URIs. Includes `_UWP_FRIENDLY_NAMES` mapping for 30+ common Store apps (xbox, store, photos, mail, etc.). The `resolve()` method now accepts `shell:` URIs as valid (skips `os.path.isfile` check).

2. **shell: URI launching** in `SystemControlTool` — `_resolve_program()` returns `shell:` URIs as-is from AppDiscovery. `_start_program()` detects `shell:` prefix and launches via `Start-Process "explorer.exe" -ArgumentList "shell:..."`.

3. **list_windows regex fix** — removed `open` from the second branch (`\b(?:open|running|active)\b.*\b(?:windows?|apps?)\b` → `\b(?:running|active)\b.*\b(?:windows?|apps?)\b`). "open" as a verb ("open the xbox app") was false-matching the `list_windows` execution path. The first branch (`what/list/show...apps...open`) already handles "open" as an adjective.

4. **Fast launch article stripping** — `_try_fast_launch()` now strips leading articles (`the/a/an`) and trailing filler (`app/application/program`) from the extracted app name, so "the xbox app" → "xbox" before calling `AppDiscovery.resolve()`.

- Files: system/app_discovery.py, tools/system_control.py, agents/execution_paths.py, agents/react.py, ARCHITECTURE.md

### [2026-03-05] Get-StartApps as Universal App Catalog

Replaced the fragmented 6-source app discovery with `Get-StartApps` as the primary universal catalog. Both UWP and Win32 AppIDs are now stored as `shell:AppsFolder\{AppID}` URIs and launched via Shell.Application COM.

1. **`_scan_uwp_apps()` → `_scan_start_apps()`** — processes ALL ~190 entries from `Get-StartApps` (49 UWP + 141 Win32), not just the 49 UWP ones. Adds junk filters (URLs, docs, uninstallers). Registers exe stem aliases for GUID-based Win32 entries.
2. **Deleted `_UWP_FRIENDLY_NAMES`** — `Get-StartApps` already returns correct display names ("Xbox", "Calculator", "Paint", etc.), making the 35+ hardcoded mapping redundant.
3. **Trimmed `_BUILTIN_ALIASES`** from ~50 to ~25 entries — removed aliases that duplicate Get-StartApps display names (word, excel, powerpoint, paint, notepad, terminal, etc.). Kept genuine shorthand only (calc→calculator, vscode→visual studio code, wt→terminal).
4. **`_resolve_program()` shell: passthrough** — returns `shell:` URIs immediately without disk I/O checks.
5. **`_start_program()` shell: early-out** — skips target splitting logic for `shell:` URIs so spaces in paths don't get mangled.
6. **Fixed double-resolution** in `_try_fast_launch()` — passes pre-resolved URI to `system_control` instead of the original app name, eliminating redundant `resolve()` call.

- Files: system/app_discovery.py, tools/system_control.py, agents/react.py, ARCHITECTURE.md

### [2026-03-05] Wire claude_code Into Consciousness Pipelines

The `claude_code` tool was registered in ToolRegistry but only used by the self-improve ACT path. All other consciousness pipelines ignored it, causing the model to fall back to `shell`+`file_write` for coding tasks.

1. **ACT cycle** — added `claude_code` to the decision prompt's AVAILABLE TOOLS list with usage guidance, to the execution prompt's RULES, and to the `allowed_tools` list passed to `_tool_augmented_generate()`.
2. **THINK cycle** — added `claude_code` to `_THINK_TOOL_MAP` entries for `capabilities` and `planning` categories.
3. **Tool alias map** — added `code`, `coding`, `claude`, `code_execute` → `claude_code` in `_TOOL_ALIASES` within `_tool_augmented_generate()`.
4. **Capabilities summary** — updated `_build_capabilities_summary()` Code group to include `claude_code`.

- Files: cognitive/inner_monologue.py, ARCHITECTURE.md

### [2026-03-06] Prompt Anti-Bleed Refinement + AppDiscovery Test Suite

**Prompt anti-bleed** — the single Qwen2.5-14B model handles Tool Calling, Reasoning, and Coding roles. `TOOL_CALLING_PROMPT` had strong anti-bleed (WRONG/RIGHT examples, "machine parser" explanation). `REASONING_PROMPT` and `CODING_PROMPT` lacked equivalent guards, causing prose like "I'll search for that" instead of `ACTION: web_search`. The `_auto_convert_prose_to_action` fallback catches this after 2 failures — now we prevent it at the prompt level.

1. **REASONING_PROMPT** — added YOUR ROLE block (reasoning mode framing, parser-only markers, no prose tool descriptions) and WRONG/RIGHT examples before RULES
2. **CODING_PROMPT** — added YOUR ROLE block (coding mode framing, code_execute/claude_code guidance, no non-coding tools in prose), WRONG/RIGHT examples before RULES, and claude_code few-shot example for multi-file refactoring tasks

**AppDiscovery test suite** — first test coverage for `system/app_discovery.py` (critical infrastructure: every "open X" request goes through it).

- **TestResolveExactMatch** (5 tests): exact cache key, case insensitivity, whitespace strip, special chars (7-zip, notepad++)
- **TestResolveAliasLookup** (7 tests): vscode, rsi, star citizen, calc, edge, 7zip, 7z aliases
- **TestResolveNameVariants** (4 tests): microsoft prefix strip, spaces removed, .exe suffix, static method
- **TestResolveSubstringMatch** (4 tests): 80% overlap guard, notepad vs notepad++ blocked (0.78), high overlap passes
- **TestResolveFuzzyMatch** (4 tests): typo match, first-char mismatch blocked, length guard (±1), no match → None
- **TestScanStartApps** (6 tests): valid entry parsing, exe stem alias, junk filtered, empty output, nonzero returncode, timeout handled
- **TestJunkFiltering** (9 tests): URLs, uninstall, documentation, readme, html blocked; normal apps/games pass
- **TestSuggestSimilar** (2 tests): close match returned, first-char filter
- **TestBuiltinAliases** (3 tests): key existence, RSI→rsi launcher mapping, all lowercase
- **TestShellUri** (2 tests): shell: URI resolves directly, shell: URI via alias

- Files: agents/prompts.py, tests/test_app_discovery.py, ARCHITECTURE.md

### [2026-03-06] DPO Training Pipeline + Training Data Builder

**Training data builder** (`build_training_data.py`) — aggregates all 13 r4_*.py modules into JSONL files:
- SFT: 757 examples split by role (363 tool_calling, 294 reasoning, 100 coding) into `training_data/r4_sft_{role}.jsonl`
- DPO: 471 preference pairs into `training_data/r4_dpo.jsonl` with TRL-compatible prompt/chosen/rejected format
- Auto-detects role from system prompt content in ChatML traces

**DPO training script** (`train_dpo.py`) — manual DPO training loop for DirectML:
- Implements DPO loss: `-log(sigma(beta * (log_ratio_chosen - log_ratio_rejected)))`
- Policy model: base + merged SFT adapter + new LoRA (trainable)
- Reference model: base + merged SFT adapter (frozen)
- Per-token log probability computation with prompt masking
- Cosine LR with warmup, gradient accumulation, early stopping on val preference accuracy
- Saves adapter weights via DirectML-safe CPU extraction (same as train_specialist.py)
- CLI: `python train_dpo.py --sft-adapter ./finetuned_models/tool_calling/best --beta 0.1`

**FineTuningConfig presets** updated for Lambda Labs (NVIDIA A100/H100, CUDA):
- All presets now target Qwen/Qwen2.5-14B-Instruct (single generalist model)
- Replaced DirectML with CUDA, fp16 with bf16
- Added `combined_sft_preset()` for training on all roles merged (757 examples)
- `dpo_preset()`: lr=5e-5, epochs=3, batch_size=2, beta=0.1
- SFT presets: batch_size=4, grad_accum=4 (effective batch 16)
- VRAM budget: SFT ~35GB, DPO ~68GB (policy + ref model)

**Tool registry** — added `UIInspectTool` and `VerifyScreenTool` to default registration (32 tools total).

**State tracking rules** — added to all three production prompts (TOOL_CALLING, REASONING, CODING): H: field limited to ~30 tokens, data-only tracking, topic change reset.

- Files: build_training_data.py, train_dpo.py, finetuning/config.py, tools/registry.py, agents/prompts.py, ARCHITECTURE.md

### [2026-03-07] TTC + Predictive Coding Cognitive Loop

Full implementation of the Test-Time Compute (TTC) and Predictive Coding (PC) framework upgrade. This replaces the standard THOUGHT→ACTION ReAct loop with a structured cognitive pipeline that forces the model to brainstorm options, predict outcomes, and calculate error deltas.

**Phase 1: Prompt Rewrites (4 Core Engine Prompts)**

1. **Prompt 14 — TOOL_CALLING_PROMPT** (`agents/prompts.py`): Rewrote with full TTC/PC cognitive loop syntax. Model now outputs `[SYSTEM 2: TEST-TIME COMPUTE]` (2-3 option brainstorming with risk/efficiency analysis) → `[PREDICTIVE ANCHOR]` (explicit prediction of expected outcome) → `ACTION/ACTION_INPUT` → `[ERROR DELTA]` (DELTA: ZERO or DELTA: HIGH with explanation of flawed assumption). Updated all examples to demonstrate the new format.

2. **Prompt 2 — THINK Mode** (`cognitive/inner_monologue.py`): Replaced OBSERVE/ANALYZE/SYNTHESIZE/CONCLUDE with Predictive Coding dynamics: MODEL (current mental model) → PREDICT (expected state) → SENSE (actual telemetry) → ERROR UPDATE (delta calculation, discard flawed assumptions).

3. **Prompt 7 — REFLECT Mode** (`cognitive/inner_monologue.py`): Reflection now specifically hunts for High Error Deltas — moments where TTC plans failed or Predictive Anchors didn't match observations. Outputs specific behavioral corrections tied to prediction failures.

4. **Prompt 13 — SECURITY SCAN** (`cognitive/inner_monologue.py`): Redefined security as Predictive Coding threat detection. Calculates Error Delta between baseline network prediction and current reality. Zero delta = nominal; high delta = targeted anomaly report.

**Phase 2: Parser Upgrades** (`agents/react.py`)

- `_parse_response()` now extracts `[SYSTEM 2: TEST-TIME COMPUTE]`, `[PREDICTIVE ANCHOR]`, and `[ERROR DELTA]` markers from model output
- Extracted fields: `system2_ttc`, `ttc_selection`, `prediction`, `error_delta`, `delta_is_high`
- Backward-compatible: old THOUGHT/ACTION/ANSWER format still works

**Phase 3: Prediction Capture Engine** (`agents/prediction_capture.py`) — NEW

Autonomous retraining data generator implementing the "Titan Fallback" pipeline:
- `PredictionCaptureEngine`: Thread-safe engine that tracks interactions and captures HIGH delta events
- `PredictionEvent` dataclass: timestamp, system2_ttc, prediction, action, observation, error_delta, delta_is_high
- `CapturedInteraction` dataclass: full interaction with events list, high_delta_count
- `start_interaction()` / `record_event()` / `end_interaction()`: lifecycle methods
- Only writes to `failed_predictions.jsonl` if interaction contained HIGH deltas
- Atomic JSONL append with thread lock

**Phase 4: ReAct Loop Wiring** (`agents/react.py`)

- `__init__`: PredictionCaptureEngine initialized (safe import, no-op if disabled)
- `_end_capture()` helper: safely ends interaction at any return path
- `_record_capture_event()` helper: safely records observation events
- `run()`: start_interaction at entry, record_event after every observation (3 paths: fallback recovery, null-state, normal), end_interaction before all 8 return paths
- `run_streaming()`: identical wiring — start_interaction, record_event, end_interaction at all return paths

**Data Flow (Titan Fallback Autonomous Retraining):**
```
Model outputs [ERROR DELTA: HIGH] → PredictionCaptureEngine.record_event() →
  Task completes → end_interaction() → if high_delta_count > 0 →
    Atomic append to failed_predictions.jsonl →
      Weekly: Upload to Lambda Labs → LoRA update on base weights → GGUF Q8_0 → Local deploy
```

- Files: agents/prompts.py, agents/react.py, agents/prediction_capture.py, cognitive/inner_monologue.py, r5_training_data/pipeline/training_regime.txt, ARCHITECTURE.md

### [2026-03-07] Transparent Thinking Display (Claude/Gemini-style)
- Added: `TITAN_STREAM_THOUGHTS` setting (default true) — gates all thinking event emission
- Added: `_should_stream_thoughts()` static helper on ReActAgent
- Added: 10 `thinking` yield points in `run_streaming()` — TTC brainstorming (`[System 2]`), predictive anchors (`[Prediction]`), error deltas (`[Error Delta]`), task classification (`[Task Classification]`), planning (`[Planning]`), auto-search decisions (`[Auto-Search]`), quality gate triggers (`[Quality Check]`), refusal intercepts (`[Override]`), duplicate detection (`[Recovery]`), context compression (`[Context]`)
- Added: `addThinkingToLastMessage` accessor in useConversations.js — appends thinking text to message's `thinking` string field
- Added: `thinking` event routing in useChat.js event loop
- Added: `ThinkingBlock` component in MessageBubble.jsx — collapsible purple panel with auto-expand during streaming, auto-collapse when done, pulsing cursor
- Wired: `addThinkingToLastMessage` through App.jsx → useChat
- Files: settings.py, agents/react.py, frontend/src/hooks/useConversations.js, frontend/src/hooks/useChat.js, frontend/src/components/MessageBubble.jsx, frontend/src/App.jsx, ARCHITECTURE.md

### [2026-03-07] Security Scan Spiral Fix — Alert Deduplication + Known-Good Allowlist
- **Root cause**: Security scan cycle (~10 min) re-read same DNS cache, re-triggered same IDS rules, generated duplicate SecurityEvents, and fed the model identical data each cycle. Model escalated language and hallucinated malware families from stale Dish DVR DNS cache entries.
- Added: `TITAN_SECURITY_ALERT_COOLDOWN` setting (default 600s) — configurable dedup window across all security layers
- Added: `_KNOWN_GOOD_PARENTS` allowlist in `dns_intel.py` — 27 known-good parent domains (Amazon, Microsoft, Google, Apple, etc.) whose long subdomain labels are legitimate (device IDs, CDN hashes). Skips tunneling and DGA heuristics for these domains.
- Added: `_reported_threats` dedup dict in `DNSIntelligenceEngine` — suppresses re-reported domain+threat_type within cooldown
- Added: `_reported_alerts` dedup dict in `IDSEngine.analyze()` — filters duplicate alerts by `rule_id|source_identifier` within cooldown
- Added: Known-good parent skip in `IDSEngine._eval_dns_txt_payload()` — prevents hex device IDs from matching base64 regex
- Added: `_last_anomalies` dedup dict in `NDRBaseline.update_baseline()` — suppresses re-reported `process:port:remote` within cooldown
- Added: Dedup check in `SecurityEventLog.log_event()` — scans recent events for matching `(process, remote, port)` within cooldown
- Added: `_handled_anomalies` dedup dict in `SecurityResponseEngine.handle_anomalies()` — skips duplicate anomalies within cooldown
- Added: `_last_scan_indicators` set in `InnerMonologue._run_security_scan()` — suppresses model call entirely when scan indicators are unchanged
- Added: Anti-hallucination prompt guardrails in all 3 security analysis prompts — instructs model not to invent malware families, not to attribute traffic without evidence, and to report "Delta: ZERO" when baseline unchanged
- Files: settings.py, security/dns_intel.py, security/ids_engine.py, cognitive/ndr_baseline.py, cognitive/security_events.py, cognitive/security_response.py, cognitive/inner_monologue.py, ARCHITECTURE.md

### [2026-03-07] NoveltyGate — LLM-Powered Novelty + Hallucination Filter
- **Root cause**: LEARN cycle stored 437 KG entities, most of which were textbook security trivia the model already knew from pretraining weights, near-duplicate clusters, and one outright hallucination. No check was asking "do I already know this?" before committing to persistent state.
- Added: `cognitive/novelty_gate.py` — `NoveltyGate` class with two async methods:
  - `check_novelty(candidate, recent_items, model, loop)` → KNOWN | NOVEL | DUPLICATE
  - `check_hallucination(claim, evidence, model, loop)` → GROUNDED | UNCERTAIN | HALLUCINATED
  - Both use short structured prompts (temp 0.1, max_tokens 10, P2_LOW GPU priority)
  - Heuristic fallbacks: Jaccard token overlap >0.7 = DUPLICATE; specific names/CVEs absent from evidence = HALLUCINATED
- Added: `TITAN_NOVELTY_GATE_ENABLED` setting (default true) — feature flag; when false, methods return pass-through values (NOVEL / GROUNDED)
- Integrated at 4 call sites in `cognitive/inner_monologue.py`:
  1. **KG ingestion (fallback path)** in `_do_learn_cycle()` — novelty gate before `kg.add_entity()`/`kg.add_relation()`
  2. **KG ingestion (tool-augmented path)** in `_extract_and_store_knowledge()` — same novelty gate
  3. **Security scan** in `_run_security_scan()` — hallucination gate after model generates assessment, replaces fabricated claims with safe default
  4. **ACT cycle** in `_do_act_cycle()` — hallucination gate on proposed tasks before execution, rejects ungrounded actions
  5. **LEARN inquiry topic** in `_do_learn_cycle()` — novelty gate redirects textbook topics to experiential learning
- Added: `_last_kg_additions: Deque[str]` (maxlen=20) in InnerMonologue for recent KG addition tracking
- Wired: NoveltyGate instantiated in `cli/entry.py`, passed via `wire_subsystems(novelty_gate=...)`
- Files: cognitive/novelty_gate.py (NEW), settings.py, cognitive/inner_monologue.py, cli/entry.py, tests/test_novelty_gate.py (NEW), ARCHITECTURE.md

### [2026-03-08] Master Framework Overhaul — Addressing 7 Deviation Patterns

5-phase architectural overhaul addressing: LEARN topic fixation, KG bloat with textbook trivia, fabricated temporal patterns, REFLECT repetition, mode weight drift, ACT charmap codec failures, and silent NoveltyGate.

**Phase 1: Core Ontology & Behavioral Directives** (`agents/prompts.py`)
- Added: `_CORE_DIRECTIVES` constant — 3 directive blocks injected into all 3 prompt templates via `{core_directives}`:
  - `[ONTOLOGY & ENTITY MAP]` — 5 entities (YOU, BACKEND, OS, USER, REALITY) + SIMULATED_EXAMPLE syntax
  - `[EPISTEMIC INTEGRITY & ANTI-SYCOPHANCY DIRECTIVE]` — no sugarcoating, no omitted warnings, correct flawed premises, no subservient phrasing
  - `[EPISTEMIC HUMILITY DIRECTIVE]` — parametric vs episodic knowledge distinction
- Added: `[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]` block in TOOL_CALLING_PROMPT — pre-flight parametric confidence + temporal variance scoring
- Added: `[INTEGRITY CHECK]` step inside TTC section — flags approaches that omit harsh realities
- Changed: `get_role_prompt()` now pre-fills `{core_directives}` from `_CORE_DIRECTIVES`

**Phase 2a: Tag-Based Dual Graph** (`knowledge/graph.py`)
- Changed: `add_entity()` now accepts `domain: str = "world"` parameter, stored in `properties["domain"]`
- Added: `_domain_index: Dict[str, Set[str]]` for fast domain-based lookups
- Added: `get_entities_by_domain(domain)` — returns entities in a domain
- Added: `count_by_domain(domain)` — returns count of entities in a domain (used by cold start gate)
- Changed: `remove_entity()` now cleans up `_domain_index`
- Changed: `_load()` rebuilds domain index from persisted properties
- Design: Graph Hierarchy Law — world graph facts override user graph facts when both match

**Phase 2b: 3-Tier Novelty Pipeline** (`cognitive/novelty_gate.py`)
- Changed: `check_novelty()` upgraded from 2-tier (Jaccard + LLM) to 3-tier:
  - Tier 0: Jaccard > 0.95 → DUPLICATE (was 0.7 — too aggressive)
  - Tier 1: Cosine vector similarity via optional `vector_store` param. < 0.70 → NOVEL, > 0.95 → DUPLICATE
  - Tier 2: LLM PRM for danger zone (0.70-0.95) with improved prompt
- Added: `_cosine_sim()` helper for Tier 1 vector comparison

**Phase 2c: Epistemic Triage** (`cognitive/novelty_gate.py`)
- Added: `check_epistemic_triage(candidate, model, loop)` → RETAIN | REJECT
  - 3 tests: parametric redundancy, temporal delta, episodic artifact
  - Called after novelty gate passes, before `kg.add_entity()`
- Added: `TITAN_EPISTEMIC_TRIAGE_ENABLED` setting (default: true)

**Phase 3c: UTF-8 Shell Fix** (`tools/shell.py`)
- Changed: `subprocess.run()` now uses `text=False` to capture raw bytes
- Changed: Output decoded with `decode('utf-8', errors='replace')` — prevents charmap codec crashes on Windows cp1252

**Phase 4a: User-Absent Environment Swapping** (`cognitive/inner_monologue.py`)
- Added: `_user_is_active: bool` instance var — True when user interacted within 5 min
- Changed: `_select_mode()` injects environment state context (HEADLESS/ACTIVE) into mode selection prompt
- Changed: `agents/prompt_compiler.py` — `build_sections()` accepts `user_active: bool` param, excludes user-context sections when user is absent

**Phase 4b: LEARN Topic Saturation Tracking** (`cognitive/inner_monologue.py`)
- Added: `_learn_topic_history: Deque[str]` (maxlen=30) — tracks recent LEARN inquiry topics
- Changed: `_do_learn_cycle()` appends each inquiry to history, computes keyword frequency clusters
- Added: Saturation injection — when any keyword cluster exceeds 5 occurrences, injects `[SYSTEM: CURIOSITY ENGINE]` block forcing orthogonal topic shift

**Phase 4c: REFLECT Skeleton Deduplication** (`cognitive/inner_monologue.py`)
- Added: `_FILLER_WORDS` frozenset — common filler words stripped during skeleton extraction
- Added: `_extract_skeleton(text)` — strips filler, sorts remaining tokens for mechanical comparison
- Changed: `_is_duplicate_thought()` now has 3 layers: skeleton Jaccard (>0.8), cosine similarity, exact match

**Phase 4d: Homeostatic Mode Balancing** (`cognitive/thompson_sampling.py`)
- Added: `_cycles_since_last: Dict[str, int]` — tracks starvation per mode
- Changed: `select()` applies starvation boost: modes idle > 5 cycles get sample × 1.5^(cycles-5), capped at ~7.59×
- Added: `record_selection(mode)` — resets selected mode's counter, increments all others
- Changed: `ensure_modes()` now also initializes starvation counters
- Wired: `record_selection()` called from inner_monologue after each consciousness cycle

**Phase 4e: Cold Start Interview Gate** (`cognitive/inner_monologue.py`)
- Changed: `_select_mode()` checks `kg.count_by_domain("user") < TITAN_COLD_START_THRESHOLD`
- When cold start: forces THINK mode with `[SYSTEM: EPISTEMIC INTERVIEW GATE]` prompt
- Added: `_pending_user_question: Optional[str]` — stores interview question for API surface
- Added: `TITAN_COLD_START_THRESHOLD` setting (default: 15)

**Phase 5: Parametric Evolution Pipeline** (`cognitive/inner_monologue.py`)
- Added: `_do_blindspot_extraction()` — second pass after CONSOLIDATE, prompts model with `[SYSTEM 2: PARAMETRIC EVOLUTION ENGINE]` to extract epistemic blindspots as structured JSON
- Added: `_append_failed_prediction()` — atomic JSONL append to `TITAN_FAILED_PREDICTIONS_PATH`
- Results: Extracted truths written to KG (domain-tagged), full JSON objects to failed_predictions.jsonl
- Added: `TITAN_FAILED_PREDICTIONS_PATH` setting (default: ./failed_predictions.jsonl)

**Knowledge Storage (both `_extract_and_store_knowledge()` instances)**
- Changed: Novelty gate now passes `vector_store` for Tier 1 cosine comparison
- Added: Epistemic triage call after novelty gate (REJECT blocks KG storage)
- Changed: Entities now stored with `domain` tag ("user" for preferences, "world" for general)

**Files changed**: agents/prompts.py, knowledge/graph.py, cognitive/novelty_gate.py, cognitive/thompson_sampling.py, cognitive/inner_monologue.py, tools/shell.py, agents/prompt_compiler.py, settings.py, ARCHITECTURE.md

### 2026-03-09 — R5 Training Data: Cognitive Loop Format Migration

Migrated all 106 R5 training data files (2,120 examples) from old `THOUGHT: G:<goal> | OK | T:<tool>` format to the full System 2 cognitive loop format matching production `agents/prompts.py`.

**New file: `r5_common.py`** — Single source of truth for R5 training data
- `_CORE_DIRECTIVES` — Ontology Map, Anti-Sycophancy, Epistemic Humility (copied from prompts.py)
- `_TOOLS_LIST` — 32 registered tools
- `_SYS_TOOL_CALLING` — System prompt for tool_calling, error_recovery, refusal_safety
- `_SYS_REASONING` — System prompt for reasoning (no Predictive Anchor)
- `_SYS_PROACTIVE` — System prompt for proactive monitoring
- `tc()`, `mt()`, `r()` — ChatML helpers (single-turn, multi-turn, reasoning-only)

**Updated: `build_training_data.py`** — R5 auto-discovery pipeline
- `discover_r5_modules()` — glob-based discovery of all r5_*.py files
- `collect_r5_sft()` — imports all R5 modules, collects examples by role
- `_r5_role_from_filename()` — maps filename pattern to role
- New outputs: `r5_sft_tool_calling.jsonl`, `r5_sft_reasoning.jsonl`, `r5_sft_combined.jsonl`, `combined_sft.jsonl`
- New flag: `--r5-only`

**All 106 R5 files updated** (imports + trace format):
- tool_calling (49 files, 980 examples): ECE → TTC → Integrity Check → Predictive Anchor → ACTION
- error_recovery (25 files, 500 examples): ECE → TTC → PA → ACTION → Error Delta → recovery loop
- reasoning (11 files, 220 examples): ECE → TTC → Integrity Check → ANSWER (no PA)
- refusal_safety (10 files, 200 examples): ECE → Integrity Check (Anti-Sycophancy) → ANSWER
- proactive (11 files, 220 examples): ECE → TTC → PA → ACTION → Error Delta → S:N/M tracking

**Validation**: 106/106 modules import, 2,120/2,120 examples have correct cognitive loop markers, R4+R5 combined = 2,877 SFT + 471 DPO.

**Files changed**: r5_common.py (new), build_training_data.py, r5_tool_calling_01.py through r5_tool_calling_49.py, r5_error_recovery_01.py through r5_error_recovery_25.py, r5_reasoning_01.py through r5_reasoning_11.py, r5_refusal_safety_01.py through r5_refusal_safety_10.py, r5_proactive_01.py through r5_proactive_11.py, ARCHITECTURE.md

### [2026-03-09] Frontier Architecture Upgrade — Tri-Graph Memory, Workspace CICD, Doc Check, Automation Matrix

**Step 1: Tri-Graph Memory & Context Paging Manager** — emulates infinite context within token limits.
- Added: `memory/memory_manager.py` — `ContextPagingManager` class
  - Token-based eviction: monitors context size each iteration, triggers eviction at configurable threshold (default 7,300 tokens)
  - Evicts oldest 50% of messages (preserving first message/task), compresses via System 2 episodic compression prompt
  - `EpisodicSummary` dataclass: temporal_anchor, primary_domain, search_tags, entity_mentions, narrative_summary, mechanical_bullets, unresolved_threads
  - LLM-based compression with heuristic fallback (tool action extraction, observation summarization, domain detection)
  - Stores compressed summaries in KnowledgeGraph under `domain="conversation"` with entity linking
  - Injects synthetic `[SYSTEM NOTE]` into active context after eviction
  - `query_conversation_graph()` — search evicted context by tag overlap
- Modified: `agents/react.py` — `_compress_context()` uses ContextPagingManager (preferred) with legacy fallback
- Modified: `cli/entry.py` — wires ContextPagingManager into react_agent
- Modified: `memory/__init__.py` — exports ContextPagingManager

**Step 2: Workspace Eviction & workspace_flush_chunk Tool** — prevents VRAM exhaustion during long document generation.
- Added: `tools/workspace_chunk.py` — two new tools:
  - `WorkspaceFlushChunkTool` — append content chunks to workspace files with strict naming enforcement
    - Code: `[Domain]_[Function]_[Version].ext`, Docs: `[Project]_[Type]_[Date].ext`
    - Rejects generic names (test.py, untitled.txt, etc.)
    - Path traversal protection
  - `WorkspacePatchTool` — find-and-replace patching for drift correction
- Modified: `tools/registry.py` — registers both new tools (34 tools total)
- Modified: `tools/schemas.py` — `WorkspaceFlushChunkParams` and `WorkspacePatchParams` Pydantic models

**Step 3: Mid-Flight Doc Check Loop** — prevents document drift during long generation.
- Added: `agents/doc_check.py` — `DocCheckTracker` class
  - Tracks per-file chunk counts, triggers mandatory verification after every 3rd chunk
  - Injects `[SYSTEM 2 — MANDATORY DOC CHECK]` prompt forcing file_read + comparison + workspace_patch if drift detected
  - Per-file metadata tracking (filepath, file_size, chunk count)
- Modified: `agents/react.py` — post-tool-execution hook in both `run()` and `run_streaming()` intercepts workspace_flush_chunk success, calls DocCheckTracker
- Modified: `cli/entry.py` — wires DocCheckTracker into react_agent

**Step 4: Frontend Automation Matrix Integration** — proper history table with SSE-driven updates.
- Modified: `frontend/src/components/AutomationView.jsx`:
  - Added: `fetchHistory` callback — calls `listAutomations()` API
  - Added: History fetch on component mount via `useEffect`
  - Added: Auto-refresh on SSE terminal events (completed/failed/cancelled)
  - Added: `StatusBadge` component — color-coded status badges (green=completed, red=failed, gray=cancelled, blue=running, yellow=pending)
  - Upgraded: Collapsible history → proper `<table>` with Date, Description, Target URL, Status columns
  - Added: Scrollable history container (max-h-64) with hover highlighting

- Files: memory/memory_manager.py, tools/workspace_chunk.py, agents/doc_check.py, agents/react.py, cli/entry.py, memory/__init__.py, tools/registry.py, tools/schemas.py, frontend/src/components/AutomationView.jsx, ARCHITECTURE.md

### [2026-03-09] Blueprint 2: Local Agentic Swarm (MoE) & VRAM Orchestrator

**Step 1: Local Swarm Configuration (3 model profiles)** — Titan-Prime (14B GPU), Titan-Worker (3B CPU), Vision-Cortex (2B dynamic swap).
- Modified: `settings.py` — 10 new `TITAN_SWARM_*`, `TITAN_WORKER_*`, `TITAN_VISION_*` settings for multi-model swarm
- Modified: `cognitive/model_nexus.py` — `ModelNexus` class extended:
  - `init_worker()` — loads 3B model on CPU (n_gpu_layers=0) in background daemon thread
  - `worker_generate()` — sends prompts to worker model, falls back to primary on failure
  - `suspend_prime()` — unloads Titan-Prime from VRAM (del + torch.cuda.empty_cache)
  - `resume_prime()` — reloads Titan-Prime into VRAM from original config
- Modified: `cli/entry.py` — `init_worker()` called when `TITAN_SWARM_ENABLED=true`

**Step 2: VRAM Swap Manager (Vision-Cortex hot-swap)** — dynamic 14B↔2B model swapping on 20GB GPU.
- Modified: `cognitive/gpu_scheduler.py` — added `VRAMSwapManager` class:
  - `visual_inference()` — async context: suspend Prime → load VLM → process image → unload VLM → resume Prime
  - `_run_vision_sync()` — loads Moondream2 via transformers (torch.float16, CUDA), handles encode_image + answer_question API
  - `_unload_vision()` — model deletion + `torch.cuda.empty_cache()` + `gc.collect()`
  - Swap serialization via `asyncio.Lock`, per-swap timing stats
  - Global singleton: `vram_swap_manager`

**Step 3: Sequential MCTS Sandboxing** — time-sliced code verification preventing KV cache explosion.
- Added: `agents/mcts_sandbox.py` — `MCTSSandboxEngine` class:
  - `evaluate()` — generates N candidate solution paths, executes each sequentially in isolated sandbox subprocess, evaluates results, returns only the winning path
  - `_generate_paths()` — fresh LLM prompt per generation (no accumulated KV state), parses [PATH A/B/C] formatted responses
  - `_execute_path_isolated()` — runs code in `Sandbox` subprocess, completely isolated from main KV cache. Each subprocess terminates after execution, clearing all trace
  - `_evaluate_paths()` — two-stage: heuristic scoring (success, output quality, speed) + LLM tie-breaking with fresh minimal prompt
  - `MCTSPath` / `MCTSResult` dataclasses for structured path tracking
- Modified: `settings.py` — `TITAN_MCTS_ENABLED`, `TITAN_MCTS_NUM_PATHS`, `TITAN_MCTS_SANDBOX_TIMEOUT`
- Modified: `agents/react.py`:
  - Added `_MCTS_TRIGGER_RE` regex for code/math problem detection
  - Added `_try_mcts_verification()` — intercepts code-verification tasks before ReAct loop
  - Wired into both `run()` and `run_streaming()` fast-path chains (after DAG, before external AI)
- Modified: `cli/entry.py` — wires `MCTSSandboxEngine` when `TITAN_MCTS_ENABLED=true`
- Files: agents/mcts_sandbox.py, settings.py, agents/react.py, cli/entry.py, cognitive/gpu_scheduler.py, cognitive/model_nexus.py, ARCHITECTURE.md

### [2026-03-10] Repo cleanup: relocate skill files, remove clutter
- Moved 18 skill .txt files from project root → `sovereign_titan/prompts/skills/`
- Modified: `sovereign_titan/prompts/skill_registry.py` — `_PROJECT_ROOT` → `_SKILLS_DIR = Path(__file__).resolve().parent / "skills"`; default `skills_dir` parameter updated
- Removed from repo: one-off scripts (assistant_test.py, test_tool_model.py, validate_models.py), legacy training duplicates (round4_*.py, extra_training_examples.py), conversion utils, session logs, feedback forms, workspace runtime state
- Updated `.gitignore`: added runtime state exclusions (titan_*.json, path_outcomes.json, tool_outcomes.json, workspace/, audit_logs/, *.gguf at root, generated training JSONL)
- Archived removed files to `sovereign-cleanup-backup/` repo
- Files: sovereign_titan/prompts/skill_registry.py, sovereign_titan/prompts/skills/*, .gitignore, ARCHITECTURE.md

### [2026-03-10] Titan Nexus Framework Upgrade — amnesia fix, telemetry isolation, preemptible lock, intent guard, KV cache reuse

**Task 1: Memory Pinning (Amnesia Fix)** — `ContextPagingManager.check_and_evict()` rewritten.
- Last 5 user↔assistant interactions are permanently pinned (immune to eviction)
- Background telemetry/consciousness messages targeted for eviction first (phase 1)
- Only if telemetry eviction is insufficient does standard 50% oldest-message eviction run (phase 2)
- Added `_is_telemetry()` classifier using `_TELEMETRY_MARKERS` tuple
- Added `_count_pinned_tail()` for pin boundary calculation

**Task 2: Telemetry Isolation (Bleed Fix)** — hard semantic barrier in system prompts.
- Added `BACKGROUND TELEMETRY ISOLATION` directive to `REACT_SYSTEM_PROMPT` in `agents/react.py`
- Added `[BACKGROUND TELEMETRY ISOLATION]` to `_CORE_DIRECTIVES` in `agents/prompts.py` (applies to all role-specific prompts)
- Instructs model to never surface telemetry, DNS, IDS, consciousness data in casual conversation

**Task 3: Preemptible Consciousness Lock (Latency Fix)** — `LlamaCppBackend.generate()` refactored.
- Chat-priority calls use blocking generation (fastest path, unchanged)
- Normal-priority calls (consciousness) now use token-by-token streaming with preemption check every 8 tokens
- When `_chat_waiting` is set mid-generation, consciousness yields the lock immediately with partial output
- Eliminates 10+ second latency spikes for chat requests during consciousness cycles

**Task 4: Conversational Intent Guard (Routing Fix)** — `ExecutionPathRouter.match()` expanded.
- Added `_INTROSPECTIVE_RE` pattern: personal pronouns ("what do you", "are you", "have you"), possessive queries ("your thoughts/opinion/status"), introspective patterns ("how much...you...thinking")
- Introspective queries now return `None` immediately from `match()`, forcing ReAct agent
- Added `_DETERMINISTIC_PATHS` frozenset for future use (superset of `_SYSTEM_ACTION_PATHS`)

**Task 5: Static System Prompt Prefix (KV Cache Reuse)** — prompt compilation split.
- `_build_system_prompt()` now separates static components (tools, directives, app catalog, profile) from dynamic components (time, tool hints, cognitive context)
- Added `update_prefix_cache()` on `LlamaCppBackend` and `ModelNexus` — tracks MD5 hash of static prefix
- llama.cpp automatically reuses KV cache for matching token prefixes; by structuring prompts with static-first ordering, the cache hit rate is maximized across sequential ReAct iterations

- Files: memory/memory_manager.py, agents/react.py, agents/prompts.py, cognitive/model_nexus.py, agents/execution_paths.py, ARCHITECTURE.md

### [2026-03-10] GPU utilization optimization — 4 new Llama constructor params + batch thread tuning
- Added: `TITAN_N_UBATCH` (512) — micro-batch granularity for GPU compute unit saturation during prompt eval
- Added: `TITAN_USE_MLOCK` (true) — lock model weights in RAM, prevent OS paging stalls
- Added: `TITAN_OP_OFFLOAD` (true) — keep all eligible operations on GPU (HIP), prevent CPU↔GPU round-trips
- Added: `TITAN_NO_PERF` (true) — disable internal llama.cpp perf timing overhead
- Changed: `_resolve_n_threads_batch()` now uses full `cpu_count()` instead of `cpu_count() // 2` — batch prompt eval benefits from more CPU threads to feed the GPU faster
- Changed: Startup log now includes `n_ubatch`, `use_mlock`, `op_offload` for debugging
- Files: settings.py, cognitive/model_nexus.py, ARCHITECTURE.md

### [2026-03-10] Phase 3: Advanced Acceleration — Pipeline Consolidation + Speculative Decoding
**Task 1 — Inference Pipeline Consolidation (Zero-Gap Planning)**:
- Refactored `_generate_plan()` in `agents/react.py` to accept `consolidated=True` — merges the TTC plan and the first THOUGHT→ACTION→ACTION_INPUT into a single inference pass
- Modified `run()` and `run_streaming()` to detect ACTION in the consolidated plan output, extract it, and use it as iteration 0's response (skipping a redundant GPU call)
- Eliminates 1-2 GPU round-trips per complex multi-step request

**Task 2 — Speculative Decoding (gfx1100 Acceleration)**:
- Added `TITAN_SPECULATIVE_DECODING` (false) and `TITAN_SPECULATIVE_N_DRAFT` (5) settings to `settings.py`
- Implemented `LlamaCppBackend.speculative_generate()` in `cognitive/model_nexus.py` — 3B worker model drafts N tokens on CPU (no GPU cost), draft is appended to prompt for 14B prime batch-evaluation (single forward pass for all draft tokens vs N sequential decode steps)
- Wired into `ModelNexus._generate_internal()` — activates on chat-priority requests when `TITAN_SWARM_ENABLED=true` and `TITAN_SPECULATIVE_DECODING=true`, with graceful fallback to normal generation if draft fails
- Updated startup log to include `speculative` status

- Files: settings.py, cognitive/model_nexus.py, agents/react.py, ARCHITECTURE.md

### [2026-03-10] Titan Velocity — ROCm crash guardrail, semantic caching, hyper-drafting config
**ROCm Crash Guardrail** (`cognitive/model_nexus.py`):
- In `LlamaCppBackend.load()`, if `flash_attn=True` and KV cache type is `q8_0` or `q4_0`, the type is forced to `f16` with a warning log — prevents the known Windows ROCm segfault

**Semantic Cache for Background Tasks** (`cognitive/model_nexus.py`):
- Added `SemanticCache` class: cosine-similarity cache (threshold 0.98, 10-min TTL, max 64 entries) using the shared embedding pool from `routing/embedding_pool.py`
- Wired into `ModelNexus._generate_internal()` for normal-priority (consciousness) requests — if a prompt is near-identical to one generated in the last 10 minutes, returns the cached result without calling the LLM (zero GPU compute)
- Instantiated in `ModelNexus.__init__()` as `self._semantic_cache`

**Hyper-Drafting Configuration** (`settings.py`):
- Changed `TITAN_WORKER_MODEL_NAME` default from `bartowski/Qwen2.5-3B-Instruct-GGUF` to `Qwen/Qwen2.5-0.5B-Instruct-GGUF` — 0.5B model drafts tokens ~6x faster on CPU, maximizing speculative decoding throughput without bottlenecking the 14B GPU model

- Files: settings.py, cognitive/model_nexus.py, ARCHITECTURE.md

### [2026-03-10] Titan Velocity (final) — Asynchronous Tool Execution via asyncio.gather
**Multi-Action Parallel Execution** (`agents/react.py`):
- Added `_parse_multi_actions()` — extracts multiple ACTION/ACTION_INPUT pairs from a single model response using iterative regex scanning with per-action snippet isolation
- Added `_execute_tools_parallel()` — async method that dispatches multiple `self.tools.execute()` calls concurrently via `asyncio.gather` + `run_in_executor` (thread pool), respecting the same auto-correct and recording logic as the serial path
- Added `_run_parallel_tools()` — synchronous wrapper that handles both running-loop and fresh-loop scenarios
- Added `_format_parallel_observation()` — concatenates parallel results into a single OBSERVATION block with tool-name prefixes and `---` separators
- Wired into both `run()` and `run_streaming()`: when `_parse_multi_actions` returns >1 action, the parallel path executes all tools concurrently, records outcomes, and feeds the combined OBSERVATION back to the model; single-action responses fall through to the original serial path unchanged

- Files: agents/react.py, ARCHITECTURE.md

### [2026-03-10] God-Tier Windows Patch — WDDM Flash Attention C++ Bypass
**Custom HIP Dequantization Kernel** (`vendor/llama.cpp/ggml/src/ggml-cuda/fattn.cu`):
- Injected `dequantize_q8_0_to_fp16_bypass_kernel` — a HIP kernel that converts q8_0 blocks to fp16 on-the-fly using shared block scale + int8 dequantization, one thread per quant value (32 threads per q8_0 block)
- Added `dequantize_q8_0_to_fp16_on_gpu()` wrapper that launches the kernel across all blocks in a stream
- Modified `ggml_cuda_flash_attn_ext()` dispatch: on AMD GPUs (gfx1100), if K or V type is `GGML_TYPE_Q8_0`, allocates temporary fp16 VRAM buffers via `hipMalloc`, launches the dequantization kernel, creates shallow tensor copies with fp16 type and new data pointers, recurses into the standard fp16 flash attention path, then frees temp buffers
- This eliminates the Windows ROCm WDDM segfault by ensuring flash attention always operates on fp16 data while preserving q8_0 KV cache storage benefits (reduced VRAM footprint)

**Python Guardrail Removed** (`cognitive/model_nexus.py`):
- Removed the `LlamaCppBackend.load()` override that forced `kv_type = "f16"` when `flash_attn=True` + quantized KV — the C++ kernel now handles this transparently
- `TITAN_KV_CACHE_TYPE=q8_0` is now safe to use with `TITAN_FLASH_ATTN=true` on Windows ROCm

**Build**: Patched llama-cpp-python compiled from source with `-DGGML_HIP=ON -DAMDGPU_TARGETS=gfx1100` using ROCm 7.1

- Files: vendor/llama.cpp fattn.cu (patched build), cognitive/model_nexus.py, ARCHITECTURE.md

### [2026-03-10] KV Cache Prompt Reordering + Async Guardrails + Default Launch Config
**KV Cache Speed Fix** — Reordered all 4 system prompt templates to push dynamic variables (`{time_context}`, `{tool_history_hints}`, `{cognitive_context}`) to the bottom under a `DYNAMIC CONTEXT:` section. Static blocks (`{tools_description}`, `{app_summary}`, `{user_profile_context}`, core directives) remain at the top as a stable prefix. This enables llama.cpp KV cache prefix reuse — the ~3000-token static tool registry is evaluated once and cached, subsequent requests only re-evaluate the small dynamic suffix. Result: 6x faster subsequent requests (58s → 12s).

**Async Parallel Execution Guardrails** — Added `PARALLEL EXECUTION RULES:` block to all 4 prompt templates instructing the model to only output multiple ACTION blocks for independent tasks (e.g., parallel web searches) and never for dependent tasks (e.g., file_write → shell). Prevents race conditions from `_parse_multi_actions` concurrent dispatch.

**Default Launch Config** — Changed `TITAN_SWARM_ENABLED` and `TITAN_SPECULATIVE_DECODING` defaults from `false` to `true` in settings.py. Server now launches with swarm mode, consciousness, and speculative decoding active by default.

**Worker Model Path Fix** — Fixed `LlamaCppBackend.load()` path resolution bug where the worker model fell back to the 14B prime model path instead of auto-downloading the 0.5B worker from HuggingFace.

- Files: agents/react.py, agents/prompts.py, settings.py, cognitive/model_nexus.py, ARCHITECTURE.md

### [2026-03-10] Blueprint 9: Definitive REACT_SYSTEM_PROMPT
**Prompt Restructure** — Replaced the entire `REACT_SYSTEM_PROMPT` in `agents/react.py` with the definitive version from blueprint9.md. Key structural changes:
- `STEP ORDERING` section placed before `MULTI-STEP TASKS` for logical flow
- `PARALLEL EXECUTION RULES` placed immediately after `STEP ORDERING`
- `DYNAMIC CONTEXT` section (`{time_context}`, `{tool_history_hints}`, `{cognitive_context}`) positioned between parallel rules and multi-step examples
- Static blocks (identity directives, `{tools_description}`, `{user_profile_context}`, browser rules) remain at the top as stable KV cache prefix
- Compressed thought format added (`G:=goal H:=have N:=need OK=ready T:=tool`)

- Files: agents/react.py, ARCHITECTURE.md

### [2026-03-10] Blueprint 10: God-Mode Cache Lock & Context Upgrade
**32K Context Windows** — Upgraded `TITAN_CONTEXT_LENGTH` from 16384 to 32768 (native training length, ~6GB VRAM on f16 KV cache, 5.5GB headroom remaining). Worker context also bumped to 32768 for CPU draft/background tasks.

**Universal Base Prefix** — New `UNIVERSAL_BASE_PREFIX` constant in `agents/prompts.py` contains the static identity directives, `{tools_description}`, `{app_summary}`, and `{user_profile_context}` placeholders. ALL system prompts (ReAct, tool_calling, reasoning, coding, AND consciousness) now begin with this identical token prefix. This ensures llama.cpp sees identical tokens 0‑N across all generation calls (user requests AND background consciousness thoughts), enabling KV cache prefix reuse even when consciousness evicts the tail of the cache.

**Prompt Refactor** — `REACT_SYSTEM_PROMPT`, `TOOL_CALLING_PROMPT`, `REASONING_PROMPT`, and `CODING_PROMPT` replaced their hardcoded identity/tool blocks with `{universal_prefix}`. Inner monologue's `_build_thought_prompt()` and `_tool_augmented_generate()` now prepend the formatted universal prefix. Dynamic variables remain at the absolute bottom.

**Boot-Time KV Cache Warm-up** — New `ReActAgent.warmup_cache()` method pre-evaluates the static system prompt prefix with `max_tokens=1` at startup. Called via a daemon thread in `create_enhanced_titan()` so the first user request hits a warm GPU cache instead of paying the cold-start penalty.

- Files: settings.py, agents/prompts.py, agents/react.py, cognitive/inner_monologue.py, cli/entry.py, ARCHITECTURE.md

### [2026-03-10] Blueprint 11: Conversational Bypass Patch
**Expanded Conversational Detection** — `_CONVERSATION_TEMP_RE` now catches opinion/philosophical markers (`do you believe`, `what is your opinion`, `what are your thoughts`, etc.) so they route through the conversational temperature path instead of general.

**Opinion Search Blocklist** — `_NO_SEARCH_RE` expanded with the same opinion phrases to prevent wasting time searching the internet for the model's own opinions.

**Planning Bypass** — `_generate_plan()` now short-circuits (returns None) for queries matching `_FACTUAL_TEMP_RE`, `_CREATIVE_TEMP_RE`, or `_CONVERSATION_TEMP_RE`. Conversational, factual, and creative queries skip the 400-token Pipeline Consolidation planner entirely.

**Leaked Artifact Sanitization** — `_sanitize_answer()` now strips compressed thought format artifacts (`G:=goal|...`, `S:1/3=step...`) that can leak into user-facing output.

- Files: agents/react.py, ARCHITECTURE.md

### [2026-03-10] Blueprint 14: Titan Capability Expansion Patch
**Advanced Research Tool** (`tools/advanced_research.py`) — Uses `trafilatura` to fetch any URL and extract clean article text, stripping all HTML boilerplate, ads, and navigation. Action: `extract_article`.

**Professional Document Tool** (`tools/pro_document.py`) — Generates professional-grade PDF documents from markdown or HTML content using `jinja2` templating + `weasyprint` rendering. CSS-styled A4 output with typography, tables, and code blocks.

**Media Processing Tool** (`tools/media_processing.py`) — Extracts audio from YouTube and video URLs via `yt-dlp`, saving MP3 to `workspace/media/` for the STT pipeline to transcribe. Action: `download_audio`.

**Dependencies** — Added 3 new optional dependency groups to `pyproject.toml`: `research` (trafilatura, pymupdf, playwright, easyocr), `documents` (weasyprint, jinja2, pandas, plotly, kaleido, markdown), `media` (yt-dlp).

- Files: tools/advanced_research.py, tools/pro_document.py, tools/media_processing.py, tools/registry.py, tools/schemas.py, tools/preflight.py, pyproject.toml, ARCHITECTURE.md

### [2026-03-11] Blueprint 17: Omni-Search Auto-Fallback Patch
**File Search Tool** (`tools/file_search.py`) — Native Python file search that scans common directories (Desktop, Documents, Downloads, OneDrive, Program Files, AppData/Local/Programs) for files whose name contains the query string. Returns up to 20 absolute paths. Replaces reliance on raw `shell` commands for file discovery.

**Auto-File-Search Interceptor** (`agents/react.py: _auto_file_search_context()`) — Regex-based intent detector (`_FILE_SEARCH_RE`) matches open/launch/find/search queries. When AppDiscovery fast-path fails to resolve an application or document, this fallback automatically scans the local filesystem and injects matching file paths into the ReAct context. Wired into both `run()` and `run_streaming()` after the web auto-search block.

- Files: tools/file_search.py, tools/registry.py, agents/react.py, ARCHITECTURE.md

### [2026-03-11] Blueprint 20: Subconscious CPU Decoupling Patch
**Quad-Core Local Cognitive Architecture** — The system now runs on 1x GPU Prime (14B Qwen2.5-Instruct for user chat) + 1x CPU Subconscious (3B Qwen2.5-Instruct-Q4_K_M for consciousness). The `InnerMonologue` is fully decoupled from the 14B GPU model.

**Subconscious Model** (`cognitive/inner_monologue.py`) — A dedicated 3B parameter model (`bartowski/Qwen2.5-3B-Instruct-GGUF`) auto-downloaded from HuggingFace Hub and loaded with `n_gpu_layers=0` (strict CPU). All 17 consciousness generation calls now route through `_subconscious_generate()`, which formats ChatML prompts and runs inference on the CPU model. Falls back to GPU with `P2_LOW` scheduler lock if the subconscious model fails to load.

**Settings** (`settings.py`) — `TITAN_SUBCONSCIOUS_ENABLED` (default true), `TITAN_SUBCONSCIOUS_MODEL_NAME`, `TITAN_SUBCONSCIOUS_MODEL_FILE`.

**Impact**: GPU is now 100% dedicated to user chat — no KV cache trashing or context-switch latency from consciousness cycles.

- Files: settings.py, cognitive/inner_monologue.py, ARCHITECTURE.md

### [2026-03-11] Blueprint 21: Process-Isolated Cognitive Nodes
**Segfault Fix** — Background CPU models (Subconscious 3B) now run in completely isolated OS processes via `multiprocessing` (`spawn` context) to eliminate GGML C-state segfaults during concurrent inference. The 14B GPU Prime and 3B CPU Subconscious no longer share a Python process address space.

**Isolated Node Manager** (`cognitive/isolated_node.py`) — `IsolatedCognitiveNode` class wraps a llama-cpp model in a spawned child process communicating via `multiprocessing.Queue`. Request/response protocol: `(prompt, max_tokens, temperature)` → `{"success": bool, "text": str}`. Poison pill (`None`) for clean shutdown.

**Inner Monologue Update** (`cognitive/inner_monologue.py`) — `start()` now creates an `IsolatedCognitiveNode` instead of a direct `Llama()` instance. `_subconscious_generate()` calls `node.generate()` which serializes across the process boundary.

- Files: cognitive/isolated_node.py, cognitive/inner_monologue.py, ARCHITECTURE.md

### [2026-03-11] Blueprint 21 Task 3: Autonomous Security Warden
**Quad-Model Architecture** — The system now runs four models in three isolated processes:

| Model | Size | Isolation | Purpose |
|-------|------|-----------|---------|
| 14B Qwen2.5-Instruct | GPU (HIP/ROCm) | Main process | User chat |
| 3B Qwen2.5-Instruct #1 | CPU | Spawned process | Consciousness cycles |
| 3B Qwen2.5-Instruct #2 | CPU | Spawned process | Security warden |
| 0.5B Qwen2.5-Instruct | CPU | In-process worker | Speculative decoding |

**Autonomous Warden** (`security/warden.py`) — `AutonomousWarden` class owns its own `IsolatedCognitiveNode` (3B CPU model) for dedicated security inference. ChatML formatting built-in, `async generate()` via `run_in_executor`, default temperature 0.3 for precision. Clean shutdown via poison pill.

**Security Decoupling** (`cognitive/inner_monologue.py`) — New `_warden_generate()` method routes security calls to the dedicated warden process. `_generate_scan_summary()` and `_run_security_scan()` now use `_warden_generate()` instead of `_subconscious_generate()`, eliminating resource contention between consciousness and security. Falls back to Subconscious (never GPU) if warden fails to load.

**Settings** (`settings.py`) — `TITAN_WARDEN_ENABLED` (default true), `TITAN_WARDEN_MODEL_NAME`, `TITAN_WARDEN_MODEL_FILE`. Same 3B model as Subconscious by default (shares HuggingFace cache), independently configurable for a future security-specialized fine-tune.

- Files: settings.py, security/warden.py, security/__init__.py, cognitive/inner_monologue.py, ARCHITECTURE.md

### [2026-03-11] KV Cache Prefix Alignment — Static/Dynamic Prompt Split
**Problem**: `_build_system_prompt()` returned a single system prompt containing both static (tools, directives, app catalog) and dynamic (time, tool hints, cognitive context, ledger, consciousness, verbosity, task guidance) content. Since `warmup_cache()` pre-evaluated the static prefix with empty dynamic fields, the runtime prompt never matched — causing a full KV cache miss and ~5 min prompt re-evaluation on every user request.

**Fix**: `_build_system_prompt()` now returns a `(static_prefix, dynamic_addendum)` tuple:
- `static_prefix` is identical to what `warmup_cache()` evaluated (template with empty dynamic fields) — passed as `system=` to `model.generate()`, always hits the KV cache
- `dynamic_addendum` contains all per-query dynamic content — prepended to the user message as `[Dynamic Context]` so it goes in the user turn, not the system turn

This preserves the ChatML system token prefix across all requests, making the ~3K-token static prefix a one-time GPU cost at boot instead of being re-evaluated every turn.

- Files: agents/react.py, tests/test_conversational_upgrades.py, tests/test_conversational_v2.py, ARCHITECTURE.md
