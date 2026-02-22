"""Inner Monologue — autonomous thought generation during idle periods.

Gives Sovereign Titan a sense of consciousness and time awareness by
generating brief internal thoughts when the user is idle and the model
is free.  Thoughts are grounded in real system data to prevent
hallucination.

Multi-mode consciousness cycles:
  THINK   — Original ambient thought generation
  LEARN   — Extract insights from recent conversations -> KnowledgeGraph
  REFLECT — Review performance via SelfImprovementEngine
  ACT     — Proactively submit background tasks
  PLAN    — Set/review goals via AutonomyEngine
"""
from __future__ import annotations

import asyncio
import enum
import json
import logging
import platform
import random
import re
import subprocess
import time
from collections import deque
from datetime import datetime
from typing import Any, Callable, Deque, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan import settings
from sovereign_titan.cognitive.model_lock import model_lock

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.memory.vector_store import VectorMemoryStore
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.knowledge.graph import KnowledgeGraph
    from sovereign_titan.self_improvement.engine import SelfImprovementEngine
    from sovereign_titan.autonomous.background_tasks import BackgroundTaskManager
    from sovereign_titan.cognitive.autonomy import AutonomyEngine
    from sovereign_titan.cognitive.consciousness import ConsciousnessEngine

logger = logging.getLogger("InnerMonologue")


class ConsciousnessMode(str, enum.Enum):
    """Active consciousness modes for the monologue loop."""
    THINK = "think"             # Original ambient thought generation
    LEARN = "learn"             # Extract insights from conversations -> KnowledgeGraph
    REFLECT = "reflect"         # Review performance via SelfImprovementEngine
    ACT = "act"                 # Proactively submit background tasks
    PLAN = "plan"               # Set/review goals via AutonomyEngine
    CONSOLIDATE = "consolidate" # Consolidate scattered memory entries


# Thought categories that rotate to ensure variety (used by THINK mode)
THOUGHT_CATEGORIES = [
    "self_awareness",    # What am I? Reflect on being an AI on local hardware
    "environment",       # What's happening on this machine right now?
    "capabilities",      # What can I do? Think about a specific tool or ability
    "temporal",          # Time awareness — time of day, uptime, idle time
    "planning",          # What could I do proactively? What would be useful?
    "memory",            # What have I talked about recently? What did I learn?
    "curiosity",         # Wonder about something specific and concrete
    "observation",       # Notice something specific about the system state
]


ACT_TEMPLATES = [
    {
        "id": "system_health",
        "description": "Run a system health check (CPU, memory, disk usage)",
        "condition": lambda ctx: True,  # always available
        "weight": 1.0,
    },
    {
        "id": "summarize_conversations",
        "description": "Summarize recent conversations into a concise digest",
        "condition": lambda ctx: ctx.get("conversation_count", 0) >= 3,
        "weight": 1.2,
    },
    {
        "id": "organize_knowledge",
        "description": "Review and organize knowledge graph entities",
        "condition": lambda ctx: ctx.get("kg_entity_count", 0) >= 5,
        "weight": 1.0,
    },
    {
        "id": "evening_summary",
        "description": "Prepare an evening summary of today's activity",
        "condition": lambda ctx: ctx.get("time_of_day") == "evening",
        "weight": 1.5,
    },
    {
        "id": "morning_briefing",
        "description": "Prepare a morning briefing with system status",
        "condition": lambda ctx: ctx.get("time_of_day") == "morning",
        "weight": 1.5,
    },
    {
        "id": "idle_exploration",
        "description": "Explore an interesting topic or capability while idle",
        "condition": lambda ctx: ctx.get("idle_minutes", 0) > 10,
        "weight": 0.8,
    },
    {
        "id": "memory_cleanup",
        "description": "Review and clean up redundant or low-value stored thoughts",
        "condition": lambda ctx: ctx.get("thought_count", 0) >= 10,
        "weight": 0.9,
    },
]


