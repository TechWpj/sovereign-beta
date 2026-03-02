"""HTTP API clients for free academic/research source APIs.

Each function returns ``List[Dict]`` with keys:
    title, url, snippet, source, year

All clients use httpx with timeout=10. Failures return [] (never raise).

Rate limits are enforced per-API to avoid hitting upstream limits:
    - Semantic Scholar: 100 req/5min → min 3s between calls
    - arXiv: documented 1 req/3s
    - PubMed (NCBI): 3 req/s (no key) / 10 req/s (with key)
    - DOAJ: conservative 1 req/s
    - Hacker News (Algolia): 10k/hr → 1 req/s
    - PLOS: conservative 1 req/s
"""
from __future__ import annotations

import logging
import re
import threading
import time
import xml.etree.ElementTree as ET
from typing import Callable, Dict, List, Optional

logger = logging.getLogger("AcademicClients")

try:
    import httpx
    _HTTPX = True
except ImportError:
    _HTTPX = False
    httpx = None  # type: ignore[assignment]

_TIMEOUT = 10

# ---------------------------------------------------------------------------
# Per-API rate limiter
# ---------------------------------------------------------------------------

# Minimum seconds between requests per API
_API_MIN_INTERVAL: Dict[str, float] = {
    "semantic_scholar": 3.0,   # 100 req / 5 min
    "arxiv": 3.0,              # documented 1 req / 3s
    "pubmed": 0.35,            # 3 req/s without key
    "pubmed_keyed": 0.1,       # 10 req/s with key
    "doaj": 1.0,               # conservative
    "hackernews": 1.0,         # 10k/hr but be polite
    "plos": 1.0,               # conservative
    "google_cse": 1.0,         # 100/day — space them out
    "youtube": 1.0,            # 100 searches/day (10k units, 100/search)
}

_api_last_call: Dict[str, float] = {}
_api_lock = threading.Lock()


def _throttle(api_name: str) -> None:
    """Block until the minimum interval has elapsed since the last call."""
    interval = _API_MIN_INTERVAL.get(api_name, 1.0)
    with _api_lock:
        now = time.monotonic()
        last = _api_last_call.get(api_name, 0.0)
        wait = interval - (now - last)
        if wait > 0:
            logger.debug("Rate-limiting %s: sleeping %.2fs", api_name, wait)
            time.sleep(wait)
        _api_last_call[api_name] = time.monotonic()


def _safe_get(url: str, params: Optional[Dict] = None,
              headers: Optional[Dict] = None,
              api_name: str = "") -> Optional[httpx.Response]:
    """Perform a GET request with per-API rate limiting.

    Returns None on any failure.
    """
    if not _HTTPX:
        return None
    if api_name:
        _throttle(api_name)
    try:
        resp = httpx.get(url, params=params, headers=headers,
                         timeout=_TIMEOUT, follow_redirects=True)
        resp.raise_for_status()
        return resp
    except Exception as exc:
        logger.debug("GET %s failed: %s", url[:80], exc)
        return None


# ---------------------------------------------------------------------------
# Semantic Scholar
# ---------------------------------------------------------------------------

def search_semantic_scholar(query: str, limit: int = 5) -> List[Dict]:
    """Search Semantic Scholar Graph API (free, no key required)."""
    resp = _safe_get(
        "https://api.semanticscholar.org/graph/v1/paper/search",
        params={
            "query": query,
            "limit": str(min(limit, 10)),
            "fields": "title,url,year,abstract,citationCount,tldr",
        },
        api_name="semantic_scholar",
    )
    if not resp:
        return []

    try:
        data = resp.json().get("data", [])
    except Exception:
        return []

    results: List[Dict] = []
    for paper in data[:limit]:
        tldr = paper.get("tldr") or {}
        snippet = tldr.get("text", "") if isinstance(tldr, dict) else ""
        if not snippet:
            snippet = (paper.get("abstract") or "")[:300]
        results.append({
            "title": paper.get("title", ""),
            "url": paper.get("url", ""),
            "snippet": snippet,
            "source": "Semantic Scholar",
            "year": paper.get("year"),
            "citations": paper.get("citationCount", 0),
        })
    return results


# ---------------------------------------------------------------------------
# arXiv
# ---------------------------------------------------------------------------

