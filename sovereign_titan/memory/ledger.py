"""ContextLedger — physical Markdown scratchpad for complex, long-horizon tasks.

Instead of stuffing 50+ tool results into the model's KV cache, the Ledger
offloads filtered context to a structured Markdown file on disk.  The model
only needs to hold the Table of Contents and the *current* step — everything
else can be recalled on demand via ``ledger_read_section``.

File structure:
    # Table of Contents
    - [User Goal](#user-goal)
    - [Flight Options](#flight-options)
    ...

    ## User Goal
    Book a flight to Chicago under $400.

    ## Flight Options
    Found 3 flights. Cheapest is Delta $350 at 8 AM.

    ---
    **Status:** Step 3 of 5 | Next: Select hotel
"""
from __future__ import annotations

import logging
import os
import re
import threading
from collections import OrderedDict
from typing import Dict, List, Optional

logger = logging.getLogger("ContextLedger")


class ContextLedger:
    """Manages a physical, structured Markdown scratchpad for complex tasks.

    Thread-safe.  Automatically maintains a Table of Contents and a
    Status footer.  Sections are ordered by insertion time.
    """

    def __init__(
        self,
        filepath: str = "workspace/active_ledger.md",
        max_section_size: int = 0,
    ) -> None:
        self.filepath = filepath
        self.max_section_size = max_section_size or 50_000
        self.sections: OrderedDict[str, str] = OrderedDict()
        self._status: str = ""
        self._lock = threading.Lock()
        self._load_existing()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def append_filtered_data(self, heading: str, content: str) -> None:
        """Append or replace distilled data under a heading and rebuild the file."""
        if self.max_section_size and len(content) > self.max_section_size:
            content = content[: self.max_section_size]
        with self._lock:
            self.sections[heading] = content
            self._write_to_disk()
        logger.debug("Ledger updated: '%s' (%d chars)", heading, len(content))

    def set_status(self, status: str) -> None:
        """Update the status footer (e.g. 'Step 3 of 5 | Next: Select hotel')."""
        with self._lock:
            self._status = status
            self._write_to_disk()

    def read_toc(self) -> str:
        """Return just the Table of Contents (heading names)."""
        with self._lock:
            if not self.sections:
                return "(empty ledger)"
            return "\n".join(f"- {h}" for h in self.sections.keys())

    def read_section(self, heading: str) -> str:
        """Return the content of a specific section."""
        with self._lock:
            # Try exact match first, then case-insensitive
            if heading in self.sections:
                return self.sections[heading]
            heading_lower = heading.lower()
            for h, content in self.sections.items():
                if h.lower() == heading_lower:
                    return content
            return f"Section '{heading}' not found. Available: {', '.join(self.sections.keys())}"

    def clear(self) -> None:
        """Remove all sections and delete the file."""
        with self._lock:
            self.sections.clear()
            self._status = ""
            if os.path.exists(self.filepath):
                os.remove(self.filepath)
        logger.info("Ledger cleared")

    def get_summary(self) -> str:
        """Return a compact summary: TOC + status (for injecting into prompts)."""
        with self._lock:
            if not self.sections:
                return ""
            lines = ["[Context Ledger]"]
            for h in self.sections:
                preview = self.sections[h][:80].replace("\n", " ")
                lines.append(f"  - {h}: {preview}...")
            if self._status:
                lines.append(f"  Status: {self._status}")
            return "\n".join(lines)

    def get_all_content(self) -> str:
        """Return all sections concatenated (for consolidation)."""
        with self._lock:
            if not self.sections:
                return ""
            parts = []
            for heading, content in self.sections.items():
                parts.append(f"## {heading}\n{content}")
            return "\n\n".join(parts)

    def get_size_bytes(self) -> int:
        """Return file size on disk (0 if file doesn't exist)."""
        try:
            return os.path.getsize(self.filepath)
        except OSError:
            return 0

    def merge_from(self, other: "ContextLedger", headings: Optional[List[str]] = None) -> int:
        """Copy sections from *other* into this ledger.

        Args:
            other: Source ledger to copy from.
            headings: If given, only copy these headings. Otherwise copy all.

        Returns:
            Number of sections copied.
        """
        with other._lock:
            source_sections = dict(other.sections)

        copied = 0
        with self._lock:
            for heading, content in source_sections.items():
                if headings and heading not in headings:
                    continue
                if self.max_section_size and len(content) > self.max_section_size:
                    content = content[: self.max_section_size]
                self.sections[heading] = content
                copied += 1
            if copied:
                self._write_to_disk()
        return copied

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load_existing(self) -> None:
        """Parse an existing Markdown ledger into self.sections."""
        if not os.path.exists(self.filepath):
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception as exc:
            logger.warning("Failed to read ledger: %s", exc)
            return

        # Split on ## headings
        parts = re.split(r'\n## ', text)
        for part in parts[1:]:  # skip the TOC / preamble
            lines = part.split("\n", 1)
            heading = lines[0].strip()
            content = lines[1].strip() if len(lines) > 1 else ""
            # Stop at the status footer
            if heading.startswith("---"):
                break
            self.sections[heading] = content

        # Parse status footer
        status_match = re.search(r'\*\*Status:\*\*\s*(.+)', text)
        if status_match:
            self._status = status_match.group(1).strip()

        if self.sections:
            logger.info("Loaded ledger with %d sections from %s", len(self.sections), self.filepath)

    def _write_to_disk(self) -> None:
        """Rebuild the Markdown file from sections."""
        os.makedirs(os.path.dirname(self.filepath) or ".", exist_ok=True)

        # Table of Contents
        toc = "# Table of Contents\n"
        for heading in self.sections:
            anchor = heading.lower().replace(" ", "-")
            anchor = re.sub(r'[^\w-]', '', anchor)
            toc += f"- [{heading}](#{anchor})\n"

        # Body
        body = ""
        for heading, content in self.sections.items():
            body += f"\n## {heading}\n{content}\n"

        # Status footer
        footer = ""
        if self._status:
            footer = f"\n---\n**Status:** {self._status}\n"

        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                f.write(toc + body + footer)
        except Exception as exc:
            logger.error("Failed to write ledger: %s", exc)
