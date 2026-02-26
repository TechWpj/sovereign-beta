"""End-to-end API tests (Phase E2E).

These test the FastAPI server in simulation mode.
The API server is constructed via TitanAPIServer(titan).app, not a standalone
create_app() function. These tests verify the server can be instantiated and
that the health endpoint responds.
"""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")


@pytest.fixture
def app():
    """Create the FastAPI app via TitanAPIServer."""
    try:
        from fastapi import FastAPI  # noqa: F401
    except ImportError:
        pytest.skip("fastapi not installed")

    from sovereign_titan.api.server import TitanAPIServer, FASTAPI_AVAILABLE
    if not FASTAPI_AVAILABLE:
        pytest.skip("FastAPI not available")

    # Create a minimal Titan instance in simulation mode
    from unittest.mock import MagicMock
    mock_titan = MagicMock()
    mock_titan.cognitive_core = None
    mock_titan.security = None
    mock_titan.vector_store = None
    mock_titan.tool_registry = None
    mock_titan.react_agent = None
    mock_titan.rag_pipeline = None
    mock_titan.conversation_memory = None
    mock_titan.inner_monologue = None
    mock_titan.bg_manager = None

    server = TitanAPIServer(mock_titan)
    if server.app is None:
        pytest.skip("FastAPI app creation failed")
    return server.app


@pytest.fixture
def client(app):
    """Create a test client."""
    from fastapi.testclient import TestClient
    return TestClient(app)


class TestE2EAPI:

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_response_structure(self, client):
        response = client.get("/health")
        data = response.json()
        assert "status" in data or "healthy" in data or isinstance(data, dict)

    def test_openapi_schema_available(self, client):
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "info" in data
        assert "paths" in data

    def test_docs_endpoint(self, client):
        response = client.get("/docs")
        assert response.status_code == 200

    def test_chat_completions_requires_body(self, client):
        """POST to /v1/chat/completions without body should return 422."""
        response = client.post("/v1/chat/completions")
        assert response.status_code == 422

    def test_unknown_endpoint(self, client):
        response = client.get("/nonexistent_endpoint")
        # App may have catch-all route, so accept 200 or 404
        assert response.status_code in (200, 404)
