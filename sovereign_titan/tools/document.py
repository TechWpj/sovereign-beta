"""DocumentTool — create Word (.docx), Excel (.xlsx), and PDF documents.

Parses a Markdown-like content format and converts it to the target document
type using python-docx, openpyxl, or reportlab.

Content syntax:
    # Heading         → doc.add_heading(level=1)
    ## Sub-heading    → doc.add_heading(level=2)
    - bullet item     → bulleted list
    | col | col |     → table row
    plain text        → paragraph

Risk Fix (Phase 2 — Syntax Fragility):
    All content parsing is wrapped in try/except.  On failure, the exact
    Python exception is returned so the caller (or LLM retry) can fix the
    Markdown syntax and re-submit.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Any, Dict, List, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult

logger = logging.getLogger("DocumentTool")


# ---------------------------------------------------------------------------
# Content parser — Markdown-like → structured blocks
# ---------------------------------------------------------------------------

def _sanitize_table_row(line: str) -> List[str]:
    """Parse a pipe-delimited table row, tolerating common LLM mistakes."""
    # Strip leading/trailing pipes and whitespace
    stripped = line.strip().strip("|")
    cells = [c.strip() for c in stripped.split("|")]
    return cells


def _is_separator_row(cells: List[str]) -> bool:
    """Check if a table row is a Markdown separator (e.g. |---|---|)."""
    return all(re.match(r'^[-:]+$', c) or c == '' for c in cells)


def _parse_content(content: str) -> List[Dict[str, Any]]:
    """Parse Markdown-like content into structured blocks.

    Returns a list of dicts:
        {"type": "heading", "level": int, "text": str}
        {"type": "bullet", "text": str}
        {"type": "table", "headers": [...], "rows": [[...]]}
        {"type": "paragraph", "text": str}
    """
    blocks: List[Dict[str, Any]] = []
    lines = content.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]

        # Heading: # ... ## ... ### ...
        heading_match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())
        if heading_match:
            level = len(heading_match.group(1))
            blocks.append({"type": "heading", "level": level, "text": heading_match.group(2).strip()})
            i += 1
            continue

        # Bullet: - item or * item
        bullet_match = re.match(r'^\s*[-*]\s+(.+)$', line.strip())
        if bullet_match:
            blocks.append({"type": "bullet", "text": bullet_match.group(1).strip()})
            i += 1
            continue

        # Table: | col | col |
        if "|" in line and line.strip().startswith("|"):
            table_lines = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1

            if table_lines:
                headers = _sanitize_table_row(table_lines[0])
                rows = []
                for tl in table_lines[1:]:
                    cells = _sanitize_table_row(tl)
                    if _is_separator_row(cells):
                        continue
                    rows.append(cells)
                blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        # Paragraph: non-empty lines
        text = line.strip()
        if text:
            blocks.append({"type": "paragraph", "text": text})
        i += 1

    return blocks


# ---------------------------------------------------------------------------
# Document builders
# ---------------------------------------------------------------------------

def _build_word(blocks: List[Dict[str, Any]], path: str, title: str = "") -> str:
    """Build a Word (.docx) document from parsed blocks."""
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    if title:
        doc.add_heading(title, level=0)

    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            doc.add_heading(block["text"], level=min(block["level"], 9))
        elif btype == "bullet":
            doc.add_paragraph(block["text"], style="List Bullet")
        elif btype == "table":
            headers = block["headers"]
            rows = block["rows"]
            cols = max(len(headers), max((len(r) for r in rows), default=0)) if rows else len(headers)
            table = doc.add_table(rows=1 + len(rows), cols=cols)
            table.style = "Table Grid"
            # Header row
            for ci, header in enumerate(headers[:cols]):
                table.rows[0].cells[ci].text = header
            # Data rows
            for ri, row in enumerate(rows):
                for ci, cell in enumerate(row[:cols]):
                    table.rows[ri + 1].cells[ci].text = cell
        elif btype == "paragraph":
            doc.add_paragraph(block["text"])

    doc.save(path)
    return path


def _build_excel(blocks: List[Dict[str, Any]], path: str, title: str = "") -> str:
    """Build an Excel (.xlsx) workbook from parsed blocks."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = title[:31] if title else "Sheet1"

    row_num = 1
    if title:
        ws.cell(row=row_num, column=1, value=title).font = Font(bold=True, size=14)
        row_num += 2

    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            ws.cell(row=row_num, column=1, value=block["text"]).font = Font(
                bold=True, size=max(8, 16 - block["level"] * 2),
            )
            row_num += 1
        elif btype == "bullet":
            ws.cell(row=row_num, column=1, value=f"  • {block['text']}")
            row_num += 1
        elif btype == "table":
            # Write headers
            for ci, header in enumerate(block["headers"]):
                ws.cell(row=row_num, column=ci + 1, value=header).font = Font(bold=True)
            row_num += 1
            # Write data rows
            for data_row in block["rows"]:
                for ci, cell in enumerate(data_row):
                    ws.cell(row=row_num, column=ci + 1, value=cell)
                row_num += 1
            row_num += 1  # blank row after table
        elif btype == "paragraph":
            ws.cell(row=row_num, column=1, value=block["text"])
            row_num += 1

    wb.save(path)
    return path


