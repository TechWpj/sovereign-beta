"""Smoke test: verify every subpackage can be imported without error."""
import importlib
import pytest

SUBPACKAGES = [
    "sovereign_titan",
    "sovereign_titan._compat",
    "sovereign_titan._version",
    "sovereign_titan.settings",
    "sovereign_titan.agents",
    "sovereign_titan.agents.react",
    "sovereign_titan.agents.orchestrator",
    "sovereign_titan.api",
    "sovereign_titan.api.server",
    "sovereign_titan.autodidactic",
    "sovereign_titan.autonomous",
    "sovereign_titan.cli",
    "sovereign_titan.cli.entry",
    "sovereign_titan.cognitive",
    "sovereign_titan.cognitive.model_nexus",
    "sovereign_titan.cognitive.sandbox",
    "sovereign_titan.computer_use",
    "sovereign_titan.database",
    "sovereign_titan.documents",
    "sovereign_titan.email_calendar",
    "sovereign_titan.email_calendar.providers",
    "sovereign_titan.finetuning",
    "sovereign_titan.image_gen",
    "sovereign_titan.kernel",
    "sovereign_titan.knowledge",
    "sovereign_titan.legacy_bridge",
    "sovereign_titan.mcp",
    "sovereign_titan.mcp.client",
    "sovereign_titan.memory",
    "sovereign_titan.models",
    "sovereign_titan.observability",
    "sovereign_titan.persona",
    "sovereign_titan.physics",
    "sovereign_titan.plugins",
    "sovereign_titan.routing",
    "sovereign_titan.safety",
    "sovereign_titan.security",
    "sovereign_titan.security.kernel",
    "sovereign_titan.self_improvement",
    "sovereign_titan.tools",
    "sovereign_titan.tools.registry",
    "sovereign_titan.tools.calculator",
    "sovereign_titan.tools.code",
    "sovereign_titan.tools.shell",
    "sovereign_titan.tools.file_ops",
    "sovereign_titan.utils",
    "sovereign_titan.utils.hardware",
    "sovereign_titan.vision",
    "sovereign_titan.vision.engine",
    "sovereign_titan.voice",
    "sovereign_titan.web_ui",
    "sovereign_titan.web_ui.server",
    "sovereign_titan.workflows",
]


@pytest.mark.parametrize("module_name", SUBPACKAGES)
def test_import(module_name: str):
    """Each subpackage should import without raising."""
    mod = importlib.import_module(module_name)
    assert mod is not None
