from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sovereign_titan.memory.vector_store import VectorMemoryStore

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus


class RAGPipeline:
    """
    Complete RAG (Retrieval-Augmented Generation) pipeline.

    Combines vector search with LLM generation for grounded responses.
    """

    RAG_SYSTEM_PROMPT = """You are a helpful AI assistant with access to a knowledge base.

Use the following retrieved context to answer the user's question. If the context doesn't contain relevant information, say so and answer based on your general knowledge.

Retrieved Context:
{context}

Instructions:
- Prioritize information from the context when relevant
- Cite specific parts of the context when possible
- If the context is insufficient, clearly state that
- Be concise but comprehensive
"""

    def __init__(self, model_nexus: ModelNexus, vector_store: VectorMemoryStore):
        self.model = model_nexus
        self.vector_store = vector_store
        self.logger = logging.getLogger("RAGPipeline")

        # Statistics
        self._stats = {
            "total_queries": 0,
            "avg_context_docs": 0,
            "avg_response_time": 0
        }

    def add_document(self, text: str, metadata: Optional[Dict] = None,
                    collection: str = "knowledge") -> str:
        """Add a document to the knowledge base."""
        return self.vector_store.add(text, metadata, collection)

    def add_documents(self, texts: List[str], metadatas: Optional[List[Dict]] = None,
                     collection: str = "knowledge") -> List[str]:
        """Add multiple documents."""
        return self.vector_store.add_batch(texts, metadatas, collection)

    def query(self, question: str, n_context: int = 5,
             collection: str = "knowledge",
             temperature: float = 0.7) -> Dict[str, Any]:
        """
        Query the RAG pipeline.

        Args:
            question: User's question
            n_context: Number of context documents to retrieve
            collection: Collection to search
            temperature: LLM temperature

        Returns:
            Dictionary with 'answer', 'sources', 'context_used'
        """
        start_time = time.time()
        self._stats["total_queries"] += 1

        # Retrieve relevant documents
        results = self.vector_store.search(question, n_results=n_context, collection=collection)

        # Build context
        context_parts = []
        sources = []

        for i, r in enumerate(results):
            if r['score'] > 0.3:  # Filter low-relevance
                context_parts.append(f"[{i+1}] {r['text']}")
                sources.append({
                    "id": r.get('id'),
                    "score": r['score'],
                    "preview": r['text'][:100]
                })

        context = "\n\n".join(context_parts) if context_parts else "No relevant context found."

        # Generate response
        system_prompt = self.RAG_SYSTEM_PROMPT.format(context=context)

        response = self.model.generate(
            prompt=question,
            system=system_prompt,
            temperature=temperature,
            max_tokens=1024
        )

        # Update stats
        elapsed = time.time() - start_time
        self._stats["avg_context_docs"] = (
            (self._stats["avg_context_docs"] * (self._stats["total_queries"] - 1) + len(sources))
            / self._stats["total_queries"]
        )
        self._stats["avg_response_time"] = (
            (self._stats["avg_response_time"] * (self._stats["total_queries"] - 1) + elapsed)
            / self._stats["total_queries"]
        )

        return {
            "answer": response,
            "sources": sources,
            "context_used": len(sources),
            "response_time": elapsed
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get RAG pipeline statistics."""
        return {
            **self._stats,
            "vector_store": self.vector_store.get_stats()
        }
