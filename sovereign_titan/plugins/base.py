from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, List

from sovereign_titan.plugins.metadata import PluginMetadata

if TYPE_CHECKING:
    pass


class PluginBase(ABC):
    """
    Base class for all plugins.

    Plugins can:
    - Add new tools
    - Add event handlers
    - Extend API endpoints
    - Provide custom agents
    """

    # Override in subclass
    metadata = PluginMetadata("base", "0.0.0")

    def __init__(self):
        self.logger = logging.getLogger(f"Plugin.{self.metadata.name}")
        self._registered_tools: List[str] = []
        self._registered_handlers: List[str] = []

    @abstractmethod
    def register(self, titan: Any) -> bool:
        """
        Register the plugin with Titan.

        Args:
            titan: The Titan instance

        Returns:
            True if registration successful
        """
        pass

    def unregister(self, titan: Any) -> bool:
        """
        Unregister the plugin.

        Override if cleanup is needed.
        """
        # Remove registered tools
        for tool_name in self._registered_tools:
            if hasattr(titan, 'tool_registry'):
                titan.tool_registry.unregister(tool_name)

        return True

    def on_load(self):
        """Called when plugin is loaded."""
        self.logger.info(f"Plugin loaded: {self.metadata.name} v{self.metadata.version}")

    def on_unload(self):
        """Called when plugin is unloaded."""
        self.logger.info(f"Plugin unloaded: {self.metadata.name}")
