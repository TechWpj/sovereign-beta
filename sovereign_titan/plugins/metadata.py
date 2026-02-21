from __future__ import annotations

from typing import Any, Dict, List, Optional


class PluginMetadata:
    """Metadata for a plugin."""

    def __init__(self, name: str, version: str, author: str = "Unknown",
                 description: str = "", dependencies: Optional[List[str]] = None):
        self.name = name
        self.version = version
        self.author = author
        self.description = description
        self.dependencies = dependencies or []
        self.loaded_at: Optional[float] = None
        self.enabled = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "author": self.author,
            "description": self.description,
            "dependencies": self.dependencies,
            "loaded_at": self.loaded_at,
            "enabled": self.enabled
        }
