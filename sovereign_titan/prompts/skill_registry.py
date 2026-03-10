"""SkillRegistry — discovers *skill*.txt files and matches user queries to skills.

Skill files live in ``sovereign_titan/prompts/skills/`` and follow a convention:
  - Filename ends with ``skill.txt`` (e.g., ``researchskill.txt``)
  - YAML frontmatter with ``name:`` and ``description:`` fields
  - The description contains trigger conditions and example queries

The registry uses a two-phase matcher:
  1. **Regex patterns** for high-confidence matches (product info, doc creation, etc.)
  2. **Keyword overlap** between query and skill descriptions as fallback

Matched skill content is injected into the system prompt as a Tier-3 section
via the PromptCompiler, giving the agent detailed guidance for the task.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("SkillRegistry")

# ---------------------------------------------------------------------------
# Skills directory (sibling to this file)
# ---------------------------------------------------------------------------
_SKILLS_DIR = Path(__file__).resolve().parent / "skills"

# Max chars of skill content to inject into the prompt (~3500 tokens).
# The PromptCompiler will further trim if needed.
_MAX_SKILL_CHARS = 14000

# Minimum score for keyword-fallback matching
_KEYWORD_THRESHOLD = 3.5

# ---------------------------------------------------------------------------
# High-confidence regex patterns per skill name.
# Each entry is (compiled_pattern_string, score).
# If score >= 6.0 the match is accepted immediately (no fallback needed).
# ---------------------------------------------------------------------------
_SKILL_PATTERNS: Dict[str, List[Tuple[str, float]]] = {
    "product-self-knowledge": [
        (r"\b(?:what are you|who (?:made|created|built) you|what can you do)\b", 10),
        (r"\b(?:tell me about|what is)\b.+\b(?:titan|sovereign)\b", 10),
        (r"\b(?:sovereign titan|meredosia)\b", 8),
        (r"\bhow does (?:titan|this system|sovereign) work\b", 8),
        (r"\b(?:what (?:models?|tools?|features?|capabilities?))\b.+\b(?:do you|does titan)\b", 7),
        (r"\b(?:hardware requirements?|supported platforms?|how.+get started)\b", 5),
    ],
    "docx": [
        (r"\b(?:create|write|generate|make|build)\b.+\b(?:word\s*doc|docx|\.docx)\b", 10),
        (r"\b(?:create|write|generate|make|build)\b.+\b(?:microsoft\s*(?:word|document))\b", 10),
        (r"\b(?:word\s*document|docx\s*file)\b", 8),
        (r"\b(?:create|write|generate)\b.+\b(?:document|report|memo)\b.+\b(?:about|on|for|regarding)\b", 6),
    ],
    "pdf": [
        (r"\b(?:create|generate|build)\b.+\bpdf\b", 8),
        (r"\bpdf\s*(?:document|file|report)\b", 7),
    ],
    "pptx": [
        (r"\b(?:create|generate|build|make)\b.+\b(?:presentation|powerpoint|pptx|slide\s*deck|slides)\b", 10),
        (r"\b(?:powerpoint|pptx|slide\s*deck)\b", 8),
    ],
    "xlsx": [
        (r"\b(?:create|generate|build|make)\b.+\b(?:spreadsheet|excel|xlsx)\b", 10),
        (r"\b(?:excel|xlsx|spreadsheet)\s*(?:file|document)?\b", 7),
    ],
    "frontend-design": [
        (r"\b(?:build|create|design|make)\b.+\b(?:website|landing\s*page|dashboard|web\s*(?:page|app|component|ui)|frontend)\b", 8),
        (r"\b(?:html|css|react|vue)\b.+\b(?:page|component|layout|design)\b", 6),
        (r"\bbeautif(?:y|ul)\b.+\b(?:ui|interface|page|website)\b", 6),
    ],
    "doc-coauthoring": [
        (r"\b(?:co-?author|collaborate)\b.+\b(?:doc|document|writing)\b", 10),
        (r"\b(?:write|draft|create)\b.+\b(?:proposal|spec|rfc|prd|design\s*doc|decision\s*doc|technical\s*spec)\b", 8),
        (r"\b(?:structured\s*(?:doc|document|writing)|doc\s*workflow)\b", 7),
    ],
    "algorithmic-art": [
        (r"\b(?:generative|algorithmic)\s*art\b", 10),
        (r"\bp5\.?js\b", 8),
        (r"\b(?:flow\s*field|particle\s*system|perlin\s*noise|generative\s*design)\b", 7),
    ],
    "canvas-design": [
        (r"\b(?:create|make|design)\b.+\b(?:poster|artwork|visual\s*art|canvas|flyer|banner)\b", 8),
        (r"\bdesign\s*philosophy\b", 6),
        (r"\b(?:png|pdf)\s*(?:art|poster|design)\b", 6),
    ],
    "mcp-builder": [
        (r"\bmcp\s*server\b", 10),
        (r"\bmodel\s*context\s*protocol\b", 10),
        (r"\b(?:build|create)\b.+\bmcp\b", 9),
    ],
    "internal-comms": [
        (r"\b3p\s*update\b", 10),
        (r"\b(?:internal\s*comms?|company\s*newsletter|status\s*report|leadership\s*update)\b", 8),
        (r"\b(?:incident\s*report|project\s*update)\b", 6),
    ],
    "theme-factory": [
        (r"\b(?:apply|choose|pick|select)\b.+\btheme\b", 8),
        (r"\btheme\s*(?:showcase|factory|maker)\b", 8),
        (r"\b(?:color\s*palette|font\s*pairing)\b.+\b(?:apply|choose|styling)\b", 6),
    ],
    "web-artifacts-builder": [
        (r"\b(?:react|shadcn)\b.+\b(?:artifact|component)\b", 8),
        (r"\bweb\s*artifact\b", 8),
        (r"\bbundle.+\bhtml\b", 6),
    ],
    "research": [
        (r"\b(?:research|investigate)\b.+\b(?:document|report|paper|write[\s-]*up)\b", 8),
        (r"\b(?:write|create|generate)\b.+\b(?:research\s*(?:document|report|paper))\b", 10),
        (r"\b(?:deep|comprehensive|thorough)\s*research\b", 8),
        (r"\b(?:research)\b.+\b(?:save|store|context|knowledge|expand)\b", 7),
        # Bare "research <topic>" — verb at start of query
        (r"^research\s+(?:the|a|an|how|what|why|about)?\s*\w", 6),
        (r"\b(?:look\s+into|find\s+out\s+about|deep\s+dive)\b", 6),
    ],
    "deep-pipeline": [
        # Matches deep analysis phase prompts — the phase_prompt text
        (r"\bresearch phase \d+ of \d+\b", 10),
        (r"\bdeep analysis\b", 8),
        (r"\b(?:data targets|research objectives)\b.+\b(?:find|gather|collect)\b", 7),
    ],
    "skill-creator": [
        (r"\b(?:create|write|build|make)\b.+\bskill\b", 8),
        (r"\bskill\s*(?:file|template|creator)\b", 8),
    ],
    "source-skill": [
        (r"\b(?:academic|scholarly|peer[\s-]*review(?:ed)?)\s*(?:source|paper|journal|article)", 8),
        (r"\b(?:find|search|look\s+for)\b.+\b(?:paper|study|citation|preprint)", 7),
        (r"\b(?:semantic\s*scholar|arxiv|pubmed|doaj|plos\s*one|medrxiv|biorxiv|ssrn)\b", 10),
        (r"\b(?:fact[\s-]*check|verify|cite|citation)\b", 6),
    ],
}

# ---------------------------------------------------------------------------
# Stop words excluded from keyword matching
# ---------------------------------------------------------------------------
_STOP_WORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "can", "to", "of", "in", "for", "on",
    "with", "at", "by", "from", "as", "and", "but", "or", "if", "this",
    "that", "these", "those", "it", "its", "i", "me", "my", "we", "our",
    "you", "your", "he", "she", "they", "them", "their", "what", "which",
    "who", "use", "skill", "whenever", "asked", "about", "also", "trigger",
    "includes", "questions", "like", "when", "user", "wants", "any", "not",
    "how", "than", "so", "just", "only", "very", "too", "more", "most",
    "some", "such", "no", "nor", "each", "every", "all", "both", "few",
    "other", "same", "into", "through", "during", "before", "after",
})


# ---------------------------------------------------------------------------
# SkillFile — parsed metadata for a single skill
# ---------------------------------------------------------------------------
class _SkillFile:
    """Metadata for a discovered skill file."""
    __slots__ = ("name", "description", "path", "keywords")

    def __init__(self, name: str, description: str, path: Path):
        self.name = name
        self.description = description.lower()
        self.path = path
        words = set(re.findall(r"[a-z][a-z0-9_-]+", self.description))
        self.keywords = words - _STOP_WORDS


# ---------------------------------------------------------------------------
# SkillRegistry
# ---------------------------------------------------------------------------
class SkillRegistry:
    """Discover skill files, match user queries, and return skill content.

    Usage::

        registry = SkillRegistry()
        content = registry.get_matched_content("create a word document about AI")
        # -> "SKILL GUIDANCE (docx):\n# DOCX creation, editing ..."
    """

    def __init__(self, skills_dir: Optional[Path] = None):
        self._skills_dir = skills_dir or _SKILLS_DIR
        self._skills: Dict[str, _SkillFile] = {}
        self._content_cache: Dict[str, str] = {}
        self._discover()

    # ---- Discovery --------------------------------------------------------

    def _discover(self) -> None:
        """Scan project root for skill files and parse their frontmatter."""
        seen: set = set()

        # Primary pattern: files ending with "skill.txt" or containing "skill"
        for path in sorted(self._skills_dir.glob("*skill*.txt")):
            if path.name in seen:
                continue
            seen.add(path.name)
            self._try_load(path)

        # Also load Skill.txt (document-creation — capital S, doesn't match *skill*)
        skill_txt = self._skills_dir / "Skill.txt"
        if skill_txt.exists() and skill_txt.name not in seen:
            self._try_load(skill_txt)

        logger.info(
            "SkillRegistry: discovered %d skills: %s",
            len(self._skills), list(self._skills.keys()),
        )

    def _try_load(self, path: Path) -> None:
        """Attempt to load a skill file."""
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
            name, desc = _parse_frontmatter(raw)
            if name and desc:
                self._skills[name] = _SkillFile(name, desc, path)
                logger.debug("Loaded skill '%s' from %s", name, path.name)
            else:
                logger.debug("Skipped %s — no valid frontmatter", path.name)
        except Exception as exc:
            logger.warning("Failed to load skill from %s: %s", path.name, exc)

    # ---- Matching ---------------------------------------------------------

    def match(self, query: str) -> Optional[str]:
        """Return the skill name best matching *query*, or ``None``.

        Uses a two-phase approach:
          1. Regex patterns for high-confidence matches (score >= 6.0).
          2. Keyword overlap with skill descriptions (score >= threshold).
        """
        if not query or not self._skills:
            return None

        query_lower = query.lower().strip()
        best_name: Optional[str] = None
        best_score = 0.0

        # Phase 1: regex patterns
        for skill_name, patterns in _SKILL_PATTERNS.items():
            if skill_name not in self._skills:
                continue
            for pattern_str, weight in patterns:
                try:
                    if re.search(pattern_str, query_lower):
                        if weight > best_score:
                            best_score = weight
                            best_name = skill_name
                except re.error:
                    continue

        if best_name and best_score >= 6.0:
            logger.debug(
                "Skill matched via regex: '%s' (score=%.1f)", best_name, best_score,
            )
            return best_name

        # Phase 2: keyword overlap fallback
        query_words = set(re.findall(r"[a-z][a-z0-9_-]+", query_lower))
        query_words -= _STOP_WORDS

        if not query_words:
            return None

        for name, skill in self._skills.items():
            score = 0.0
            overlap = query_words & skill.keywords
            score += len(overlap) * 1.5

            # Bonus for longer words matching (more specific)
            for word in overlap:
                if len(word) >= 6:
                    score += 1.0

            if score > best_score:
                best_score = score
                best_name = name

        if best_name and best_score >= _KEYWORD_THRESHOLD:
            logger.debug(
                "Skill matched via keywords: '%s' (score=%.1f)", best_name, best_score,
            )
            return best_name

        return None

    # ---- Content retrieval ------------------------------------------------

    def get_content(self, name: str) -> str:
        """Load and return skill content for prompt injection.

        Returns the skill body (frontmatter stripped) truncated to
        ``_MAX_SKILL_CHARS`` with a note about the full file path.
        """
        if name in self._content_cache:
            return self._content_cache[name]

        skill = self._skills.get(name)
        if not skill:
            return ""

        try:
            raw = skill.path.read_text(encoding="utf-8", errors="replace")
            # Strip YAML frontmatter
            content = re.sub(
                r"^---\s*\n.*?\n---\s*\n?", "", raw, count=1, flags=re.DOTALL,
            ).strip()

            if len(content) > _MAX_SKILL_CHARS:
                # Truncate at a line boundary
                content = content[:_MAX_SKILL_CHARS].rsplit("\n", 1)[0]
                content += (
                    f"\n\n[Skill content truncated. Full instructions in "
                    f"{skill.path.name} — use file_read to load if needed.]"
                )

            result = f"SKILL GUIDANCE ({skill.name}):\n{content}"
            self._content_cache[name] = result
            return result
        except Exception as exc:
            logger.warning("Failed to read skill '%s': %s", name, exc)
            return ""

    def get_matched_content(self, query: str) -> str:
        """One-shot: match *query* to a skill and return its content, or ``''``."""
        name = self.match(query)
        return self.get_content(name) if name else ""

    # ---- Introspection ----------------------------------------------------

    @property
    def skill_names(self) -> List[str]:
        """Return names of all discovered skills."""
        return list(self._skills.keys())

    @property
    def skill_count(self) -> int:
        return len(self._skills)

    def reload(self) -> int:
        """Re-scan for skill files and clear cache. Returns count discovered."""
        self._skills.clear()
        self._content_cache.clear()
        self._discover()
        return len(self._skills)


# ---------------------------------------------------------------------------
# Frontmatter parser
# ---------------------------------------------------------------------------
def _parse_frontmatter(text: str) -> Tuple[str, str]:
    """Extract ``name`` and ``description`` from YAML frontmatter.

    Handles both quoted and unquoted values, single-line and multi-line.
    """
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return ("", "")

    fm = m.group(1)

    # Extract name
    name = ""
    nm = re.search(r"^name:\s*(.+)", fm, re.MULTILINE)
    if nm:
        name = nm.group(1).strip().strip("\"'")

    # Extract description — may be quoted and span the full line
    desc = ""
    dm = re.search(
        r'^description:\s*["\']?(.*?)(?:["\']?\s*$)',
        fm,
        re.MULTILINE,
    )
    if dm:
        desc = dm.group(1).strip().strip("\"'")

    # If description is empty, try grabbing everything after 'description:'
    # up to the next top-level key or end of frontmatter
    if not desc:
        dm2 = re.search(
            r"^description:\s*(.*?)(?=\n[a-z]+:|\Z)",
            fm,
            re.DOTALL | re.MULTILINE,
        )
        if dm2:
            desc = dm2.group(1).strip().strip("\"'")

    return (name, desc)
