"""ObservationDistiller — intelligent observation compression for the ReAct loop.

When a tool observation exceeds the threshold (3000 chars), this module
sends it through a small model with an extraction prompt to pull out
only the relevant information. Falls back to simple truncation on failure.

Enhanced with:
  - Tool-specific extraction templates
  - Higher caps (600 tokens, 12000 input chars)
  - Confidence scoring to reject hallucinated distillations
"""
from __future__ import annotations

import logging
import re
from typing import Dict, Optional

logger = logging.getLogger("ObservationDistiller")

# Observations shorter than this are returned as-is.
DISTILL_THRESHOLD = 3000

# Max output from the distillation model.
DISTILL_MAX_TOKENS = 600

# Max input chars fed to the distillation model.
DISTILL_INPUT_CAP = 12000

# Minimum confidence (word overlap ratio) for distilled output.
DISTILL_MIN_CONFIDENCE = 0.25

_NO_DATA_MARKER = "[NO RELEVANT DATA FOUND]"

# ---------------------------------------------------------------------------
# Tool-specific extraction templates
# ---------------------------------------------------------------------------

_TOOL_TEMPLATES: Dict[str, str] = {
    "web_search": (
        "Extract the top search results relevant to the user's query.\n"
        "For each result, include: title, URL, and a one-line summary.\n"
        "Discard ads, navigation elements, and irrelevant results.\n"
        "If results contain a direct answer (date, number, name), state it first."
    ),
    "system_map": (
        "Extract the specific system information requested.\n"
        "Include exact values (versions, counts, paths, sizes).\n"
        "Discard verbose headers and formatting."
    ),
    "web_fetch": (
        "Extract the main content from the fetched web page.\n"
        "Discard navigation, ads, footers, and boilerplate HTML.\n"
        "Preserve key data: names, numbers, dates, facts.\n"
        "If the page contains a table, preserve its structure."
    ),
    "file_read": (
        "Summarize the key content of the file.\n"
        "For code: note the main classes/functions and their purpose.\n"
        "For data: note the structure, row count, and key fields.\n"
        "For text: extract the main points."
    ),
    "browser_interact": (
        "Extract the visible page content and interactive elements.\n"
        "Note button labels, form fields, links, and their text.\n"
        "If results show page state, describe what is currently visible."
    ),
    "system_control": (
        "Report the outcome of the system action.\n"
        "Include: what happened, any output/errors, and current state.\n"
        "Strip verbose process output and keep only the result."
    ),
    "academic_search": (
        "Extract the most relevant academic paper results.\n"
        "For each paper: title, source, year, URL, and key finding.\n"
        "Prioritize papers with highest citation counts or most recent dates."
    ),
    "_default": (
        "Extract ONLY the information relevant to the user's task.\n"
        "Be concise — bullet points preferred.\n"
        "Discard boilerplate, repeated data, and irrelevant details."
    ),
}

_DISTILL_PROMPT = """\
You are a data extraction assistant. The user ran a tool and got a long output.
{template}

CRITICAL: If the exact information requested is NOT present in the text, you MUST \
output strictly `[NO RELEVANT DATA FOUND]`. Do not infer, guess, or summarize \
other information.

Tool: {tool_name}
User's task: {task}

Raw output (truncated to first {cap} chars):
{observation}

Extracted relevant information:"""


def _estimate_confidence(distilled: str, original: str) -> float:
    """Word-overlap heuristic: fraction of significant distilled terms found in original.

    Significant terms are words with >4 characters. A high overlap means the
    distilled output is grounded in the original; low overlap suggests hallucination.
    """
    # Extract significant terms from distilled output
    distilled_words = set(
        w.lower() for w in re.findall(r'\b\w+\b', distilled)
        if len(w) > 4
    )

    if not distilled_words:
        return 1.0  # No significant terms = trivially grounded

    # If the original has very few distinct significant words relative to its
    # length (e.g. binary data, repeated characters, hex dumps), skip the
    # confidence check — the model is doing its best with opaque input.
    original_words = set(
        w.lower() for w in re.findall(r'\b\w+\b', original[:6000])
        if len(w) > 4
    )
    if len(original_words) < 5:
        return 1.0

    original_lower = original.lower()
    found = sum(1 for w in distilled_words if w in original_lower)
    return found / len(distilled_words)


class ObservationDistiller:
    """Compress long tool observations using a small language model.

    Args:
        model: A model backend with a ``generate(prompt, system, ...)`` method.
               Typically the reasoning specialist (Phi-4-mini, 32K context)
               for better comprehension.
    """

    def __init__(self, model=None):
        self._model = model

    def distill(self, observation: str, tool_name: str = "",
                task: str = "") -> Optional[str]:
        """Attempt intelligent distillation of a long observation.

        Returns the distilled text, or None if distillation fails,
        confidence is too low, or the model is not available
        (caller should fall back to truncation).
        """
        if len(observation) <= DISTILL_THRESHOLD:
            return observation

        if not self._model:
            return None

        # Cap the input to the model
        capped = observation[:DISTILL_INPUT_CAP]

        # Select tool-specific template
        template = _TOOL_TEMPLATES.get(tool_name, _TOOL_TEMPLATES["_default"])

        prompt = _DISTILL_PROMPT.format(
            template=template,
            tool_name=tool_name or "unknown",
            task=task[:200] if task else "unknown",
            cap=DISTILL_INPUT_CAP,
            observation=capped,
        )

        try:
            result = self._model.generate(
                prompt=prompt,
                system="You extract relevant data from tool outputs. Be concise. "
                       "If the requested information is not present, output exactly: "
                       "[NO RELEVANT DATA FOUND]",
                temperature=0.05,
                max_tokens=DISTILL_MAX_TOKENS,
            )
            if result and result.strip():
                stripped = result.strip()
                # Null-state check: if the model found no relevant data,
                # return None so the caller drops this chunk entirely.
                if _NO_DATA_MARKER in stripped:
                    logger.debug(
                        "Distiller returned no-data marker for %d char observation",
                        len(observation),
                    )
                    return None
                if len(stripped) > 20:
                    # Confidence check: reject hallucinated distillations
                    confidence = _estimate_confidence(stripped, observation)
                    logger.debug(
                        "Distilled %d chars -> %d chars (confidence=%.2f)",
                        len(observation), len(stripped), confidence,
                    )
                    if confidence < DISTILL_MIN_CONFIDENCE:
                        logger.debug(
                            "Distillation confidence %.2f below threshold %.2f — "
                            "falling back to truncation",
                            confidence, DISTILL_MIN_CONFIDENCE,
                        )
                        return None
                    return stripped
        except Exception as exc:
            logger.debug("Distillation model failed: %s", exc)

        return None
