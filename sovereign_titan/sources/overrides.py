"""Override rules for academic source routing.

Handles:
- Music playback requests → skip academic sources, use YouTube
- User-specified site overrides → honor ``site:`` or ``on/from <domain>``
"""
from __future__ import annotations

import re
from typing import Optional

# ---------------------------------------------------------------------------
# Music / playback detection
# ---------------------------------------------------------------------------

_PLAYBACK_RE = re.compile(
    r"\b(?:play|listen\s+to|put\s+on|queue|shuffle)\b", re.I,
)

_MUSIC_NOUNS_RE = re.compile(
    r"\b(?:songs?|music|album|playlist|track|artist|band|rap|hip[\s-]*hop|"
    r"rock|jazz|pop|classical|beat|remix|mixtape|EP|single|spotify|"
    r"youtube\s*music|soundcloud|tunes?|melody|melodies)\b", re.I,
)

_RESEARCH_INDICATORS_RE = re.compile(
    r"\b(?:research|analy[sz]e|study|history\s+of|impact\s+of|effect\s+of|"
    r"paper|academic|scholarly|peer[\s-]*review|cite|citation|thesis|"
    r"investigate|examine|literature|survey)\b", re.I,
)


def is_music_playback_request(query: str) -> bool:
    """Return True if the query is a music playback request (not research)."""
    if not query:
        return False
    has_playback = bool(_PLAYBACK_RE.search(query))
    has_music = bool(_MUSIC_NOUNS_RE.search(query))
    has_research = bool(_RESEARCH_INDICATORS_RE.search(query))
    return has_playback and has_music and not has_research


def should_skip_academic_sources(query: str) -> bool:
    """Return True if academic sources should NOT be queried for this request.

    Skips for:
    - Music playback requests (``play song X``) UNLESS the query also
      contains research indicators (``research the impact of music``)
    """
    return is_music_playback_request(query)


# ---------------------------------------------------------------------------
# User site override detection
# ---------------------------------------------------------------------------

_SITE_OPERATOR_RE = re.compile(r"\bsite:(\S+)", re.I)

_FROM_PATTERN_RE = re.compile(
    r"\b(?:on|from|at|via)\s+([\w.-]+\.(?:com|org|net|edu|gov|io|co|uk|de|fr|jp))\b",
    re.I,
)


def get_user_site_override(query: str) -> Optional[str]:
    """Detect a user-specified site restriction in the query.

    Checks for:
    1. Explicit ``site:example.com`` operator
    2. Natural language patterns like ``from example.com``, ``on reuters.com``

    Returns the domain string or None.
    """
    if not query:
        return None

    # Check explicit site: operator
    m = _SITE_OPERATOR_RE.search(query)
    if m:
        return m.group(1).lower()

    # Check natural language patterns
    m = _FROM_PATTERN_RE.search(query)
    if m:
        return m.group(1).lower()

    return None
