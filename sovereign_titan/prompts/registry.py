"""PromptRegistry — maps TaskClassifier categories to prompt_library/*.md files."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger("PromptRegistry")

# Category → filename mapping
_CATEGORY_FILES: Dict[str, str] = {
    "tool_use": "tool_use.md",
    "code": "coding.md",
    "creative": "creative_writing.md",
    "analysis": "analysis.md",
    "math": "math_science.md",
    "simple": "simple_qa.md",
    "general": "general.md",
    # Extended categories (Improvement 6)
    "medical": "medical_health.md",
    "legal": "legal_drafting.md",
    "professional_doc": "professional_documents.md",
    "email": "email_communication.md",
    "research": "research_sourcing.md",
    "education": "education_tutoring.md",
    "technical_writing": "technical_writing.md",
    "data_extraction": "data_extraction.md",
    "opinion": "opinion.md",
    "external_ai": "external_ai.md",
    # Skill-triggered categories
    "product_info": "simple_qa.md",
    "document_creation": "professional_documents.md",
}

# Default prompt library directory (project root / prompt_library)
_DEFAULT_LIBRARY_DIR = Path(__file__).resolve().parent.parent.parent / "prompt_library"


class PromptRegistry:
    """Load and cache task-specific prompt fragments from markdown files.

    Usage::

        registry = PromptRegistry()
        guidance = registry.get_prompt("code")  # -> str from coding.md
    """

    def __init__(self, library_dir: Optional[Path] = None):
        self._library_dir = library_dir or _DEFAULT_LIBRARY_DIR
        self._cache: Dict[str, str] = {}

    def get_prompt(self, category: str) -> str:
        """Return the prompt fragment for *category*, or '' if not found."""
        if category in self._cache:
            return self._cache[category]

        filename = _CATEGORY_FILES.get(category)
        if not filename:
            # Fall through to general.md
            filename = _CATEGORY_FILES.get("general", "general.md")

        path = self._library_dir / filename
        try:
            text = path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            logger.debug("Prompt file not found: %s", path)
            text = ""
        except Exception as exc:
            logger.warning("Failed to read prompt file %s: %s", path, exc)
            text = ""

        self._cache[category] = text
        return text

    def reload(self) -> int:
        """Clear cache and reload all known prompt files. Returns count loaded."""
        self._cache.clear()
        loaded = 0
        for category in _CATEGORY_FILES:
            content = self.get_prompt(category)
            if content:
                loaded += 1
        return loaded