def _build_pdf(blocks: List[Dict[str, Any]], path: str, title: str = "") -> str:
    """Build a PDF document from parsed blocks."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors

    doc = SimpleDocTemplate(path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    if title:
        story.append(Paragraph(title, styles["Title"]))
        story.append(Spacer(1, 0.3 * inch))

    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            level = block["level"]
            style_name = f"Heading{min(level, 6)}" if f"Heading{min(level, 6)}" in [s.name for s in styles.byName.values()] else "Heading1"
            story.append(Paragraph(block["text"], styles[style_name]))
        elif btype == "bullet":
            story.append(Paragraph(f"• {block['text']}", styles["BodyText"]))
        elif btype == "table":
            data = [block["headers"]] + block["rows"]
            # Pad rows to same length
            max_cols = max(len(r) for r in data) if data else 1
            data = [r + [""] * (max_cols - len(r)) for r in data]
            t = Table(data)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]))
            story.append(t)
            story.append(Spacer(1, 0.2 * inch))
        elif btype == "paragraph":
            story.append(Paragraph(block["text"], styles["BodyText"]))
            story.append(Spacer(1, 0.1 * inch))

    doc.build(story)
    return path


# ---------------------------------------------------------------------------
# DocumentTool
# ---------------------------------------------------------------------------

class DocumentTool(BaseTool):
    """Create Word (.docx), Excel (.xlsx), or PDF documents."""

    name = "document_create"
    description = "Create Word/Excel/PDF documents from structured content"
    parameters = {
        "action": {
            "type": "string",
            "description": "Document type: word | excel | pdf",
            "required": True,
        },
        "path": {
            "type": "string",
            "description": "Output file path (e.g. C:/Users/treyd/Desktop/report.docx)",
            "required": True,
        },
        "title": {
            "type": "string",
            "description": "Document title (optional)",
        },
        "content": {
            "type": "string",
            "description": (
                "Markdown-like content: # headings, - bullets, | col | tables, "
                "plain text paragraphs"
            ),
            "required": True,
        },
    }

    # Maps action keywords to (builder_fn, default_extension)
    _BUILDERS = {
        "word": (_build_word, ".docx"),
        "docx": (_build_word, ".docx"),
        "excel": (_build_excel, ".xlsx"),
        "xlsx": (_build_excel, ".xlsx"),
        "pdf": (_build_pdf, ".pdf"),
    }

    def execute(self, action: str = "word", path: str = "", title: str = "",
                content: str = "") -> ToolResult:
        """Create a document with robust error handling and syntax sanitization.

        Risk Fix (Phase 2): Wraps all building logic in try/except.
        On failure, returns the exact Python exception so the caller can
        send it back to the LLM for syntax correction and retry.
        """
        action_lower = action.lower().strip()
        builder_info = self._BUILDERS.get(action_lower)
        if not builder_info:
            return ToolResult(
                False, None,
                f"Unknown document type '{action}'. Use: word, excel, or pdf",
            )

        builder_fn, default_ext = builder_info

        # Ensure path has correct extension
        if not path:
            path = os.path.join(os.path.expanduser("~"), "Desktop", f"document{default_ext}")
        elif not os.path.splitext(path)[1]:
            path = path + default_ext

        # Ensure output directory exists
        out_dir = os.path.dirname(path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        # --- Risk Fix: Robust sanitizer ---
        # Step 1: Parse content into structured blocks
        try:
            blocks = _parse_content(content)
        except Exception as exc:
            return ToolResult(
                False, None,
                f"SYSTEM ERROR: Content parsing failed — {type(exc).__name__}: {exc}. "
                f"Fix the Markdown syntax and retry.",
            )

        if not blocks:
            return ToolResult(
                False, None,
                "No content blocks parsed. Provide content using: "
                "# headings, - bullets, | col | tables, or plain text.",
            )

        # Step 2: Build document — catch any builder errors
        try:
            result_path = builder_fn(blocks, path, title)
        except ImportError as exc:
            pkg = "python-docx" if "docx" in str(exc) else (
                "openpyxl" if "openpyxl" in str(exc) else "reportlab"
            )
            return ToolResult(
                False, None,
                f"Missing dependency: {pkg}. Install with: pip install {pkg}",
            )
        except Exception as exc:
            return ToolResult(
                False, None,
                f"SYSTEM ERROR: Document build failed on {action_lower} — "
                f"{type(exc).__name__} at content block: {exc}. "
                f"Fix the Markdown syntax and retry.",
            )

        file_size = os.path.getsize(result_path) if os.path.exists(result_path) else 0
        return ToolResult(
            True,
            f"Document created: {result_path} ({file_size:,} bytes)",
            metadata={"path": result_path, "type": action_lower, "size": file_size},
        )
