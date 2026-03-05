"""Shared SentenceTransformer singleton + query embedding cache.

All components that need embeddings (SemanticToolMatcher, SemanticTaskClassifier,
VectorMemoryStore, ExecutionPathRouter) should use get_shared_model() instead of
creating their own SentenceTransformer instances.  This saves ~180 MB of RAM
(3 instances → 1) and the LRU cache avoids re-encoding the same query text
when multiple subsystems process a single user request.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, List, Optional, Union

import numpy as np

from sovereign_titan import settings

logger = logging.getLogger("EmbeddingPool")

_lock = threading.Lock()
_shared_model: Optional[Any] = None
_model_name: Optional[str] = None


def get_shared_model() -> Optional[Any]:
    """Return the singleton SentenceTransformer, creating it on first call.

    Thread-safe.  Returns None if sentence-transformers is not installed.
    """
    global _shared_model, _model_name

    desired = settings.TITAN_EMBEDDING_MODEL
    if _shared_model is not None and _model_name == desired:
        return _shared_model

    with _lock:
        # Double-check inside lock
        if _shared_model is not None and _model_name == desired:
            return _shared_model

        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            logger.warning("sentence-transformers not installed")
            return None

        try:
            logger.info("Loading shared embedding model: %s", desired)
            _shared_model = SentenceTransformer(desired)
            _model_name = desired
            logger.info("Shared embedding model loaded (single instance)")
            return _shared_model
        except Exception as exc:
            logger.warning("Failed to load embedding model: %s", exc)
            return None


# ---------------------------------------------------------------------------
# Query embedding cache — avoids re-encoding the same text within a short
# window (e.g. when SemanticToolMatcher, SemanticTaskClassifier, and
# ExecutionPathRouter all encode the same user query on the same request).
# ---------------------------------------------------------------------------

_CACHE_TTL = 30.0  # seconds
_CACHE_MAX = 128

_cache_lock = threading.Lock()
_cache: Dict[str, tuple] = {}  # text -> (embedding_np, timestamp)


def encode(
    text_or_texts: Union[str, List[str]],
    *,
    model: Optional[Any] = None,
    convert_to_tensor: bool = False,
) -> Any:
    """Encode text(s) using the shared model, with caching for single strings.

    For a single string: checks cache first (30s TTL), encodes on miss.
    For a list: batch-encodes all at once (no per-item caching, since batch
    calls are typically for init-time pre-computation).

    Returns numpy array(s) matching sentence-transformers' .encode() output.
    """
    if model is None:
        model = get_shared_model()
    if model is None:
        raise RuntimeError("No embedding model available")

    if isinstance(text_or_texts, str):
        return _encode_single(text_or_texts, model, convert_to_tensor)
    else:
        return _encode_batch(text_or_texts, model, convert_to_tensor)


def _encode_single(text: str, model: Any, convert_to_tensor: bool) -> Any:
    """Encode a single string, using cache when possible."""
    now = time.monotonic()

    with _cache_lock:
        entry = _cache.get(text)
        if entry is not None:
            emb, ts = entry
            if now - ts < _CACHE_TTL:
                return emb

    # Cache miss — compute
    emb = model.encode(text, convert_to_tensor=convert_to_tensor)

    with _cache_lock:
        # Evict stale entries if cache is full
        if len(_cache) >= _CACHE_MAX:
            cutoff = now - _CACHE_TTL
            stale = [k for k, (_, ts) in _cache.items() if ts < cutoff]
            for k in stale:
                del _cache[k]
            # If still full, drop oldest half
            if len(_cache) >= _CACHE_MAX:
                sorted_keys = sorted(_cache, key=lambda k: _cache[k][1])
                for k in sorted_keys[: len(sorted_keys) // 2]:
                    del _cache[k]
        _cache[text] = (emb, now)

    return emb


def _encode_batch(texts: List[str], model: Any, convert_to_tensor: bool) -> Any:
    """Batch-encode a list of strings.  Checks cache for each, encodes misses in batch."""
    now = time.monotonic()
    results: List[Optional[Any]] = [None] * len(texts)
    miss_indices: List[int] = []

    with _cache_lock:
        for i, text in enumerate(texts):
            entry = _cache.get(text)
            if entry is not None:
                emb, ts = entry
                if now - ts < _CACHE_TTL:
                    results[i] = emb
                    continue
            miss_indices.append(i)

    if miss_indices:
        miss_texts = [texts[i] for i in miss_indices]
        miss_embs = model.encode(miss_texts, convert_to_tensor=convert_to_tensor)

        with _cache_lock:
            for j, idx in enumerate(miss_indices):
                emb = miss_embs[j]
                results[idx] = emb
                _cache[texts[idx]] = (emb, now)

            # Trim cache if needed
            if len(_cache) >= _CACHE_MAX:
                cutoff = now - _CACHE_TTL
                stale = [k for k, (_, ts) in _cache.items() if ts < cutoff]
                for k in stale:
                    del _cache[k]

    return np.array(results) if not convert_to_tensor else results
