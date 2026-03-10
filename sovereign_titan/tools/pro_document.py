"""Professional Document Tool — PDF generation via WeasyPrint + Jinja2."""
from __future__ import annotations

import logging
import os
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


_DEFAULT_CSS = """\
@page { size: A4; margin: 2cm; }
body { font-family: 'Segoe UI', Arial, Helvetica, sans-serif; font-size: 12pt;
       line-height: 1.6; color: #222; }
h1 { font-size: 22pt; border-bottom: 2px solid #333; padding-bottom: 6px; }
h2 { font-size: 16pt; margin-top: 1.4em; }
h3 { font-size: 13pt; }
pre, code { font-family: 'Consolas', 'Courier New', monospace; font-size: 10pt;
            background: #f4f4f4; padding: 2px 4px; border-radius: 3px; }
pre { padding: 10px; overflow-x: auto; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; }
th, td { border: 1px solid #ccc; padding: 6px 10px; text-align: left; }
th { background: #f0f0f0; font-weight: 600; }
blockquote { border-left: 4px solid #888; margin: 1em 0; padding: 0.5em 1em;
             color: #555; background: #fafafa; }
"""

_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{{ title }}</title>
<style>{{ css }}</style>
</head>
<body>
{% if title %}<h1>{{ title }}</h1>{% endif %}
{{ body }}
</body>
</html>
"""


class ProDocumentTool(BaseTool):
    """Generate professional-grade PDF documents from markdown or HTML content."""

    name = "pro_document"
    description = (
        "Create a professional PDF document from markdown or HTML content. "
        "Accepts 'content' (markdown or HTML), 'output_path', and 'title'."
    )
    parameters = {
        "content": {
            "type": "string",
            "description": "Markdown or HTML content for the document body",
            "required": True,
        },
        "output_path": {
            "type": "string",
            "description": "File path for the output PDF (e.g., './report.pdf')",
            "required": True,
        },
        "title": {
            "type": "string",
            "description": "Document title (displayed as heading)",
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("ProDocument")

    def execute(self, content: str, output_path: str, title: str = "", **kwargs) -> ToolResult:
        try:
            from jinja2 import Template
        except ImportError:
            return ToolResult(False, None, "jinja2 is not installed. Run: pip install jinja2")
        try:
            from weasyprint import HTML
        except ImportError:
            return ToolResult(False, None, "weasyprint is not installed. Run: pip install weasyprint")

        # Convert markdown to HTML if content doesn't look like HTML
        body = content
        if not content.strip().startswith("<"):
            try:
                import markdown
                body = markdown.markdown(
                    content,
                    extensions=["tables", "fenced_code", "codehilite"],
                )
            except ImportError:
                # Minimal fallback: wrap in <pre> if no markdown lib
                body = f"<pre>{content}</pre>"

        try:
            template = Template(_HTML_TEMPLATE)
            html_str = template.render(title=title, body=body, css=_DEFAULT_CSS)

            # Ensure output directory exists
            out_dir = os.path.dirname(os.path.abspath(output_path))
            os.makedirs(out_dir, exist_ok=True)

            HTML(string=html_str).write_pdf(output_path)

            size = os.path.getsize(output_path)
            return ToolResult(
                True,
                f"PDF created: {output_path} ({size:,} bytes)",
                metadata={"path": output_path, "size": size},
            )
        except Exception as exc:
            return ToolResult(False, None, f"PDF generation failed: {exc}")
