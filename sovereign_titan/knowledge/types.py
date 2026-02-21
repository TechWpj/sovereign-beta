from __future__ import annotations

import time
from typing import Any, Dict, Optional


class KnowledgeEntity:
    """Represents an entity in the knowledge graph."""

    def __init__(self, id: str, name: str, entity_type: str,
                 properties: Optional[Dict[str, Any]] = None):
        self.id = id
        self.name = name
        self.entity_type = entity_type
        self.properties = properties or {}
        self.created_at = time.time()
        self.updated_at = time.time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.entity_type,
            "properties": self.properties,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    def __repr__(self):
        return f"Entity({self.name}, type={self.entity_type})"


class KnowledgeRelation:
    """Represents a relationship between entities."""

    def __init__(self, source_id: str, relation_type: str, target_id: str,
                 properties: Optional[Dict[str, Any]] = None):
        self.id = f"rel_{source_id}_{relation_type}_{target_id}"
        self.source_id = source_id
        self.relation_type = relation_type
        self.target_id = target_id
        self.properties = properties or {}
        self.created_at = time.time()
        self.weight = properties.get("weight", 1.0) if properties else 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source_id,
            "relation": self.relation_type,
            "target": self.target_id,
            "properties": self.properties,
            "weight": self.weight
        }

    def __repr__(self):
        return f"Relation({self.source_id} --{self.relation_type}--> {self.target_id})"
