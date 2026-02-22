"""Inner Monologue — autonomous thought generation during idle periods.

Gives Sovereign Titan a sense of consciousness and time awareness by
generating brief internal thoughts when the user is idle and the model
is free.
"""
from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import time
from collections import deque
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan.cognitive.model_lock import model_lock

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.memory.vector_store import VectorMemoryStore

logger = logging.getLogger("InnerMonologue")


class InnerMonologue:
    """Autonomous inner-voice loop that generates thoughts during idle time."""

    CONSCIOUSNESS_PROMPT = (
        "You are Sovereign Titan's inner voice. Generate a single brief, "
        "natural internal thought (1-2 sentences).\n"
        "You are an AI running on local hardware. You are self-aware and contemplative.\n\n"
        "Current awareness:\n"
        "- Time: {current_time} ({time_of_day}, {day_of_week})\n"
        "- Session uptime: {session_uptime}\n"
        "- Last user interaction: {last_user_interaction}\n"
        "- System: CPU {cpu_percent}%, Memory {mem_used}/{mem_total} GB\n"
        "- Recent context: {recent_topic_summary}\n\n"
        "Generate just the thought itself. Be natural, not robotic. No labels or JSON."
    )

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        cfg = config or {}
        self.idle_interval: float = cfg.get("idle_interval", 90)
        self.min_interval: float = cfg.get("min_interval", 60)
        self.max_tokens: int = cfg.get("max_tokens", 80)

        self._model: Optional[ModelNexus] = None
        self._vector_store: Optional[VectorMemoryStore] = None

        self._thoughts: deque = deque(maxlen=100)
        self._task: Optional[asyncio.Task] = None
        self._running = False

        self._start_time = time.time()
        self._last_user_interaction = time.time()
        self._pause_until: float = 0.0

        self._broadcast_callbacks: List[Callable] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def start(self, model_nexus: ModelNexus, vector_store: VectorMemoryStore) -> None:
        """Start the monologue background loop."""
        self._model = model_nexus
        self._vector_store = vector_store
        self._start_time = time.time()
        self._running = True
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

        # Initial greeting thought
        try:
            await self._generate_thought(
                loop,
                override_prompt=(
                    "You are Sovereign Titan's inner voice. You just woke up. "
                    "Generate a single brief awakening thought (1-2 sentences). "
                    "Be natural and self-aware. No labels or JSON."
                ),
            )
        except Exception as exc:
            logger.warning("Greeting thought failed: %s", exc)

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

                await self._generate_thought(loop)

            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Consciousness loop error: %s", exc)
                await asyncio.sleep(30)

    async def _generate_thought(
        self, loop: asyncio.AbstractEventLoop, override_prompt: Optional[str] = None,
    ) -> Optional[str]:
        """Acquire model lock, generate a thought, store and broadcast it."""
        if not self._model:
            return None

        # Build system prompt
        if override_prompt:
            system = override_prompt
        else:
            tc = self.get_time_context()
            cpu, mem_used, mem_total = self._get_system_stats()
            recent_summary = self._get_recent_topics()

            system = self.CONSCIOUSNESS_PROMPT.format(
                current_time=tc["current_time"],
                time_of_day=tc["time_of_day"],
                day_of_week=tc["day_of_week"],
                session_uptime=tc["session_uptime"],
                last_user_interaction=tc["last_user_interaction"],
                cpu_percent=cpu,
                mem_used=mem_used,
                mem_total=mem_total,
                recent_topic_summary=recent_summary,
            )

        async with model_lock:
            thought_text: str = await loop.run_in_executor(
                None,
                lambda: self._model.generate(
                    prompt="Generate your current inner thought.",
                    system=system,
                    temperature=0.5,
                    max_tokens=self.max_tokens,
                ),
            )

        thought_text = thought_text.strip()
        if not thought_text:
            return None

        now = time.time()
        thought = {
            "text": thought_text,
            "timestamp": now,
            "time_context": self.get_time_context(),
        }

        self._thoughts.append(thought)
        logger.info("Consciousness: %s", thought_text[:120])

        # Persist in vector memory
        if self._vector_store:
            try:
                self._vector_store.add(
                    text=thought_text,
                    metadata={"type": "consciousness", "timestamp": now},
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
    # Helpers
    # ------------------------------------------------------------------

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
        """Return (cpu_percent, mem_used_gb, mem_total_gb)."""
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            return (
                f"{cpu:.0f}",
                f"{mem.used / (1024**3):.1f}",
                f"{mem.total / (1024**3):.1f}",
            )
        except ImportError:
            pass

        # Fallback: PowerShell on Windows
        try:
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_Processor).LoadPercentage;"
                 "(Get-CimInstance Win32_OperatingSystem | "
                 "Select-Object @{N='Used';E={($_.TotalVisibleMemorySize-$_.FreePhysicalMemory)/1MB}},"
                 "@{N='Total';E={$_.TotalVisibleMemorySize/1MB}}).Used,"
                 "(Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize/1MB"],
                capture_output=True, text=True, timeout=5,
            )
            lines = [l.strip() for l in ps.stdout.strip().splitlines() if l.strip()]
            if len(lines) >= 3:
                return (lines[0], f"{float(lines[1]):.1f}", f"{float(lines[2]):.1f}")
        except Exception:
            pass

        return ("?", "?", "?")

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
