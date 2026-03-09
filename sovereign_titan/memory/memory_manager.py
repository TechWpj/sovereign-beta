"""Tri-Graph Context Paging Manager.

Emulates infinite context within an 8,192 token limit by:
  1. Monitoring context token length each iteration
  2. When context exceeds ~7,300 tokens, evicting the oldest 50% of messages
  3. Compressing evicted messages via a System 2 episodic compression prompt
  4. Storing the summary in the conversation graph (KnowledgeGraph)
  5. Injecting a synthetic system note so the agent knows what was evicted

The Tri-Graph architecture uses three graph domains:
  - ``world_graph`` — general knowledge (tool outputs, facts about the world)
  - ``user_graph`` — user-specific facts (preferences, history, profile)
  - ``conversation_graph`` — compressed conversation summaries from eviction
"""
from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from sovereign_titan.agents.prompt_compiler import estimate_tokens

if TYPE_CHECKING:
    from sovereign_titan.knowledge.graph import KnowledgeGraph

logger = logging.getLogger("ContextPagingManager")

# Token thresholds
_MAX_CONTEXT_TOKENS = 8192
_EVICTION_THRESHOLD = 7300  # Trigger eviction when context hits this
_EVICTION_RATIO = 0.50      # Evict oldest 50% of messages

# Episodic compression prompt — injected as a system-2 TTC pass
_COMPRESSION_PROMPT = """\
[SYSTEM 2 EPISODIC COMPRESSION ENGINE]
You are compressing evicted conversation turns into structured episodic memory.
Analyze the following conversation segment and produce a JSON summary.

<evicted_segment>
{segment}
</evicted_segment>

Output ONLY valid JSON with this exact schema:
{{
  "temporal_anchor": "<ISO-8601 timestamp of when this segment occurred>",
  "primary_domain": "<single domain tag: general|coding|security|research|system_admin|creative>",
  "search_tags": ["<tag1>", "<tag2>", "...up to 6 tags"],
  "entity_mentions": ["<entity1>", "<entity2>", "...all named entities"],
  "narrative_summary": "<2 paragraph summary: P1=what happened, P2=outcomes and decisions>",
  "mechanical_bullets": [
    "<exact technical detail 1>",
    "<exact technical detail 2>",
    "...up to 8 bullet points with precise values, paths, commands, etc."
  ],
  "unresolved_threads": ["<anything left incomplete or requiring follow-up>"]
}}
"""

# System note template injected into active context after eviction
_EVICTION_NOTE = (
    "[SYSTEM NOTE] Previous {count} messages evicted and compressed. "
    "Stored in Conversation Graph under domain '{domain}'. "
    "Key topics: {tags}. "
    "Use query_conversation_graph to retrieve details if needed."
)


class EpisodicSummary:
    """Parsed result of an episodic compression."""

    __slots__ = (
        "temporal_anchor", "primary_domain", "search_tags",
        "entity_mentions", "narrative_summary", "mechanical_bullets",
        "unresolved_threads", "raw_json",
    )

    def __init__(self, data: Dict[str, Any]):
        self.temporal_anchor: str = data.get("temporal_anchor", "")
        self.primary_domain: str = data.get("primary_domain", "general")
        self.search_tags: List[str] = data.get("search_tags", [])
        self.entity_mentions: List[str] = data.get("entity_mentions", [])
        self.narrative_summary: str = data.get("narrative_summary", "")
        self.mechanical_bullets: List[str] = data.get("mechanical_bullets", [])
        self.unresolved_threads: List[str] = data.get("unresolved_threads", [])
        self.raw_json = data