def search_arxiv(query: str, limit: int = 5) -> List[Dict]:
    """Search arXiv via Atom XML API (free, no key required)."""
    resp = _safe_get(
        "https://export.arxiv.org/api/query",
        params={
            "search_query": f"all:{query}",
            "start": "0",
            "max_results": str(min(limit, 10)),
            "sortBy": "relevance",
            "sortOrder": "descending",
        },
        api_name="arxiv",
    )
    if not resp:
        return []

    results: List[Dict] = []
    try:
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(resp.text)
        for entry in root.findall("atom:entry", ns)[:limit]:
            title_el = entry.find("atom:title", ns)
            summary_el = entry.find("atom:summary", ns)
            published_el = entry.find("atom:published", ns)

            # Get the abstract link (HTML version)
            url = ""
            for link in entry.findall("atom:link", ns):
                if link.get("type") == "text/html":
                    url = link.get("href", "")
                    break
            if not url:
                id_el = entry.find("atom:id", ns)
                url = id_el.text if id_el is not None else ""

            year = None
            if published_el is not None and published_el.text:
                m = re.match(r"(\d{4})", published_el.text)
                if m:
                    year = int(m.group(1))

            results.append({
                "title": (title_el.text or "").strip().replace("\n", " ") if title_el is not None else "",
                "url": url,
                "snippet": (summary_el.text or "").strip()[:300] if summary_el is not None else "",
                "source": "arXiv",
                "year": year,
            })
    except ET.ParseError as exc:
        logger.debug("arXiv XML parse error: %s", exc)

    return results


# ---------------------------------------------------------------------------
# PubMed (NCBI E-utilities, two-step)
# ---------------------------------------------------------------------------

def search_pubmed(query: str, limit: int = 5,
                  api_key: str = "") -> List[Dict]:
    """Search PubMed via NCBI E-utilities (free, optional API key)."""
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    # Step 1: esearch — get PMIDs
    params: Dict = {
        "db": "pubmed",
        "term": query,
        "retmax": str(min(limit, 10)),
        "retmode": "json",
        "sort": "relevance",
    }
    if api_key:
        params["api_key"] = api_key

    _pubmed_api = "pubmed_keyed" if api_key else "pubmed"
    resp = _safe_get(f"{base}/esearch.fcgi", params=params, api_name=_pubmed_api)
    if not resp:
        return []

    try:
        ids = resp.json().get("esearchresult", {}).get("idlist", [])
    except Exception:
        return []

    if not ids:
        return []

    # Step 2: esummary — get article details
    summary_params: Dict = {
        "db": "pubmed",
        "id": ",".join(ids[:limit]),
        "retmode": "json",
    }
    if api_key:
        summary_params["api_key"] = api_key

    resp2 = _safe_get(f"{base}/esummary.fcgi", params=summary_params, api_name=_pubmed_api)
    if not resp2:
        return []

    results: List[Dict] = []
    try:
        result_data = resp2.json().get("result", {})
        for pmid in ids[:limit]:
            article = result_data.get(pmid)
            if not article or not isinstance(article, dict):
                continue
            title = article.get("title", "")
            year = None
            pubdate = article.get("pubdate", "")
            if pubdate:
                m = re.match(r"(\d{4})", pubdate)
                if m:
                    year = int(m.group(1))
            results.append({
                "title": title,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "snippet": article.get("sorttitle", title)[:300],
                "source": "PubMed",
                "year": year,
            })
    except Exception as exc:
        logger.debug("PubMed summary parse error: %s", exc)

    return results


# ---------------------------------------------------------------------------
# DOAJ (Directory of Open Access Journals)
# ---------------------------------------------------------------------------

def search_doaj(query: str, limit: int = 5) -> List[Dict]:
    """Search DOAJ articles API (free, no key required)."""
    resp = _safe_get(
        f"https://doaj.org/api/search/articles/{query}",
        params={"pageSize": str(min(limit, 10))},
        api_name="doaj",
    )
    if not resp:
        return []

    results: List[Dict] = []
    try:
        for item in resp.json().get("results", [])[:limit]:
            bibjson = item.get("bibjson", {})
            title = bibjson.get("title", "")

            # Extract URL from identifiers or links
            url = ""
            for link in bibjson.get("link", []):
                if link.get("url"):
                    url = link["url"]
                    break
            if not url:
                for ident in bibjson.get("identifier", []):
                    if ident.get("type") == "doi":
                        url = f"https://doi.org/{ident['id']}"
                        break

            year = None
            pub_year = bibjson.get("year")
            if pub_year:
                try:
                    year = int(pub_year)
                except (ValueError, TypeError):
                    pass

            abstract = bibjson.get("abstract", "")
            results.append({
                "title": title,
                "url": url,
                "snippet": abstract[:300] if abstract else title,
                "source": "DOAJ",
                "year": year,
            })
    except Exception as exc:
        logger.debug("DOAJ parse error: %s", exc)

    return results


# ---------------------------------------------------------------------------
# Hacker News (Algolia API)
# ---------------------------------------------------------------------------

