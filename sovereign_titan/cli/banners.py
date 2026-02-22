"""Unified banner printing."""
from __future__ import annotations

import sys
from sovereign_titan._version import VERSION


def print_banner(variant: str = "unified") -> None:
    """Print startup banner (ASCII-safe for all terminals)."""
    if variant == "cognitive":
        banner = f"""
+========================================================================================+
|                                                                                        |
|   SOVEREIGN TITAN - COGNITIVE CORE                                                     |
|   v{VERSION} OMEGA - THE AUTODIDACTIC SINGULARITY                                      |
|                                                                                        |
|   Cybernetic Physics | Holographic Memory | Active Inference                           |
|                                                                                        |
+========================================================================================+
"""
    else:
        banner = """
+========================================================================================+
|                                                                                        |
|   SOVEREIGN TITAN v101 - UNIFIED AUTONOMOUS OPERATING SYSTEM                           |
|   SELF-DEPLOYING EDITION                                                               |
|                                                                                        |
+========================================================================================+
"""
    try:
        print(banner)
    except UnicodeEncodeError:
        # Fallback for terminals that can't handle the output
        print("[Sovereign Titan v101 - Starting...]")
