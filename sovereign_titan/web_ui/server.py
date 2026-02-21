from __future__ import annotations

import logging
import time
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
    Serves the web UI dashboard and data endpoints.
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

        @app.get("/ui/status")
        async def ui_status():
            """Return real system status for the dashboard."""
            titan = self.titan_api.titan
            status = titan.get_status() if titan else {}

            model_stats = {}
            if titan and titan.cognitive_core and hasattr(titan.cognitive_core, "model_nexus"):
                model_stats = titan.cognitive_core.model_nexus.get_stats()

            tools = []
            if self.titan_api.tool_registry:
                tools = self.titan_api.tool_registry.list_tools()

            memory_stats = {}
            if self.titan_api.vector_store:
                memory_stats = self.titan_api.vector_store.get_stats()

            return {
                "system": status,
                "model": model_stats,
                "tools": tools,
                "memory": memory_stats,
            }

        @app.get("/ui/health")
        async def ui_health():
            """Return API stats and observability data."""
            api_stats = self.titan_api._stats.copy()
            api_stats["uptime"] = time.time() - api_stats.get("start_time", time.time())

            observability = {}
            titan = self.titan_api.titan
            if hasattr(titan, "observability") and titan.observability:
                try:
                    observability = {
                        "health": titan.observability.health.check_all()
                        if hasattr(titan.observability, "health") else {},
                    }
                except Exception:
                    pass

            return {
                "api": api_stats,
                "observability": observability,
            }

        self.logger.info("Web UI routes registered")
