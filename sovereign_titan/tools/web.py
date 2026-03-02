from __future__ import annotations

import logging
import re
from typing import Dict, Any, List, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult

# Optional imports with graceful degradation
try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    BeautifulSoup = None

try:
    from ddgs import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    try:
        from duckduckgo_search import DDGS
        DDGS_AVAILABLE = True
    except ImportError:
        DDGS_AVAILABLE = False
        DDGS = None


class WebSearchTool(BaseTool):
    """Search the web using Google Custom Search (with DuckDuckGo fallback)."""

    name = "web_search"
    description = "Search the web for information. Returns relevant search results with titles, URLs, and snippets."
    parameters = {
        "query": {"type": "string", "description": "The search query", "required": True},
        "max_results": {"type": "integer", "description": "Maximum number of results (default 5)", "required": False}
    }

    # Flag set by deep analysis pipeline before research phases
    _research_context: bool = False

    # Patterns that indicate a prompt/instruction was sent instead of a search query
    _PROMPT_PREFIX_RE = re.compile(
        r'^(?:You are (?:conducting|a)|Phase \d|Original task:|'
        r'Search for|Gather |Investigate |Find |Research )',
        re.IGNORECASE,
    )

    @staticmethod
    def _extract_search_query(raw: str) -> str:
        """Extract a focused search query from a prompt-like string.

        When the model sends the entire phase prompt as a search query,
        try to extract just the topic/task from it.
        """
        import re as _re

        # Look for "Original task: ..." pattern
        m = _re.search(r'Original task:\s*(.+?)(?:\n|Phase:|Objective:)', raw, _re.IGNORECASE)
        if m:
            task = m.group(1).strip()
            # Strip "generate/write/create a ... document on" prefixes
            task = _re.sub(
                r'^(?:generate|write|create|draft)\s+a\s+\d+\s+\w+\s+'
                r'(?:research\s+)?(?:document|report|paper|essay)\s+(?:on|about)\s+',
                '', task, flags=_re.IGNORECASE,
            )
            if task and len(task) > 10:
                return task[:200]

        # Look for "about: ..." or "Objective: ... of: ..." pattern
        m = _re.search(r'(?:about|on|for|of|Objective):\s*(.+?)(?:\n|$)', raw, _re.IGNORECASE)
        if m:
            topic = m.group(1).strip()
            topic = _re.sub(
                r'^(?:generate|write|create|draft)\s+a\s+\d+\s+\w+\s+'
                r'(?:research\s+)?(?:document|report|paper|essay)\s+(?:on|about)\s+',
                '', topic, flags=_re.IGNORECASE,
            )
            if topic and len(topic) > 10:
                return topic[:200]

        # Fallback: take first sentence-like chunk, skip instruction words
        lines = raw.split('\n')
        for line in lines:
            line = line.strip()
            if line and not _re.match(
                r'^(?:You are|Phase |Objective:|Use the|Gather |When done)',
                line, _re.IGNORECASE,
            ):
                return line[:200]

        return raw[:150]

    def execute(self, query: str, max_results: int = 5) -> ToolResult:
        _log = logging.getLogger("WebSearchTool")

        # Sanitize: detect prompt-like queries and extract focused search terms
        if len(query) > 150 and self._PROMPT_PREFIX_RE.match(query):
            original_len = len(query)
            query = self._extract_search_query(query)
            _log.info(
                "Extracted search query from %d-char prompt: '%s'",
                original_len, query[:80],
            )
        elif len(query) > 300:
            _log.warning(
                "Search query truncated from %d to 300 chars", len(query),
            )
            query = query[:300]

        # Route: Google for targeted/site-specific searches (YouTube, known
        # domains), DDG for general research.  Google CSE is limited to 100
        # queries/day across 50 curated domains — save it for queries where
        # domain-specific results matter most.
        if self._should_use_google(query):
            formatted = self._search_google(query, max_results)
            if formatted is None:
                formatted = self._search_ddg(query, max_results)
        else:
            formatted = self._search_ddg(query, max_results)
            if formatted is None:
                formatted = self._search_google(query, max_results)

        if formatted is None:
            # Last resort: httpx scraping
            if HTTPX_AVAILABLE:
                return self._fallback_search(query, max_results)
            return ToolResult(False, None, "No search backend available. Install: pip install ddgs")

        if not formatted:
            return ToolResult(
                False, None,
                f"No search results found for '{query}'. "
                "The search backend may be rate-limited or unavailable. "
                "Try answering from your own knowledge instead.",
            )

        # Academic blending: in research context, append academic results
        # unless user specified a site: restriction
        if self._research_context and "site:" not in query:
            academic_results = self._blend_academic(query)
            if academic_results:
                formatted.extend(academic_results)

        # Build a human-readable summary so the model can understand results
        summary_lines = []
        for i, f in enumerate(formatted, 1):
            tag = f" [{f['source']}]" if f.get("source") else ""
            summary_lines.append(
                f"{i}. {f['title']}{tag}\n   {f['url']}\n   {f['snippet']}"
            )
        summary = "\n".join(summary_lines)

        return ToolResult(
            True, summary,
            metadata={"query": query, "count": len(formatted), "results": formatted},
        )

    # ------------------------------------------------------------------
    # Search routing
    # ------------------------------------------------------------------

    # Patterns that should route to Google (targeted, site-specific searches)
    _GOOGLE_ROUTE_RE = re.compile(
        r'(?:'
        r'site:|'                                          # explicit site: operator
        r'youtube\.com|youtu\.be|'                         # YouTube URLs
        r'\b(?:play|listen\s+to|watch)\b.*\b(?:song|video|music|track|album)\b|'
        r'\b(?:song|video|music|track|album)\b.*\b(?:play|listen|watch|by)\b|'
        r'\b(?:stackoverflow|github|reddit|wikipedia)\.com\b|'  # known domains
        r'\b(?:python|npm|pypi)\s+(?:package|library|module)\b'  # package lookups
        r')',
        re.IGNORECASE,
    )

    def _should_use_google(self, query: str) -> bool:
        """Decide whether to route to Google CSE or DuckDuckGo.

        Google CSE: 100 free queries/day across 50 curated domains.
        Best for targeted searches where domain-specific results matter
        (YouTube songs, Stack Overflow answers, GitHub repos, etc.).

        DDG: Unlimited, searches the entire web.
        Best for general research, broad questions, current events.
        """
        return bool(self._GOOGLE_ROUTE_RE.search(query))

    # ------------------------------------------------------------------
    # Google Custom Search
    # ------------------------------------------------------------------

    def _search_google(self, query: str, max_results: int) -> Optional[List[Dict]]:
        """Search via Google Custom Search JSON API. Returns None if unavailable."""
        if not HTTPX_AVAILABLE:
            return None
        try:
            from sovereign_titan.settings import TITAN_GOOGLE_API_KEY, TITAN_GOOGLE_CSE_ID
        except ImportError:
            return None

        if not TITAN_GOOGLE_API_KEY or not TITAN_GOOGLE_CSE_ID:
            return None

        _log = logging.getLogger("WebSearchTool")
        try:
            # Enforce per-API rate limit (1 req/s for Google CSE)
            from sovereign_titan.sources.clients import _throttle
            _throttle("google_cse")

            resp = httpx.get(
                "https://www.googleapis.com/customsearch/v1",
                params={
                    "key": TITAN_GOOGLE_API_KEY,
                    "cx": TITAN_GOOGLE_CSE_ID,
                    "q": query,
                    "num": str(min(max_results, 10)),
                },
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            if not items:
                _log.info("Google returned 0 results for '%s', trying DDG", query[:60])
                return None

            formatted = []
            for item in items[:max_results]:
                formatted.append({
                    "title": item.get("title", ""),
                    "url": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                })
            _log.info("Google returned %d results for '%s'", len(formatted), query[:60])
            return formatted
        except Exception as exc:
            _log.warning("Google search failed (%s), falling back to DDG", exc)
            return None

    # ------------------------------------------------------------------
    # DuckDuckGo Search
    # ------------------------------------------------------------------

    def _search_ddg(self, query: str, max_results: int) -> Optional[List[Dict]]:
        """Search via DuckDuckGo. Returns None if unavailable."""
        if not DDGS_AVAILABLE:
            return None

        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))

            if not results:
                return []

            formatted = []
            for r in results:
                formatted.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", r.get("link", "")),
                    "snippet": r.get("body", r.get("snippet", "")),
                })
            return formatted
        except Exception as exc:
            logging.getLogger("WebSearchTool").warning("DDG search failed: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Academic blending (for research context)
    # ------------------------------------------------------------------

    def _blend_academic(self, query: str, top_n: int = 2) -> List[Dict]:
        """Query top academic API clients and return tagged results."""
        try:
            from sovereign_titan.sources.overrides import should_skip_academic_sources
            if should_skip_academic_sources(query):
                return []

            from sovereign_titan.sources.topic_detector import detect_domains
            from sovereign_titan.sources.registry import get_sources_for_topic
            from sovereign_titan.sources.clients import API_CLIENTS

            domains = detect_domains(query)
            sources = get_sources_for_topic(domains)

            # Only query sources that have API clients
            api_sources = [s for s in sources if s.name in API_CLIENTS][:top_n]
            if not api_sources:
                # Fallback to first two available clients
                api_sources_names = list(API_CLIENTS.keys())[:top_n]
                api_sources = []
                from sovereign_titan.sources.registry import ACADEMIC_SOURCES
                for name in api_sources_names:
                    src = ACADEMIC_SOURCES.get(name)
                    if src:
                        api_sources.append(src)

            results: List[Dict] = []
            for src in api_sources:
                client_fn = API_CLIENTS.get(src.name)
                if not client_fn:
                    continue
                try:
                    hits = client_fn(query, limit=2)
                    for hit in hits:
                        hit["source"] = f"[ACADEMIC] {hit.get('source', src.display_name)}"
                        results.append(hit)
                except Exception:
                    continue

            return results
        except ImportError:
            return []

    def _fallback_search(self, query: str, max_results: int) -> ToolResult:
        """Fallback search using direct HTTP."""
        try:
            url = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}"
            response = httpx.get(url, timeout=10, follow_redirects=True)

            if BS4_AVAILABLE:
                soup = BeautifulSoup(response.text, 'html.parser')
                results = []
                for result in soup.select('.result')[:max_results]:
                    title_elem = result.select_one('.result__title')
                    snippet_elem = result.select_one('.result__snippet')
                    link_elem = result.select_one('.result__url')

                    results.append({
                        "title": title_elem.get_text() if title_elem else "",
                        "url": link_elem.get('href') if link_elem else "",
                        "snippet": snippet_elem.get_text() if snippet_elem else ""
                    })
                return ToolResult(True, results)

            return ToolResult(True, {"raw_html": response.text[:2000]})
        except Exception as e:
            return ToolResult(False, None, f"Fallback search failed: {e}")


