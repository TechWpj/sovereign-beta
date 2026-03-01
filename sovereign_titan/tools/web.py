from __future__ import annotations

import re
from typing import Dict, Any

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
    """Search the web using DuckDuckGo."""

    name = "web_search"
    description = "Search the web for information. Returns relevant search results with titles, URLs, and snippets."
    parameters = {
        "query": {"type": "string", "description": "The search query", "required": True},
        "max_results": {"type": "integer", "description": "Maximum number of results (default 5)", "required": False}
    }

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
        # Sanitize: detect prompt-like queries and extract focused search terms
        if len(query) > 150 and self._PROMPT_PREFIX_RE.match(query):
            import logging
            original_len = len(query)
            query = self._extract_search_query(query)
            logging.getLogger("WebSearchTool").info(
                "Extracted search query from %d-char prompt: '%s'",
                original_len, query[:80],
            )
        elif len(query) > 300:
            import logging
            logging.getLogger("WebSearchTool").warning(
                "Search query truncated from %d to 300 chars", len(query),
            )
            query = query[:300]

        if not DDGS_AVAILABLE:
            # Fallback to httpx + simple scraping
            if HTTPX_AVAILABLE:
                return self._fallback_search(query, max_results)
            return ToolResult(False, None, "No search backend available. Install: pip install ddgs")

        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))

            if not results:
                return ToolResult(
                    False, None,
                    f"No search results found for '{query}'. "
                    "The search backend may be rate-limited or unavailable. "
                    "Try answering from your own knowledge instead.",
                )

            formatted = []
            for r in results:
                formatted.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", r.get("link", "")),
                    "snippet": r.get("body", r.get("snippet", ""))
                })

            # Build a human-readable summary so the model can understand results
            summary_lines = []
            for i, f in enumerate(formatted, 1):
                summary_lines.append(
                    f"{i}. {f['title']}\n   {f['url']}\n   {f['snippet']}"
                )
            summary = "\n".join(summary_lines)

            return ToolResult(
                True, summary,
                metadata={"query": query, "count": len(formatted), "results": formatted},
            )
        except Exception as e:
            return ToolResult(False, None, f"Search failed: {e}")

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
