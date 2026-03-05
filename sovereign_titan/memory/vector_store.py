from __future__ import annotations

import logging
import math
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    chromadb = None

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    SentenceTransformer = None

from sovereign_titan.memory.embedder import SimpleEmbedder


class VectorMemoryStore:
    """
    Vector-based memory store with semantic search.

    Uses ChromaDB if available, falls back to in-memory storage.
    """

    def __init__(self, persist_directory: str = "./titan_memory",
                 embedding_model: str = "all-MiniLM-L6-v2"):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger("VectorMemory")

        # Initialize embedder — use shared singleton to avoid duplicate model loads
        self.embedder = None
        self.embedding_dimension = 384

        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                from sovereign_titan.routing.embedding_pool import get_shared_model
                self.embedder = get_shared_model()
                if self.embedder is not None:
                    self.embedding_dimension = self.embedder.get_sentence_embedding_dimension()
                    self.logger.info("Using shared SentenceTransformer singleton")
                else:
                    self.embedder = SentenceTransformer(embedding_model)
                    self.embedding_dimension = self.embedder.get_sentence_embedding_dimension()
                    self.logger.info(f"Using SentenceTransformer: {embedding_model}")
            except Exception as e:
                self.logger.warning(f"Failed to load SentenceTransformer: {e}")

        if self.embedder is None:
            self.embedder = SimpleEmbedder(self.embedding_dimension)
            self.logger.info("Using SimpleEmbedder fallback")

        # Initialize storage
        self.chroma_client = None
        self.collections: Dict[str, Any] = {}
        self._memory_store: Dict[str, List[Dict]] = {}  # Fallback storage

        if CHROMADB_AVAILABLE:
            try:
                self.chroma_client = chromadb.PersistentClient(
                    path=str(self.persist_directory / "chroma")
                )
                self.logger.info("Using ChromaDB for vector storage")
            except Exception as e:
                self.logger.warning(f"Failed to initialize ChromaDB: {e}")

        if self.chroma_client is None:
            self.logger.info("Using in-memory vector storage (non-persistent)")

        # Statistics
        self._stats = {
            "total_documents": 0,
            "total_queries": 0,
            "collections": []
        }

        # TTL configuration
        self.TTL_CATEGORIES = {
            "ephemeral": 3600,        # 1 hour (screen states, temp observations)
            "session": 86400,         # 24 hours (conversation context)
            "learned": 604800,        # 7 days (insights from self-improvement)
            "permanent": None,        # No expiry (user preferences, core knowledge)
        }
        self.SIMILARITY_FLOOR = 0.78  # Below this, result is noise
        self.MAX_RAG_RESULT_CHARS = 1800  # ~450 tokens at 4 chars/token (15% of 3B context)

    def _get_collection(self, name: str):
        """Get or create a collection."""
        if self.chroma_client:
            if name not in self.collections:
                self.collections[name] = self.chroma_client.get_or_create_collection(
                    name=name,
                    metadata={"created": time.time()}
                )
            return self.collections[name]
        else:
            if name not in self._memory_store:
                self._memory_store[name] = []
            return None

    def _embed(self, text: str) -> List[float]:
        """Embed text (uses shared cache to avoid re-encoding same query)."""
        if isinstance(self.embedder, SimpleEmbedder):
            return self.embedder.embed(text)
        try:
            from sovereign_titan.routing.embedding_pool import encode
            return encode(text, model=self.embedder).tolist()
        except ImportError:
            return self.embedder.encode(text).tolist()

    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts in batch."""
        if isinstance(self.embedder, SimpleEmbedder):
            return self.embedder.embed_batch(texts)
        try:
            from sovereign_titan.routing.embedding_pool import encode
            return encode(texts, model=self.embedder).tolist()
        except ImportError:
            return self.embedder.encode(texts).tolist()

    def _prune_expired(self, collection: str = "default") -> int:
        """Remove expired entries from in-memory store.

        Called on every search() to enforce TTL.
        Returns number of pruned entries.
        """
        if self.chroma_client:
            # ChromaDB: filter at query time via metadata
            return 0

        if collection not in self._memory_store:
            return 0

        now = time.time()
        before = len(self._memory_store[collection])
        self._memory_store[collection] = [
            doc for doc in self._memory_store[collection]
            if doc['metadata'].get('expires_at') is None
            or doc['metadata']['expires_at'] > now
        ]
        pruned = before - len(self._memory_store[collection])
        if pruned > 0:
            self.logger.debug("Pruned %d expired entries from '%s'", pruned, collection)
        return pruned

    def _apply_token_budget(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Trim results to fit within the RAG token budget.

        Ensures memory search results don't consume more than 15% of
        the 3B model's effective context window. Always returns at
        least one result if any exist.
        """
        if not results:
            return results
        budget = self.MAX_RAG_RESULT_CHARS
        kept: List[Dict[str, Any]] = []
        chars_used = 0
        for r in results:
            text_len = len(r.get("text", ""))
            if kept and chars_used + text_len > budget:
                break
            kept.append(r)
            chars_used += text_len
        return kept

    def add(self, text: str, metadata: Optional[Dict] = None,
            collection: str = "default", doc_id: Optional[str] = None) -> str:
        """
        Add a document to the memory store.

        Args:
            text: Document text
            metadata: Optional metadata dictionary
            collection: Collection name
            doc_id: Optional document ID (generated if not provided)

        Returns:
            Document ID
        """
        doc_id = doc_id or f"doc_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        metadata = metadata or {}
        metadata['timestamp'] = time.time()

        # Assign TTL category
        if 'ttl_category' not in metadata:
            metadata['ttl_category'] = 'session'  # Default
        ttl_cat = metadata['ttl_category']
        ttl_seconds = self.TTL_CATEGORIES.get(ttl_cat)
        if ttl_seconds is not None:
            metadata['expires_at'] = time.time() + ttl_seconds

        embedding = self._embed(text)

        if self.chroma_client:
            coll = self._get_collection(collection)
            coll.add(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[metadata]
            )
        else:
            self._get_collection(collection)
            self._memory_store[collection].append({
                "id": doc_id,
                "text": text,
                "embedding": embedding,
                "metadata": metadata
            })

        self._stats["total_documents"] += 1
        if collection not in self._stats["collections"]:
            self._stats["collections"].append(collection)

        return doc_id

    def add_batch(self, texts: List[str], metadatas: Optional[List[Dict]] = None,
                  collection: str = "default") -> List[str]:
        """Add multiple documents."""
        doc_ids = [f"doc_{int(time.time() * 1000)}_{i}" for i in range(len(texts))]
        metadatas = metadatas or [{}] * len(texts)

        # Add timestamp and TTL to all metadata
        for m in metadatas:
            m['timestamp'] = time.time()
            if 'ttl_category' not in m:
                m['ttl_category'] = 'session'
            ttl_seconds = self.TTL_CATEGORIES.get(m['ttl_category'])
            if ttl_seconds is not None:
                m['expires_at'] = time.time() + ttl_seconds

        embeddings = self._embed_batch(texts)

        if self.chroma_client:
            coll = self._get_collection(collection)
            coll.add(
                ids=doc_ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas
            )
        else:
            self._get_collection(collection)
            for i, (doc_id, text, emb, meta) in enumerate(zip(doc_ids, texts, embeddings, metadatas)):
                self._memory_store[collection].append({
                    "id": doc_id,
                    "text": text,
                    "embedding": emb,
                    "metadata": meta
                })

        self._stats["total_documents"] += len(texts)
        return doc_ids

    def search(self, query: str, n_results: int = 5,
               collection: str = "default",
               filter_metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search for similar documents.

        Args:
            query: Search query
            n_results: Number of results to return
            collection: Collection to search
            filter_metadata: Optional metadata filter

        Returns:
            List of results with 'text', 'metadata', 'score'
        """
        self._stats["total_queries"] += 1

        # Prune expired entries before searching
        self._prune_expired(collection)

        query_embedding = self._embed(query)

        if self.chroma_client:
            coll = self._get_collection(collection)

            where = filter_metadata if filter_metadata else None

            results = coll.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where
            )

            # Format results
            formatted = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted.append({
                        "text": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "score": 1 - results['distances'][0][i] if results['distances'] else 0,
                        "id": results['ids'][0][i] if results['ids'] else None
                    })

            # Enforce similarity floor
            formatted = [r for r in formatted if r['score'] >= self.SIMILARITY_FLOOR]
            formatted = self._apply_token_budget(formatted)
            return formatted
        else:
            # In-memory search
            if collection not in self._memory_store:
                return []

            docs = self._memory_store[collection]

            # Calculate similarities
            scored = []
            for doc in docs:
                # Apply metadata filter (supports basic operators like $ne)
                if filter_metadata:
                    match = True
                    for k, v in filter_metadata.items():
                        doc_val = doc['metadata'].get(k)
                        if isinstance(v, dict):
                            # Handle operator syntax (e.g. {"$ne": value})
                            if "$ne" in v and doc_val == v["$ne"]:
                                match = False
                                break
                            elif "$eq" in v and doc_val != v["$eq"]:
                                match = False
                                break
                        elif doc_val != v:
                            match = False
                            break
                    if not match:
                        continue

                # Cosine similarity
                score = self._cosine_similarity(query_embedding, doc['embedding'])
                scored.append({
                    "text": doc['text'],
                    "metadata": doc['metadata'],
                    "score": score,
                    "id": doc['id']
                })

            # Sort by score
            scored.sort(key=lambda x: x['score'], reverse=True)
            # Enforce similarity floor — below this, results are noise
            scored = [r for r in scored if r['score'] >= self.SIMILARITY_FLOOR]
            scored = self._apply_token_budget(scored[:n_results])
            return scored

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def delete(self, doc_id: str, collection: str = "default") -> bool:
        """Delete a document by ID."""
        if self.chroma_client:
            coll = self._get_collection(collection)
            coll.delete(ids=[doc_id])
            return True
        else:
            if collection in self._memory_store:
                self._memory_store[collection] = [
                    d for d in self._memory_store[collection] if d['id'] != doc_id
                ]
                return True
        return False

    def clear_collection(self, collection: str = "default") -> int:
        """Clear all documents in a collection."""
        if self.chroma_client:
            try:
                self.chroma_client.delete_collection(collection)
                if collection in self.collections:
                    del self.collections[collection]
                return -1  # Unknown count
            except:
                return 0
        else:
            if collection in self._memory_store:
                count = len(self._memory_store[collection])
                self._memory_store[collection] = []
                return count
        return 0

    def get_stats(self) -> Dict[str, Any]:
        """Get memory store statistics."""
        return {
            **self._stats,
            "chromadb_available": self.chroma_client is not None,
            "embedding_type": type(self.embedder).__name__,
            "embedding_dimension": self.embedding_dimension,
            "persist_directory": str(self.persist_directory)
        }
