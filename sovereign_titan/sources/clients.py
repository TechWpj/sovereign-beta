"""HTTP API clients for free academic/research source APIs.

Each function returns ``List[Dict]`` with keys:
    title, url, snippet, source, year

All clients use httpx with timeout=10. Failures return [] (never raise).
"""
from __future__ import annotations

import logging
import re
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


def _safe_get(url: str, params: Optional[Dict] = None,
              headers: Optional[Dict] = None) -> Optional[httpx.Response]:
    """Perform a GET request, returning None on any failure."""
    if not _HTTPX:
        return None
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

    resp = _safe_get(f"{base}/esearch.fcgi", params=params)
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

    resp2 = _safe_get(f"{base}/esummary.fcgi", params=summary_params)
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
# Dispatch table: source name -> search function
# ---------------------------------------------------------------------------

API_CLIENTS: Dict[str, Callable] = {
    "semantic_scholar": search_semantic_scholar,
    "arxiv": search_arxiv,
    "pubmed": search_pubmed,
    "doaj": search_doaj,
    "hackernews": search_hackernews,
    "plos": search_plos,
}
