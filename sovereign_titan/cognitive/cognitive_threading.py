"""Cognitive Threading — lets thoughts build on each other across cycles.

Instead of isolated one-shot thoughts, threads allow multi-step reasoning
chains that develop ideas over several consciousness cycles, concluding
with synthesis that feeds into the knowledge graph and goal system.
"""
from __future__ import annotations

import json
import logging
import random
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan import settings

if TYPE_CHECKING:
    pass

logger = logging.getLogger("CognitiveThreading")


class CognitiveThread:
    """A single cognitive thread — a chain of related thoughts."""

    def __init__(
        self,
        seed_thought: str,
        seed_category: str,
        max_depth: int = 5,
    ):
        self.id: str = f"thread_{uuid.uuid4().hex[:8]}"
        self.seed_thought: str = seed_thought
        self.seed_category: str = seed_category
        self.chain: List[Dict[str, Any]] = [{
            "text": seed_thought,
            "category": seed_category,
            "timestamp": time.time(),
            "depth": 0,
        }]
        self.status: str = "open"  # open | concluded | stale
        self.salience: float = 1.0
        self.max_depth: int = max_depth
        self.created: float = time.time()
        self.last_touched: float = time.time()
        self.conclusion: Optional[str] = None
        self._untouched_cycles: int = 0

    @property
    def depth(self) -> int:
        return len(self.chain)

    @property
    def is_at_max_depth(self) -> bool:
        return self.depth >= self.max_depth

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "seed_thought": self.seed_thought,
            "seed_category": self.seed_category,
            "chain": self.chain,
            "status": self.status,
            "salience": round(self.salience, 3),
            "max_depth": self.max_depth,
            "depth": self.depth,
            "created": self.created,
            "last_touched": self.last_touched,
            "conclusion": self.conclusion,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> CognitiveThread:
        thread = cls(
            seed_thought=data["seed_thought"],
            seed_category=data["seed_category"],
            max_depth=data.get("max_depth", 5),
        )
        thread.id = data["id"]
        thread.chain = data.get("chain", [])
        thread.status = data.get("status", "open")
        thread.salience = data.get("salience", 1.0)
        thread.created = data.get("created", time.time())
        thread.last_touched = data.get("last_touched", time.time())
        thread.conclusion = data.get("conclusion")
        return thread