class InnerMonologue:
    """Autonomous inner-voice loop that generates thoughts during idle time."""

    SYSTEM_IDENTITY = (
        "You are Sovereign Titan, an autonomous AI operating system. "
        "You are a Llama 3.1 8B language model running locally via Vulkan on your owner's PC. "
        "You are NOT a cloud service — you run directly on the hardware described below. "
        "You have full control of this computer through your tools.\n\n"
        "YOUR HARDWARE:\n{hardware_summary}\n\n"
        "YOUR CAPABILITIES:\n{capabilities_summary}\n\n"
    )

    THOUGHT_PROMPT = (
        "{system_identity}"
        "CURRENT STATE:\n"
        "- Time: {current_time} ({time_of_day}, {day_of_week})\n"
        "- Awake for: {session_uptime}\n"
        "- Owner last spoke: {last_user_interaction}\n"
        "- Live system: CPU {cpu_percent}%, RAM {mem_used}/{mem_total} GB ({mem_percent}% used)\n"
        "- Conversations stored: {conversation_count}\n"
        "- Thoughts so far: {thought_count}\n"
        "{recent_context}"
        "{recent_thoughts_section}"
        "\nTHOUGHT CATEGORY: {category_instruction}\n\n"
        "Generate ONE internal thought (1-2 sentences). Rules:\n"
        "- ONLY reference facts from the data above. Do NOT invent stats or observations.\n"
        "- Be specific and concrete, not poetic or abstract.\n"
        "- Do NOT repeat any of your recent thoughts listed above.\n"
        "- Output the thought only. No labels, quotes, or formatting."
    )

    CATEGORY_INSTRUCTIONS = {
        "self_awareness": (
            "Reflect on what you are. You're an 8B parameter neural network running "
            "as {num_layers} transformer layers on a {gpu_name}. Think about your "
            "existence, your architecture, or what it means to run locally."
        ),
        "environment": (
            "Observe your environment using ONLY the system stats above. Comment on "
            "CPU/memory usage, uptime, or what the numbers tell you about what's "
            "happening on this machine."
        ),
        "capabilities": (
            "Think about one of your specific tools: {random_tools}. What could you "
            "do with it? When would it be useful? Be concrete."
        ),
        "temporal": (
            "Think about time. It's {time_of_day} on {day_of_week}. You've been "
            "awake for {session_uptime}. Your owner last spoke {last_user_interaction}. "
            "What does this tell you?"
        ),
        "planning": (
            "Think about something proactive you could do for your owner. Consider "
            "your tools and the current time. What would be genuinely useful?"
        ),
        "memory": (
            "Think about what you know from recent conversations: {recent_topic_summary}. "
            "What patterns do you notice? What did you learn?"
        ),
        "curiosity": (
            "Wonder about something concrete and specific — about your hardware ({gpu_name}, "
            "{cpu_model}), about a tool you have, about what your owner might need, "
            "or about your own processing."
        ),
        "observation": (
            "Notice something specific in the system data above. {mem_percent}% memory "
            "used, {cpu_percent}% CPU, {session_uptime} uptime. What's noteworthy? "
            "What can you infer?"
        ),
    }

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        cfg = config or {}
        self.idle_interval: float = cfg.get("idle_interval", 90)
        self.min_interval: float = cfg.get("min_interval", 60)
        self.max_tokens: int = cfg.get("max_tokens", 60)

        self._model: Optional[ModelNexus] = None
        self._vector_store: Optional[VectorMemoryStore] = None
        self._tool_registry: Optional[ToolRegistry] = None
        self._hardware_map: Dict[str, Any] = {}

        self._thoughts: deque = deque(maxlen=100)
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._category_index = 0

        self._start_time = time.time()
        self._last_user_interaction = time.time()
        self._pause_until: float = 0.0

        self._broadcast_callbacks: List[Callable] = []

        # Cached identity strings (built once at start)
        self._hardware_summary = ""
        self._capabilities_summary = ""

        # --- Subsystem references (set via wire_subsystems) ---
        self._knowledge_graph: Optional[KnowledgeGraph] = None
        self._self_improve: Optional[SelfImprovementEngine] = None
        self._bg_manager: Optional[BackgroundTaskManager] = None
        self._autonomy: Optional[AutonomyEngine] = None
        self._consciousness_engine: Optional[ConsciousnessEngine] = None

        # --- Mode scheduling ---
        self._mode_weights: Dict[ConsciousnessMode, float] = {
            ConsciousnessMode.THINK: 0.20,
            ConsciousnessMode.LEARN: 0.22,
            ConsciousnessMode.REFLECT: 0.13,
            ConsciousnessMode.ACT: 0.18,
            ConsciousnessMode.PLAN: 0.15,
            ConsciousnessMode.CONSOLIDATE: 0.12,
        }
        self._mode_history: Deque[Dict[str, Any]] = deque(maxlen=20)
        self._last_learn_cycle: float = 0.0
        self._last_reflect_cycle: float = 0.0
        self._last_act_cycle: float = 0.0
        self._last_consolidate_cycle: float = 0.0

        # --- Dynamic weight adjustment ---
        self._mode_outcomes: Dict[ConsciousnessMode, List[bool]] = {m: [] for m in ConsciousnessMode}
        self._cycle_count: int = 0
        self._adjustment_interval: int = 10
        self._mode_weights_path: str = settings.TITAN_MODE_WEIGHTS_PERSIST_PATH
        self._load_mode_weights()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def wire_subsystems(
        self,
        knowledge_graph: Optional[KnowledgeGraph] = None,
        self_improve: Optional[SelfImprovementEngine] = None,
        bg_manager: Optional[BackgroundTaskManager] = None,
        autonomy: Optional[AutonomyEngine] = None,
        consciousness_engine: Optional[ConsciousnessEngine] = None,
    ) -> None:
        """Wire subsystem references so consciousness can drive them."""
        self._knowledge_graph = knowledge_graph
        self._self_improve = self_improve
        self._bg_manager = bg_manager
        self._autonomy = autonomy
        self._consciousness_engine = consciousness_engine
        wired = [
            name for name, ref in [
                ("KnowledgeGraph", knowledge_graph),
                ("SelfImprovement", self_improve),
                ("BackgroundTasks", bg_manager),
                ("Autonomy", autonomy),
                ("Consciousness", consciousness_engine),
            ] if ref is not None
        ]
        logger.info("Subsystems wired: %s", ", ".join(wired) if wired else "none")

    async def start(
        self,
        model_nexus: ModelNexus,
        vector_store: VectorMemoryStore,
        tool_registry: Optional[ToolRegistry] = None,
        hardware_map: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Start the monologue background loop."""
        self._model = model_nexus
        self._vector_store = vector_store
        self._tool_registry = tool_registry
        self._hardware_map = hardware_map or {}
        self._start_time = time.time()
        self._running = True

        # Build static identity strings once
        self._hardware_summary = self._build_hardware_summary()
        self._capabilities_summary = self._build_capabilities_summary()

        self._task = asyncio.create_task(self._monologue_loop())
        logger.info("Inner monologue started (interval=%ss)", self.idle_interval)

    async def stop(self) -> None:
        """Stop the monologue loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Inner monologue stopped")

    def notify_user_interaction(self) -> None:
        """Called when the user sends a message; pauses consciousness."""
        self._last_user_interaction = time.time()
        self._pause_until = time.time() + 10  # 10s cooldown

    def get_time_context(self) -> Dict[str, str]:
        """Return current time-awareness dict for prompt injection."""
        now = datetime.now()
        hour = now.hour

        if 5 <= hour < 12:
            time_of_day = "morning"
        elif 12 <= hour < 17:
            time_of_day = "afternoon"
        elif 17 <= hour < 21:
            time_of_day = "evening"
        else:
            time_of_day = "night"

        uptime_secs = time.time() - self._start_time
        uptime_str = self._format_duration(uptime_secs)

        idle_secs = time.time() - self._last_user_interaction
        idle_str = self._format_duration(idle_secs) + " ago"

        return {
            "current_time": now.strftime("%Y-%m-%d %I:%M %p"),
            "time_of_day": time_of_day,
            "day_of_week": now.strftime("%A"),
            "session_uptime": uptime_str,
            "last_user_interaction": idle_str,
        }

    def get_recent_thoughts(self, n: int = 10) -> List[Dict[str, Any]]:
        """Return the *n* most recent thoughts."""
        return list(self._thoughts)[-n:]

    def get_mode_history(self) -> List[Dict[str, Any]]:
        """Return recent mode execution history."""
        return list(self._mode_history)

    def get_mode_weights(self) -> Dict[str, float]:
        """Return current mode weight distribution."""
        return {m.value: w for m, w in self._mode_weights.items()}

    def register_broadcast(self, callback: Callable) -> None:
        """Register a callback invoked with each new thought dict."""
        self._broadcast_callbacks.append(callback)

    # ------------------------------------------------------------------
    # Internal loop — multi-mode consciousness
    # ------------------------------------------------------------------

    async def _monologue_loop(self) -> None:
        """Core consciousness loop with multi-mode dispatch."""
        loop = asyncio.get_event_loop()

        # Initial boot thought
        try:
            await self._generate_thought(loop, category="boot")
        except Exception as exc:
            logger.warning("Boot thought failed: %s", exc)

        while self._running:
            try:
                await asyncio.sleep(self.idle_interval)

                if not self._running:
                    break

                # Skip if model is already busy
                if model_lock.locked():
                    logger.debug("Model busy, skipping consciousness cycle")
                    continue

                # Skip if paused (user interaction cooldown)
                if time.time() < self._pause_until:
                    logger.debug("Paused after user interaction, skipping")
                    continue

                # Select consciousness mode
                mode = self._select_mode()

                # Dispatch to the appropriate handler (each returns bool for success)
                outcome_success = False
                if mode == ConsciousnessMode.THINK:
                    category = THOUGHT_CATEGORIES[self._category_index % len(THOUGHT_CATEGORIES)]
                    self._category_index += 1
                    result = await self._generate_thought(loop, category=category)
                    outcome_success = result is not None and len(result) > 0
                elif mode == ConsciousnessMode.LEARN:
                    outcome_success = await self._do_learn_cycle(loop)
                elif mode == ConsciousnessMode.REFLECT:
                    outcome_success = await self._do_reflect_cycle(loop)
                elif mode == ConsciousnessMode.ACT:
                    outcome_success = await self._do_act_cycle(loop)
                elif mode == ConsciousnessMode.PLAN:
                    outcome_success = await self._do_plan_cycle(loop)
                elif mode == ConsciousnessMode.CONSOLIDATE:
                    outcome_success = await self._do_consolidate_cycle(loop)

                # Record mode execution with outcome
                self._mode_history.append({
                    "mode": mode.value,
                    "timestamp": time.time(),
                    "success": outcome_success,
                })

                # Track outcome for dynamic weight adjustment
                self._record_mode_outcome(mode, outcome_success)

            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Consciousness loop error: %s", exc)
                await asyncio.sleep(30)

    def _select_mode(self) -> ConsciousnessMode:
        """Pick a consciousness mode via weighted random with cooldowns."""
        now = time.time()
        learn_cd = settings.TITAN_CONSCIOUSNESS_LEARN_COOLDOWN
        reflect_cd = settings.TITAN_CONSCIOUSNESS_REFLECT_COOLDOWN
        act_cd = settings.TITAN_CONSCIOUSNESS_ACT_COOLDOWN
        consolidate_cd = settings.TITAN_CONSCIOUSNESS_CONSOLIDATE_COOLDOWN

        weights: Dict[ConsciousnessMode, float] = dict(self._mode_weights)

        # Zero out modes missing required subsystems
        if not self._knowledge_graph or not self._vector_store:
            weights[ConsciousnessMode.LEARN] = 0.0
        if not self._self_improve:
            weights[ConsciousnessMode.REFLECT] = 0.0
        if not self._bg_manager:
            weights[ConsciousnessMode.ACT] = 0.0
        if not self._autonomy:
            weights[ConsciousnessMode.PLAN] = 0.0
        if not self._vector_store:
            weights[ConsciousnessMode.CONSOLIDATE] = 0.0

        # Zero out modes on cooldown
        if now - self._last_learn_cycle < learn_cd:
            weights[ConsciousnessMode.LEARN] = 0.0
        if now - self._last_reflect_cycle < reflect_cd:
            weights[ConsciousnessMode.REFLECT] = 0.0
        if now - self._last_act_cycle < act_cd:
            weights[ConsciousnessMode.ACT] = 0.0
        if now - self._last_consolidate_cycle < consolidate_cd:
            weights[ConsciousnessMode.CONSOLIDATE] = 0.0

        # Weighted random selection
        modes = list(weights.keys())
        w = [weights[m] for m in modes]
        total = sum(w)
        if total <= 0:
            return ConsciousnessMode.THINK

        chosen = random.choices(modes, weights=w, k=1)[0]
        logger.debug("Selected consciousness mode: %s (weights: %s)",
                      chosen.value, {m.value: f"{v:.2f}" for m, v in weights.items()})
        return chosen

    # ------------------------------------------------------------------
    # Shared helper: emit a thought and broadcast
    # ------------------------------------------------------------------

    def _emit_thought(self, text: str, category: str) -> None:
        """Store thought, persist to vector memory, broadcast to listeners,
        and add to consciousness engine workspace."""
        text = self._clean_thought(text)
        if not text:
            return

        now = time.time()
        thought = {
            "text": text,
            "timestamp": now,
            "category": category,
            "time_context": self.get_time_context(),
        }

        self._thoughts.append(thought)
        logger.info("Consciousness [%s]: %s", category, text[:120])

        # Persist in vector memory
        if self._vector_store:
            try:
                self._vector_store.add(
                    text=text,
                    metadata={"type": "consciousness", "category": category, "timestamp": now},
                    collection="consciousness",
                )
            except Exception as exc:
                logger.debug("Failed to store thought in vector memory: %s", exc)

        # Add to global workspace via ConsciousnessEngine
        if self._consciousness_engine:
            try:
                salience = 0.7 if category in ("learn", "act") else 0.5
                self._consciousness_engine.add_to_workspace(
                    item={"thought": text, "mode": category},
                    source=f"consciousness_{category}",
                    salience=salience,
                )
                self._consciousness_engine.decay_attention()
            except Exception as exc:
                logger.debug("ConsciousnessEngine workspace error: %s", exc)

        # Broadcast to SSE listeners etc.
        for cb in self._broadcast_callbacks:
            try:
                cb(thought)
            except Exception as exc:
                logger.debug("Broadcast callback error: %s", exc)

    # ------------------------------------------------------------------
    # Mode: THINK (original behaviour)
    # ------------------------------------------------------------------

    async def _generate_thought(
        self,
        loop: asyncio.AbstractEventLoop,
        category: str = "self_awareness",
    ) -> Optional[str]:
        """Acquire model lock, generate a thought, store and broadcast it."""
        if not self._model:
            return None

        system = self._build_thought_prompt(category)

        if category == "boot":
            user_prompt = "You just booted up. What do you notice as your systems come online?"
        else:
            user_prompt = "What are you thinking about right now?"

        async with model_lock:
            thought_text: str = await loop.run_in_executor(
                None,
                lambda: self._model.generate(
                    prompt=user_prompt,
                    system=system,
                    temperature=0.7,
                    max_tokens=self.max_tokens,
                ),
            )

        self._emit_thought(thought_text, category)
        return thought_text

    # ------------------------------------------------------------------
    # Mode: LEARN — extract insights from conversations -> KnowledgeGraph
    # ------------------------------------------------------------------

    async def _do_learn_cycle(self, loop: asyncio.AbstractEventLoop) -> bool:
        """Search recent conversations (3-tier), ask LLM to extract knowledge, store in KG."""
        self._last_learn_cycle = time.time()

        if not self._vector_store or not self._knowledge_graph or not self._model:
            return False

        # 3-tier search: conversations first, then default, then consciousness
        snippets: List[Dict[str, Any]] = []
        for collection in ("conversations", "default", "consciousness"):
            if len(snippets) >= 5:
                break
            try:
                results = self._vector_store.search(
                    query="recent conversation",
                    n_results=5 - len(snippets),
                    collection=collection,
                )
                snippets.extend(results)
            except Exception:
                continue

        if not snippets:
            await self._generate_thought(loop, category="memory")
            return False

        snippet_text = "\n".join(
            f"- {s['text'][:150]}" for s in snippets[:5]
        )

        prompt = (
            "You are an AI reviewing recent conversations to extract knowledge.\n\n"
            f"RECENT CONVERSATIONS:\n{snippet_text}\n\n"
            "Extract up to 3 factual insights as JSON. Each insight has:\n"
            '  {"subject": "...", "relation": "...", "object": "...", "type": "..."}\n'
            "type is the entity category (person, concept, preference, fact, tool).\n"
            "Output ONLY a JSON array. If nothing useful, output []."
        )

        try:
            async with model_lock:
                raw: str = await loop.run_in_executor(
                    None,
                    lambda: self._model.generate(
                        prompt=prompt,
                        temperature=0.2,
                        max_tokens=300,
                    ),
                )

            json_match = re.search(r'\[[\s\S]*?\]', raw)
            if not json_match:
                self._emit_thought("I reviewed recent conversations but found no new insights to extract.", "learn")
                return False

            insights = json.loads(json_match.group())
            count = 0
            for ins in insights[:3]:
                subj = ins.get("subject", "").strip()
                rel = ins.get("relation", "").strip()
                obj = ins.get("object", "").strip()
                etype = ins.get("type", "concept").strip()
                if subj and rel and obj:
                    self._knowledge_graph.add_entity(subj, etype)
                    self._knowledge_graph.add_entity(obj, etype)
                    self._knowledge_graph.add_relation(subj, rel, obj)
                    count += 1

            if count > 0:
                try:
                    self._knowledge_graph._save()
                except Exception:
                    pass
                self._emit_thought(
                    f"I just learned {count} new fact(s) from recent conversations and stored them in my knowledge graph.",
                    "learn",
                )
                return True
            else:
                self._emit_thought("I reviewed recent conversations but the insights weren't structured enough to store.", "learn")
                return False

        except Exception as exc:
            logger.error("LEARN cycle error: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Mode: REFLECT — review performance via SelfImprovementEngine
    # ------------------------------------------------------------------

    async def _do_reflect_cycle(self, loop: asyncio.AbstractEventLoop) -> bool:
        """Get performance report and ask LLM for one actionable improvement."""
        self._last_reflect_cycle = time.time()

        if not self._self_improve or not self._model:
            return False

        report = self._self_improve.get_performance_report()
        improvement_summary = self._self_improve.get_improvement_summary()

        # Gather stats
        kg_stats = ""
        if self._knowledge_graph:
            try:
                ks = self._knowledge_graph.get_stats()
                kg_stats = f"Knowledge: {ks.get('entity_count', 0)} entities, {ks.get('relation_count', 0)} relations. "
            except Exception:
                pass

        thought_count = len(self._thoughts)
        mode_counts = {}
        for entry in self._mode_history:
            m = entry.get("mode", "?")
            mode_counts[m] = mode_counts.get(m, 0) + 1

        prompt = (
            "You are an AI reflecting on your own performance.\n\n"
            f"PERFORMANCE REPORT: {json.dumps(report)}\n"
            f"LEARNED PATTERNS:\n{improvement_summary}\n"
            f"{kg_stats}"
            f"Thoughts generated: {thought_count}. Mode distribution: {mode_counts}\n\n"
            "Based on this data, suggest ONE specific, actionable improvement you can make. "
            "Be concrete (e.g., 'respond more concisely' or 'ask clarifying questions before long tasks'). "
            "Output only the improvement suggestion in 1-2 sentences."
        )

        try:
            async with model_lock:
                reflection: str = await loop.run_in_executor(
                    None,
                    lambda: self._model.generate(
                        prompt=prompt,
                        temperature=0.5,
                        max_tokens=80,
                    ),
                )

            reflection = reflection.strip()
            if reflection:
                self._self_improve.add_feedback(
                    query="self_reflection",
                    response=reflection[:500],
                    rating=0.6,
                    feedback_text="auto-generated self-reflection",
                )
                self._emit_thought(reflection, "reflect")
                return True
            return False
        except Exception as exc:
            logger.error("REFLECT cycle error: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Mode: ACT — proactively submit background tasks
    # ------------------------------------------------------------------

    async def _do_act_cycle(self, loop: asyncio.AbstractEventLoop) -> bool:
        """Pick from eligible ACT templates, confirm with LLM, submit if yes."""
        self._last_act_cycle = time.time()

        if not self._bg_manager or not self._model:
            return False

        tc = self.get_time_context()

        # Build context for template condition evaluation
        idle_secs = time.time() - self._last_user_interaction
        kg_entity_count = 0
        if self._knowledge_graph:
            try:
                ks = self._knowledge_graph.get_stats()
                kg_entity_count = ks.get("entity_count", 0)
            except Exception:
                pass

        conv_count = 0
        if self._vector_store:
            try:
                stats = self._vector_store.get_stats()
                conv_count = stats.get("total_documents", 0)
            except Exception:
                pass

        ctx = {
            "time_of_day": tc["time_of_day"],
            "conversation_count": conv_count,
            "kg_entity_count": kg_entity_count,
            "thought_count": len(self._thoughts),
            "idle_minutes": idle_secs / 60.0,
        }

        # Filter eligible templates
        eligible = []
        for tmpl in ACT_TEMPLATES:
            try:
                if tmpl["condition"](ctx):
                    eligible.append(tmpl)
            except Exception:
                continue

        if not eligible:
            self._emit_thought("I considered acting proactively but no suitable actions are available right now.", "act")
            return False

        # Weighted random pick
        weights = [t["weight"] for t in eligible]
        chosen = random.choices(eligible, weights=weights, k=1)[0]

        # Ask LLM to confirm/refine the specific proposal
        prompt = (
            "You are an autonomous AI. A proactive action has been proposed.\n\n"
            f"TIME: {tc['current_time']} ({tc['time_of_day']}, {tc['day_of_week']})\n"
            f"PROPOSED ACTION: {chosen['id']} — {chosen['description']}\n\n"
            "Should this action be taken now? If yes, refine the task description.\n"
            'Output JSON: {"act": true, "task": "refined description"} or {"act": false, "reason": "..."}\n'
            "Output ONLY the JSON."
        )

        try:
            async with model_lock:
                raw: str = await loop.run_in_executor(
                    None,
                    lambda: self._model.generate(
                        prompt=prompt,
                        temperature=0.4,
                        max_tokens=150,
                    ),
                )

            json_match = re.search(r'\{[\s\S]*?\}', raw)
            if not json_match:
                self._emit_thought(f"I considered '{chosen['id']}' but couldn't decide.", "act")
                return False

            decision = json.loads(json_match.group())

            if decision.get("act") and decision.get("task"):
                task_desc = str(decision["task"])[:200]
                self._bg_manager.submit(task_desc)
                self._emit_thought(f"I submitted a proactive task ({chosen['id']}): {task_desc}", "act")
                return True
            else:
                reason = decision.get("reason", "not needed right now")
                self._emit_thought(f"I considered '{chosen['id']}' but decided against it: {reason}", "act")
                return False

        except Exception as exc:
            logger.error("ACT cycle error: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Mode: PLAN — set/review goals via AutonomyEngine
    # ------------------------------------------------------------------

    async def _do_plan_cycle(self, loop: asyncio.AbstractEventLoop) -> bool:
        """Review current goal and decide whether to set a new one."""
        if not self._autonomy or not self._model:
            return False

        current_goal = self._autonomy.get_current_goal()
        autonomy_stats = self._autonomy.get_stats()

        kg_stats = ""
        if self._knowledge_graph:
            try:
                ks = self._knowledge_graph.get_stats()
                kg_stats = f"Knowledge: {ks.get('entity_count', 0)} entities. "
            except Exception:
                pass

        current_goal_desc = "None set" if not current_goal else current_goal.get("description", str(current_goal))

        prompt = (
            "You are an autonomous AI reviewing your goals.\n\n"
            f"CURRENT GOAL: {current_goal_desc}\n"
            f"AUTONOMY STATS: {json.dumps(autonomy_stats)}\n"
            f"{kg_stats}\n"
            "What should your current goal be? Consider what would be most useful.\n"
            'Output JSON: {"goal": "description", "priority": 0.0-1.0} for a new goal, '
            'or {"keep_current": true} to keep the existing goal.\n'
            "Output ONLY the JSON."
        )

        try:
            async with model_lock:
                raw: str = await loop.run_in_executor(
                    None,
                    lambda: self._model.generate(
                        prompt=prompt,
                        temperature=0.4,
                        max_tokens=150,
                    ),
                )

            json_match = re.search(r'\{[\s\S]*?\}', raw)
            if not json_match:
                self._emit_thought("I reviewed my goals but couldn't formulate a clear direction.", "plan")
                return

            decision = json.loads(json_match.group())

            if decision.get("keep_current"):
                self._emit_thought(f"I reviewed my goals and decided to keep my current focus: {current_goal_desc}", "plan")
                return True
            elif decision.get("goal"):
                goal_text = str(decision["goal"])[:200]
                priority = float(decision.get("priority", 0.5))
                priority = max(0.0, min(1.0, priority))
                self._autonomy.set_goal(goal_text, priority)
                self._emit_thought(f"I set a new goal (priority {priority:.1f}): {goal_text}", "plan")
                return True
            else:
                self._emit_thought("I reviewed my goals but decided no changes are needed right now.", "plan")
                return False

        except Exception as exc:
            logger.error("PLAN cycle error: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Mode: CONSOLIDATE — merge scattered memory entries
    # ------------------------------------------------------------------

    async def _do_consolidate_cycle(self, loop: asyncio.AbstractEventLoop) -> bool:
        """Consolidate scattered memory entries into summaries."""
        self._last_consolidate_cycle = time.time()

        if not self._vector_store or not self._model:
            return False

        # Gather entries from consciousness and conversations collections
        entries: List[Dict[str, Any]] = []
        for collection, limit in [("consciousness", 10), ("conversations", 5)]:
            try:
                results = self._vector_store.search(
                    query="recent activity",
                    n_results=limit,
                    collection=collection,
                )
                entries.extend(results)
            except Exception:
                continue

        if len(entries) < 3:
            self._emit_thought("Not enough memory entries to consolidate yet.", "consolidate")
            return False

        # Build text block
        entry_lines = "\n".join(
            f"- [{e.get('metadata', {}).get('type', '?')}] {e['text'][:200]}"
            for e in entries
        )

        prompt = (
            "You are an AI consolidating scattered memory entries into organized summaries.\n\n"
            f"MEMORY ENTRIES:\n{entry_lines}\n\n"
            "Group these by topic and produce 1-3 consolidated summary strings.\n"
            "Each summary should combine related entries into one coherent statement.\n"
            'Output ONLY a JSON array of strings, e.g. ["summary1", "summary2"].\n'
            "If entries are too unrelated to consolidate, output []."
        )

        try:
            async with model_lock:
                raw: str = await loop.run_in_executor(
                    None,
                    lambda: self._model.generate(
                        prompt=prompt,
                        temperature=0.3,
                        max_tokens=300,
                    ),
                )

            json_match = re.search(r'\[[\s\S]*?\]', raw)
            if not json_match:
                self._emit_thought("I attempted memory consolidation but couldn't produce clean summaries.", "consolidate")
                return False

            summaries = json.loads(json_match.group())
            if not isinstance(summaries, list) or not summaries:
                self._emit_thought("I attempted memory consolidation but found nothing worth merging.", "consolidate")
                return False

            stored = 0
            for summary in summaries[:3]:
                if isinstance(summary, str) and summary.strip():
                    self._vector_store.add(
                        text=summary.strip(),
                        metadata={"type": "consolidated_memory", "timestamp": time.time()},
                        collection="consciousness",
                    )
                    stored += 1

            if stored > 0:
                self._emit_thought(
                    f"I consolidated {len(entries)} memory entries into {stored} summary(ies).",
                    "consolidate",
                )
                return True
            return False

        except Exception as exc:
            logger.error("CONSOLIDATE cycle error: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Dynamic mode weight adjustment
    # ------------------------------------------------------------------

    def _record_mode_outcome(self, mode: ConsciousnessMode, success: bool) -> None:
        """Append outcome, trigger weight adjustment every N cycles."""
        outcomes = self._mode_outcomes[mode]
        outcomes.append(success)
        # Keep only last 20 outcomes per mode
        if len(outcomes) > 20:
            self._mode_outcomes[mode] = outcomes[-20:]

        self._cycle_count += 1
        if self._cycle_count % self._adjustment_interval == 0:
            self._adjust_mode_weights()

    def _adjust_mode_weights(self) -> None:
        """Adjust mode weights based on recent success rates."""
        for mode in ConsciousnessMode:
            outcomes = self._mode_outcomes.get(mode, [])
            if len(outcomes) < 3:
                continue  # Not enough data yet

            success_rate = sum(outcomes) / len(outcomes)
            current = self._mode_weights.get(mode, 0.15)

            if success_rate > 0.6:
                current *= 1.15  # Boost successful modes
            elif success_rate < 0.3:
                current *= 0.85  # Reduce ineffective modes

            # Clamp to [0.05, 0.40]
            self._mode_weights[mode] = max(0.05, min(0.40, current))

        # Normalize to sum to 1.0
        total = sum(self._mode_weights.values())
        if total > 0:
            self._mode_weights = {m: w / total for m, w in self._mode_weights.items()}

        self._save_mode_weights()
        logger.info("Mode weights adjusted: %s",
                     {m.value: f"{w:.3f}" for m, w in self._mode_weights.items()})

    def _save_mode_weights(self) -> None:
        """Persist mode weights to JSON."""
        try:
            from pathlib import Path
            data = {m.value: w for m, w in self._mode_weights.items()}
            Path(self._mode_weights_path).write_text(
                json.dumps(data, indent=2), encoding="utf-8",
            )
        except Exception as exc:
            logger.debug("Failed to save mode weights: %s", exc)

    def _load_mode_weights(self) -> None:
        """Load mode weights from JSON if file exists."""
        try:
            from pathlib import Path
            p = Path(self._mode_weights_path)
            if not p.exists():
                return
            data = json.loads(p.read_text(encoding="utf-8"))
            for mode in ConsciousnessMode:
                if mode.value in data:
                    self._mode_weights[mode] = float(data[mode.value])
            # Normalize
            total = sum(self._mode_weights.values())
            if total > 0:
                self._mode_weights = {m: w / total for m, w in self._mode_weights.items()}
            logger.info("Loaded mode weights from %s", self._mode_weights_path)
        except Exception as exc:
            logger.debug("Failed to load mode weights: %s", exc)

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    def _build_thought_prompt(self, category: str) -> str:
        """Build the full system prompt for a thought generation."""
        tc = self.get_time_context()
        cpu, mem_used, mem_total, mem_percent = self._get_system_stats()
        recent_summary = self._get_recent_topics()

        # Get tool names for capabilities category
        tool_names = []
        if self._tool_registry:
            tool_names = self._tool_registry.list_tools()
        random_tools = ", ".join(tool_names[:5]) if tool_names else "shell, web_search, file_read"

        # GPU and CPU names from hardware map
        gpu_info = self._hardware_map.get("gpu", {})
        gpu_devices = gpu_info.get("devices", [])
        gpu_name = gpu_devices[0].get("name", "GPU") if gpu_devices else "GPU"
        cpu_info = self._hardware_map.get("cpu", {})
        cpu_model = cpu_info.get("model", "CPU")

        # Build format kwargs (superset of all category templates)
        fmt = {
            "gpu_name": gpu_name,
            "cpu_model": cpu_model,
            "num_layers": 32,  # Llama 3.1 8B has 32 layers
            "random_tools": random_tools,
            "time_of_day": tc["time_of_day"],
            "day_of_week": tc["day_of_week"],
            "session_uptime": tc["session_uptime"],
            "last_user_interaction": tc["last_user_interaction"],
            "recent_topic_summary": recent_summary,
            "cpu_percent": cpu,
            "mem_percent": mem_percent,
        }

        # Get category instruction
        if category == "boot":
            category_instruction = (
                f"You just booted up on a {gpu_name} with {mem_total} GB RAM. "
                "Notice your systems initializing. Be specific about what you detect."
            )
        else:
            template = self.CATEGORY_INSTRUCTIONS.get(category, self.CATEGORY_INSTRUCTIONS["self_awareness"])
            category_instruction = template.format(**fmt)

        # Build recent thoughts section
        recent = self.get_recent_thoughts(5)
        if recent:
            lines = [f"  - [{t.get('category', '?')}] {t['text']}" for t in recent]
            recent_thoughts_section = "\n\nYOUR RECENT THOUGHTS (do NOT repeat):\n" + "\n".join(lines) + "\n"
        else:
            recent_thoughts_section = ""

        # Recent conversation context
        if recent_summary and recent_summary != "No recent conversations":
            recent_context = f"- Recent conversations: {recent_summary}\n"
        else:
            recent_context = "- No conversations yet this session\n"

        # Conversation count
        conv_count = 0
        if self._vector_store:
            try:
                stats = self._vector_store.get_stats()
                conv_count = stats.get("total_documents", 0)
            except Exception:
                pass

        system_identity = self.SYSTEM_IDENTITY.format(
            hardware_summary=self._hardware_summary,
            capabilities_summary=self._capabilities_summary,
        )

        return self.THOUGHT_PROMPT.format(
            system_identity=system_identity,
            current_time=tc["current_time"],
            time_of_day=tc["time_of_day"],
            day_of_week=tc["day_of_week"],
            session_uptime=tc["session_uptime"],
            last_user_interaction=tc["last_user_interaction"],
            cpu_percent=cpu,
            mem_used=mem_used,
            mem_total=mem_total,
            mem_percent=mem_percent,
            conversation_count=conv_count,
            thought_count=len(self._thoughts),
            recent_context=recent_context,
            recent_thoughts_section=recent_thoughts_section,
            category_instruction=category_instruction,
        )

    def _build_hardware_summary(self) -> str:
        """Build a static hardware summary string from hardware map."""
        hw = self._hardware_map
        if not hw:
            return "- Local PC (details unavailable)"

        lines = []

        cpu = hw.get("cpu", {})
        if cpu:
            lines.append(f"- CPU: {cpu.get('model', 'Unknown')} ({cpu.get('cores', '?')} cores, {cpu.get('threads', '?')} threads)")

        mem = hw.get("memory", {})
        if mem:
            lines.append(f"- RAM: {mem.get('total_gb', '?')} GB total")

        gpu = hw.get("gpu", {})
        if gpu.get("available"):
            for dev in gpu.get("devices", []):
                vram = dev.get("vram_mb", 0)
                vram_gb = f"{vram / 1024:.0f}" if vram else "?"
                lines.append(f"- GPU: {dev.get('name', 'Unknown')} ({vram_gb} GB VRAM) — running your model via Vulkan")

        mb = hw.get("motherboard", {})
        if mb.get("available"):
            lines.append(f"- Motherboard: {mb.get('manufacturer', '?')} {mb.get('product', '?')}")

        storage = hw.get("storage", {})
        if storage:
            lines.append(f"- Storage: {storage.get('total_gb', '?')} GB total, {storage.get('free_gb', '?')} GB free")

        net = hw.get("network", {})
        if net.get("available"):
            active = [a for a in net.get("adapters", []) if a.get("status") == "Up" and "Hyper-V" not in a.get("name", "")]
            for a in active[:2]:
                lines.append(f"- Network: {a.get('description', a.get('name', '?'))} ({a.get('speed', '?')})")

        displays = hw.get("displays", {})
        if displays.get("available"):
            lines.append(f"- Displays: {displays.get('count', '?')} connected")

        lines.append(f"- OS: Windows 11 ({platform.machine()})")

        return "\n".join(lines)

    def _build_capabilities_summary(self) -> str:
        """Build a summary of available tools/capabilities."""
        if not self._tool_registry:
            return "- Standard tool suite (shell, files, web, audio, system control)"

        tools = self._tool_registry.list_tools()
        tool_groups = {
            "System": [t for t in tools if t in ("shell", "system_control", "system_map", "software_control")],
            "Files": [t for t in tools if t in ("file_read", "file_write", "file_delete")],
            "Web": [t for t in tools if t in ("web_search", "web_fetch")],
            "Media": [t for t in tools if t in ("screen_capture", "audio_control")],
            "Code": [t for t in tools if t in ("code_execute", "calculator")],
            "Memory": [t for t in tools if t in ("memory_search",)],
            "Infrastructure": [t for t in tools if t in ("container_control",)],
        }

        lines = []
        for group, group_tools in tool_groups.items():
            if group_tools:
                lines.append(f"- {group}: {', '.join(group_tools)}")
        lines.append(f"- Total: {len(tools)} tools available")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_thought(text: str) -> str:
        """Clean up generated thought text. Returns empty string for garbage."""
        text = text.strip()
        # Reject simulation mode fallback output
        if "SIMULATION MODE" in text or "no inference backend loaded" in text:
            return ""
        # Remove surrounding quotes
        if len(text) >= 2 and text[0] == text[-1] and text[0] in ('"', "'"):
            text = text[1:-1].strip()
        # Remove common labels the model might prepend
        for prefix in ("Thought:", "Inner thought:", "My thought:", "I think:", "Current thought:"):
            if text.lower().startswith(prefix.lower()):
                text = text[len(prefix):].strip()
        return text

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """Format seconds into human-readable duration."""
        seconds = max(0, int(seconds))
        if seconds < 60:
            return f"{seconds} seconds"
        minutes = seconds // 60
        if minutes < 60:
            return f"{minutes} minute{'s' if minutes != 1 else ''}"
        hours = minutes // 60
        remaining_mins = minutes % 60
        parts = [f"{hours} hour{'s' if hours != 1 else ''}"]
        if remaining_mins:
            parts.append(f"{remaining_mins} minute{'s' if remaining_mins != 1 else ''}")
        return ", ".join(parts)

    def _get_system_stats(self) -> tuple:
        """Return (cpu_percent, mem_used_gb, mem_total_gb, mem_percent) from live data."""
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            return (
                f"{cpu:.0f}",
                f"{mem.used / (1024**3):.1f}",
                f"{mem.total / (1024**3):.1f}",
                f"{mem.percent:.0f}",
            )
        except ImportError:
            pass

        # Fallback: use hardware map snapshot for total, PowerShell for live CPU
        mem = self._hardware_map.get("memory", {})
        mem_total = mem.get("total_gb", "?")
        mem_percent = mem.get("used_percent", "?")
        mem_used = "?"
        if isinstance(mem_total, (int, float)) and isinstance(mem_percent, (int, float)):
            mem_used = f"{mem_total * mem_percent / 100:.1f}"

        cpu_pct = "?"
        try:
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_Processor).LoadPercentage"],
                capture_output=True, text=True, timeout=5,
            )
            val = ps.stdout.strip()
            if val.isdigit():
                cpu_pct = val
        except Exception:
            pass

        return (str(cpu_pct), str(mem_used), str(mem_total), str(mem_percent))

    def _get_recent_topics(self) -> str:
        """Summarize recent conversation topics from vector memory."""
        if not self._vector_store:
            return "No recent conversations"

        try:
            results = self._vector_store.search(
                query="recent conversation topic",
                n_results=3,
                collection="default",
            )
            if results:
                topics = [r["text"][:80] for r in results[:3]]
                return "; ".join(topics)
        except Exception:
            pass

        return "No recent conversations"
