"""Semantic Tool Routing — embedding-based tool matching and task classification.

Uses sentence-transformers (all-MiniLM-L6-v2, ~80MB, CPU) to:
  1. Match user queries to the most relevant tools via cosine similarity.
  2. Classify tasks into categories using a hybrid semantic+regex approach.
  3. Auto-correct invalid tool names to the nearest valid tool.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan import settings

logger = logging.getLogger("SemanticRouting")


class SemanticToolMatcher:
    """Matches user queries to tools via embedding cosine similarity."""

    def __init__(self, tool_registry: Any) -> None:
        self._registry = tool_registry
        self._model: Any = None
        self._tool_embeddings: Dict[str, Any] = {}
        self._tool_texts: Dict[str, str] = {}
        self._initialized = False

    def initialize(self) -> bool:
        """Pre-compute embeddings for all tool descriptions.

        Returns True on success, False if sentence-transformers unavailable.
        """
        if self._initialized:
            return True

        try:
            from sovereign_titan.routing.embedding_pool import get_shared_model, encode
        except ImportError:
            logger.warning("embedding_pool not available")
            return False

        try:
            self._model = get_shared_model()
            if self._model is None:
                logger.warning("sentence-transformers not installed — semantic routing disabled")
                return False

            # Build text descriptions for each tool
            for name, tool in self._registry.tools.items():
                desc = getattr(tool, "description", name)
                self._tool_texts[name] = f"{name}: {desc}"

            # Batch encode all tool descriptions
            texts = list(self._tool_texts.values())
            names = list(self._tool_texts.keys())
            embeddings = encode(texts, model=self._model)

            for i, name in enumerate(names):
                self._tool_embeddings[name] = embeddings[i]

            self._initialized = True
            logger.info("Pre-computed embeddings for %d tools", len(names))
            return True

        except Exception as exc:
            logger.warning("Semantic tool matcher init failed: %s", exc)
            return False

    def suggest_tools(self, query: str, top_k: int = 3) -> List[Tuple[str, float]]:
        """Return top-k tools most relevant to the query.

        Returns list of (tool_name, cosine_similarity) tuples, sorted by
        descending similarity.
        """
        if not self._initialized or self._model is None:
            return []

        try:
            from sentence_transformers import util as st_util
            from sovereign_titan.routing.embedding_pool import encode

            query_emb = encode(query, model=self._model)
            scores: List[Tuple[str, float]] = []

            for name, tool_emb in self._tool_embeddings.items():
                sim = float(st_util.cos_sim(query_emb, tool_emb)[0][0])
                scores.append((name, sim))

            scores.sort(key=lambda x: x[1], reverse=True)
            return scores[:top_k]

        except Exception as exc:
            logger.debug("suggest_tools failed: %s", exc)
            return []

    def find_nearest_tool(self, tool_name_guess: str) -> Optional[str]:
        """Find the closest valid tool name for a model-guessed name.

        Returns the best match if similarity > 0.5, else None.
        """
        if not self._initialized or self._model is None:
            return None

        try:
            from sentence_transformers import util as st_util
            from sovereign_titan.routing.embedding_pool import encode

            guess_emb = encode(tool_name_guess, model=self._model)
            best_name: Optional[str] = None
            best_score = 0.5  # minimum threshold

            for name, tool_emb in self._tool_embeddings.items():
                sim = float(st_util.cos_sim(guess_emb, tool_emb)[0][0])
                if sim > best_score:
                    best_score = sim
                    best_name = name

            if best_name:
                logger.debug(
                    "Nearest tool for '%s' → '%s' (sim=%.3f)",
                    tool_name_guess, best_name, best_score,
                )
            return best_name

        except Exception as exc:
            logger.debug("find_nearest_tool failed: %s", exc)
            return None


# Category descriptions for task classification
_CATEGORY_DESCRIPTIONS: Dict[str, str] = {
    "tool_use": "Execute system commands, open programs, control hardware, interact with the desktop, click buttons, type text, manage files, search the web",
    "code": "Write code, program, create scripts, debug software, implement algorithms, build applications",
    "math": "Calculate, compute, solve equations, algebra, statistics, mathematical formulas",
    "creative": "Write stories, poems, creative fiction, narrative, imaginative descriptions",
    "analysis": "Analyze data, compare options, evaluate, assess, review information critically",
    "general": "Answer general knowledge questions, explain concepts, define terms, have a conversation",
    "external_ai": "Ask another AI like Gemini, Claude, ChatGPT, delegate to an external language model",
    "research": "Verify facts, find citations, check sources, find peer-reviewed evidence",
}


class SemanticTaskClassifier:
    """Hybrid semantic + regex task classifier.

    Blends 70% semantic similarity with 30% regex pattern scores from
    the existing TaskClassifier for robust classification.

    Also pre-computes embeddings for SEMANTIC_INTENTS from classifier.py —
    if cosine similarity between the query and any intent exceeds the
    SEMANTIC_BYPASS_THRESHOLD (0.65), the semantic result forcefully
    overrides the regex result.
    """

    def __init__(self) -> None:
        self._model: Any = None
        self._category_embeddings: Dict[str, Any] = {}
        self._intent_embeddings: List[Tuple[str, Any]] = []  # [(category, embedding), ...]
        self._initialized = False

    def initialize(self) -> bool:
        """Pre-compute embeddings for category descriptions and semantic intents."""
        if self._initialized:
            return True

        try:
            from sovereign_titan.routing.embedding_pool import get_shared_model, encode
        except ImportError:
            return False

        try:
            self._model = get_shared_model()
            if self._model is None:
                return False

            # 1. Category-level embeddings (for blended scoring)
            texts = list(_CATEGORY_DESCRIPTIONS.values())
            names = list(_CATEGORY_DESCRIPTIONS.keys())
            embeddings = encode(texts, model=self._model)

            for i, name in enumerate(names):
                self._category_embeddings[name] = embeddings[i]

            # 2. Fine-grained intent embeddings (for 0.65 bypass)
            from sovereign_titan.routing.classifier import SEMANTIC_INTENTS, SEMANTIC_BYPASS_THRESHOLD
            self._bypass_threshold = SEMANTIC_BYPASS_THRESHOLD

            intent_texts: List[str] = []
            intent_cats: List[str] = []
            for category, phrases in SEMANTIC_INTENTS.items():
                for phrase in phrases:
                    intent_texts.append(phrase)
                    intent_cats.append(category)

            if intent_texts:
                intent_embs = encode(intent_texts, model=self._model)
                self._intent_embeddings = [
                    (intent_cats[i], intent_embs[i])
                    for i in range(len(intent_texts))
                ]
                logger.info(
                    "Loaded %d semantic intents across %d categories (bypass=%.2f)",
                    len(intent_texts), len(SEMANTIC_INTENTS), self._bypass_threshold,
                )

            self._initialized = True
            logger.info("Task classifier initialized with %d categories", len(names))
            return True

        except Exception as exc:
            logger.warning("SemanticTaskClassifier init failed: %s", exc)
            return False

    def classify(self, query: str) -> str:
        """Classify a query using hybrid semantic + regex scoring.

        If any SEMANTIC_INTENTS phrase has cosine similarity > 0.65 with
        the query, that category wins immediately (bypass).  Otherwise
        falls back to the 70/30 semantic+regex blend.
        """
        from sovereign_titan.routing.classifier import TaskClassifier

        # Always compute regex score
        regex_result = TaskClassifier.classify(query)

        if not self._initialized or self._model is None:
            return regex_result

        try:
            from sentence_transformers import util as st_util
            from sovereign_titan.routing.embedding_pool import encode
            import re
            from collections import defaultdict

            query_emb = encode(query, model=self._model)

            # ----------------------------------------------------------
            # Step 1: Check fine-grained intents for high-confidence bypass
            # ----------------------------------------------------------
            if self._intent_embeddings:
                best_intent_cat: Optional[str] = None
                best_intent_sim = 0.0
                for cat, emb in self._intent_embeddings:
                    sim = float(st_util.cos_sim(query_emb, emb)[0][0])
                    if sim > best_intent_sim:
                        best_intent_sim = sim
                        best_intent_cat = cat

                if best_intent_cat and best_intent_sim > self._bypass_threshold:
                    logger.debug(
                        "Semantic bypass: '%s' → %s (sim=%.3f > %.2f)",
                        query[:60], best_intent_cat, best_intent_sim,
                        self._bypass_threshold,
                    )
                    return best_intent_cat

            # ----------------------------------------------------------
            # Step 2: Blended scoring (70% semantic + 30% regex)
            # ----------------------------------------------------------
            semantic_scores: Dict[str, float] = {}
            for cat, cat_emb in self._category_embeddings.items():
                sim = float(st_util.cos_sim(query_emb, cat_emb)[0][0])
                semantic_scores[cat] = max(sim, 0.0)

            query_lower = query.lower().strip()
            regex_scores: Dict[str, float] = defaultdict(float)
            for task_type, patterns in TaskClassifier.TASK_PATTERNS.items():
                for pattern, weight in patterns:
                    if re.search(pattern, query_lower):
                        regex_scores[task_type] += weight

            max_regex = max(regex_scores.values()) if regex_scores else 1.0
            if max_regex > 0:
                for k in regex_scores:
                    regex_scores[k] /= max_regex

            all_cats = set(semantic_scores) | set(regex_scores)
            blended: Dict[str, float] = {}
            for cat in all_cats:
                sem = semantic_scores.get(cat, 0.0)
                reg = regex_scores.get(cat, 0.0)
                blended[cat] = 0.7 * sem + 0.3 * reg

            if not blended:
                return regex_result

            return max(blended, key=blended.get)  # type: ignore[arg-type]

        except Exception as exc:
            logger.debug("Hybrid classification failed: %s — using regex", exc)
            return regex_result