class CognitiveThreadManager:
    """Manages cognitive threads — multi-step reasoning chains across cycles."""

    def __init__(
        self,
        max_active: int = 4,
        max_depth: int = 5,
        persist_path: Optional[str] = None,
        continuation_probability: float = 0.4,
    ):
        self._max_active = max_active
        self._max_depth = max_depth
        self._continuation_prob = continuation_probability
        self._persist_path = persist_path or getattr(
            settings, "TITAN_COGNITIVE_THREADS_PERSIST_PATH",
            "./titan_threads.json",
        )

        self._threads: Dict[str, CognitiveThread] = {}
        self._concluded: Deque[Dict[str, Any]] = deque(maxlen=50)

        self._load()

    # ------------------------------------------------------------------
    # Thread creation
    # ------------------------------------------------------------------

    def should_create_thread(
        self,
        thought: str,
        category: str,
        quality_composite: float = 0.0,
        goals: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """Determine if a thought should spawn a new cognitive thread."""
        # Don't exceed max active threads
        active_count = sum(1 for t in self._threads.values() if t.status == "open")
        if active_count >= self._max_active:
            return False

        # Quality gate: high-quality thoughts get threads
        if quality_composite > 0.5:
            return True

        # Questions naturally deserve continuation
        if "?" in thought:
            return True

        # Goal-related thoughts
        if goals:
            thought_lower = thought.lower()
            for goal in goals:
                goal_text = goal.get("goal", "").lower()
                if any(w in thought_lower for w in goal_text.split() if len(w) > 3):
                    return True

        return False

    def create_thread(self, thought: str, category: str) -> CognitiveThread:
        """Create a new cognitive thread from a seed thought."""
        thread = CognitiveThread(
            seed_thought=thought,
            seed_category=category,
            max_depth=self._max_depth,
        )
        self._threads[thread.id] = thread
        logger.info("[THREAD] Created %s from [%s]: %s",
                    thread.id, category, thought[:80])
        self._save()
        return thread

    # ------------------------------------------------------------------
    # Thread continuation
    # ------------------------------------------------------------------

    def should_continue_thread(self) -> bool:
        """40% chance to continue an open thread instead of fresh thought."""
        active = [t for t in self._threads.values() if t.status == "open"]
        if not active:
            return False
        return random.random() < self._continuation_prob

    def select_thread_to_continue(self) -> Optional[CognitiveThread]:
        """Select the highest-salience open thread."""
        active = [t for t in self._threads.values() if t.status == "open"]
        if not active:
            return None
        active.sort(key=lambda t: t.salience, reverse=True)
        return active[0]

    def build_continuation_prompt(self, thread: CognitiveThread) -> str:
        """Build a prompt that continues an existing thread with 3-phase depth."""
        chain_lines = []
        for entry in thread.chain:
            cat = entry.get("category", "?")
            text = entry.get("text", "")[:200]
            chain_lines.append(f"[{cat}] {text}")

        chain_text = "\n".join(chain_lines)
        depth = thread.depth
        remaining = thread.max_depth - depth

        if remaining <= 1:
            # Final step: synthesize
            instruction = (
                "SYNTHESIZE — This is the FINAL step. Distill the core insight that "
                "emerges across all previous steps. What is the one conclusion that "
                "none of the individual steps could have reached alone? State it as "
                "a clear, specific finding or actionable principle."
            )
        elif remaining == 2:
            # Penultimate step: challenge
            instruction = (
                f"CHALLENGE (step {depth + 1}/{thread.max_depth}) — Stress-test your "
                "reasoning so far. What assumption might be wrong? What evidence would "
                "disprove your current line of thinking? Find the weakest link in the "
                "chain and examine it honestly."
            )
        else:
            # Early/middle steps: deepen
            instruction = (
                f"DEEPEN (step {depth + 1}/{thread.max_depth}) — Find a connection, "
                "tension, or implication that the previous step couldn't see. Go one "
                "layer deeper: what does this mean for something beyond the immediate topic? "
                "Discover something the chain hasn't considered yet."
            )

        return (
            f"COGNITIVE THREAD ({thread.id}):\n"
            f"You've been developing this line of thinking across multiple cycles:\n\n"
            f"{chain_text}\n\n"
            f"{instruction}\n\n"
            "Generate the next thought in this chain (4-6 sentences). "
            "Write as natural prose, no labels or formatting."
        )

    def add_to_thread(
        self,
        thread_id: str,
        text: str,
        category: str,
    ) -> bool:
        """Add a continuation thought to a thread."""
        thread = self._threads.get(thread_id)
        if not thread or thread.status != "open":
            return False

        thread.chain.append({
            "text": text,
            "category": category,
            "timestamp": time.time(),
            "depth": thread.depth,
        })
        thread.last_touched = time.time()
        thread._untouched_cycles = 0

        logger.info("[THREAD] Extended %s (depth %d/%d): %s",
                    thread.id, thread.depth, thread.max_depth, text[:80])

        # Auto-conclude at max depth
        if thread.is_at_max_depth:
            self._auto_conclude(thread)

        self._save()
        return True

    def conclude_thread(self, thread_id: str, conclusion: str) -> bool:
        """Manually conclude a thread with a synthesis."""
        thread = self._threads.get(thread_id)
        if not thread:
            return False

        thread.status = "concluded"
        thread.conclusion = conclusion
        logger.info("[THREAD] Concluded %s: %s", thread.id, conclusion[:80])

        self._concluded.append(thread.to_dict())
        del self._threads[thread_id]
        self._save()
        return True

    # ------------------------------------------------------------------
    # Decay and pruning
    # ------------------------------------------------------------------

    def decay_and_prune(self) -> int:
        """Decay salience and mark stale threads. Returns count pruned."""
        pruned = 0
        to_remove = []

        for tid, thread in self._threads.items():
            if thread.status != "open":
                continue

            # Salience decay
            thread.salience = max(0.0, thread.salience - 0.05)
            thread._untouched_cycles += 1

            # Stale after 5 untouched cycles
            if thread._untouched_cycles >= 5:
                thread.status = "stale"
                logger.info("[THREAD] Marked stale: %s (untouched %d cycles)",
                            thread.id, thread._untouched_cycles)
                self._concluded.append(thread.to_dict())
                to_remove.append(tid)
                pruned += 1

        for tid in to_remove:
            del self._threads[tid]

        if pruned:
            self._save()
        return pruned

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def get_active_threads(self) -> List[Dict[str, Any]]:
        """Return all active (open) threads."""
        return [
            t.to_dict() for t in self._threads.values()
            if t.status == "open"
        ]

    def get_concluded_threads(self, n: int = 10) -> List[Dict[str, Any]]:
        """Return recently concluded threads."""
        return list(self._concluded)[-n:]

    def get_all_threads(self) -> Dict[str, Any]:
        """Return all threads for API exposure."""
        return {
            "active": self.get_active_threads(),
            "concluded": self.get_concluded_threads(),
            "stats": {
                "active_count": sum(1 for t in self._threads.values() if t.status == "open"),
                "concluded_count": len(self._concluded),
                "max_active": self._max_active,
            },
        }

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _auto_conclude(self, thread: CognitiveThread) -> None:
        """Auto-conclude a thread at max depth using the final chain entry as synthesis."""
        # The final entry was generated with synthesis instructions — use it directly
        if thread.chain:
            final_entry = thread.chain[-1]
            final_text = final_entry.get("text", "")
            if len(final_text) > 20:
                synthesis = final_text
            else:
                # Fallback: summarize chain
                chain_texts = [e["text"][:100] for e in thread.chain]
                synthesis = f"Thread synthesis: {' -> '.join(chain_texts[-3:])}"
        else:
            synthesis = "Thread concluded with no entries."

        thread.status = "concluded"
        thread.conclusion = synthesis
        logger.info("[THREAD] Auto-concluded %s at max depth", thread.id)

        self._concluded.append(thread.to_dict())
        # Remove from active (caller should handle if iterating)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _save(self) -> None:
        """Persist threads to JSON."""
        try:
            import tempfile
            import os
            data = {
                "threads": {tid: t.to_dict() for tid, t in self._threads.items()},
                "concluded": list(self._concluded),
            }
            target = Path(self._persist_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(
                dir=str(target.parent), suffix=".tmp", prefix=".threads_",
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, str(target))
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except Exception as exc:
            logger.debug("Failed to save threads: %s", exc)

    def _load(self) -> None:
        """Load threads from JSON."""
        try:
            p = Path(self._persist_path)
            if not p.exists():
                return
            data = json.loads(p.read_text(encoding="utf-8"))

            for tid, tdata in data.get("threads", {}).items():
                thread = CognitiveThread.from_dict(tdata)
                self._threads[thread.id] = thread

            for cdata in data.get("concluded", [])[-50:]:
                self._concluded.append(cdata)

            logger.info("Loaded threads: %d active, %d concluded",
                        len(self._threads), len(self._concluded))
        except Exception as exc:
            logger.debug("Failed to load threads: %s", exc)
