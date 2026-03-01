"""Keyword-based topic/domain detection for routing queries to sources."""
from __future__ import annotations

import re
from typing import List

# Regex patterns mapping query keywords to domain tags.
# Order matters: first match wins per group, but multiple groups can match.
_DOMAIN_PATTERNS: List[tuple] = [
    # Medical / health
    (re.compile(
        r"\b(?:medic(?:al|ine)|health|disease|pharma|drug|clinical|patient|"
        r"hospital|epidemiol|symptom|diagnos|therap|patholog|oncolog|cardio|"
        r"neurol|psychiat|surg(?:ery|ical)|vaccine|immun|virus|bacter|"
        r"covid|pandemic|cancer|diabetes|mental\s*health)\b", re.I,
    ), "medical"),

    # Biology
    (re.compile(
        r"\b(?:biolog|genom|proteo|cell(?:ular)?|molecul|genetic|DNA|RNA|"
        r"protein|microb|ecolog|evolution|species|organism|biotech|"
        r"biochem|bioinformat)\b", re.I,
    ), "biology"),

    # CS / AI / ML
    (re.compile(
        r"\b(?:machine\s*learn\w*|deep\s*learn\w*|neural\s*net\w*|artificial\s*intell\w*|"
        r"NLP|natural\s*language|computer\s*(?:vision|science)|algorithm|"
        r"LLM|transformer|GPT|BERT|diffusion\s*model|reinforcement\s*learn\w*|"
        r"robot(?:ic)?s|autonom\w*|AGI|AI\s*(?:safety|alignment|ethics)|"
        r"large\s*language\s*model)\b", re.I,
    ), "ai"),

    (re.compile(
        r"\b(?:software|programming|compiler|database|distributed|"
        r"cloud\s*comput|cyber\s*security|cryptograph|blockchain|"
        r"operat(?:ing)?\s*system|network(?:ing)?|data\s*struct|"
        r"web\s*(?:develop|framework)|API|microservice)\b", re.I,
    ), "cs"),

    # Tech / startups
    (re.compile(
        r"\b(?:startup|venture\s*capital|silicon\s*valley|Y\s*Combinator|"
        r"open\s*source|SaaS|fintech|devops|kubernetes|docker)\b", re.I,
    ), "tech"),

    # Physics / math
    (re.compile(
        r"\b(?:physic|quantum|relativity|particle|cosmolog|astrophys|"
        r"thermodynam|electr(?:o)?magnet|optic|nuclear)\b", re.I,
    ), "physics"),

    (re.compile(
        r"\b(?:mathematic|algebra|calculus|topology|statistic|probabilit|"
        r"number\s*theory|combinatoric|differential\s*equat)\b", re.I,
    ), "math"),

    # Economics / finance / law
    (re.compile(
        r"\b(?:econom|GDP|inflation|monetary|fiscal|trade\s*(?:war|deficit)|"
        r"macroeconom|microeconom|labor\s*market|supply\s*chain)\b", re.I,
    ), "economics"),

    (re.compile(
        r"\b(?:financ|stock|invest|banking|portfolio|crypto(?:currency)?|"
        r"wall\s*street|hedge\s*fund|IPO|bond|commodit)\b", re.I,
    ), "finance"),

    (re.compile(
        r"\b(?:legal|law(?:suit)?|court|regulation|legislat|constitution|"
        r"supreme\s*court|attorney|patent|copyright|privacy\s*law)\b", re.I,
    ), "law"),

    # Journalism / news
    (re.compile(
        r"\b(?:journalism|reporter|investigat(?:ive)?|breaking\s*news|"
        r"press\s*(?:release|freedom)|media\s*(?:bias|coverage)|"
        r"fact[\s-]*check|misinformation|disinformation)\b", re.I,
    ), "journalism"),

    # Education
    (re.compile(
        r"\b(?:education|curriculum|pedagog|teaching|universit|college|"
        r"student|classroom|e[\s-]*learning|MOOC|online\s*course)\b", re.I,
    ), "education"),

    # Engineering
    (re.compile(
        r"\b(?:engineer(?:ing)?|mechanical|electrical|civil\s*engineer|"
        r"aerospace|materials?\s*science|semiconductor|circuit)\b", re.I,
    ), "engineering"),

    # Social science
    (re.compile(
        r"\b(?:sociolog|psycholog|anthropolog|political\s*science|"
        r"demograph|public\s*(?:policy|health)|social\s*(?:media|network|justice))\b",
        re.I,
    ), "social_science"),
]


def detect_domains(query: str) -> List[str]:
    """Detect topic domain tags from a query string.

    Returns a list of domain tags like ``["ai", "cs"]`` or ``["medical"]``.
    Falls back to ``["general"]`` if no specific domain is detected.
    """
    if not query or not query.strip():
        return ["general"]

    domains: List[str] = []
    seen: set = set()

    for pattern, domain in _DOMAIN_PATTERNS:
        if domain not in seen and pattern.search(query):
            domains.append(domain)
            seen.add(domain)

    return domains if domains else ["general"]