def search_hackernews(query: str, limit: int = 5) -> List[Dict]:
    """Search Hacker News via Algolia API (free, no key required)."""
    resp = _safe_get(
        "https://hn.algolia.com/api/v1/search",
        params={
            "query": query,
            "tags": "story",
            "hitsPerPage": str(min(limit, 10)),
        },
        api_name="hackernews",
    )
    if not resp:
        return []

    results: List[Dict] = []
    try:
        for hit in resp.json().get("hits", [])[:limit]:
            title = hit.get("title", "")
            url = hit.get("url", "")
            if not url:
                # Link to HN discussion
                object_id = hit.get("objectID", "")
                url = f"https://news.ycombinator.com/item?id={object_id}" if object_id else ""

            year = None
            created = hit.get("created_at", "")
            if created:
                m = re.match(r"(\d{4})", created)
                if m:
                    year = int(m.group(1))

            points = hit.get("points", 0)
            num_comments = hit.get("num_comments", 0)
            snippet = f"{points} points, {num_comments} comments"
            story_text = hit.get("story_text", "")
            if story_text:
                snippet = story_text[:200]

            results.append({
                "title": title,
                "url": url,
                "snippet": snippet,
                "source": "Hacker News",
                "year": year,
            })
    except Exception as exc:
        logger.debug("HN parse error: %s", exc)

    return results


# ---------------------------------------------------------------------------
# PLOS ONE
# ---------------------------------------------------------------------------

def search_plos(query: str, limit: int = 5) -> List[Dict]:
    """Search PLOS ONE articles API (free, no key required)."""
    resp = _safe_get(
        "https://api.plos.org/search",
        params={
            "q": query,
            "rows": str(min(limit, 10)),
            "fl": "id,title_display,abstract,publication_date",
            "wt": "json",
        },
        api_name="plos",
    )
    if not resp:
        return []

    results: List[Dict] = []
    try:
        docs = resp.json().get("response", {}).get("docs", [])
        for doc in docs[:limit]:
            title = doc.get("title_display", "")
            doi = doc.get("id", "")
            url = f"https://doi.org/{doi}" if doi else ""
            abstract = doc.get("abstract", [""])[0] if isinstance(doc.get("abstract"), list) else doc.get("abstract", "")

            year = None
            pub_date = doc.get("publication_date", "")
            if pub_date:
                m = re.match(r"(\d{4})", pub_date)
                if m:
                    year = int(m.group(1))

            results.append({
                "title": title,
                "url": url,
                "snippet": (abstract or "")[:300],
                "source": "PLOS ONE",
                "year": year,
            })
    except Exception as exc:
        logger.debug("PLOS parse error: %s", exc)

    return results


# ---------------------------------------------------------------------------
# YouTube Data API v3
# ---------------------------------------------------------------------------

def search_youtube(query: str, limit: int = 5,
                   api_key: str = "") -> List[Dict]:
    """Search YouTube via Data API v3 (requires TITAN_GOOGLE_API_KEY).

    Returns direct watch URLs with video ID, title, and channel.
    Costs 100 quota units per call (10,000 units/day free = ~100 searches).
    """
    if not api_key:
        try:
            from sovereign_titan.settings import TITAN_GOOGLE_API_KEY
            api_key = TITAN_GOOGLE_API_KEY or ""
        except ImportError:
            pass
    if not api_key:
        return []

    resp = _safe_get(
        "https://www.googleapis.com/youtube/v3/search",
        params={
            "key": api_key,
            "q": query,
            "part": "snippet",
            "type": "video",
            "maxResults": str(min(limit, 10)),
        },
        api_name="youtube",
    )
    if not resp:
        return []

    results: List[Dict] = []
    try:
        for item in resp.json().get("items", [])[:limit]:
            vid = item.get("id", {}).get("videoId", "")
            snippet = item.get("snippet", {})
            results.append({
                "title": snippet.get("title", ""),
                "url": f"https://www.youtube.com/watch?v={vid}" if vid else "",
                "snippet": snippet.get("description", "")[:300],
                "source": "YouTube",
                "channel": snippet.get("channelTitle", ""),
                "video_id": vid,
            })
    except Exception as exc:
        logger.debug("YouTube parse error: %s", exc)

    return results


# ---------------------------------------------------------------------------
# Dispatch table: source name -> search function
# ---------------------------------------------------------------------------

API_CLIENTS: Dict[str, Callable] = {
    "semantic_scholar": search_semantic_scholar,
    "arxiv": search_arxiv,
    "pubmed": search_pubmed,
    "doaj": search_doaj,
    "hackernews": search_hackernews,
    "plos": search_plos,
    "youtube": search_youtube,
}
