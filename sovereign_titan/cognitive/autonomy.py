from __future__ import annotations

import json
import math
import threading
import time
from collections import deque
from pathlib import Path
from typing import TYPE_CHECKING, Any, Deque, Dict, List, Optional, Tuple

from sovereign_titan import settings
from sovereign_titan.utils import INTERNAL_LOG, compute_hash

if TYPE_CHECKING:
    from sovereign_titan.physics.metabolism import MetabolicEngine  # noqa: F401
    from sovereign_titan.memory.vector_store import VectorMemoryStore  # noqa: F401


class AutonomyEngine:
    """
    Autonomy Engine - Goal-directed planning and action.

    Features:
    - Hierarchical task decomposition
    - Goal tracking with dedup + cap + stale pruning
    - Action rate limiting
    - Human approval gates
    - Goal progress tracking
    """

    def __init__(self, config: Dict[str, Any], metabolism: MetabolicEngine,
                 persist_path: Optional[str] = None,
                 vector_store: Optional[VectorMemoryStore] = None):
        self.config = config
        self.metabolism = metabolism

        self.max_depth = config.get("max_depth", 5)
        self.rate_limit = config.get("rate_limit", 30)  # Actions per minute
        self.require_approval = config.get("require_approval_threshold", 0.8)

        # Goal management settings
        self._max_active_goals: int = config.get("max_active_goals", settings.TITAN_MAX_ACTIVE_GOALS)
        self._goal_stale_seconds: int = config.get("goal_stale_seconds", settings.TITAN_GOAL_STALE_SECONDS)
        self._similarity_threshold: float = config.get("goal_similarity_threshold", settings.TITAN_GOAL_SIMILARITY_THRESHOLD)

        # Vector store for semantic dedup
        self._vector_store: Optional[VectorMemoryStore] = vector_store

        # Goal tracking
        self.active_goals: List[Dict[str, Any]] = []
        self.completed_goals: Deque[Dict[str, Any]] = deque(maxlen=100)

        # Action tracking
        self.action_history: Deque[Dict[str, Any]] = deque(maxlen=1000)
        self.actions_this_minute = 0
        self.last_minute_reset = time.time()

        self.lock = threading.RLock()

        # Goal persistence
        self.persist_path: Optional[str] = persist_path
        if self.persist_path:
            self._load_goals()

        # Prune stale goals on startup
        pruned = self._prune_stale_goals()
        if pruned > 0:
            INTERNAL_LOG.info("AutonomyEngine", f"Pruned {pruned} stale goals on startup", {})

        INTERNAL_LOG.info("AutonomyEngine", "Initialized", {
            "max_depth": self.max_depth,
            "rate_limit": self.rate_limit,
            "persist_path": self.persist_path,
            "max_active_goals": self._max_active_goals,
        })

    def set_goal(self, goal: str, priority: float = 0.5,
                metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Set a new goal. Returns goal ID, or None if rejected (cap or duplicate)."""
        with self.lock:
            # Prune stale goals first to free slots
            self._prune_stale_goals()

            # Check cap
            if len(self.active_goals) >= self._max_active_goals:
                INTERNAL_LOG.info("AutonomyEngine", "Goal rejected: cap reached", {
                    "active": len(self.active_goals),
                    "max": self._max_active_goals,
                    "goal": goal[:100],
                })
                return None

            # Check dedup
            if self._is_duplicate_goal(goal):
                INTERNAL_LOG.info("AutonomyEngine", "Goal rejected: duplicate", {
                    "goal": goal[:100],
                })
                return None

            goal_id = compute_hash(f"{goal}{time.time()}")[:12]

            goal_entry = {
                "id": goal_id,
                "goal": goal,
                "priority": priority,
                "status": "active",
                "created": time.time(),
                "subtasks": [],
                "metadata": metadata or {},
                "progress": [],
            }

            self.active_goals.append(goal_entry)
            self.active_goals.sort(key=lambda x: x["priority"], reverse=True)

            INTERNAL_LOG.info("AutonomyEngine", f"Goal set: {goal_id}", {
                "goal": goal[:100],
                "priority": priority
            })

            self._save_goals()
            return goal_id

    def _is_duplicate_goal(self, goal_text: str) -> bool:
        """Check if goal_text is semantically similar to any active goal."""
        if not self.active_goals:
            return False

        active_texts = [g["goal"] for g in self.active_goals]

        # Try semantic similarity via vector store
        if self._vector_store:
            try:
                new_emb = self._vector_store._embed(goal_text)
                for existing_text in active_texts:
                    existing_emb = self._vector_store._embed(existing_text)
                    sim = self._cosine_similarity(new_emb, existing_emb)
                    if sim >= self._similarity_threshold:
                        return True
                return False
            except Exception:
                pass

        # Fallback: substring containment check
        goal_lower = goal_text.lower().strip()
        for existing_text in active_texts:
            existing_lower = existing_text.lower().strip()
            if goal_lower in existing_lower or existing_lower in goal_lower:
                return True
            # Also check if >80% of words overlap
            goal_words = set(goal_lower.split())
            existing_words = set(existing_lower.split())
            if goal_words and existing_words:
                overlap = len(goal_words & existing_words)
                max_len = max(len(goal_words), len(existing_words))
                if max_len > 0 and overlap / max_len > 0.8:
                    return True

        return False

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _prune_stale_goals(self) -> int:
        """Remove goals older than _goal_stale_seconds with no progress.
        Returns count of pruned goals."""
        now = time.time()
        pruned = 0
        remaining = []

        for goal in self.active_goals:
            age = now - goal.get("created", now)
            has_progress = bool(goal.get("progress"))
            has_subtask_progress = any(
                s.get("status") != "pending" for s in goal.get("subtasks", [])
            )

            if age > self._goal_stale_seconds and not has_progress and not has_subtask_progress:
                goal["status"] = "pruned_stale"
                goal["completed"] = now
                self.completed_goals.append(goal)
                pruned += 1
                INTERNAL_LOG.info("AutonomyEngine", f"Goal pruned (stale): {goal.get('id')}", {
                    "goal": goal.get("goal", "")[:100],
                    "age_seconds": int(age),
                })
            else:
                remaining.append(goal)

        if pruned > 0:
            self.active_goals = remaining
            self._save_goals()

        return pruned

    def get_all_goals(self) -> List[Dict[str, Any]]:
        """Returns full list of active goals (for PLAN prompt)."""
        with self.lock:
            return list(self.active_goals)

    def record_progress(self, goal_id: str, note: str) -> bool:
        """Append a timestamped progress note to a goal."""
        with self.lock:
            for goal in self.active_goals:
                if goal["id"] == goal_id:
                    if "progress" not in goal:
                        goal["progress"] = []
                    goal["progress"].append({"note": note, "timestamp": time.time()})
                    self._save_goals()
                    return True
        return False

    def decompose_goal(self, goal_id: str, subtasks: List[str]) -> bool:
        """Decompose a goal into subtasks."""
        with self.lock:
            for goal in self.active_goals:
                if goal["id"] == goal_id:
                    goal["subtasks"] = [
                        {
                            "task": task,
                            "status": "pending",
                            "depth": len(goal.get("subtasks", [])) + 1
                        }
                        for task in subtasks
                    ]
                    return True
            return False

    def can_act(self) -> Tuple[bool, str]:
        """Check if action is allowed (rate limiting + metabolic check)."""
        with self.lock:
            # Reset minute counter
            now = time.time()
            if now - self.last_minute_reset > 60:
                self.actions_this_minute = 0
                self.last_minute_reset = now

            # Rate limit check
            if self.actions_this_minute >= self.rate_limit:
                return False, f"Rate limit exceeded ({self.rate_limit}/min)"

            # Metabolic check
            status = self.metabolism.get_status()
            if status["state"] in ["critical", "sleeping"]:
                return False, f"Metabolic state: {status['state']}"

            return True, "OK"

    def record_action(self, action_type: str, action_details: Dict[str, Any],
                     success: bool) -> None:
        """Record an action taken."""
        with self.lock:
            self.actions_this_minute += 1

            self.action_history.append({
                "type": action_type,
                "details": action_details,
                "success": success,
                "timestamp": time.time(),
                "metabolic_state": self.metabolism.state.value
            })

    def complete_goal(self, goal_id: str, success: bool = True) -> bool:
        """Mark a goal as complete."""
        with self.lock:
            for i, goal in enumerate(self.active_goals):
                if goal["id"] == goal_id:
                    goal["status"] = "completed" if success else "failed"
                    goal["completed"] = time.time()
                    self.completed_goals.append(goal)
                    del self.active_goals[i]
                    self._save_goals()
                    return True
            return False

    def get_current_goal(self) -> Optional[Dict[str, Any]]:
        """Get highest priority active goal."""
        with self.lock:
            if self.active_goals:
                return self.active_goals[0]
            return None

    def get_stats(self) -> Dict[str, Any]:
        """Get autonomy engine statistics."""
        with self.lock:
            return {
                "active_goals": len(self.active_goals),
                "max_active_goals": self._max_active_goals,
                "completed_goals": len(self.completed_goals),
                "actions_this_minute": self.actions_this_minute,
                "rate_limit": self.rate_limit,
                "total_actions": len(self.action_history)
            }

    # ------------------------------------------------------------------
    # Goal persistence
    # ------------------------------------------------------------------

    def _save_goals(self) -> None:
        """Serialize active_goals + completed_goals to JSON file."""
        if not self.persist_path:
            return
        try:
            data = {
                "active_goals": list(self.active_goals),
                "completed_goals": list(self.completed_goals),
            }
            Path(self.persist_path).write_text(
                json.dumps(data, indent=2, default=str), encoding="utf-8",
            )
        except Exception as exc:
            INTERNAL_LOG.info("AutonomyEngine", f"Failed to save goals: {exc}", {})

    def _load_goals(self) -> None:
        """Restore goals from JSON file on init."""
        if not self.persist_path:
            return
        p = Path(self.persist_path)
        if not p.exists():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            self.active_goals = data.get("active_goals", [])
            for g in data.get("completed_goals", []):
                self.completed_goals.append(g)
            INTERNAL_LOG.info("AutonomyEngine", "Goals loaded", {
                "active": len(self.active_goals),
                "completed": len(self.completed_goals),
            })
        except Exception as exc:
            INTERNAL_LOG.info("AutonomyEngine", f"Failed to load goals: {exc}", {})
