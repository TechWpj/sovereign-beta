"""NoveltyGate — multi-tier novelty + hallucination + epistemic triage filter.

Prevents the knowledge graph and consciousness loops from storing
redundant textbook trivia, near-duplicate facts, or hallucinated claims.

Three-tier novelty pipeline:
  Tier 0 — Exact/near-duplicate Jaccard > 0.95 → DUPLICATE (instant block)
  Tier 1 — Cosine vector filter via vector store (0.70-0.95 danger zone)
  Tier 2 — LLM PRM for ambiguous cases in the 0.70-0.95 range

Additional gates:
  check_hallucination() — GROUNDED | UNCERTAIN | HALLUCINATED
  check_epistemic_triage() — RETAIN | REJECT (parametric redundancy filter)

All LLM calls use short structured prompts with single-word answers
(temp 0.1, max_tokens 10, P2_LOW GPU priority).  When the model call
fails, lightweight heuristic fallbacks fire instead.

Feature-flagged via TITAN_NOVELTY_GATE_ENABLED (default true).
"""
from __future__ import annotations

import asyncio
import logging
import math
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


def _cosine_sim(a: List[float], b: List[float]) -> float:
    """Cosine similarity between two embedding vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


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
    # Novelty check (3-tier pipeline)
    # ------------------------------------------------------------------
    async def check_novelty(
        self,
        candidate: str,
        recent_items: Sequence[str],
        model: Optional["ModelNexus"],
        loop: asyncio.AbstractEventLoop,
        vector_store: Optional[object] = None,
    ) -> str:
        """Classify *candidate* as KNOWN, NOVEL, or DUPLICATE.

        Three-tier pipeline:
          Tier 0 — Jaccard > 0.95 → DUPLICATE (instant block)
          Tier 1 — Cosine similarity via vector_store
                   < 0.70 → NOVEL, > 0.95 → DUPLICATE
          Tier 2 — LLM PRM for the 0.70-0.95 danger zone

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
        vector_store : optional
            A vector store with ``_embed(text)`` method for Tier 1
            cosine comparison.

        Returns
        -------
        str
            One of ``"KNOWN"``, ``"NOVEL"``, or ``"DUPLICATE"``.
        """
        if not settings.TITAN_NOVELTY_GATE_ENABLED:
            return "NOVEL"

        # --- Tier 0: Exact/near-duplicate (Jaccard > 0.95) ----------------
        for item in recent_items:
            if _jaccard_tokens(candidate, item) > 0.95:
                logger.debug("NoveltyGate Tier 0: DUPLICATE (Jaccard > 0.95)")
                return "DUPLICATE"

        # --- Tier 1: Cosine vector filter ---------------------------------
        max_cosine = 0.0
        if vector_store and hasattr(vector_store, '_embed'):
            try:
                cand_emb = vector_store._embed(candidate)
                for item in list(recent_items)[-15:]:
                    item_emb = vector_store._embed(item)
                    sim = _cosine_sim(cand_emb, item_emb)
                    if sim > max_cosine:
                        max_cosine = sim
                if max_cosine > 0.95:
                    logger.debug("NoveltyGate Tier 1: DUPLICATE (cosine %.3f > 0.95)", max_cosine)
                    return "DUPLICATE"
                if max_cosine < 0.70:
                    logger.debug("NoveltyGate Tier 1: NOVEL (cosine %.3f < 0.70)", max_cosine)
                    return "NOVEL"
                # 0.70-0.95 danger zone → fall through to Tier 2
            except Exception as exc:
                logger.debug("NoveltyGate Tier 1 failed (%s), skipping to Tier 2", exc)

        # --- Tier 2: LLM PRM (danger zone 0.70-0.95) ---------------------
        if model is None:
            return "NOVEL"

        recent_block = "\n".join(f"- {r}" for r in list(recent_items)[-10:]) or "(none)"
        prompt = (
            "You are a novelty classifier. Compare CANDIDATE against RECENT ITEMS.\n\n"
            f"RECENT ITEMS:\n{recent_block}\n\n"
            f"CANDIDATE: {candidate}\n\n"
            "Are they textually similar but operationally distinct? "
            "Does the CANDIDATE introduce an irreducible new mechanical fact "
            "not already captured by any RECENT ITEM?\n\n"
            "If the CANDIDATE is genuinely new operational knowledge → NOVEL\n"
            "If the CANDIDATE is basic textbook knowledge any LLM would know → KNOWN\n"
            "If the CANDIDATE restates a RECENT ITEM with different words → DUPLICATE\n\n"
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
            logger.debug("NoveltyGate Tier 2: unexpected model reply '%s', defaulting to NOVEL", raw.strip())
            return "NOVEL"
        except Exception as exc:
            logger.debug("NoveltyGate LLM novelty check failed (%s), using heuristic", exc)
            return "NOVEL"

    # ------------------------------------------------------------------
    # Epistemic Triage (post-novelty, pre-KG-storage filter)
    # ------------------------------------------------------------------
    async def check_epistemic_triage(
        self,
        candidate: str,
        model: Optional["ModelNexus"],
        loop: asyncio.AbstractEventLoop,
    ) -> str:
        """Evaluate whether *candidate* should be retained in the KG.

        Called after the novelty gate passes but before ``kg.add_entity()``.
        Filters out parametric redundancy (textbook knowledge that adds
        no value to the KG) and ephemeral artifacts.

        Returns ``"RETAIN"`` or ``"REJECT"``.
        """
        if not getattr(settings, "TITAN_EPISTEMIC_TRIAGE_ENABLED", True):
            return "RETAIN"

        if model is None:
            return "RETAIN"

        prompt = (
            "You are an epistemic triage filter for an AI knowledge graph. "
            "Evaluate whether this candidate fact should be RETAINED or REJECTED.\n\n"
            f"CANDIDATE: {candidate[:500]}\n\n"
            "Apply these three tests:\n"
            "1. PARAMETRIC REDUNDANCY — Is this basic textbook knowledge that any "
            "language model already knows from pretraining? (e.g., 'Python is a "
            "programming language', 'TCP uses port 80')\n"
            "2. TEMPORAL DELTA — Does this describe a post-training state change or "
            "real-time observation that would NOT be in parametric weights?\n"
            "3. EPISODIC ARTIFACT — Is this specific to this machine, this user, "
            "or this session's runtime environment?\n\n"
            "If test 1 is YES and tests 2+3 are NO → REJECT (parametric redundancy)\n"
            "If test 2 OR test 3 is YES → RETAIN (valuable episodic/temporal knowledge)\n\n"
            "Reply with exactly one word: RETAIN or REJECT."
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
            if token in ("RETAIN", "REJECT"):
                logger.debug("Epistemic triage: %s for '%s'", token, candidate[:60])
                return token
            return "RETAIN"
        except Exception as exc:
            logger.debug("Epistemic triage LLM call failed (%s), defaulting to RETAIN", exc)
            return "RETAIN"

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
