from __future__ import annotations

import logging
import random
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional

from sovereign_titan.memory.vector_store import VectorMemoryStore


class ConversationMemory:
    """
    Manages conversation history with automatic summarization and RAG integration.
    """

    def __init__(self, vector_store: VectorMemoryStore,
                 max_history: int = 50,
                 summarize_threshold: int = 20):
        self.vector_store = vector_store
        self.max_history = max_history
        self.summarize_threshold = summarize_threshold
        self.logger = logging.getLogger("ConversationMemory")

        # In-memory recent history
        self.history: Deque[Dict[str, Any]] = deque(maxlen=max_history)

        # Conversation ID
        self.conversation_id = f"conv_{int(time.time())}_{random.randint(1000, 9999)}"

    def add_turn(self, role: str, content: str, metadata: Optional[Dict] = None):
        """Add a conversation turn."""
        turn = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "metadata": metadata or {}
        }

        self.history.append(turn)

        # Store in vector memory
        self.vector_store.add(
            text=f"{role}: {content}",
            metadata={
                "role": role,
                "conversation_id": self.conversation_id,
                "type": "conversation_turn",
                **(metadata or {})
            },
            collection="conversations"
        )

        # Check if we need to summarize
        if len(self.history) >= self.summarize_threshold:
            self._maybe_summarize()

    def get_recent(self, n: int = 10) -> List[Dict[str, Any]]:
        """Get recent conversation turns."""
        return list(self.history)[-n:]

    def get_context_for_query(self, query: str, n_recent: int = 5,
                             n_relevant: int = 3) -> str:
        """
        Build context for a query by combining recent history with relevant past conversations.
        """
        parts = []

        # Recent history
        recent = self.get_recent(n_recent)
        if recent:
            parts.append("Recent conversation:")
            for turn in recent:
                parts.append(f"  {turn['role']}: {turn['content'][:200]}")

        # Search for relevant past context
        relevant = self.vector_store.search(
            query=query,
            n_results=n_relevant,
            collection="conversations",
            filter_metadata={"conversation_id": {"$ne": self.conversation_id}}  # Exclude current
        )

        if relevant:
            parts.append("\nRelevant past context:")
            for r in relevant:
                if r['score'] > 0.5:  # Only include if reasonably similar
                    parts.append(f"  [{r['score']:.2f}] {r['text'][:200]}")

        return "\n".join(parts)

    def _maybe_summarize(self):
        """Summarize old conversation turns if threshold reached."""
        # This would typically use the LLM to summarize
        # For now, just log that summarization would happen
        self.logger.debug("Conversation summarization triggered (not implemented)")

    def search_history(self, query: str, n_results: int = 5) -> List[Dict]:
        """Search conversation history."""
        return self.vector_store.search(
            query=query,
            n_results=n_results,
            collection="conversations"
        )

    def clear(self):
        """Clear current conversation history."""
        self.history.clear()
        self.conversation_id = f"conv_{int(time.time())}_{random.randint(1000, 9999)}"
