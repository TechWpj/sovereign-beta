"""Shared fixtures for Sovereign Titan tests."""
from __future__ import annotations

import os
import pytest

# Force simulation mode during tests so we don't need a real model
os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")


@pytest.fixture
def model_nexus():
    """ModelNexus in simulation mode."""
    from sovereign_titan.cognitive.model_nexus import ModelNexus
    return ModelNexus({"backend": "simulation"})


@pytest.fixture
def tool_registry():
    """ToolRegistry with default tools."""
    from sovereign_titan.tools.registry import ToolRegistry
    return ToolRegistry()


@pytest.fixture
def security_kernel():
    """SecurityKernel with default config."""
    from sovereign_titan.security.kernel import SecurityKernel
    return SecurityKernel()


@pytest.fixture
def sandbox():
    """Sandbox with default config."""
    from sovereign_titan.cognitive.sandbox import Sandbox
    return Sandbox({})
