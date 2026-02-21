from __future__ import annotations

import math
import re
from typing import Dict, List


class SimpleEmbedder:
    """Simple embedding using TF-IDF-like approach when sentence-transformers unavailable."""

    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self.vocab: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}
        self.doc_count = 0

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization."""
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        return [w for w in text.split() if len(w) > 2]

    def _hash_token(self, token: str) -> int:
        """Hash token to dimension index."""
        return hash(token) % self.dimension

    def embed(self, text: str) -> List[float]:
        """Create a simple embedding vector."""
        tokens = self._tokenize(text)
        if not tokens:
            return [0.0] * self.dimension

        # Create sparse vector
        vector = [0.0] * self.dimension

        for token in tokens:
            idx = self._hash_token(token)
            vector[idx] += 1.0

        # Normalize
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude > 0:
            vector = [v / magnitude for v in vector]

        return vector

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts."""
        return [self.embed(text) for text in texts]
