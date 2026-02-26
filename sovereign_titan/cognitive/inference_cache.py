"""InferenceCache — LRU + TTL cache for model inference results.

Avoids redundant GPU hits for identical (or near-identical) queries.
Each entry is keyed by a hash of (system_prompt_hash, prompt, temperature,
max_tokens) and expires after a configurable TTL.

Tool-calling role prompts are NOT cached (TTL=0) because their outputs
are action-oriented and should always be fresh.
"""
from __future__ import annotations

import hashlib
import logging
import threading
import time
from collections import OrderedDict
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("InferenceCache")

# Defaults
_DEFAULT_MAX_ENTRIES = 256
_DEFAULT_TTL_SECONDS = 300     # 5 minutes for general queries
_TOOL_USE_TTL = 0              # Never cache tool_use responses


class InferenceCache:
    """Thread-safe LRU cache with TTL for inference results.

    Args:
        max_entries: Maximum cache entries before LRU eviction.
        default_ttl: Default time-to-live in seconds.
    """

    def __init__(
        self,
        max_entries: int = _DEFAULT_MAX_ENTRIES,
        default_ttl: float = _DEFAULT_TTL_SECONDS,
    ):
        self._max_entries = max_entries
        self._default_ttl = default_ttl
        self._lock = threading.Lock()
        # OrderedDict for LRU: most recently used at the end
        self._cache: OrderedDict[str, Tuple[Any, float]] = OrderedDict()

        # Stats
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _make_key(
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Generate a cache key from the request parameters."""
        sys_hash = hashlib.md5(
            (system_prompt or "").encode("utf-8", errors="replace")
        ).hexdigest()[:8]
        prompt_hash = hashlib.md5(
            prompt.encode("utf-8", errors="replace")
        ).hexdigest()
        return f"{sys_hash}:{prompt_hash}:{temperature}:{max_tokens}"

    def get(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> Optional[Dict[str, Any]]:
        """Look up a cached result. Returns None on miss or expiry."""
        key = self._make_key(prompt, system_prompt, temperature, max_tokens)

        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                self._misses += 1
                return None

            value, expires_at = entry
            if time.time() > expires_at:
                # Expired — evict
                del self._cache[key]
                self._misses += 1
                return None

            # Move to end (most recently used)
            self._cache.move_to_end(key)
            self._hits += 1
            return value

    def put(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
        result: Dict[str, Any],
        ttl: Optional[float] = None,
    ) -> None:
        """Store a result in the cache."""
        key = self._make_key(prompt, system_prompt, temperature, max_tokens)
        expires_at = time.time() + (ttl if ttl is not None else self._default_ttl)

        with self._lock:
            # If already exists, update in place
            if key in self._cache:
                self._cache[key] = (result, expires_at)
                self._cache.move_to_end(key)
                return

            # Evict oldest entries if at capacity
            while len(self._cache) >= self._max_entries:
                self._cache.popitem(last=False)

            self._cache[key] = (result, expires_at)

    def should_cache(self, system_prompt: Optional[str] = None,
                     role: Optional[str] = None) -> bool:
        """Determine if a request should use the cache.

        Tool-calling prompts should not be cached since their outputs
        are action instructions.
        """
        if role == "tool_calling":
            return False
        # Heuristic: if system prompt contains tool selection keywords
        if system_prompt and "ACTION:" in system_prompt and "ACTION_INPUT:" in system_prompt:
            # Still cache the ReAct prompt — it's the full agent prompt
            pass
        return True

    def get_ttl(self, role: Optional[str] = None) -> float:
        """Get the appropriate TTL for a request role."""
        if role == "tool_calling":
            return _TOOL_USE_TTL
        return self._default_ttl

    def clear(self) -> int:
        """Clear all entries. Returns count of entries cleared."""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            return count

    def get_stats(self) -> Dict[str, Any]:
        """Return cache statistics."""
        with self._lock:
            total = self._hits + self._misses
            return {
                "entries": len(self._cache),
                "max_entries": self._max_entries,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": self._hits / total if total > 0 else 0.0,
                "default_ttl": self._default_ttl,
            }
