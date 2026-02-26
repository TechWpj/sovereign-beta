"""ConversationSession — multi-turn memory pipeline for the ReAct agent.

Combines three retrieval strategies:
  1. Sliding window of the last N turns (recency)
  2. Semantic retrieval of the K most relevant prior turns (relevance)
  3. Entity reference tracking for pronoun resolution

The result is a single ``CONVERSATION HISTORY:`` block that gets prepended
to the system prompt, giving the agent awareness of prior conversation context.
"""
from __future__ import annotations

import logging
import re
import time
from collections import OrderedDict
from typing import Any, Deque, Dict, List, Optional, Tuple

logger = logging.getLogger("ConversationSession")

# Defaults
_DEFAULT_WINDOW_SIZE = 6       # Keep last 6 turns in the sliding window
_DEFAULT_RELEVANCE_K = 3       # Retrieve 3 semantically relevant prior turns
_DEFAULT_RELEVANCE_MIN = 0.45  # Minimum similarity score to include
_MAX_CONTEXT_CHARS = 2000      # Hard cap on the generated context block


class ConversationSession:
    """Multi-turn memory that merges recency + relevance + entity tracking.

    Args:
        conversation_memory: The existing ``ConversationMemory`` instance.
        vector_store: The ``VectorMemoryStore`` for semantic search.
        window_size: Number of recent turns to keep in the sliding window.
        relevance_k: Number of semantically similar prior turns to retrieve.
    """

    def __init__(
        self,
        conversation_memory=None,
        vector_store=None,
        window_size: int = _DEFAULT_WINDOW_SIZE,
        relevance_k: int = _DEFAULT_RELEVANCE_K,
    ):
        self._conv_memory = conversation_memory
        self._vector_store = vector_store
        self._window_size = window_size
        self._relevance_k = relevance_k

        # Entity tracking: maps entity names to their last description/context.
        # Used for pronoun resolution ("open that" → what is "that"?)
        self._entities: OrderedDict[str, str] = OrderedDict()
        self._MAX_ENTITIES = 20

        # Local turn buffer (lightweight, doesn't require conv_memory)
        self._turns: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def record_turn(self, role: str, content: str,
                    metadata: Optional[Dict] = None) -> None:
        """Record a conversation turn and update entity tracking."""
        turn = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "metadata": metadata or {},
        }
        self._turns.append(turn)

        # Extract entities from user and assistant messages
        self._extract_entities(content)

        # Also push to conversation_memory if available
        if self._conv_memory:
            try:
                self._conv_memory.add_turn(role, content, metadata)
            except Exception as exc:
                logger.debug("Failed to push turn to ConversationMemory: %s", exc)

    def get_augmented_context(self, query: str) -> str:
        """Build a merged context string from recency + relevance + entities.

        Returns a formatted ``CONVERSATION HISTORY:`` block, or empty string
        if there's nothing relevant.
        """
        parts: List[str] = []

        # 1. Recent turns (sliding window)
        recent = self._get_recent_turns()
        if recent:
            recent_lines = []
            for t in recent:
                role_label = "User" if t["role"] == "user" else "Assistant"
                content_snippet = t["content"][:200]
                recent_lines.append(f"  {role_label}: {content_snippet}")
            parts.append("Recent conversation:\n" + "\n".join(recent_lines))

        # 2. Semantically relevant prior turns
        relevant = self._get_relevant_turns(query)
        if relevant:
            rel_lines = []
            for text, score in relevant:
                rel_lines.append(f"  [{score:.2f}] {text[:200]}")
            parts.append("Relevant prior context:\n" + "\n".join(rel_lines))

        # 3. Entity context for pronoun resolution
        entity_ctx = self._get_entity_context(query)
        if entity_ctx:
            parts.append(f"Referenced entities: {entity_ctx}")

        if not parts:
            return ""

        context = "CONVERSATION HISTORY:\n" + "\n\n".join(parts)

        # Hard cap
        if len(context) > _MAX_CONTEXT_CHARS:
            context = context[:_MAX_CONTEXT_CHARS - 3] + "..."

        return context

    def get_entity(self, name: str) -> Optional[str]:
        """Look up a tracked entity by name."""
        return self._entities.get(name.lower())

    def clear(self) -> None:
        """Reset session state."""
        self._turns.clear()
        self._entities.clear()

    # ------------------------------------------------------------------
    # Internal: sliding window
    # ------------------------------------------------------------------

    def _get_recent_turns(self) -> List[Dict[str, Any]]:
        """Return the last N turns from the local buffer."""
        return self._turns[-self._window_size:]

    # ------------------------------------------------------------------
    # Internal: semantic retrieval
    # ------------------------------------------------------------------

    def _get_relevant_turns(self, query: str) -> List[Tuple[str, float]]:
        """Search vector store for relevant prior conversation turns."""
        if not self._vector_store:
            return []

        try:
            results = self._vector_store.search(
                query=query,
                n_results=self._relevance_k,
                collection="conversations",
            )
        except Exception as exc:
            logger.debug("Vector search failed: %s", exc)
            return []

        relevant = []
        for r in results:
            score = r.get("score", 0)
            if score >= _DEFAULT_RELEVANCE_MIN:
                relevant.append((r.get("text", ""), score))

        return relevant

    # ------------------------------------------------------------------
    # Internal: entity tracking
    # ------------------------------------------------------------------

    # Simple noun-phrase patterns for entity extraction
    _ENTITY_RE = re.compile(
        r'\b(?:the|my|a|an)\s+(\w[\w\s]{1,30}?)(?:\.|,|\?|!|$)',
        re.IGNORECASE,
    )
    # Proper nouns (capitalized words not at sentence start)
    _PROPER_NOUN_RE = re.compile(
        r'(?<!^)(?<!\. )([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
    )

    def _extract_entities(self, text: str) -> None:
        """Extract and track named entities from text."""
        # Extract noun phrases
        for match in self._ENTITY_RE.finditer(text):
            entity = match.group(1).strip().lower()
            if len(entity) > 2 and entity not in ("user", "system", "assistant"):
                self._entities[entity] = text[:100]
                self._entities.move_to_end(entity)

        # Extract proper nouns
        for match in self._PROPER_NOUN_RE.finditer(text):
            entity = match.group(1).strip().lower()
            if len(entity) > 1:
                self._entities[entity] = text[:100]
                self._entities.move_to_end(entity)

        # Evict oldest entities if over capacity
        while len(self._entities) > self._MAX_ENTITIES:
            self._entities.popitem(last=False)

    def _get_entity_context(self, query: str) -> str:
        """Check if query references entities via pronouns or short refs."""
        # Common pronouns that might reference entities
        pronouns = {"it", "that", "this", "them", "those", "the thing",
                    "the one", "there", "here"}

        query_lower = query.lower()
        has_pronoun = any(p in query_lower for p in pronouns)

        if not has_pronoun or not self._entities:
            return ""

        # Return the most recently tracked entities as context
        recent_entities = list(self._entities.items())[-3:]
        parts = []
        for name, ctx in recent_entities:
            parts.append(f"'{name}' (from: {ctx[:60]})")

        return "; ".join(parts)
