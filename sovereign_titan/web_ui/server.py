from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI

_HTML_PATH = Path(__file__).parent / "dashboard.html"


def _load_html() -> str:
    """Load the dashboard HTML from the package data file."""
    try:
        return _HTML_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "<html><body><h1>Sovereign Titan Web UI</h1></body></html>"


class WebUIServer:
    """
    Serves the web UI dashboard.
    """

    def __init__(self, titan_api: Any):
        self.titan_api = titan_api
        self.logger = logging.getLogger("WebUI")

    def register_routes(self, app: 'FastAPI'):
        """Register web UI routes."""
        from fastapi.responses import HTMLResponse

        html_content = _load_html()

        @app.get("/", response_class=HTMLResponse)
        async def serve_ui():
            return html_content

        @app.get("/ui", response_class=HTMLResponse)
        async def serve_ui_alt():
            return html_content

        self.logger.info("Web UI routes registered")
