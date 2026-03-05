"""LedgerWorkspace — hierarchical disk-backed context for Sovereign Titan.

Provides per-task, per-tool, and consciousness environments, each backed by
its own ``ContextLedger`` Markdown file.  Environments are lazy-created on
first access and can be consolidated into a target ledger.

Directory layout::

    {root}/
        active_ledger.md          # existing active-task ledger
        tasks/{task_id}/ledger.md # per-task environments
        tools/{tool_name}/ledger.md
        consciousness/ledger.md   # consciousness persistence
"""
from __future__ import annotations

import logging
import os
import time
import threading
from pathlib import Path
from typing import Dict, List, Optional

from sovereign_titan.memory.ledger import ContextLedger

logger = logging.getLogger("LedgerWorkspace")


class LedgerWorkspace:
    """Hierarchical workspace manager for disk-backed ledger environments."""

    def __init__(
        self,
        root_dir: str = "./workspace",
        disk_budget_gb: float = 30.0,
        max_section_size: int = 50_000,
    ) -> None:
        self.root_dir = os.path.abspath(root_dir)
        self.disk_budget_gb = disk_budget_gb
        self.max_section_size = max_section_size

        # Cache of open ContextLedger instances keyed by (env_type, env_name)
        self._envs: Dict[tuple, ContextLedger] = {}
        self._lock = threading.Lock()

        os.makedirs(self.root_dir, exist_ok=True)

    # ------------------------------------------------------------------
    # Core accessors
    # ------------------------------------------------------------------

    def get_environment(self, env_type: str, env_name: str = "") -> ContextLedger:
        """Get or create an environment ledger.

        Args:
            env_type: Category — e.g. ``"tasks"``, ``"tools"``, ``"consciousness"``.
            env_name: Sub-name inside that category (e.g. a task id or tool name).
                      Can be empty for singleton environments like *consciousness*.
        """
        key = (env_type, env_name)
        with self._lock:
            if key in self._envs:
                return self._envs[key]

        # Build path
        if env_name:
            filepath = os.path.join(self.root_dir, env_type, env_name, "ledger.md")
        else:
            filepath = os.path.join(self.root_dir, env_type, "ledger.md")

        ledger = ContextLedger(filepath=filepath, max_section_size=self.max_section_size)

        with self._lock:
            # Double-check after releasing/reacquiring
            if key not in self._envs:
                self._envs[key] = ledger
            return self._envs[key]

    def get_task_env(self, task_id: str) -> ContextLedger:
        """Shortcut for ``get_environment("tasks", task_id)``."""
        return self.get_environment("tasks", task_id)

    def get_tool_env(self, tool_name: str) -> ContextLedger:
        """Shortcut for ``get_environment("tools", tool_name)``."""
        return self.get_environment("tools", tool_name)

    def get_consciousness_env(self) -> ContextLedger:
        """Return the singleton consciousness ledger (rolling thoughts)."""
        return self.get_environment("consciousness")

    def get_consciousness_persona(self) -> ContextLedger:
        """Return the consciousness persona ledger (identity, traits, values)."""
        return self.get_environment("consciousness", "persona")

    def get_consciousness_knowledge(self) -> ContextLedger:
        """Return the consciousness knowledge ledger (facts, insights, learnings)."""
        return self.get_environment("consciousness", "knowledge")

    def get_consciousness_security(self) -> ContextLedger:
        """Return the consciousness security ledger (NDR baselines, threat log)."""
        return self.get_environment("consciousness", "security")

    def get_consciousness_goals(self) -> ContextLedger:
        """Return the consciousness goals ledger (micro-goals, growth objectives)."""
        return self.get_environment("consciousness", "goals")

    def get_consciousness_dialogue(self) -> ContextLedger:
        """Return the consciousness dialogue ledger (user<->consciousness messages, undeletable)."""
        return self.get_environment("consciousness", "dialogue")

    # ------------------------------------------------------------------
    # Consolidation
    # ------------------------------------------------------------------

    def consolidate_into(
        self,
        target: ContextLedger,
        source_envs: List[ContextLedger],
        headings: Optional[List[str]] = None,
    ) -> int:
        """Merge selected sections from *source_envs* into *target*.

        Copies (does not move) data so source environments remain intact.

        Returns:
            Total number of sections copied.
        """
        total = 0
        for src in source_envs:
            total += target.merge_from(src, headings=headings)
        if total:
            logger.info(
                "Consolidated %d sections from %d sources into %s",
                total, len(source_envs), target.filepath,
            )
        return total

    # ------------------------------------------------------------------
    # Disk management
    # ------------------------------------------------------------------

    def get_disk_usage(self) -> float:
        """Return total size in GB across all workspace files."""
        total_bytes = 0
        for dirpath, _dirnames, filenames in os.walk(self.root_dir):
            for fn in filenames:
                try:
                    total_bytes += os.path.getsize(os.path.join(dirpath, fn))
                except OSError:
                    pass
        return total_bytes / (1024 ** 3)

    def is_over_budget(self) -> bool:
        return self.get_disk_usage() > self.disk_budget_gb

    def cleanup_stale(self, max_age_hours: float = 24) -> int:
        """Remove environment ledger files not modified within *max_age_hours*.

        Returns the number of files removed.
        """
        cutoff = time.time() - max_age_hours * 3600
        removed = 0

        for dirpath, _dirnames, filenames in os.walk(self.root_dir):
            for fn in filenames:
                if not fn.endswith(".md"):
                    continue
                fpath = os.path.join(dirpath, fn)
                # Never remove the active ledger
                if os.path.basename(fpath) == "active_ledger.md" and os.path.dirname(fpath) == self.root_dir:
                    continue
                try:
                    mtime = os.path.getmtime(fpath)
                    if mtime < cutoff:
                        os.remove(fpath)
                        removed += 1
                        # Remove empty parent dirs
                        parent = os.path.dirname(fpath)
                        if parent != self.root_dir and not os.listdir(parent):
                            os.rmdir(parent)
                except OSError:
                    pass

        # Evict stale entries from the cache
        if removed:
            with self._lock:
                stale_keys = [
                    k for k, ledger in self._envs.items()
                    if not os.path.exists(ledger.filepath)
                ]
                for k in stale_keys:
                    del self._envs[k]

            logger.info("Cleaned up %d stale ledger files", removed)
        return removed

    def list_environments(self) -> List[Dict]:
        """List all active environments with sizes."""
        envs = []
        for dirpath, _dirnames, filenames in os.walk(self.root_dir):
            for fn in filenames:
                if not fn.endswith(".md"):
                    continue
                fpath = os.path.join(dirpath, fn)
                rel = os.path.relpath(fpath, self.root_dir)
                try:
                    size = os.path.getsize(fpath)
                    mtime = os.path.getmtime(fpath)
                except OSError:
                    size = 0
                    mtime = 0
                envs.append({
                    "path": rel,
                    "size_bytes": size,
                    "modified": mtime,
                })
        return envs
