"""Sovereign Titan - Unified Autonomous Operating System."""
from __future__ import annotations

from sovereign_titan._version import VERSION, CODENAME, BUILD_DATE
from sovereign_titan.cli.entry import create_enhanced_titan, main

__version__ = VERSION
__all__ = [
    "VERSION",
    "CODENAME",
    "BUILD_DATE",
    "create_enhanced_titan",
    "main",
]
