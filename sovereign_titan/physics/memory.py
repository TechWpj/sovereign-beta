from __future__ import annotations

import re
import time
import threading
from collections import OrderedDict, defaultdict
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan.utils.logging import INTERNAL_LOG
from sovereign_titan.utils.helpers import compute_hash

# Optional imports with graceful degradation
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    np = None

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch = None


class HolographicMemory:
    """
    Holographic Associative Memory using Vector Symbolic Architecture.

    Implements:
    - High-dimensional random vectors (D=10,000)
    - Binding via element-wise multiplication
    - Bundling via normalized addition
    - Similarity via cosine distance
    - Graceful degradation under noise
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.dimension = config.get("dimension", 10000)
        self.max_memories = config.get("max_memories", 100000)
        self.similarity_threshold = config.get("similarity_threshold", 0.65)
        self.decay_rate = config.get("decay_rate", 0.001)
        self.binding_strength = config.get("binding_strength", 0.85)
        self.recall_top_k = config.get("recall_top_k", 10)
        self.use_gpu = config.get("use_gpu", True)

        # Try to use PyTorch for GPU acceleration
        self.device = "cpu"
        self.backend = "numpy"

        try:
            import torch
            self.torch = torch
            if self.use_gpu and torch.cuda.is_available():
                self.device = "cuda"
            self.backend = "torch"
            INTERNAL_LOG.info("HolographicMemory", f"Using PyTorch backend on {self.device}")
        except ImportError:
            import numpy as np
            self.np = np
            INTERNAL_LOG.info("HolographicMemory", "Using NumPy backend")

        # Memory storage
        self.codebook: Dict[str, Any] = {}  # Symbol -> Vector
        self.memories: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self.access_counts: Dict[str, int] = defaultdict(int)
        self.last_access: Dict[str, float] = {}

        # Statistics
        self.total_binds = 0
        self.total_recalls = 0
        self.cache_hits = 0

        # Lock for thread safety
        self.lock = threading.RLock()

        # Initialize with seed vectors
        self._initialize_seed_vectors()

    def _initialize_seed_vectors(self) -> None:
        """Initialize seed vectors for common concepts."""
        seed_concepts = [
            "energy", "entropy", "metabolism", "thought", "response",
            "code", "error", "success", "user", "system", "query",
            "memory", "recall", "bind", "similarity", "vector"
        ]
        for concept in seed_concepts:
            self._get_or_create_vector(concept)

    def _random_vector(self) -> Any:
        """Generate a random high-dimensional vector."""
        if self.backend == "torch":
            vec = self.torch.randn(self.dimension, device=self.device)
            return vec / self.torch.norm(vec)
        else:
            vec = self.np.random.randn(self.dimension).astype(self.np.float32)
            return vec / self.np.linalg.norm(vec)

    def _get_or_create_vector(self, symbol: str) -> Any:
        """Get existing vector for symbol or create new one."""
        if symbol not in self.codebook:
            self.codebook[symbol] = self._random_vector()
        return self.codebook[symbol]

    def _normalize(self, vec: Any) -> Any:
        """Normalize vector to unit length."""
        if self.backend == "torch":
            norm = self.torch.norm(vec)
            if norm > 0:
                return vec / norm
            return vec
        else:
            norm = self.np.linalg.norm(vec)
            if norm > 0:
                return vec / norm
            return vec

    def _cosine_similarity(self, a: Any, b: Any) -> float:
        """Compute cosine similarity between vectors."""
        if self.backend == "torch":
            return float(self.torch.dot(a, b))
        else:
            return float(self.np.dot(a, b))

    def _bind(self, a: Any, b: Any) -> Any:
        """Bind two vectors via element-wise multiplication."""
        if self.backend == "torch":
            return self._normalize(a * b * self.binding_strength)
        else:
            return self._normalize(a * b * self.binding_strength)

    def _bundle(self, vectors: List[Any]) -> Any:
        """Bundle multiple vectors via normalized addition."""
        if not vectors:
            return self._random_vector()

        if self.backend == "torch":
            result = self.torch.zeros(self.dimension, device=self.device)
            for v in vectors:
                result += v
            return self._normalize(result)
        else:
            result = self.np.zeros(self.dimension, dtype=self.np.float32)
            for v in vectors:
                result += v
            return self._normalize(result)

    def encode(self, text: str) -> Any:
        """Encode text into a holographic vector."""
        with self.lock:
            # Tokenize
            tokens = re.findall(r'\b\w+\b', text.lower())
            if not tokens:
                return self._random_vector()

            # Get vectors for each token
            token_vectors = [self._get_or_create_vector(t) for t in tokens]

            # Bundle with position encoding
            encoded_vectors = []
            for i, vec in enumerate(token_vectors):
                # Bind with position vector
                pos_vec = self._get_or_create_vector(f"_pos_{i % 100}")
                encoded_vectors.append(self._bind(vec, pos_vec))

            return self._bundle(encoded_vectors)

    def store(self, key: str, content: str, metadata: Optional[Dict] = None) -> str:
        """
        Store content in holographic memory.

        Args:
            key: Unique identifier
            content: Text content to store
            metadata: Optional metadata

        Returns:
            Memory ID
        """
        with self.lock:
            # Evict if at capacity
            if len(self.memories) >= self.max_memories:
                self._evict_oldest()

            # Encode content
            vector = self.encode(content)

            # Store
            memory_id = key or compute_hash(content)[:16]
            self.memories[memory_id] = {
                "vector": vector,
                "content": content,
                "metadata": metadata or {},
                "created": time.time(),
                "access_count": 0
            }
            self.last_access[memory_id] = time.time()

            INTERNAL_LOG.trace("HolographicMemory", f"Stored memory: {memory_id}")
            return memory_id

    def _evict_oldest(self) -> None:
        """Evict oldest/least accessed memory."""
        if not self.memories:
            return

        # Find least recently accessed
        oldest_key = min(self.last_access.keys(),
                        key=lambda k: self.last_access.get(k, 0))

        del self.memories[oldest_key]
        del self.last_access[oldest_key]
        if oldest_key in self.access_counts:
            del self.access_counts[oldest_key]

        INTERNAL_LOG.trace("HolographicMemory", f"Evicted memory: {oldest_key}")

    def recall(self, query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Recall memories similar to query.

        Args:
            query: Query text
            top_k: Number of results to return

        Returns:
            List of similar memories with scores
        """
        with self.lock:
            self.total_recalls += 1
            top_k = top_k or self.recall_top_k

            if not self.memories:
                return []

            # Encode query
            query_vec = self.encode(query)

            # Compute similarities
            similarities = []
            for mem_id, mem_data in self.memories.items():
                sim = self._cosine_similarity(query_vec, mem_data["vector"])
                if sim >= self.similarity_threshold:
                    similarities.append((mem_id, sim, mem_data))

            # Sort by similarity
            similarities.sort(key=lambda x: x[1], reverse=True)

            # Update access tracking
            results = []
            for mem_id, sim, mem_data in similarities[:top_k]:
                self.access_counts[mem_id] += 1
                self.last_access[mem_id] = time.time()
                results.append({
                    "id": mem_id,
                    "similarity": sim,
                    "content": mem_data["content"],
                    "metadata": mem_data["metadata"]
                })

            if results:
                self.cache_hits += 1

            return results

    def bind_concepts(self, *concepts: str) -> Any:
        """Bind multiple concepts into a composite vector."""
        with self.lock:
            self.total_binds += 1
            vectors = [self._get_or_create_vector(c.lower()) for c in concepts]
            result = vectors[0]
            for v in vectors[1:]:
                result = self._bind(result, v)
            return result

    def query_binding(self, binding: Any, top_k: int = 5) -> List[Tuple[str, float]]:
        """Query codebook for symbols similar to a binding."""
        with self.lock:
            similarities = []
            for symbol, vec in self.codebook.items():
                if not symbol.startswith("_"):  # Skip internal vectors
                    sim = self._cosine_similarity(binding, vec)
                    similarities.append((symbol, sim))

            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_k]

    def intuition(self, query: str) -> Dict[str, Any]:
        """
        Generate intuitive associations for a query.

        This performs cross-modal binding to find unexpected connections.
        """
        with self.lock:
            # Encode query
            query_vec = self.encode(query)

            # Find similar symbols in codebook
            symbol_sims = self.query_binding(query_vec, top_k=10)

            # Find similar memories
            memory_sims = self.recall(query, top_k=5)

            # Generate cross-bindings
            tokens = re.findall(r'\b\w+\b', query.lower())[:3]
            cross_bindings = []

            if len(tokens) >= 2:
                for i in range(len(tokens)):
                    for j in range(i + 1, len(tokens)):
                        bound = self.bind_concepts(tokens[i], tokens[j])
                        associations = self.query_binding(bound, top_k=3)
                        cross_bindings.append({
                            "binding": f"{tokens[i]} \u2299 {tokens[j]}",
                            "associations": associations
                        })

            return {
                "symbol_associations": symbol_sims,
                "memory_recalls": memory_sims,
                "cross_bindings": cross_bindings
            }

    def seed_from_training(self, examples: List[Dict[str, Any]]) -> int:
        """
        Seed memory from training examples.

        Args:
            examples: Training examples with thought_process and response

        Returns:
            Number of memories seeded
        """
        seeded = 0
        for example in examples:
            thought = example.get("thought_process", "")
            response = example.get("response", "")
            user = example.get("user", "")

            if thought:
                # Store thought patterns
                key = f"thought_{compute_hash(thought)[:12]}"
                self.store(key, thought, {
                    "type": "thought_pattern",
                    "user_query": user[:100]
                })
                seeded += 1

            if response:
                # Store response patterns
                key = f"response_{compute_hash(response)[:12]}"
                self.store(key, response, {
                    "type": "response_pattern",
                    "user_query": user[:100]
                })
                seeded += 1

        INTERNAL_LOG.info("HolographicMemory", f"Seeded {seeded} memories from training")
        return seeded

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        with self.lock:
            return {
                "dimension": self.dimension,
                "codebook_size": len(self.codebook),
                "memory_count": len(self.memories),
                "max_memories": self.max_memories,
                "total_binds": self.total_binds,
                "total_recalls": self.total_recalls,
                "cache_hits": self.cache_hits,
                "backend": self.backend,
                "device": self.device
            }
