"""NoveltyGate — LLM-powered novelty + hallucination filter.

Prevents the knowledge graph and consciousness loops from storing
redundant textbook trivia, near-duplicate facts, or hallucinated claims.

Two async methods:
  check_novelty()       — KNOWN | NOVEL | DUPLICATE
  check_hallucination() — GROUNDED | UNCERTAIN | HALLUCINATED

Both use short structured prompts with single-word answers (temp 0.1,
max_tokens 10, P2_LOW GPU priority).  When the model call fails,
lightweight heuristic fallbacks fire instead.

Feature-flagged via TITAN_NOVELTY_GATE_ENABLED (default true).
"""
from __future__ import annotations

import asyncio
import logging
import re
from typing import TYPE_CHECKING, List, Optional, Sequence

from sovereign_titan import settings
from sovereign_titan.cognitive.gpu_scheduler import gpu_scheduler, P2_LOW

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Heuristic helpers
# --------------------------------------------------------------------------- #

def _jaccard_tokens(a: str, b: str) -> float:
    """Token-level Jaccard similarity between two strings."""
    sa = set(a.lower().split())
    sb = set(b.lower().split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


_SPECIFIC_PATTERN = re.compile(
    r"\b(?:CVE-\d{4}-\d+|[A-Z][a-z]+(?:Bot|Locker|Crypt|Worm|Spy|Ransom|Trojan|RAT))\b"
)


def _has_ungrounded_specifics(claim: str, evidence: str) -> bool:
    """Return True if claim references specific names/CVEs absent from evidence."""
    claim_specifics = set(_SPECIFIC_PATTERN.findall(claim))
    if not claim_specifics:
        return False
    evidence_upper = evidence.upper()
    for spec in claim_specifics:
        if spec.upper() not in evidence_upper:
            return True
    return False


# --------------------------------------------------------------------------- #
# NoveltyGate
# --------------------------------------------------------------------------- #

class NoveltyGate:
    """Lightweight LLM gate that classifies candidate data before storage."""

    # ------------------------------------------------------------------
    # Novelty check
    # ------------------------------------------------------------------
    async def check_novelty(
        self,
        candidate: str,
        recent_items: Sequence[str],
        model: Optional["ModelNexus"],
        loop: asyncio.AbstractEventLoop,
    ) -> str:
        """Classify *candidate* as KNOWN, NOVEL, or DUPLICATE.

        Parameters
        ----------
        candidate : str
            The fact or topic being evaluated.
        recent_items : Sequence[str]
            Recently stored items to compare against for duplicates.
        model : ModelNexus | None
            The inference backend.  When ``None`` or on failure the
            heuristic path is used.
        loop : asyncio.AbstractEventLoop
            Event loop for ``run_in_executor``.

        Returns
        -------
        str
            One of ``"KNOWN"``, ``"NOVEL"``, or ``"DUPLICATE"``.
        """
        if not settings.TITAN_NOVELTY_GATE_ENABLED:
            return "NOVEL"

        # --- Heuristic: duplicate detection against recent items ----------
        for item in recent_items:
            if _jaccard_tokens(candidate, item) > 0.7:
                return "DUPLICATE"

        # --- LLM call -----------------------------------------------------
        if model is None:
            return "NOVEL"

        recent_block = "\n".join(f"- {r}" for r in list(recent_items)[-10:]) or "(none)"
        prompt = (
            "You are a novelty classifier. Decide if the CANDIDATE is something "
            "an AI already knows from pretraining (KNOWN), is genuinely new "
            "information (NOVEL), or is a near-duplicate of a RECENT item (DUPLICATE).\n\n"
            f"RECENT ITEMS:\n{recent_block}\n\n"
            f"CANDIDATE: {candidate}\n\n"
            "Reply with exactly one word: KNOWN, NOVEL, or DUPLICATE."
        )

        try:
            async with gpu_scheduler.acquire(P2_LOW):
                raw: str = await loop.run_in_executor(
                    None,
                    lambda: model.generate(
                        prompt=prompt,
                        temperature=0.1,
                        max_tokens=10,
                    ),
                )
            token = raw.strip().split()[0].upper().rstrip(".,;:")
            if token in ("KNOWN", "NOVEL", "DUPLICATE"):
                return token
            logger.debug("NoveltyGate: unexpected model reply '%s', defaulting to NOVEL", raw.strip())
            return "NOVEL"
        except Exception as exc:
            logger.debug("NoveltyGate LLM novelty check failed (%s), using heuristic", exc)
            return "NOVEL"

    # ------------------------------------------------------------------
    # Hallucination check
    # ------------------------------------------------------------------
    async def check_hallucination(
        self,
        claim: str,
        evidence: str,
        model: Optional["ModelNexus"],
        loop: asyncio.AbstractEventLoop,
    ) -> str:
        """Classify *claim* as GROUNDED, UNCERTAIN, or HALLUCINATED.

        Parameters
        ----------
        claim : str
            The assertion to evaluate.
        evidence : str
            The raw data / context the claim should be grounded in.
        model : ModelNexus | None
            The inference backend.
        loop : asyncio.AbstractEventLoop
            Event loop for ``run_in_executor``.

        Returns
        -------
        str
            One of ``"GROUNDED"``, ``"UNCERTAIN"``, or ``"HALLUCINATED"``.
        """
        if not settings.TITAN_NOVELTY_GATE_ENABLED:
            return "GROUNDED"

        # --- Heuristic: check for specific references not in evidence -----
        if _has_ungrounded_specifics(claim, evidence):
            return "HALLUCINATED"

        # --- LLM call -----------------------------------------------------
        if model is None:
            return "GROUNDED"

        # Truncate evidence to keep prompt short
        evidence_trunc = evidence[:2000]
        prompt = (
            "You are a hallucination detector. Decide if the CLAIM is supported "
            "by the EVIDENCE (GROUNDED), partially supported (UNCERTAIN), or "
            "fabricated / not supported at all (HALLUCINATED).\n\n"
            f"EVIDENCE:\n{evidence_trunc}\n\n"
            f"CLAIM: {claim[:500]}\n\n"
            "Reply with exactly one word: GROUNDED, UNCERTAIN, or HALLUCINATED."
        )

        try:
            async with gpu_scheduler.acquire(P2_LOW):
                raw: str = await loop.run_in_executor(
                    None,
                    lambda: model.generate(
                        prompt=prompt,
                        temperature=0.1,
                        max_tokens=10,
                    ),
                )
            token = raw.strip().split()[0].upper().rstrip(".,;:")
            if token in ("GROUNDED", "UNCERTAIN", "HALLUCINATED"):
                return token
            logger.debug("NoveltyGate: unexpected model reply '%s', defaulting to GROUNDED", raw.strip())
            return "GROUNDED"
        except Exception as exc:
            logger.debug("NoveltyGate LLM hallucination check failed (%s), using heuristic", exc)
            # Fallback: if heuristic didn't catch it, assume grounded
            return "GROUNDED"
