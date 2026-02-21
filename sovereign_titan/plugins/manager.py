from __future__ import annotations

import importlib.util
import inspect
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from sovereign_titan.plugins.metadata import PluginMetadata
from sovereign_titan.plugins.base import PluginBase

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    Observer = None  # type: ignore[assignment,misc]
    FileSystemEventHandler = None  # type: ignore[assignment,misc]


class PluginManager:
    """
    Manages plugin discovery, loading, and lifecycle.

    Features:
    - Auto-discovery from plugin directories
    - Hot-reload support
    - Dependency management
    - Enable/disable plugins
    """

    def __init__(self, plugin_dirs: Optional[List[str]] = None):
        self.plugin_dirs = plugin_dirs or ["./plugins", "~/.titan/plugins"]
        self.plugins: Dict[str, PluginBase] = {}
        self.logger = logging.getLogger("PluginManager")

        # File watcher for hot-reload
        self._observer = None
        self._watching = False

        # Ensure plugin directories exist
        for dir_path in self.plugin_dirs:
            expanded = os.path.expanduser(dir_path)
            os.makedirs(expanded, exist_ok=True)

    def discover(self) -> List[str]:
        """Discover available plugins."""
        discovered = []

        for dir_path in self.plugin_dirs:
            expanded = os.path.expanduser(dir_path)
            if not os.path.isdir(expanded):
                continue

            for filename in os.listdir(expanded):
                if filename.endswith('.py') and not filename.startswith('_'):
                    plugin_path = os.path.join(expanded, filename)
                    discovered.append(plugin_path)
                    self.logger.debug(f"Discovered plugin: {plugin_path}")

        return discovered

    def load_plugin(self, plugin_path: str, titan: Optional[Any] = None) -> bool:
        """
        Load a plugin from file.

        Args:
            plugin_path: Path to plugin Python file
            titan: Optional Titan instance to register with

        Returns:
            True if loading successful
        """
        try:
            # Load module
            spec = importlib.util.spec_from_file_location(
                f"titan_plugin_{Path(plugin_path).stem}",
                plugin_path
            )
            if not spec or not spec.loader:
                return False

            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)

            # Find plugin class
            plugin_class = None
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, PluginBase) and obj is not PluginBase:
                    plugin_class = obj
                    break

            if not plugin_class:
                # Check for register function (simple plugin format)
                if hasattr(module, 'register'):
                    return self._load_simple_plugin(module, plugin_path, titan)
                self.logger.warning(f"No plugin class found in {plugin_path}")
                return False

            # Instantiate and register
            plugin = plugin_class()
            plugin.metadata.loaded_at = time.time()

            if titan:
                if not plugin.register(titan):
                    self.logger.error(f"Plugin registration failed: {plugin.metadata.name}")
                    return False

            plugin.on_load()
            self.plugins[plugin.metadata.name] = plugin
            self.logger.info(f"Loaded plugin: {plugin.metadata.name} v{plugin.metadata.version}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to load plugin {plugin_path}: {e}")
            return False

    def _load_simple_plugin(self, module: Any, plugin_path: str,
                           titan: Optional[Any]) -> bool:
        """Load a simple plugin with just a register() function."""
        try:
            plugin_name = Path(plugin_path).stem

            # Create wrapper plugin
            class SimplePlugin(PluginBase):
                metadata = PluginMetadata(
                    name=plugin_name,
                    version=getattr(module, '__version__', '1.0.0'),
                    author=getattr(module, '__author__', 'Unknown'),
                    description=getattr(module, '__doc__', '') or ''
                )

                def register(self, titan):
                    return module.register(titan)

            plugin = SimplePlugin()
            plugin.metadata.loaded_at = time.time()

            if titan:
                if not plugin.register(titan):
                    return False

            plugin.on_load()
            self.plugins[plugin_name] = plugin
            return True

        except Exception as e:
            self.logger.error(f"Failed to load simple plugin: {e}")
            return False

    def unload_plugin(self, name: str, titan: Optional[Any] = None) -> bool:
        """Unload a plugin."""
        if name not in self.plugins:
            return False

        plugin = self.plugins[name]

        try:
            if titan:
                plugin.unregister(titan)
            plugin.on_unload()
            del self.plugins[name]
            self.logger.info(f"Unloaded plugin: {name}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to unload plugin {name}: {e}")
            return False

    def load_all(self, titan: Optional[Any] = None) -> int:
        """Load all discovered plugins."""
        discovered = self.discover()
        loaded = 0

        for plugin_path in discovered:
            if self.load_plugin(plugin_path, titan):
                loaded += 1

        self.logger.info(f"Loaded {loaded}/{len(discovered)} plugins")
        return loaded

    def reload_plugin(self, name: str, titan: Optional[Any] = None) -> bool:
        """Reload a plugin."""
        if name not in self.plugins:
            return False

        # Find plugin path
        plugin_path = None
        for dir_path in self.plugin_dirs:
            expanded = os.path.expanduser(dir_path)
            potential_path = os.path.join(expanded, f"{name}.py")
            if os.path.isfile(potential_path):
                plugin_path = potential_path
                break

        if not plugin_path:
            return False

        # Unload and reload
        self.unload_plugin(name, titan)
        return self.load_plugin(plugin_path, titan)

    def start_watching(self, titan: Optional[Any] = None):
        """Start watching plugin directories for changes."""
        if not WATCHDOG_AVAILABLE:
            self.logger.warning("Watchdog not available for hot-reload")
            return

        if self._watching:
            return

        class PluginReloadHandler(FileSystemEventHandler):
            def __init__(handler_self, manager, titan_instance):
                handler_self.manager = manager
                handler_self.titan = titan_instance

            def on_modified(handler_self, event):
                if event.src_path.endswith('.py'):
                    plugin_name = Path(event.src_path).stem
                    handler_self.manager.logger.info(f"Plugin modified: {plugin_name}")
                    handler_self.manager.reload_plugin(plugin_name, handler_self.titan)

        self._observer = Observer()
        handler = PluginReloadHandler(self, titan)

        for dir_path in self.plugin_dirs:
            expanded = os.path.expanduser(dir_path)
            if os.path.isdir(expanded):
                self._observer.schedule(handler, expanded, recursive=False)

        self._observer.start()
        self._watching = True
        self.logger.info("Started watching plugin directories")

    def stop_watching(self):
        """Stop watching plugin directories."""
        if self._observer and self._watching:
            self._observer.stop()
            self._observer.join()
            self._watching = False
            self.logger.info("Stopped watching plugin directories")

    def get_plugin(self, name: str) -> Optional[PluginBase]:
        """Get a plugin by name."""
        return self.plugins.get(name)

    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all loaded plugins."""
        return [p.metadata.to_dict() for p in self.plugins.values()]

    def enable_plugin(self, name: str) -> bool:
        """Enable a plugin."""
        if name in self.plugins:
            self.plugins[name].metadata.enabled = True
            return True
        return False

    def disable_plugin(self, name: str) -> bool:
        """Disable a plugin."""
        if name in self.plugins:
            self.plugins[name].metadata.enabled = False
            return True
        return False
