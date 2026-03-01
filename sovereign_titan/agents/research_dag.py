"""Map-Reduce Research DAG — parallel research with deterministic flow control.

Architecture (from the Gemini "Deterministic Governor" conversation):

    USER QUERY
        ↓
    [1] DECOMPOSE (LLM): Break into independent search queries
        ↓
    [2] MAP (deterministic): Parallel web_search for each query — no LLM
        ↓
    [3] DISTILL (coding model): Compress each result to key facts
        ↓
    [4] REDUCE (LLM): Synthesize all distilled results into final answer

Steps 2 and 3 are fully deterministic — Python fires the searches and routes
results through the distiller.  The LLM is only called at step 1 (decompose)
and step 4 (synthesize).

Risk Fix (Phase 4 — Over-Decomposition):
    - Decompose prompt caps queries at MAX_QUERIES (5)
    - Python forcefully truncates the list: queries[:MAX_QUERIES]
    - Each web_search/web_fetch has a strict FETCH_TIMEOUT (15 s)
      so a hanging website never stalls the asyncio.gather pool
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Optional

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.agents.distiller import ObservationDistiller

logger = logging.getLogger("ResearchDAG")

# Risk Fix: hard caps
MAX_QUERIES = 5
FETCH_TIMEOUT = 15  # seconds per web_search call


class MapReduceResearchDAG:
    """Parallel Map-Reduce research pipeline with deterministic flow control.

    Args:
        model_nexus: LLM backend for decompose + synthesize steps.
        tool_registry: Tool registry (must have ``web_search``).
        distiller: ObservationDistiller for compressing raw search results.
    """

    def __init__(
        self,
        model_nexus: ModelNexus,
        tool_registry: ToolRegistry,
        distiller: Optional[ObservationDistiller] = None,
    ):
        self.model = model_nexus
        self.tools = tool_registry
        self.distiller = distiller
        # Optional subsystems wired via entry.py
        self._context_ledger = None
        self._workspace = None
        self._knowledge_graph = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run_streaming(
        self,
        task: str,
        system_prompt_override: Optional[str] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """Execute the full DECOMPOSE → MAP → DISTILL → REDUCE pipeline.

        Yields typed dicts for each event:
            {"type": "phase_start", "phase": str, "detail": str}
            {"type": "query", "index": int, "query": str}
            {"type": "search_result", "index": int, "chars": int}
            {"type": "distilled", "index": int, "chars": int}
            {"type": "synthesis_start"}
            {"type": "answer", "content": str}
        """
        # --- Step 1: DECOMPOSE (LLM) ---
        yield {"type": "phase_start", "phase": "decompose",
               "detail": "Breaking task into search queries"}

        queries = self._decompose(task)
        if not queries:
            yield {"type": "answer",
                   "content": "Could not decompose the task into search queries."}
            return

        for i, q in enumerate(queries):
            yield {"type": "query", "index": i, "query": q}

        # --- Step 2: MAP (deterministic parallel search) ---
        yield {"type": "phase_start", "phase": "map",
               "detail": f"Searching {len(queries)} queries in parallel"}

        raw_results = self._map_search(queries)

        for i, text in enumerate(raw_results):
            yield {"type": "search_result", "index": i,
                   "chars": len(text) if text else 0}

        # --- Step 3: DISTILL (coding model, no LLM flow control) ---
        yield {"type": "phase_start", "phase": "distill",
               "detail": "Compressing search results"}

        distilled = self._distill_all(raw_results, queries, task)

        for i, text in enumerate(distilled):
            yield {"type": "distilled", "index": i,
                   "chars": len(text) if text else 0}

        # Drop empty/null results
        facts = [d for d in distilled if d]
        if not facts:
            yield {"type": "answer",
                   "content": "Research completed but no relevant data was found."}
            return

        # --- Step 4: REDUCE (LLM synthesis) ---
        yield {"type": "synthesis_start"}

        answer = self._reduce(task, facts)

        # Persist research findings to ledger and knowledge graph
        self._persist_findings(task, facts, answer)

        yield {"type": "answer", "content": answer}

    # ------------------------------------------------------------------
    # Step 1: Decompose
    # ------------------------------------------------------------------

    def _decompose(self, task: str) -> List[str]:
        """Use the LLM to break the task into independent search queries.

        Risk Fix: The prompt hard-caps at MAX_QUERIES, and Python truncates
        the list to MAX_QUERIES entries regardless of LLM output.
        """
        prompt = (
            f"You are a research planner. Given the user's task, decompose it "
            f"into a MAXIMUM of {MAX_QUERIES} independent web search queries.\n\n"
            f"Task: {task}\n\n"
            f"Return ONLY a JSON array of strings (search queries). "
            f"Example: [\"query one\", \"query two\"]\n"
            f"You must decompose this into a MAXIMUM of {MAX_QUERIES} queries.\n"
            f"Return ONLY the JSON array, no other text."
        )

        response = self.model.generate(
            prompt=prompt,
            system="You decompose research tasks into search queries. "
                   "Return only valid JSON arrays of strings.",
            temperature=0.3,
            max_tokens=512,
        )

        return self._parse_queries(response)

    def _parse_queries(self, response: str) -> List[str]:
        """Parse the LLM's decomposition into a list of query strings."""
        # Strip markdown code fences
        cleaned = re.sub(r"```(?:json)?\s*", "", response)
        cleaned = cleaned.strip().rstrip("`")
        # Strip <think>...</think>
        cleaned = re.sub(r'<think>.*?</think>\s*', '', cleaned, flags=re.DOTALL)

        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(cleaned[start:end + 1])
                if isinstance(parsed, list):
                    queries = [str(q).strip() for q in parsed if isinstance(q, str) and q.strip()]
                    # Risk Fix: forcefully cap fan-out
                    return queries[:MAX_QUERIES]
            except json.JSONDecodeError:
                pass

        logger.warning("Could not parse decomposition, falling back to raw task")
        return [response.strip()[:200]] if response.strip() else []

    # ------------------------------------------------------------------
    # Step 2: Map (deterministic parallel search)
    # ------------------------------------------------------------------

    def _map_search(self, queries: List[str]) -> List[Optional[str]]:
        """Execute web_search for each query in parallel.

        Risk Fix: Each search has a strict FETCH_TIMEOUT so a hanging
        website never stalls the asyncio.gather pool.
        """
        # Try async execution, fall back to synchronous if no loop
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # We're inside an async context — run synchronously
                return self._map_search_sync(queries)
            return loop.run_until_complete(self._map_search_async(queries))
        except RuntimeError:
            return self._map_search_sync(queries)

    async def _map_search_async(self, queries: List[str]) -> List[Optional[str]]:
        """Async parallel search with timeout per query."""
        async def _search_one(query: str) -> Optional[str]:
            try:
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda: self.tools.execute("web_search", query=query),
                    ),
                    timeout=FETCH_TIMEOUT,
                )
                parts: List[str] = []
                if result.success and result.output:
                    parts.append(str(result.output))

                # Blend academic results
                academic_text = self._get_academic_results(query)
                if academic_text:
                    parts.append(academic_text)

                return "\n\n".join(parts) if parts else None
            except asyncio.TimeoutError:
                logger.warning("Search timed out after %ds: %s", FETCH_TIMEOUT, query[:60])
            except Exception as exc:
                logger.warning("Search failed for '%s': %s", query[:60], exc)
            return None

        return await asyncio.gather(*[_search_one(q) for q in queries])

    def _map_search_sync(self, queries: List[str]) -> List[Optional[str]]:
        """Synchronous fallback for map search."""
        results: List[Optional[str]] = []
        for query in queries:
            try:
                result = self.tools.execute("web_search", query=query)
                parts: List[str] = []
                if result.success and result.output:
                    parts.append(str(result.output))

                # Blend academic results if available
                academic_text = self._get_academic_results(query)
                if academic_text:
                    parts.append(academic_text)

                results.append("\n\n".join(parts) if parts else None)
            except Exception as exc:
                logger.warning("Search failed for '%s': %s", query[:60], exc)
                results.append(None)
        return results

    # ------------------------------------------------------------------
    # Academic search blending
    # ------------------------------------------------------------------

    def _get_academic_results(self, query: str) -> Optional[str]:
        """Query academic_search tool and return text, or None."""
        try:
            from sovereign_titan.sources.overrides import should_skip_academic_sources
            if should_skip_academic_sources(query):
                return None
        except ImportError:
            return None

        academic_tool = self.tools.get("academic_search")
        if not academic_tool:
            return None

        try:
            result = self.tools.execute(
                "academic_search", query=query, max_results=2,
            )
            if result.success and result.output:
                return f"[ACADEMIC SOURCES]\n{result.output}"
        except Exception as exc:
            logger.debug("Academic search failed for '%s': %s", query[:60], exc)
        return None

    # ------------------------------------------------------------------
    # Step 3: Distill (coding model, deterministic)
    # ------------------------------------------------------------------

    def _distill_all(
        self,
        raw_results: List[Optional[str]],
        queries: List[str],
        task: str,
    ) -> List[Optional[str]]:
        """Distill each raw search result into key facts.

        Uses the ObservationDistiller if available.  Falls back to
        simple truncation otherwise.
        """
        distilled: List[Optional[str]] = []
        for i, raw in enumerate(raw_results):
            if not raw:
                distilled.append(None)
                continue

            if self.distiller:
                compressed = self.distiller.distill(
                    raw,
                    tool_name="web_search",
                    task=f"{task} — sub-query: {queries[i]}",
                )
                # If distiller returns None (no relevant data / null-state),
                # drop this chunk entirely.
                distilled.append(compressed)
            else:
                # Simple truncation fallback
                distilled.append(raw[:3000])

        return distilled

    # ------------------------------------------------------------------
    # Step 4: Reduce (LLM synthesis)
    # ------------------------------------------------------------------

    def _reduce(self, task: str, facts: List[str]) -> str:
        """Synthesize all distilled facts into a final answer."""
        numbered = "\n\n".join(
            f"[Source {i + 1}]:\n{fact}" for i, fact in enumerate(facts)
        )

        prompt = (
            f"You conducted parallel research on the following task:\n\n"
            f"Task: {task}\n\n"
            f"Here are the distilled findings from {len(facts)} sources:\n\n"
            f"{numbered}\n\n"
            f"Synthesize these findings into a comprehensive, well-structured "
            f"answer. Include specific data, evidence, and conclusions. "
            f"If sources conflict, note the discrepancy."
        )

        return self.model.generate(
            prompt=prompt,
            system=(
                "You are an expert research analyst. Synthesize findings "
                "into a clear, thorough, and well-structured response."
            ),
            temperature=0.4,
            max_tokens=2048,
        )

    # ------------------------------------------------------------------
    # Persistence — write findings to Ledger + KnowledgeGraph
    # ------------------------------------------------------------------

    def _persist_findings(
        self, task: str, facts: List[str], answer: str,
    ) -> None:
        """Save research findings to context ledger and knowledge graph.

        This bridges the gap between the ephemeral MapReduceResearchDAG
        output and the persistent memory subsystems.
        """
        # Write distilled facts to context ledger
        ledger = self._context_ledger
        if ledger:
            try:
                # Save a summary of each distilled source
                for i, fact in enumerate(facts[:5]):
                    ledger.append_filtered_data(
                        f"ResearchDAG — Source {i + 1}",
                        fact[:3000],
                    )
                # Save the synthesized answer
                ledger.append_filtered_data(
                    "ResearchDAG — Synthesis",
                    answer[:6000],
                )
                logger.info(
                    "Persisted %d facts + synthesis to context ledger",
                    min(len(facts), 5),
                )
            except Exception as exc:
                logger.debug("Ledger persistence failed: %s", exc)

        # Extract entities/relations to knowledge graph
        kg = self._knowledge_graph
        if kg and answer:
            try:
                kg.extract_from_text(answer[:4000], self.model)
                logger.info("Extracted KG entities from research answer")
            except Exception as exc:
                logger.debug("KG extraction failed: %s", exc)
