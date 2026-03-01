"""DocumentTool — create Word (.docx), Excel (.xlsx), and PDF documents.

Parses a Markdown-like content format and converts it to the target document
type using python-docx, openpyxl, or reportlab.

Content syntax:
    # Heading         → doc.add_heading(level=1)
    ## Sub-heading    → doc.add_heading(level=2)
    - bullet item     → bulleted list
    1. numbered item  → numbered list
    | col | col |     → table row
    ---               → page break
    **bold**          → bold text
    *italic*          → italic text
    ***bold italic*** → bold + italic
    ~~strikethrough~~ → strikethrough text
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


# Inline formatting regex — order matters (longest match first)
_INLINE_RE = re.compile(
    r'\*\*\*(.+?)\*\*\*'   # ***bold italic***
    r'|\*\*(.+?)\*\*'      # **bold**
    r'|\*(.+?)\*'          # *italic*
    r'|~~(.+?)~~'          # ~~strikethrough~~
)


def _parse_inline(text: str) -> List[Dict[str, Any]]:
    """Parse inline formatting markers into segments.

    Returns list of: {"text": str, "bold": bool, "italic": bool, "strikethrough": bool}
    """
    segments: List[Dict[str, Any]] = []
    last_end = 0

    for m in _INLINE_RE.finditer(text):
        # Plain text before this match
        if m.start() > last_end:
            segments.append({
                "text": text[last_end:m.start()],
                "bold": False, "italic": False, "strikethrough": False,
            })

        if m.group(1) is not None:       # ***bold italic***
            segments.append({"text": m.group(1), "bold": True, "italic": True, "strikethrough": False})
        elif m.group(2) is not None:      # **bold**
            segments.append({"text": m.group(2), "bold": True, "italic": False, "strikethrough": False})
        elif m.group(3) is not None:      # *italic*
            segments.append({"text": m.group(3), "bold": False, "italic": True, "strikethrough": False})
        elif m.group(4) is not None:      # ~~strikethrough~~
            segments.append({"text": m.group(4), "bold": False, "italic": False, "strikethrough": True})

        last_end = m.end()

    # Trailing plain text
    if last_end < len(text):
        segments.append({
            "text": text[last_end:],
            "bold": False, "italic": False, "strikethrough": False,
        })

    # If no formatting found, return a single plain segment
    if not segments:
        segments.append({"text": text, "bold": False, "italic": False, "strikethrough": False})

    return segments


def _strip_inline(text: str) -> str:
    """Remove inline formatting markers, returning plain text."""
    text = re.sub(r'\*\*\*(.+?)\*\*\*', r'\1', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'~~(.+?)~~', r'\1', text)
    return text


def _parse_content(content: str) -> List[Dict[str, Any]]:
    """Parse Markdown-like content into structured blocks.

    Returns a list of dicts:
        {"type": "heading", "level": int, "text": str, "segments": [...]}
        {"type": "bullet", "text": str, "segments": [...]}
        {"type": "numbered", "number": int, "text": str, "segments": [...]}
        {"type": "page_break"}
        {"type": "table", "headers": [...], "rows": [[...]]}
        {"type": "paragraph", "text": str, "segments": [...]}
    """
    blocks: List[Dict[str, Any]] = []
    lines = content.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]

        # Page break: --- (3 or more dashes on a line by themselves)
        if re.match(r'^\s*-{3,}\s*$', line):
            blocks.append({"type": "page_break"})
            i += 1
            continue

        # Heading: # ... ## ... ### ...
        heading_match = re.match(r'^(#{1,6})\s+(.+)$', line.strip())
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2).strip()
            blocks.append({
                "type": "heading", "level": level, "text": text,
                "segments": _parse_inline(text),
            })
            i += 1
            continue

        # Bullet: - item or * item (but not --- page break or ** bold)
        bullet_match = re.match(r'^\s*[-*]\s+(.+)$', line.strip())
        if bullet_match:
            text = bullet_match.group(1).strip()
            blocks.append({
                "type": "bullet", "text": text,
                "segments": _parse_inline(text),
            })
            i += 1
            continue

        # Numbered list: 1. item, 2. item, etc.
        numbered_match = re.match(r'^\s*(\d+)\.\s+(.+)$', line.strip())
        if numbered_match:
            num = int(numbered_match.group(1))
            text = numbered_match.group(2).strip()
            blocks.append({
                "type": "numbered", "number": num, "text": text,
                "segments": _parse_inline(text),
            })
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
            blocks.append({
                "type": "paragraph", "text": text,
                "segments": _parse_inline(text),
            })
        i += 1

    return blocks


# ---------------------------------------------------------------------------
# Document builders
# ---------------------------------------------------------------------------

def _add_formatted_runs(paragraph, segments: List[Dict[str, Any]]) -> None:
    """Add formatted runs to a python-docx paragraph from parsed segments."""
    for seg in segments:
        run = paragraph.add_run(seg["text"])
        if seg.get("bold"):
            run.bold = True
        if seg.get("italic"):
            run.italic = True
        if seg.get("strikethrough"):
            run.font.strike = True


def _build_word_docxjs(blocks: List[Dict[str, Any]], path: str, title: str = "",
                       subtitle: str = "") -> str:
    """Build a Word .docx via Node.js docx-js for professional formatting."""
    import json
    import subprocess

    script = os.path.join(os.path.dirname(__file__), "docx_builder.js")
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    payload = json.dumps({"title": title, "subtitle": subtitle, "blocks": blocks, "path": path})

    result = subprocess.run(
        ["node", script],
        input=payload, capture_output=True, text=True, timeout=30,
        cwd=project_root,  # so require('docx') finds node_modules/
    )

    if result.returncode != 0:
        raise RuntimeError(f"docx-js builder failed: {result.stderr[:500]}")

    output = json.loads(result.stdout)
    if not output.get("success"):
        raise RuntimeError(f"docx-js builder error: {output.get('error', 'unknown')}")

    return path


def _build_word_legacy(blocks: List[Dict[str, Any]], path: str, title: str = "",
                       subtitle: str = "") -> str:
    """Build a Word (.docx) document from parsed blocks (python-docx fallback)."""
    from docx import Document
    from docx.shared import Pt, RGBColor

    doc = Document()

    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)

    navy = RGBColor(0x1F, 0x49, 0x7D)
    for i in range(1, 4):
        heading_style_name = f"Heading {i}"
        if heading_style_name in doc.styles:
            h_style = doc.styles[heading_style_name]
            h_style.font.color.rgb = navy
            h_style.font.name = "Calibri"

    if title:
        title_para = doc.add_heading(title, level=0)
        for run in title_para.runs:
            run.font.color.rgb = navy

    for block in blocks:
        btype = block["type"]
        if btype == "page_break":
            doc.add_page_break()
        elif btype == "heading":
            level = min(block["level"], 9)
            segments = block.get("segments")
            if segments and any(s.get("bold") or s.get("italic") or s.get("strikethrough") for s in segments):
                p = doc.add_heading("", level=level)
                p.clear()
                _add_formatted_runs(p, segments)
                for run in p.runs:
                    run.font.color.rgb = navy
            else:
                h = doc.add_heading(_strip_inline(block["text"]), level=level)
                for run in h.runs:
                    run.font.color.rgb = navy
        elif btype == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            segments = block.get("segments")
            if segments:
                _add_formatted_runs(p, segments)
            else:
                p.add_run(block["text"])
        elif btype == "numbered":
            p = doc.add_paragraph(style="List Number")
            segments = block.get("segments")
            if segments:
                _add_formatted_runs(p, segments)
            else:
                p.add_run(block["text"])
        elif btype == "table":
            headers = block["headers"]
            rows = block["rows"]
            cols = max(len(headers), max((len(r) for r in rows), default=0)) if rows else len(headers)
            table = doc.add_table(rows=1 + len(rows), cols=cols)
            table.style = "Table Grid"
            for ci, header in enumerate(headers[:cols]):
                cell = table.rows[0].cells[ci]
                cell.text = ""
                run = cell.paragraphs[0].add_run(header)
                run.bold = True
            for ri, row in enumerate(rows):
                for ci, cell_text in enumerate(row[:cols]):
                    table.rows[ri + 1].cells[ci].text = cell_text
        elif btype == "paragraph":
            p = doc.add_paragraph()
            segments = block.get("segments")
            if segments:
                _add_formatted_runs(p, segments)
            else:
                p.add_run(block["text"])

    doc.save(path)
    return path


def _build_word(blocks: List[Dict[str, Any]], path: str, title: str = "",
                subtitle: str = "") -> str:
    """Build a Word .docx — uses docx-js for professional output, falls back to python-docx."""
    try:
        return _build_word_docxjs(blocks, path, title, subtitle=subtitle)
    except Exception as exc:
        logger.warning("docx-js builder unavailable (%s), falling back to python-docx", exc)
        return _build_word_legacy(blocks, path, title, subtitle=subtitle)


def _build_excel(blocks: List[Dict[str, Any]], path: str, title: str = "",
                  subtitle: str = "") -> str:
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
        if btype == "page_break":
            row_num += 3  # visual gap in Excel
        elif btype == "heading":
            ws.cell(row=row_num, column=1, value=_strip_inline(block["text"])).font = Font(
                bold=True, size=max(8, 16 - block["level"] * 2),
            )
            row_num += 1
        elif btype == "bullet":
            ws.cell(row=row_num, column=1, value=f"  • {_strip_inline(block['text'])}")
            row_num += 1
        elif btype == "numbered":
            ws.cell(row=row_num, column=1, value=f"  {block['number']}. {_strip_inline(block['text'])}")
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
            ws.cell(row=row_num, column=1, value=_strip_inline(block["text"]))
            row_num += 1

    wb.save(path)
    return path


def _segments_to_html(segments: List[Dict[str, Any]]) -> str:
    """Convert parsed inline segments to HTML tags for ReportLab Paragraph."""
    parts = []
    for seg in segments:
        text = seg["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if seg.get("bold") and seg.get("italic"):
            text = f"<b><i>{text}</i></b>"
        elif seg.get("bold"):
            text = f"<b>{text}</b>"
        elif seg.get("italic"):
            text = f"<i>{text}</i>"
        elif seg.get("strikethrough"):
            text = f"<strike>{text}</strike>"
        parts.append(text)
    return "".join(parts)


def _build_pdf(blocks: List[Dict[str, Any]], path: str, title: str = "",
                subtitle: str = "") -> str:
    """Build a PDF document from parsed blocks with professional styling."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.enums import TA_LEFT
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors

    doc = SimpleDocTemplate(path, pagesize=letter)
    styles = getSampleStyleSheet()

    # Professional body style
    body_style = ParagraphStyle(
        "ProfBody", parent=styles["BodyText"],
        fontName="Helvetica", fontSize=11, leading=15,
        spaceAfter=6,
    )
    # Numbered list style
    numbered_style = ParagraphStyle(
        "NumberedList", parent=body_style,
        leftIndent=24, spaceAfter=4,
    )

    story = []

    if title:
        story.append(Paragraph(title, styles["Title"]))
        story.append(Spacer(1, 0.3 * inch))

    for block in blocks:
        btype = block["type"]
        if btype == "page_break":
            story.append(PageBreak())
        elif btype == "heading":
            level = block["level"]
            style_name = f"Heading{min(level, 6)}" if f"Heading{min(level, 6)}" in [s.name for s in styles.byName.values()] else "Heading1"
            segments = block.get("segments")
            if segments:
                story.append(Paragraph(_segments_to_html(segments), styles[style_name]))
            else:
                story.append(Paragraph(block["text"], styles[style_name]))
        elif btype == "bullet":
            segments = block.get("segments")
            html = _segments_to_html(segments) if segments else block["text"]
            story.append(Paragraph(f"\u2022 {html}", body_style))
        elif btype == "numbered":
            segments = block.get("segments")
            html = _segments_to_html(segments) if segments else block["text"]
            story.append(Paragraph(f"{block['number']}. {html}", numbered_style))
        elif btype == "table":
            data = [block["headers"]] + block["rows"]
            # Pad rows to same length
            max_cols = max(len(r) for r in data) if data else 1
            data = [r + [""] * (max_cols - len(r)) for r in data]
            t = Table(data)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F497D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
            ]))
            story.append(t)
            story.append(Spacer(1, 0.2 * inch))
        elif btype == "paragraph":
            segments = block.get("segments")
            if segments:
                story.append(Paragraph(_segments_to_html(segments), body_style))
            else:
                story.append(Paragraph(block["text"], body_style))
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
        "subtitle": {
            "type": "string",
            "description": (
                "Cover page tagline shown below the title (Word docs only). "
                "ASK THE USER what they want this to say before generating. "
                "Examples: 'PREPARED FOR REVIEW', 'CONFIDENTIAL', "
                "'DRAFT — NOT FOR DISTRIBUTION', 'Final Report'. "
                "Defaults to empty (no tagline) if not provided."
            ),
        },
        "content": {
            "type": "string",
            "description": (
                "Markdown-like content: # headings, - bullets, 1. numbered lists, "
                "| col | tables, plain text paragraphs. "
                "Inline: **bold**, *italic*, ***bold italic***, ~~strikethrough~~. "
                "Use --- on a line for page breaks."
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
                subtitle: str = "", content: str = "") -> ToolResult:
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
            result_path = builder_fn(blocks, path, title, subtitle=subtitle)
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
