from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional

from sovereign_titan.utils import INTERNAL_LOG


class ConsciousnessEngine:
    """
    Consciousness Engine - Global workspace theory implementation.

    Features:
    - Limited capacity workspace (7+-2 items)
    - Attention-based broadcasting
    - Integration of multiple cognitive streams
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

        self.workspace_size = config.get("workspace_size", 7)
        self.broadcast_threshold = config.get("broadcast_threshold", 0.6)
        self.attention_decay = config.get("attention_decay", 0.1)

        # Global workspace
        self.workspace: List[Dict[str, Any]] = []

        # Attention weights
        self.attention: Dict[str, float] = {}

        # Integration buffer
        self.integration_buffer: Deque[Dict[str, Any]] = deque(maxlen=50)

        # Broadcast history
        self.broadcasts: Deque[Dict[str, Any]] = deque(maxlen=100)

        self.lock = threading.RLock()

        INTERNAL_LOG.info("ConsciousnessEngine", "Initialized", {
            "workspace_size": self.workspace_size,
            "broadcast_threshold": self.broadcast_threshold
        })

    def add_to_workspace(self, item: Dict[str, Any], source: str,
                        salience: float = 0.5) -> bool:
        """Add item to global workspace if salient enough."""
        with self.lock:
            item_entry = {
                "content": item,
                "source": source,
                "salience": salience,
                "timestamp": time.time(),
                "attention": salience
            }

            if len(self.workspace) < self.workspace_size:
                self.workspace.append(item_entry)
                self._sort_workspace()
                return True
            else:
                # Check if more salient than least salient item
                if salience > self.workspace[-1]["salience"]:
                    self.workspace[-1] = item_entry
                    self._sort_workspace()
                    return True

            return False

    def _sort_workspace(self) -> None:
        """Sort workspace by salience/attention."""
        self.workspace.sort(key=lambda x: x["attention"], reverse=True)

    def decay_attention(self) -> None:
        """Apply attention decay to workspace items."""
        with self.lock:
            for item in self.workspace:
                item["attention"] *= (1 - self.attention_decay)

            # Remove items below threshold
            self.workspace = [
                item for item in self.workspace
                if item["attention"] > 0.1
            ]

    def broadcast(self) -> Optional[Dict[str, Any]]:
        """Broadcast most salient workspace content."""
        with self.lock:
            if not self.workspace:
                return None

            # Get most salient item
            top_item = self.workspace[0]

            if top_item["attention"] >= self.broadcast_threshold:
                broadcast_content = {
                    "content": top_item["content"],
                    "source": top_item["source"],
                    "attention": top_item["attention"],
                    "timestamp": time.time()
                }

                self.broadcasts.append(broadcast_content)

                # Boost attention from broadcast
                top_item["attention"] = min(1.0, top_item["attention"] + 0.1)

                return broadcast_content

            return None

    def integrate(self, streams: Dict[str, Any]) -> Dict[str, Any]:
        """Integrate multiple cognitive streams into unified representation."""
        with self.lock:
            integration = {
                "timestamp": time.time(),
                "streams": streams,
                "workspace_state": [
                    {"source": item["source"], "attention": item["attention"]}
                    for item in self.workspace
                ],
                "dominant_source": None
            }

            # Find dominant stream
            if self.workspace:
                integration["dominant_source"] = self.workspace[0]["source"]

            self.integration_buffer.append(integration)

            return integration

    def get_workspace_contents(self) -> List[Dict[str, Any]]:
        """Get current workspace contents."""
        with self.lock:
            return [
                {
                    "source": item["source"],
                    "attention": item["attention"],
                    "content_preview": str(item["content"])[:100]
                }
                for item in self.workspace
            ]

    def get_stats(self) -> Dict[str, Any]:
        """Get consciousness engine statistics."""
        with self.lock:
            return {
                "workspace_size": len(self.workspace),
                "max_workspace": self.workspace_size,
                "total_broadcasts": len(self.broadcasts),
                "integrations": len(self.integration_buffer),
                "sources": list(set(item["source"] for item in self.workspace))
            }
