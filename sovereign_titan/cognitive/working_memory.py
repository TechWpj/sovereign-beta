"""Cross-cycle Working Memory Buffer for consciousness loop.

Maintains a small set of high-importance items that persist across
consciousness cycles, providing continuity and context for LLM prompts.
Items are evicted by staleness or low importance when the buffer is full.
"""

import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

from sovereign_titan import settings

logger = logging.getLogger(__name__)


@dataclass
class WorkingMemoryItem:
    """A single item held in working memory."""

    content: str
    source: str
    importance: float
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0

    def __post_init__(self) -> None:
        if len(self.content) > 500:
            self.content = self.content[:500]


class WorkingMemory:
    """Fixed-size buffer of high-importance items that persist across cycles."""

    def __init__(
        self,
        max_size: int = None,
        stale_seconds: int = None,
    ) -> None:
        self.max_size = (
            max_size if max_size is not None else settings.TITAN_WORKING_MEMORY_SIZE
        )
        self.stale_seconds = (
            stale_seconds
            if stale_seconds is not None
            else settings.TITAN_WORKING_MEMORY_STALE_SECONDS
        )
        self._items: List[WorkingMemoryItem] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add(
        self,
        content: str,
        source: str,
        importance: float = 0.5,
    ) -> Optional[WorkingMemoryItem]:
        """Add an item to working memory.

        Returns the new item, or ``None`` if the content was a duplicate
        of an existing item (in which case the existing item is updated).
        """
        content = content[:500]

        # Dedup: check Jaccard word similarity against existing items.
        for item in self._items:
            if self._jaccard_similarity(content, item.content) > 0.85:
                item.importance = max(item.importance, importance)
                item.last_accessed = time.time()
                logger.debug(
                    "Working memory dedup — updated existing item %s", item.id
                )
                return None

        # Evict stale items first.
        evicted = self._evict_stale()
        if evicted:
            logger.debug("Evicted %d stale working-memory items", evicted)

        # If still full, evict the lowest-importance item (oldest on tie).
        if len(self._items) >= self.max_size:
            victim = min(self._items, key=lambda i: (i.importance, -i.created_at))
            self._items.remove(victim)
            logger.debug(
                "Evicted working-memory item %s (importance=%.2f)",
                victim.id,
                victim.importance,
            )

        new_item = WorkingMemoryItem(
            content=content,
            source=source,
            importance=importance,
        )
        self._items.append(new_item)
        return new_item

    def get_prompt_block(self) -> str:
        """Return a formatted block suitable for injection into LLM prompts.

        Each item's ``last_accessed`` and ``access_count`` are updated.
        """
        if not self._items:
            return ""

        lines: List[str] = ["WORKING MEMORY:"]
        now = time.time()
        for item in self._items:
            item.last_accessed = now
            item.access_count += 1
            lines.append(f"  [{item.source}] {item.content}")
        return "\n".join(lines)

    def get_items(self) -> List[WorkingMemoryItem]:
        """Return a shallow copy of the current items list."""
        return list(self._items)

    def clear(self) -> None:
        """Remove all items from working memory."""
        self._items.clear()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _jaccard_similarity(a: str, b: str) -> float:
        """Compute Jaccard similarity between two strings by word sets."""
        set_a = set(a.split())
        set_b = set(b.split())
        union = set_a | set_b
        if not union:
            return 0.0
        return len(set_a & set_b) / len(union)

    def _evict_stale(self) -> int:
        """Remove items older than ``stale_seconds``. Return count removed."""
        cutoff = time.time() - self.stale_seconds
        before = len(self._items)
        self._items = [i for i in self._items if i.created_at > cutoff]
        return before - len(self._items)
