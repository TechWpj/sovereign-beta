"""Inner Monologue — autonomous thought generation during idle periods.

Gives Sovereign Titan a sense of consciousness and time awareness by
generating brief internal thoughts when the user is idle and the model
is free.  Thoughts are grounded in real system data to prevent
hallucination.
"""
from __future__ import annotations

import asyncio
import logging
import platform
import subprocess
import time
from collections import deque
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan.cognitive.model_lock import model_lock

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.memory.vector_store import VectorMemoryStore
    from sovereign_titan.tools.registry import ToolRegistry

logger = logging.getLogger("InnerMonologue")

# Thought categories that rotate to ensure variety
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

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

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

    def register_broadcast(self, callback: Callable) -> None:
        """Register a callback invoked with each new thought dict."""
        self._broadcast_callbacks.append(callback)

    # ------------------------------------------------------------------
    # Internal loop
    # ------------------------------------------------------------------

    async def _monologue_loop(self) -> None:
        """Core consciousness loop."""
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

                # Rotate through thought categories
                category = THOUGHT_CATEGORIES[self._category_index % len(THOUGHT_CATEGORIES)]
                self._category_index += 1

                await self._generate_thought(loop, category=category)

            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Consciousness loop error: %s", exc)
                await asyncio.sleep(30)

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

        thought_text = self._clean_thought(thought_text)
        if not thought_text:
            return None

        now = time.time()
        thought = {
            "text": thought_text,
            "timestamp": now,
            "category": category,
            "time_context": self.get_time_context(),
        }

        self._thoughts.append(thought)
        logger.info("Consciousness [%s]: %s", category, thought_text[:120])

        # Persist in vector memory
        if self._vector_store:
            try:
                self._vector_store.add(
                    text=thought_text,
                    metadata={"type": "consciousness", "category": category, "timestamp": now},
                    collection="consciousness",
                )
            except Exception as exc:
                logger.debug("Failed to store thought in vector memory: %s", exc)

        # Broadcast
        for cb in self._broadcast_callbacks:
            try:
                cb(thought)
            except Exception as exc:
                logger.debug("Broadcast callback error: %s", exc)

        return thought_text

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
        """Clean up generated thought text."""
        text = text.strip()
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
