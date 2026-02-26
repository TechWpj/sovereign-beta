"""ObservationDistiller — intelligent observation compression for the ReAct loop.

When a tool observation exceeds the threshold (3000 chars), this module
sends it through a small model with an extraction prompt to pull out
only the relevant information. Falls back to simple truncation on failure.
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger("ObservationDistiller")

# Observations shorter than this are returned as-is.
DISTILL_THRESHOLD = 3000

# Max output from the distillation model.
DISTILL_MAX_TOKENS = 400

_DISTILL_PROMPT = """\
You are a data extraction assistant. The user ran a tool and got a long output.
Extract ONLY the information relevant to their task. Be concise — bullet points preferred.
Discard boilerplate, repeated data, and irrelevant details.

Tool: {tool_name}
User's task: {task}

Raw output (truncated to first 6000 chars):
{observation}

Extracted relevant information:"""


class ObservationDistiller:
    """Compress long tool observations using a small language model.

    Args:
        model: A model backend with a ``generate(prompt, system, ...)`` method.
               Typically the coding specialist (DeepSeek-Coder 1.3B) which is
               already loaded — no extra VRAM.
    """

    def __init__(self, model=None):
        self._model = model

    def distill(self, observation: str, tool_name: str = "",
                task: str = "") -> Optional[str]:
        """Attempt intelligent distillation of a long observation.

        Returns the distilled text, or None if distillation fails or
        is not available (caller should fall back to truncation).
        """
        if len(observation) <= DISTILL_THRESHOLD:
            return observation

        if not self._model:
            return None

        # Cap the input to the model to avoid exceeding its context window
        capped = observation[:6000]

        prompt = _DISTILL_PROMPT.format(
            tool_name=tool_name or "unknown",
            task=task[:200] if task else "unknown",
            observation=capped,
        )

        try:
            result = self._model.generate(
                prompt=prompt,
                system="You extract relevant data from tool outputs. Be concise.",
                temperature=0.1,
                max_tokens=DISTILL_MAX_TOKENS,
            )
            if result and len(result.strip()) > 20:
                logger.debug(
                    "Distilled %d chars -> %d chars",
                    len(observation), len(result),
                )
                return result.strip()
        except Exception as exc:
            logger.debug("Distillation model failed: %s", exc)

        return None
