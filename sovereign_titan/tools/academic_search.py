"""AcademicSearchTool — search scholarly databases for papers and preprints.

Queries multiple free academic APIs (Semantic Scholar, arXiv, PubMed,
DOAJ, Hacker News, PLOS) based on detected topic domains, and returns
formatted results with source attribution.
"""
from __future__ import annotations

import logging
from typing import Dict, List

from sovereign_titan.tools.base import BaseTool, ToolResult

logger = logging.getLogger("AcademicSearchTool")


class AcademicSearchTool(BaseTool):
    """Search academic databases for scholarly papers, preprints, and expert analysis."""

    name = "academic_search"
    description = (
        "Search academic databases (Semantic Scholar, arXiv, PubMed, DOAJ, "
        "Hacker News, PLOS) for scholarly papers, preprints, and expert analysis. "
        "Use for research tasks, fact-checking, finding citations."
    )
    parameters = {
        "query": {
            "type": "string",
            "description": "The search query for academic sources",
            "required": True,
        },
        "max_results": {
            "type": "integer",
            "description": "Maximum results per source (default 3)",
            "required": False,
        },
        "domain": {
            "type": "string",
            "description": "Optional domain hint (e.g. 'ai', 'medical', 'economics')",
            "required": False,
        },
    }

    def execute(self, query: str, max_results: int = 3,
                domain: str = "") -> ToolResult:
        try:
            from sovereign_titan.settings import TITAN_ACADEMIC_SOURCES_ENABLED
            if not TITAN_ACADEMIC_SOURCES_ENABLED:
                return ToolResult(
                    False, None,
                    "Academic sources are disabled. Set TITAN_ACADEMIC_SOURCES_ENABLED=true.",
                )
        except ImportError:
            pass

        try:
            from sovereign_titan.sources.overrides import should_skip_academic_sources
            if should_skip_academic_sources(query):
                return ToolResult(
                    True,
                    "Skipped academic search — query appears to be a playback request.",
                    metadata={"query": query, "skipped": True},
                )
        except ImportError:
            pass

        # Detect topic domains
        domains: List[str] = []
        if domain:
            domains = [d.strip() for d in domain.split(",") if d.strip()]

        if not domains:
            try:
                from sovereign_titan.sources.topic_detector import detect_domains
                domains = detect_domains(query)
            except ImportError:
                domains = ["general"]

        # Get ranked sources for these domains
        try:
            from sovereign_titan.sources.registry import get_sources_for_topic
            from sovereign_titan.sources.clients import API_CLIENTS
        except ImportError:
            return ToolResult(
                False, None,
                "Academic source modules not available.",
            )

        sources = get_sources_for_topic(domains)
        # Only use sources with API clients, take top 4
        api_sources = [s for s in sources if s.name in API_CLIENTS][:4]

        if not api_sources:
            # Fallback to first 4 available
            from sovereign_titan.sources.registry import ACADEMIC_SOURCES
            for name in list(API_CLIENTS.keys())[:4]:
                src = ACADEMIC_SOURCES.get(name)
                if src:
                    api_sources.append(src)

        all_results: List[Dict] = []
        sources_queried: List[str] = []

        for src in api_sources:
            client_fn = API_CLIENTS.get(src.name)
            if not client_fn:
                continue
            try:
                kwargs = {"query": query, "limit": max_results}
                # Pass NCBI API key to PubMed if available
                if src.name == "pubmed":
                    try:
                        from sovereign_titan.settings import TITAN_NCBI_API_KEY
                        if TITAN_NCBI_API_KEY:
                            kwargs["api_key"] = TITAN_NCBI_API_KEY
                    except ImportError:
                        pass
                hits = client_fn(**kwargs)
                all_results.extend(hits)
                sources_queried.append(src.display_name)
                logger.info(
                    "Academic search: %s returned %d results for '%s'",
                    src.display_name, len(hits), query[:60],
                )
            except Exception as exc:
                logger.debug("Academic client %s failed: %s", src.name, exc)

        if not all_results:
            return ToolResult(
                True,
                f"No academic results found for '{query}' "
                f"(searched: {', '.join(sources_queried) or 'none'}).",
                metadata={"query": query, "sources": sources_queried, "count": 0},
            )

        # Format results
        lines: List[str] = []
        for i, r in enumerate(all_results, 1):
            year_str = f" ({r['year']})" if r.get("year") else ""
            cite_str = ""
            if r.get("citations"):
                cite_str = f" [cited: {r['citations']}]"
            lines.append(
                f"{i}. [{r.get('source', 'Academic')}]{year_str}{cite_str} "
                f"{r.get('title', 'Untitled')}\n"
                f"   {r.get('url', '')}\n"
                f"   {r.get('snippet', '')}"
            )

        summary = "\n".join(lines)
        return ToolResult(
            True, summary,
            metadata={
                "query": query,
                "domains": domains,
                "sources": sources_queried,
                "count": len(all_results),
                "results": all_results,
            },
        )
