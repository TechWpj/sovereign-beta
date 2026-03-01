"""Declarative catalog of curated academic and research sources.

Maps topic domains to ranked sources so that research pipelines can
target the most relevant databases for any query.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class AcademicSource:
    """Metadata for a single academic/research source."""
    name: str
    display_name: str
    base_url: str
    api_url: str = ""
    domains: List[str] = field(default_factory=list)
    priority: int = 5
    has_api: bool = False


# ---------------------------------------------------------------------------
# Primary sources (from sourceskill.txt — 16 curated sources)
# ---------------------------------------------------------------------------
ACADEMIC_SOURCES: Dict[str, AcademicSource] = {
    "semantic_scholar": AcademicSource(
        name="semantic_scholar",
        display_name="Semantic Scholar",
        base_url="https://www.semanticscholar.org",
        api_url="https://api.semanticscholar.org/graph/v1/paper/search",
        domains=["cs", "ai", "ml", "nlp", "science"],
        priority=1,
        has_api=True,
    ),
    "arxiv": AcademicSource(
        name="arxiv",
        display_name="arXiv",
        base_url="https://arxiv.org",
        api_url="https://export.arxiv.org/api/query",
        domains=["cs", "ai", "ml", "physics", "math", "science"],
        priority=1,
        has_api=True,
    ),
    "pubmed": AcademicSource(
        name="pubmed",
        display_name="PubMed",
        base_url="https://pubmed.ncbi.nlm.nih.gov",
        api_url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
        domains=["medical", "biology", "health", "biomedical"],
        priority=1,
        has_api=True,
    ),
    "doaj": AcademicSource(
        name="doaj",
        display_name="DOAJ",
        base_url="https://doaj.org",
        api_url="https://doaj.org/api/search/articles",
        domains=["general", "science", "humanities"],
        priority=2,
        has_api=True,
    ),
    "hackernews": AcademicSource(
        name="hackernews",
        display_name="Hacker News",
        base_url="https://news.ycombinator.com",
        api_url="https://hn.algolia.com/api/v1/search",
        domains=["cs", "ai", "tech", "startups"],
        priority=3,
        has_api=True,
    ),
    "plos": AcademicSource(
        name="plos",
        display_name="PLOS ONE",
        base_url="https://journals.plos.org",
        api_url="https://api.plos.org/search",
        domains=["science", "biology", "medical", "general"],
        priority=2,
        has_api=True,
    ),
    "ssrn": AcademicSource(
        name="ssrn",
        display_name="SSRN",
        base_url="https://www.ssrn.com",
        domains=["economics", "law", "finance", "social_science"],
        priority=2,
        has_api=False,
    ),
    "biorxiv": AcademicSource(
        name="biorxiv",
        display_name="bioRxiv",
        base_url="https://www.biorxiv.org",
        domains=["biology", "biomedical", "medical"],
        priority=2,
        has_api=False,
    ),
    "medrxiv": AcademicSource(
        name="medrxiv",
        display_name="medRxiv",
        base_url="https://www.medrxiv.org",
        domains=["medical", "health", "epidemiology"],
        priority=2,
        has_api=False,
    ),
    "bmc": AcademicSource(
        name="bmc",
        display_name="BMC",
        base_url="https://www.biomedcentral.com",
        domains=["medical", "biology", "health"],
        priority=3,
        has_api=False,
    ),
    "core": AcademicSource(
        name="core",
        display_name="CORE",
        base_url="https://core.ac.uk",
        api_url="https://api.core.ac.uk/v3/search/works",
        domains=["general", "science", "humanities"],
        priority=3,
        has_api=True,
    ),
    "mit_ocw": AcademicSource(
        name="mit_ocw",
        display_name="MIT OpenCourseWare",
        base_url="https://ocw.mit.edu",
        domains=["cs", "engineering", "science", "math"],
        priority=4,
        has_api=False,
    ),
    "propublica": AcademicSource(
        name="propublica",
        display_name="ProPublica",
        base_url="https://www.propublica.org",
        domains=["journalism", "law", "politics", "investigation"],
        priority=3,
        has_api=False,
    ),
    "ap_news": AcademicSource(
        name="ap_news",
        display_name="AP News",
        base_url="https://apnews.com",
        domains=["journalism", "news", "politics"],
        priority=3,
        has_api=False,
    ),
    "reuters": AcademicSource(
        name="reuters",
        display_name="Reuters",
        base_url="https://www.reuters.com",
        domains=["journalism", "news", "economics", "finance"],
        priority=3,
        has_api=False,
    ),
    "the_conversation": AcademicSource(
        name="the_conversation",
        display_name="The Conversation",
        base_url="https://theconversation.com",
        domains=["journalism", "science", "general", "education"],
        priority=3,
        has_api=False,
    ),
    "npr": AcademicSource(
        name="npr",
        display_name="NPR",
        base_url="https://www.npr.org",
        domains=["journalism", "news", "culture"],
        priority=4,
        has_api=False,
    ),
}

# ---------------------------------------------------------------------------
# Domain → source name mapping
# ---------------------------------------------------------------------------
DOMAIN_SOURCES: Dict[str, List[str]] = {
    "medical": ["pubmed", "medrxiv", "biorxiv", "bmc", "plos"],
    "health": ["pubmed", "medrxiv", "bmc"],
    "biology": ["pubmed", "biorxiv", "plos", "bmc"],
    "biomedical": ["pubmed", "biorxiv", "medrxiv"],
    "cs": ["semantic_scholar", "arxiv", "hackernews"],
    "ai": ["semantic_scholar", "arxiv", "hackernews"],
    "ml": ["semantic_scholar", "arxiv"],
    "nlp": ["semantic_scholar", "arxiv"],
    "tech": ["hackernews", "semantic_scholar", "arxiv"],
    "physics": ["arxiv"],
    "math": ["arxiv"],
    "economics": ["ssrn", "reuters"],
    "finance": ["ssrn", "reuters"],
    "law": ["ssrn", "propublica"],
    "social_science": ["ssrn", "doaj"],
    "journalism": ["ap_news", "reuters", "the_conversation", "npr", "propublica"],
    "news": ["ap_news", "reuters", "npr"],
    "science": ["semantic_scholar", "arxiv", "doaj", "plos", "core"],
    "general": ["doaj", "core", "the_conversation", "semantic_scholar"],
    "humanities": ["doaj", "core"],
    "education": ["mit_ocw", "the_conversation"],
    "engineering": ["arxiv", "semantic_scholar", "mit_ocw"],
}

# ---------------------------------------------------------------------------
# Second-line sources (high quality, not in primary catalog)
# ---------------------------------------------------------------------------
SECOND_LINE_SOURCES: Dict[str, str] = {
    "nature": "https://www.nature.com",
    "ieee_xplore": "https://ieeexplore.ieee.org",
    "google_scholar": "https://scholar.google.com",
    "pew_research": "https://www.pewresearch.org",
    "our_world_in_data": "https://ourworldindata.org",
    "statista": "https://www.statista.com",
    "world_bank": "https://data.worldbank.org",
}


def get_sources_for_topic(keywords: List[str]) -> List[AcademicSource]:
    """Return ranked academic sources for a set of topic keywords.

    Sources are deduplicated and sorted by priority (lower = higher priority).
    """
    seen: set = set()
    sources: List[AcademicSource] = []

    for kw in keywords:
        kw_lower = kw.lower()
        source_names = DOMAIN_SOURCES.get(kw_lower, [])
        for name in source_names:
            if name not in seen:
                seen.add(name)
                src = ACADEMIC_SOURCES.get(name)
                if src:
                    sources.append(src)

    # Fallback: if no domain-specific match, use general sources
    if not sources:
        for name in DOMAIN_SOURCES.get("general", []):
            src = ACADEMIC_SOURCES.get(name)
            if src and name not in seen:
                sources.append(src)
                seen.add(name)

    sources.sort(key=lambda s: s.priority)
    return sources
