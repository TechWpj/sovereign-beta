from __future__ import annotations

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

    def execute(self, query: str, max_results: int = 5) -> ToolResult:
        # Sanitize: cap query length to avoid sending prompts as search queries
        if len(query) > 300:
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

        # Reject prompt-like strings passed as URLs (e.g. deep analysis phase prompts)
        if ' ' in url.strip() and len(url) > 200:
            return ToolResult(False, None, f"URL looks like a prompt, not a valid URL: {url[:80]}...")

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
        except Exception as e:
            return ToolResult(False, None, f"Fetch failed: {e}")
