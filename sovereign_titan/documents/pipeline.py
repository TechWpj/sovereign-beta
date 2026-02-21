from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Union

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None  # type: ignore[assignment]

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    BeautifulSoup = None  # type: ignore[assignment,misc]

from sovereign_titan.documents.chunker import DocumentChunker
from sovereign_titan.documents.parser import DocumentParser


class DocumentIngestionPipeline:
    """
    Complete document ingestion pipeline.

    Features:
    - Recursive directory scanning
    - Multiple format support
    - Intelligent chunking
    - Automatic embedding and storage
    - Progress tracking
    """

    def __init__(self, vector_store: Any,
                 chunk_size: int = 512,
                 chunk_overlap: int = 50):
        self.vector_store = vector_store
        self.parser = DocumentParser()
        self.chunker = DocumentChunker(chunk_size, chunk_overlap)
        self.logger = logging.getLogger("DocumentIngestion")

        # Statistics
        self._stats: Dict[str, Any] = {
            "files_processed": 0,
            "files_failed": 0,
            "chunks_created": 0,
            "total_chars": 0
        }

    def ingest_file(self, file_path: Union[str, Path],
                    collection: str = "documents",
                    metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Ingest a single file.

        Args:
            file_path: Path to file
            collection: Vector store collection
            metadata: Additional metadata

        Returns:
            Ingestion result
        """
        file_path = Path(file_path)
        self.logger.info(f"Ingesting: {file_path}")

        # Parse document
        parsed = self.parser.parse(file_path)

        if not parsed["success"]:
            self._stats["files_failed"] += 1
            return {"success": False, "error": parsed.get("error"), "file": str(file_path)}

        text = parsed["text"]
        file_metadata = parsed.get("metadata", {})

        if not text.strip():
            return {"success": False, "error": "Empty document", "file": str(file_path)}

        # Determine chunking strategy
        if file_metadata.get("type") == "code":
            strategy = "code"
        else:
            strategy = "semantic"

        # Chunk document
        chunks = self.chunker.chunk_text(text, strategy=strategy)

        # Store chunks
        doc_ids = []
        for chunk in chunks:
            chunk_metadata = {
                **file_metadata,
                **(metadata or {}),
                "chunk_index": chunk.get("chunk_index", 0),
                "source_file": str(file_path),
                "ingested_at": time.time()
            }

            doc_id = self.vector_store.add(
                text=chunk["text"],
                metadata=chunk_metadata,
                collection=collection
            )
            doc_ids.append(doc_id)

        self._stats["files_processed"] += 1
        self._stats["chunks_created"] += len(chunks)
        self._stats["total_chars"] += len(text)

        return {
            "success": True,
            "file": str(file_path),
            "chunks": len(chunks),
            "doc_ids": doc_ids,
            "metadata": file_metadata
        }

    def ingest_directory(self, directory: Union[str, Path],
                         collection: str = "documents",
                         recursive: bool = True,
                         extensions: Optional[Set[str]] = None,
                         exclude_patterns: Optional[List[str]] = None,
                         progress_callback: Optional[Callable[[Dict], None]] = None) -> Dict[str, Any]:
        """
        Ingest all documents in a directory.

        Args:
            directory: Directory path
            collection: Vector store collection
            recursive: Whether to scan subdirectories
            extensions: Allowed file extensions (None = all supported)
            exclude_patterns: Glob patterns to exclude
            progress_callback: Called with progress updates

        Returns:
            Summary of ingestion
        """
        directory = Path(directory)

        if not directory.is_dir():
            return {"success": False, "error": "Not a directory"}

        extensions = extensions or DocumentParser.SUPPORTED_EXTENSIONS
        exclude_patterns = exclude_patterns or ['__pycache__', '.git', 'node_modules', '.env']

        # Find all files
        files: List[Path] = []
        pattern = '**/*' if recursive else '*'

        for file_path in directory.glob(pattern):
            if not file_path.is_file():
                continue

            # Check extension
            if file_path.suffix.lower() not in extensions:
                continue

            # Check exclusions
            skip = False
            for excl in exclude_patterns:
                if excl in str(file_path):
                    skip = True
                    break

            if not skip:
                files.append(file_path)

        self.logger.info(f"Found {len(files)} files to ingest")

        # Process files
        results = []
        for i, file_path in enumerate(files):
            result = self.ingest_file(file_path, collection)
            results.append(result)

            if progress_callback:
                progress_callback({
                    "current": i + 1,
                    "total": len(files),
                    "file": str(file_path),
                    "success": result["success"]
                })

        successful = sum(1 for r in results if r["success"])

        return {
            "success": True,
            "directory": str(directory),
            "files_found": len(files),
            "files_processed": successful,
            "files_failed": len(files) - successful,
            "total_chunks": self._stats["chunks_created"],
            "results": results
        }

    def ingest_text(self, text: str, source_name: str = "direct_input",
                    collection: str = "documents",
                    metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Ingest raw text directly."""
        chunks = self.chunker.chunk_text(text, strategy="semantic")

        doc_ids = []
        for chunk in chunks:
            chunk_metadata = {
                "source": source_name,
                "chunk_index": chunk.get("chunk_index", 0),
                "type": "text",
                "ingested_at": time.time(),
                **(metadata or {})
            }

            doc_id = self.vector_store.add(
                text=chunk["text"],
                metadata=chunk_metadata,
                collection=collection
            )
            doc_ids.append(doc_id)

        self._stats["chunks_created"] += len(chunks)
        self._stats["total_chars"] += len(text)

        return {
            "success": True,
            "chunks": len(chunks),
            "doc_ids": doc_ids
        }

    def ingest_url(self, url: str, collection: str = "documents") -> Dict[str, Any]:
        """Ingest content from a URL."""
        if not HTTPX_AVAILABLE:
            return {"success": False, "error": "httpx not available"}

        try:
            response = httpx.get(url, timeout=30, follow_redirects=True)
            response.raise_for_status()

            # Extract text
            if BS4_AVAILABLE:
                soup = BeautifulSoup(response.text, 'html.parser')
                for element in soup(['script', 'style', 'nav', 'footer']):
                    element.decompose()
                text = soup.get_text(separator='\n', strip=True)
            else:
                text = response.text

            return self.ingest_text(
                text,
                source_name=url,
                collection=collection,
                metadata={"url": url, "type": "web"}
            )

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "avg_chars_per_chunk": (
                self._stats["total_chars"] / self._stats["chunks_created"]
                if self._stats["chunks_created"] > 0 else 0
            )
        }
