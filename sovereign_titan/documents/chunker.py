from __future__ import annotations

import re
import logging
from typing import Any, Dict, List


class DocumentChunker:
    """
    Intelligently chunks documents for embedding.

    Supports multiple strategies:
    - Fixed size with overlap
    - Semantic (sentence-based)
    - Code-aware (respects function boundaries)
    """

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.logger = logging.getLogger("DocumentChunker")

    def chunk_text(self, text: str, strategy: str = "fixed") -> List[Dict[str, Any]]:
        """
        Chunk text into smaller pieces.

        Args:
            text: The text to chunk
            strategy: 'fixed', 'semantic', or 'code'

        Returns:
            List of chunk dictionaries with text and metadata
        """
        if strategy == "semantic":
            return self._chunk_semantic(text)
        elif strategy == "code":
            return self._chunk_code(text)
        else:
            return self._chunk_fixed(text)

    def _chunk_fixed(self, text: str) -> List[Dict[str, Any]]:
        """Fixed-size chunking with overlap."""
        chunks = []
        start = 0
        chunk_num = 0

        while start < len(text):
            end = start + self.chunk_size
            chunk_text = text[start:end]

            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk_text.rfind('. ')
                if last_period > self.chunk_size // 2:
                    end = start + last_period + 1
                    chunk_text = text[start:end]

            chunks.append({
                "text": chunk_text.strip(),
                "chunk_index": chunk_num,
                "start_char": start,
                "end_char": end
            })

            chunk_num += 1
            start = end - self.chunk_overlap

        return chunks

    def _chunk_semantic(self, text: str) -> List[Dict[str, Any]]:
        """Sentence-based semantic chunking."""
        # Split into sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)

        chunks = []
        current_chunk: List[str] = []
        current_length = 0
        chunk_num = 0

        for sentence in sentences:
            sentence_length = len(sentence)

            if current_length + sentence_length > self.chunk_size and current_chunk:
                chunks.append({
                    "text": ' '.join(current_chunk),
                    "chunk_index": chunk_num,
                    "sentence_count": len(current_chunk)
                })
                chunk_num += 1

                # Keep last sentence for overlap
                current_chunk = [current_chunk[-1]] if current_chunk else []
                current_length = len(current_chunk[0]) if current_chunk else 0

            current_chunk.append(sentence)
            current_length += sentence_length

        # Add remaining
        if current_chunk:
            chunks.append({
                "text": ' '.join(current_chunk),
                "chunk_index": chunk_num,
                "sentence_count": len(current_chunk)
            })

        return chunks

    def _chunk_code(self, text: str) -> List[Dict[str, Any]]:
        """Code-aware chunking that respects function/class boundaries."""
        chunks = []

        # Try to identify functions and classes
        # Python pattern
        pattern = r'(?:^|\n)((?:def |class |async def )[^\n]+\n(?:[ \t]+[^\n]*\n)*)'

        matches = list(re.finditer(pattern, text, re.MULTILINE))

        if not matches:
            # Fallback to fixed chunking
            return self._chunk_fixed(text)

        last_end = 0
        chunk_num = 0

        for match in matches:
            # Add any text before this match
            if match.start() > last_end:
                pre_text = text[last_end:match.start()].strip()
                if pre_text:
                    chunks.append({
                        "text": pre_text,
                        "chunk_index": chunk_num,
                        "type": "text"
                    })
                    chunk_num += 1

            # Add the function/class
            func_text = match.group(1).strip()

            # If too long, chunk it
            if len(func_text) > self.chunk_size * 2:
                sub_chunks = self._chunk_fixed(func_text)
                for sc in sub_chunks:
                    sc["chunk_index"] = chunk_num
                    sc["type"] = "code"
                    chunks.append(sc)
                    chunk_num += 1
            else:
                chunks.append({
                    "text": func_text,
                    "chunk_index": chunk_num,
                    "type": "code"
                })
                chunk_num += 1

            last_end = match.end()

        # Add remaining text
        if last_end < len(text):
            remaining = text[last_end:].strip()
            if remaining:
                chunks.append({
                    "text": remaining,
                    "chunk_index": chunk_num,
                    "type": "text"
                })

        return chunks