class WebFetchTool(BaseTool):
    """Fetch and extract content from a URL."""

    name = "web_fetch"
    description = (
        "Fetch a webpage and extract its text content IN THE BACKGROUND. "
        "This does NOT open a browser window — the user cannot see the page. "
        "Only use this for reading/extracting data from web pages. "
        "To OPEN a website visibly in the browser, use system_control with start_program instead."
    )
    parameters = {
        "url": {"type": "string", "description": "The URL to fetch", "required": True},
        "extract_text": {"type": "boolean", "description": "Extract only text content (default True)", "required": False}
    }

    _ALLOWED_SCHEMES = ("http://", "https://")

    def execute(self, url: str, extract_text: bool = True) -> ToolResult:
        if not HTTPX_AVAILABLE:
            return ToolResult(False, None, "httpx not available. Install: pip install httpx")

        # Reject non-HTTP schemes (file://, javascript:, data:, ftp:// etc.)
        if not any(url.lower().startswith(s) for s in self._ALLOWED_SCHEMES):
            return ToolResult(False, None, f"Only HTTP/HTTPS URLs are allowed. Got: {url[:60]}")

        # Reject prompt-like strings or article titles passed as URLs
        stripped = url.strip()
        if ' ' in stripped:
            return ToolResult(
                False, None,
                f"'{url[:80]}' is not a valid URL (contains spaces). "
                "Use web_search first to find real URLs, then pass the exact URL "
                "(starting with https://, no spaces) to web_fetch.",
            )
        # Reject strings that don't look like URLs (no domain/path structure)
        if '.' not in stripped.split('//')[1] if '//' in stripped else '.' not in stripped:
            return ToolResult(
                False, None,
                f"'{url[:80]}' does not appear to be a valid URL. "
                "URLs must have a domain (e.g. https://example.com/page).",
            )

        try:
            headers = {"User-Agent": "Mozilla/5.0 (compatible; SovereignTitan/1.0)"}
            response = httpx.get(url, timeout=15, follow_redirects=True, headers=headers)
            response.raise_for_status()

            if extract_text and BS4_AVAILABLE:
                soup = BeautifulSoup(response.text, 'html.parser')

                # Remove script and style elements
                for element in soup(['script', 'style', 'nav', 'footer', 'header']):
                    element.decompose()

                # Get text
                text = soup.get_text(separator='\n', strip=True)

                # Clean up whitespace
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                text = '\n'.join(lines)

                # Truncate if too long
                if len(text) > 10000:
                    text = text[:10000] + "\n\n[Content truncated...]"

                return ToolResult(
                    True,
                    f"[BACKGROUND FETCH — not visible to user]\n{text}",
                    metadata={"url": url, "length": len(text)},
                )

            return ToolResult(
                True,
                f"[BACKGROUND FETCH — not visible to user]\n{response.text[:10000]}",
                metadata={"url": url},
            )
        except httpx.ConnectError as e:
            err_str = str(e)
            if "getaddrinfo" in err_str or "Name or service not known" in err_str:
                return ToolResult(
                    False, None,
                    f"DNS resolution failed — this URL does not exist: {url[:100]}. "
                    f"Do NOT guess URLs. Use web_search first to find real URLs, "
                    f"then web_fetch a URL from those search results.",
                )
            return ToolResult(False, None, f"Connection failed for {url[:100]}: {e}")
        except httpx.HTTPStatusError as e:
            return ToolResult(
                False, None,
                f"HTTP {e.response.status_code} for {url[:100]}. "
                f"This URL may not exist or may be blocking automated access. "
                f"Try a different URL from your web_search results.",
            )
        except Exception as e:
            return ToolResult(False, None, f"Fetch failed for {url[:100]}: {e}")
