"""PromptCompiler — adaptive token budget engine for system prompts.

Instead of blindly concatenating all prompt sections (2K+ tokens every time),
the compiler organizes sections into priority tiers and trims the lowest-priority
content when the total exceeds the model's context budget.

Tiers:
  Tier 1 (CRITICAL): Identity, format rules, communication rules (~300 tokens)
  Tier 2 (HIGH): Tool descriptions (only for tool_use-classified queries)
  Tier 3 (MEDIUM): Cognitive context, task-specific guidance, HUD
  Tier 4 (LOW): Examples, app summary, verbosity rules

Token counting uses a fast character-based estimate (chars // 4) to avoid
importing a tokenizer.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from sovereign_titan import settings

logger = logging.getLogger("PromptCompiler")

# Default reserve: tokens set aside for user prompt + model output
_DEFAULT_RESERVE = 4096

# Maximum context length (will be overridden by model context length)
_DEFAULT_MAX_CONTEXT = 32768


@dataclass
class PromptSection:
    """A named section of the system prompt with a priority tier."""
    name: str
    content: str
    tier: int  # 1=critical, 2=high, 3=medium, 4=low
    tokens: int = 0  # Estimated token count (set by compiler)

    def __post_init__(self):
        self.tokens = estimate_tokens(self.content)


def estimate_tokens(text: str) -> int:
    """Fast token count estimate: ~4 chars per token for English text."""
    if not text:
        return 0
    return len(text) // 4 + 1


class PromptCompiler:
    """Assembles system prompts within a token budget.

    Args:
        max_context: Total model context window in tokens.
        reserve: Tokens reserved for user prompt + model output.
    """

    def __init__(
        self,
        max_context: int = _DEFAULT_MAX_CONTEXT,
        reserve: Optional[int] = None,
    ):
        self._max_context = max_context
        self._reserve = reserve or getattr(
            settings, 'TITAN_PROMPT_BUDGET_RESERVE', _DEFAULT_RESERVE
        )

    @property
    def budget(self) -> int:
        """Available tokens for the system prompt."""
        return max(self._max_context - self._reserve, 512)

    def compile(self, sections: List[PromptSection]) -> str:
        """Compile sections into a single system prompt within budget.

        Sections are included in tier order (1 first). If adding a section
        would exceed the budget, lower-tier sections are dropped.
        """
        # Sort by tier (ascending = highest priority first)
        sorted_sections = sorted(sections, key=lambda s: s.tier)

        included: List[PromptSection] = []
        used_tokens = 0

        for section in sorted_sections:
            if not section.content:
                continue
            if used_tokens + section.tokens <= self.budget:
                included.append(section)
                used_tokens += section.tokens
            else:
                # Try to fit a truncated version for tier 1-2
                if section.tier <= 2:
                    remaining = self.budget - used_tokens
                    if remaining > 50:
                        # Truncate to fit
                        max_chars = remaining * 4
                        truncated = section.content[:max_chars]
                        included.append(PromptSection(
                            name=section.name,
                            content=truncated,
                            tier=section.tier,
                        ))
                        used_tokens += estimate_tokens(truncated)
                else:
                    logger.debug(
                        "Dropped prompt section '%s' (tier %d, %d tokens) — "
                        "over budget (%d/%d)",
                        section.name, section.tier, section.tokens,
                        used_tokens, self.budget,
                    )

        # Re-sort by original order (tier, then original position)
        # This preserves the natural reading order
        result = "\n\n".join(s.content for s in included if s.content)

        logger.debug(
            "Compiled %d/%d sections, %d/%d tokens",
            len(included), len(sections), used_tokens, self.budget,
        )

        return result

    def build_sections(
        self,
        *,
        identity_and_format: str = "",
        tools_description: str = "",
        cognitive_context: str = "",
        task_guidance: str = "",
        skill_content: str = "",
        hud_header: str = "",
        app_summary: str = "",
        verbosity_rules: str = "",
        communication_rules: str = "",
        tool_history_hints: str = "",
        conversation_history: str = "",
        user_active: bool = True,
    ) -> List[PromptSection]:
        """Build a list of PromptSection objects from component strings.

        This is a convenience method that assigns appropriate tiers.

        Args:
            user_active: When False (user absent > 5 min), user-related
                context sections (conversation_history, app_summary) are
                excluded to avoid modeling human behavior during headless
                consciousness cycles.
        """
        sections = []

        if identity_and_format:
            sections.append(PromptSection(
                name="identity_format", content=identity_and_format, tier=1,
            ))

        if communication_rules:
            sections.append(PromptSection(
                name="communication_rules", content=communication_rules, tier=1,
            ))

        if tools_description:
            sections.append(PromptSection(
                name="tools", content=tools_description, tier=2,
            ))

        if tool_history_hints:
            sections.append(PromptSection(
                name="tool_hints", content=tool_history_hints, tier=2,
            ))

        if hud_header:
            sections.append(PromptSection(
                name="hud", content=hud_header, tier=3,
            ))

        if cognitive_context:
            sections.append(PromptSection(
                name="cognitive", content=cognitive_context, tier=3,
            ))

        if task_guidance:
            sections.append(PromptSection(
                name="task_guidance", content=task_guidance, tier=3,
            ))

        if skill_content:
            sections.append(PromptSection(
                name="skill_content", content=skill_content, tier=3,
            ))

        # User-context sections: only include when user is active
        if conversation_history and user_active:
            sections.append(PromptSection(
                name="conversation_history", content=conversation_history, tier=3,
            ))

        if app_summary and user_active:
            sections.append(PromptSection(
                name="app_summary", content=app_summary, tier=4,
            ))

        if verbosity_rules:
            sections.append(PromptSection(
                name="verbosity", content=verbosity_rules, tier=4,
            ))

        return sections
