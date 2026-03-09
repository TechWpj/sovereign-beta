"""Mid-Flight Doc Check — verifies document integrity every N chunks.

After every 3rd call to ``workspace_flush_chunk``, this module intercepts
the generation loop and injects a mandatory System 2 verification prompt.
The verification forces the agent to:

1. Read the physical file (``read_workspace``)
2. Query the conversation graph for the original specifications
3. Compare actual vs. intended content
4. If drift detected, use ``workspace_patch`` to correct

This prevents long-document generation from diverging from the user's
original instructions as context evictions occur.
"""
from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from sovereign_titan.memory.memory_manager import ContextPagingManager

logger = logging.getLogger("DocCheck")

# Default: trigger check every N chunks
_DEFAULT_CHECK_INTERVAL = 3

# Verification prompt injected after every Nth chunk
_DOC_CHECK_PROMPT = """\
[SYSTEM 2 — MANDATORY DOC CHECK]
You have written {chunk_count} chunks to '{filename}' ({file_size} bytes total).

MANDATORY: Execute these verification steps NOW before writing more:

1. Use file_read to read the current contents of the workspace file:
   ACTION: file_read
   ACTION_INPUT: {{"path": "{filepath}"}}

2. Compare what you've written against the original user request.
   - Does the structure match the requested format?
   - Are all required sections/features present?
   - Is the content technically accurate?
   - Has any content drifted from the specifications?

3. If you detect drift or errors, use workspace_patch to fix:
   ACTION: workspace_patch
   ACTION_INPUT: {{"filename": "{filename}", "find": "<wrong text>", "replace": "<correct text>"}}

4. Only after verification, continue writing the next chunk.

Report: "DOC CHECK PASSED" or describe what you fixed.
"""


class DocCheckTracker:
    """Tracks workspace_flush_chunk calls and triggers doc checks.

    Attributes:
        check_interval: Number of chunks between checks (default 3).
    """

    def __init__(
        self,
        check_interval: int = _DEFAULT_CHECK_INTERVAL,
        context_pager: Optional[ContextPagingManager] = None,
    ):
        self._check_interval = check_interval
        self._context_pager = context_pager

        # Per-file chunk counters
        self._chunk_counts: Dict[str, int] = {}
        # Per-file metadata
        self._file_meta: Dict[str, Dict[str, Any]] = {}

    def record_chunk(
        self, filename: str, filepath: str, chunk_size: int, file_size: int,
    ) -> Optional[str]:
        """Record a chunk write and return a doc check prompt if due.

        Args:
            filename: The workspace filename.
            filepath: Full path to the file.
            chunk_size: Size of the chunk just written.
            file_size: Total file size after write.

        Returns:
            A doc check prompt string if it's time for verification,
            or None if no check is needed yet.
        """
        self._chunk_counts[filename] = self._chunk_counts.get(filename, 0) + 1
        self._file_meta[filename] = {
            "filepath": filepath,
            "file_size": file_size,
            "last_chunk_size": chunk_size,
        }

        count = self._chunk_counts[filename]

        if count > 0 and count % self._check_interval == 0:
            logger.info(
                "Doc check triggered for '%s' after %d chunks (%d bytes)",
                filename, count, file_size,
            )
            return _DOC_CHECK_PROMPT.format(
                chunk_count=count,
                filename=filename,
                filepath=filepath,
                file_size=file_size,
            )

        return None

    def get_chunk_count(self, filename: str) -> int:
        """Return the number of chunks written to a file."""
        return self._chunk_counts.get(filename, 0)

    def get_active_files(self) -> Dict[str, Dict[str, Any]]:
        """Return metadata for all files with active chunk tracking."""
        result = {}
        for filename, meta in self._file_meta.items():
            result[filename] = {
                **meta,
                "chunks_written": self._chunk_counts.get(filename, 0),
            }
        return result

    def reset(self, filename: Optional[str] = None) -> None:
        """Reset chunk tracking for a file or all files."""
        if filename:
            self._chunk_counts.pop(filename, None)
            self._file_meta.pop(filename, None)
        else:
            self._chunk_counts.clear()
            self._file_meta.clear()