class ContextPagingManager:
    """Manages context window eviction and episodic compression.

    Integrates with:
      - The ReAct agent's ``messages`` list (List[str])
      - ``KnowledgeGraph`` for storing compressed summaries
      - The LLM backend for generating compression summaries

    Args:
        knowledge_graph: KnowledgeGraph instance for storing evicted summaries.
        max_context_tokens: Maximum context window size in tokens.
        eviction_threshold: Token count that triggers eviction.
        eviction_ratio: Fraction of oldest messages to evict (0.0-1.0).
    """

    def __init__(
        self,
        knowledge_graph: Optional[KnowledgeGraph] = None,
        max_context_tokens: int = _MAX_CONTEXT_TOKENS,
        eviction_threshold: int = _EVICTION_THRESHOLD,
        eviction_ratio: float = _EVICTION_RATIO,
    ):
        self._graph = knowledge_graph
        self._max_context_tokens = max_context_tokens
        self._eviction_threshold = eviction_threshold
        self._eviction_ratio = eviction_ratio

        # Track eviction history for this session
        self._eviction_count = 0
        self._total_messages_evicted = 0
        self._summaries: List[EpisodicSummary] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check_and_evict(
        self,
        messages: List[str],
        model_generate=None,
    ) -> List[str]:
        """Check context size and evict if over threshold.

        Args:
            messages: The current message list (mutated in place and returned).
            model_generate: Callable ``(prompt, system, max_tokens, temperature)``
                            for LLM-based compression. If None, uses a
                            heuristic summary instead.

        Returns:
            The (possibly shortened) message list with a system note prepended
            if eviction occurred.
        """
        total_tokens = self._estimate_tokens(messages)

        if total_tokens <= self._eviction_threshold:
            return messages

        logger.info(
            "Context at %d tokens (threshold %d) — triggering eviction",
            total_tokens, self._eviction_threshold,
        )

        # Determine how many messages to evict (oldest 50%)
        # Always keep messages[0] (the task/context) — evict from index 1
        n_evictable = len(messages) - 1  # exclude first message
        if n_evictable <= 2:
            return messages  # Too few messages to evict

        n_to_evict = max(2, int(n_evictable * self._eviction_ratio))

        # Slice: keep head (messages[0]), evict middle, keep tail
        head = messages[:1]
        evicted = messages[1:1 + n_to_evict]
        tail = messages[1 + n_to_evict:]

        # Compress evicted messages
        segment_text = "\n---\n".join(evicted)
        summary = self._compress_segment(segment_text, model_generate)

        # Store in conversation graph
        domain = summary.primary_domain if summary else "general"
        tags = summary.search_tags if summary else []
        self._store_in_graph(summary, segment_text)

        # Build system note
        note = _EVICTION_NOTE.format(
            count=len(evicted),
            domain=domain,
            tags=", ".join(tags[:5]) if tags else "general",
        )

        # Update stats
        self._eviction_count += 1
        self._total_messages_evicted += len(evicted)
        if summary:
            self._summaries.append(summary)

        logger.info(
            "Evicted %d messages (eviction #%d, %d total evicted). "
            "Domain: %s, Tags: %s",
            len(evicted), self._eviction_count,
            self._total_messages_evicted, domain, tags,
        )

        return head + [note] + tail

    def query_conversation_graph(
        self, query: str, n_results: int = 3,
    ) -> List[Dict[str, Any]]:
        """Search the conversation graph for relevant evicted context.

        Args:
            query: Natural language search query.
            n_results: Maximum results to return.

        Returns:
            List of matching summary dicts with narrative and bullets.
        """
        if not self._graph:
            return []

        # Search by tag overlap
        query_lower = query.lower()
        query_tokens = set(re.findall(r'\w+', query_lower))

        scored = []
        for summary in self._summaries:
            tag_tokens = set()
            for tag in summary.search_tags:
                tag_tokens.update(re.findall(r'\w+', tag.lower()))
            for entity in summary.entity_mentions:
                tag_tokens.update(re.findall(r'\w+', entity.lower()))

            overlap = len(query_tokens & tag_tokens)
            if overlap > 0 or any(t in summary.narrative_summary.lower() for t in query_tokens):
                scored.append((overlap, summary))

        # Sort by relevance (tag overlap count)
        scored.sort(key=lambda x: x[0], reverse=True)

        results = []
        for _, summary in scored[:n_results]:
            results.append({
                "domain": summary.primary_domain,
                "tags": summary.search_tags,
                "narrative": summary.narrative_summary,
                "bullets": summary.mechanical_bullets,
                "unresolved": summary.unresolved_threads,
                "temporal_anchor": summary.temporal_anchor,
            })

        return results

    def get_stats(self) -> Dict[str, Any]:
        """Return eviction statistics for the current session."""
        return {
            "eviction_count": self._eviction_count,
            "total_messages_evicted": self._total_messages_evicted,
            "summaries_stored": len(self._summaries),
            "max_context_tokens": self._max_context_tokens,
            "eviction_threshold": self._eviction_threshold,
        }

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _estimate_tokens(self, messages: List[str]) -> int:
        """Estimate total token count across all messages."""
        return sum(estimate_tokens(m) for m in messages)

    def _compress_segment(
        self, segment: str, model_generate=None,
    ) -> Optional[EpisodicSummary]:
        """Compress an evicted segment into an episodic summary.

        Uses the LLM if available, otherwise falls back to heuristic extraction.
        """
        # Try LLM-based compression
        if model_generate is not None:
            try:
                prompt = _COMPRESSION_PROMPT.format(segment=segment[:6000])
                raw = model_generate(
                    prompt=prompt,
                    system="You are a precise episodic memory compression engine.",
                    max_tokens=800,
                    temperature=0.1,
                )
                # Parse JSON from response
                json_match = re.search(r'\{[\s\S]*\}', raw)
                if json_match:
                    data = json.loads(json_match.group())
                    return EpisodicSummary(data)
            except Exception as exc:
                logger.warning("LLM compression failed, using heuristic: %s", exc)

        # Heuristic fallback
        return self._heuristic_compress(segment)

    def _heuristic_compress(self, segment: str) -> EpisodicSummary:
        """Extract a structured summary without LLM assistance."""
        # Extract tool actions
        actions = re.findall(r'ACTION:\s*(\w+)', segment, re.IGNORECASE)
        # Extract key observations (first 80 chars each)
        obs_matches = re.findall(
            r'OBSERVATION:\s*(.{1,80})', segment, re.IGNORECASE,
        )
        # Extract entities (capitalized multi-word phrases)
        entities = list(set(re.findall(
            r'(?<!\. )([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)', segment,
        )))[:10]

        # Determine domain from content
        domain = "general"
        seg_lower = segment.lower()
        if any(kw in seg_lower for kw in ("code", "function", "class", "import", "def ")):
            domain = "coding"
        elif any(kw in seg_lower for kw in ("security", "threat", "scan", "vulnerability")):
            domain = "security"
        elif any(kw in seg_lower for kw in ("search", "research", "found", "results")):
            domain = "research"

        # Build tags from actions + domain
        tags = list(set(actions[:6]))
        if domain != "general":
            tags.insert(0, domain)

        # Narrative from first and last observation
        narrative_parts = []
        if obs_matches:
            narrative_parts.append(f"Segment contained {len(obs_matches)} observations. ")
            narrative_parts.append(f"First: {obs_matches[0]}")
            if len(obs_matches) > 1:
                narrative_parts.append(f" Last: {obs_matches[-1]}")
        else:
            narrative_parts.append(
                f"Segment of {len(segment)} chars with tools: {', '.join(actions[:5]) or 'none'}."
            )

        bullets = []
        for action in actions[:8]:
            bullets.append(f"Used tool: {action}")
        for obs in obs_matches[:4]:
            bullets.append(f"Observed: {obs}")

        return EpisodicSummary({
            "temporal_anchor": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "primary_domain": domain,
            "search_tags": tags[:6],
            "entity_mentions": entities[:10],
            "narrative_summary": "".join(narrative_parts),
            "mechanical_bullets": bullets[:8],
            "unresolved_threads": [],
        })

    def _store_in_graph(
        self, summary: Optional[EpisodicSummary], raw_segment: str,
    ) -> None:
        """Store a compressed summary in the conversation graph."""
        if not self._graph or not summary:
            return

        try:
            # Create an entity for this eviction event
            entity_name = (
                f"eviction_{self._eviction_count}_{summary.primary_domain}"
            )
            props = {
                "temporal_anchor": summary.temporal_anchor,
                "domain": summary.primary_domain,
                "search_tags": summary.search_tags,
                "entity_mentions": summary.entity_mentions,
                "narrative_summary": summary.narrative_summary,
                "mechanical_bullets": summary.mechanical_bullets,
                "unresolved_threads": summary.unresolved_threads,
                "eviction_number": self._eviction_count,
                "segment_length": len(raw_segment),
            }

            self._graph.add_entity(
                name=entity_name,
                entity_type="conversation_summary",
                properties=props,
                domain="conversation",
            )

            # Also create entities for mentioned entities if not already present
            for mention in summary.entity_mentions[:5]:
                try:
                    self._graph.add_entity(
                        name=mention,
                        entity_type="mentioned_entity",
                        properties={
                            "source": entity_name,
                            "domain": summary.primary_domain,
                        },
                        domain="conversation",
                    )
                    # Link the mention to the summary
                    self._graph.add_relation(
                        source_name=entity_name,
                        relation_type="mentions",
                        target_name=mention,
                    )
                except Exception:
                    pass  # Dedup may reject — that's fine

        except Exception as exc:
            logger.warning("Failed to store eviction in graph: %s", exc)
