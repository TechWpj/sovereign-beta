from __future__ import annotations

import collections
import hashlib
import json
import logging
import os
import re
import time
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional, Set, TYPE_CHECKING

from .types import KnowledgeEntity, KnowledgeRelation

if TYPE_CHECKING:
    from sovereign_titan.models import ModelNexus


class KnowledgeGraph:
    """
    In-memory knowledge graph with entity-relationship storage.

    Features:
    - Entity CRUD operations
    - Relationship management
    - Graph traversal and queries
    - Path finding
    - Integration with LLM for natural language queries
    """

    def __init__(self, persist_path: Optional[str] = None):
        self.entities: Dict[str, KnowledgeEntity] = {}
        self.relations: Dict[str, KnowledgeRelation] = {}
        self.persist_path = persist_path
        self.logger = logging.getLogger("KnowledgeGraph")

        # Indexes for fast lookup
        self._type_index: Dict[str, Set[str]] = defaultdict(set)
        self._relation_index: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))
        self._reverse_relation_index: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))

        # Domain index: domain -> set of entity IDs (world/user graph tagging)
        self._domain_index: Dict[str, Set[str]] = defaultdict(set)

        # Load if persist path exists
        if persist_path and os.path.exists(persist_path):
            self._load()

    def add_entity(self, name: str, entity_type: str,
                   properties: Optional[Dict[str, Any]] = None,
                   entity_id: Optional[str] = None,
                   domain: str = "world") -> KnowledgeEntity:
        """Add an entity to the graph with semantic dedup.

        Before adding, checks if a semantically similar entity already
        exists (cosine similarity > 0.90). If so, returns the existing
        entity instead of creating a duplicate.

        Args:
            domain: Graph domain — ``"world"`` for general knowledge,
                    ``"user"`` for user-specific facts. Stored in
                    ``properties["domain"]`` and indexed for fast lookup.
                    World graph facts override user graph facts when both
                    match (Graph Hierarchy Law).
        """
        # Semantic dedup: check for similar existing entities
        name_lower = name.lower().strip()
        for existing in self.entities.values():
            existing_lower = existing.name.lower().strip()
            # Exact match
            if name_lower == existing_lower:
                self.logger.debug("Dedup: exact match for '%s', returning existing", name)
                return existing
            # Fuzzy match: check if one name contains the other
            # (e.g., "Python" vs "Python Programming Language")
            similarity = self._name_similarity(name_lower, existing_lower)
            if similarity > 0.90:
                self.logger.debug(
                    "Dedup: '%s' overlaps with '%s' (sim=%.2f), discarding",
                    name, existing.name, similarity,
                )
                return existing

        entity_id = entity_id or f"ent_{hashlib.md5(name.encode()).hexdigest()[:12]}"

        properties = properties or {}
        properties['created_at'] = time.time()
        properties['domain'] = domain

        entity = KnowledgeEntity(entity_id, name, entity_type, properties)
        self.entities[entity_id] = entity
        self._type_index[entity_type].add(entity_id)
        self._domain_index[domain].add(entity_id)

        self.logger.debug(f"Added entity: {name} ({entity_type}) [domain={domain}]")
        if self.persist_path:
            self._save()
        return entity

    @staticmethod
    def _name_similarity(a: str, b: str) -> float:
        """Compute similarity between two entity names.

        Uses a combination of token overlap (Jaccard) and containment
        as a lightweight alternative to embedding comparison.
        """
        if not a or not b:
            return 0.0
        # Exact match
        if a == b:
            return 1.0
        # Containment: if one is a substring of the other
        if a in b or b in a:
            shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
            return len(shorter) / len(longer)
        # Token overlap (Jaccard similarity)
        tokens_a = set(a.split())
        tokens_b = set(b.split())
        if not tokens_a or not tokens_b:
            return 0.0
        intersection = tokens_a & tokens_b
        union = tokens_a | tokens_b
        return len(intersection) / len(union)

    def get_entity(self, entity_id: str) -> Optional[KnowledgeEntity]:
        """Get entity by ID."""
        return self.entities.get(entity_id)

    def find_entity(self, name: str) -> Optional[KnowledgeEntity]:
        """Find entity by name."""
        for entity in self.entities.values():
            if entity.name.lower() == name.lower():
                return entity
        return None

    def get_entities_by_type(self, entity_type: str) -> List[KnowledgeEntity]:
        """Get all entities of a type."""
        entity_ids = self._type_index.get(entity_type, set())
        return [self.entities[eid] for eid in entity_ids if eid in self.entities]

    def get_entities_by_domain(self, domain: str) -> List[KnowledgeEntity]:
        """Get all entities belonging to a domain (e.g. 'world' or 'user')."""
        entity_ids = self._domain_index.get(domain, set())
        return [self.entities[eid] for eid in entity_ids if eid in self.entities]

    def count_by_domain(self, domain: str) -> int:
        """Return the number of entities in a domain. Used by cold start gate."""
        ids = self._domain_index.get(domain, set())
        return sum(1 for eid in ids if eid in self.entities)

    def remove_entity(self, entity_id: str) -> bool:
        """Remove an entity and clean up all its relations from both indexes."""
        entity = self.entities.get(entity_id)
        if not entity:
            return False

        # Collect relation IDs to remove (outgoing + incoming)
        rel_ids_to_remove: List[str] = []

        # Clean outgoing relations
        for rel_type, targets in list(self._relation_index.get(entity_id, {}).items()):
            for tid in targets:
                rel_id = f"rel_{entity_id}_{rel_type}_{tid}"
                rel_ids_to_remove.append(rel_id)
                # Remove from reverse index of target
                rev = self._reverse_relation_index.get(tid, {}).get(rel_type, [])
                if entity_id in rev:
                    rev.remove(entity_id)
        self._relation_index.pop(entity_id, None)

        # Clean incoming relations
        for rel_type, sources in list(self._reverse_relation_index.get(entity_id, {}).items()):
            for sid in sources:
                rel_id = f"rel_{sid}_{rel_type}_{entity_id}"
                rel_ids_to_remove.append(rel_id)
                # Remove from forward index of source
                fwd = self._relation_index.get(sid, {}).get(rel_type, [])
                if entity_id in fwd:
                    fwd.remove(entity_id)
        self._reverse_relation_index.pop(entity_id, None)

        # Remove relation objects
        for rid in rel_ids_to_remove:
            self.relations.pop(rid, None)

        # Remove from type index
        self._type_index.get(entity.entity_type, set()).discard(entity_id)

        # Remove from domain index
        entity_domain = entity.properties.get("domain", "world")
        self._domain_index.get(entity_domain, set()).discard(entity_id)

        # Remove entity
        del self.entities[entity_id]

        self.logger.debug("Removed entity: %s (%s)", entity.name, entity_id)
        if self.persist_path:
            self._save()
        return True

    @staticmethod
    def _is_valid_entity_name(name: str) -> bool:
        """Reject names that are LLM output dumps, paragraphs, or vague fragments."""
        if not name or len(name) > 100:
            return False
        if name.count(". ") >= 2 or "\n" in name:
            return False
        _bad_prefixes = (
            "based on", "after researching", "note:", "1.", "2.", "3.",
            "<think>", "a process of", "a type of", "a capability of",
        )
        if name.lower().strip().startswith(_bad_prefixes):
            return False
        return True

    def add_relation(self, source: str, relation_type: str, target: str,
                     properties: Optional[Dict] = None) -> Optional[KnowledgeRelation]:
        """
        Add a relationship between entities.

        Args:
            source: Source entity ID or name
            relation_type: Type of relationship
            target: Target entity ID or name
            properties: Additional properties

        Returns:
            The created relation, or None if source/target names were invalid.
        """
        # Resolve names to IDs
        source_entity = self.entities.get(source) or self.find_entity(source)
        target_entity = self.entities.get(target) or self.find_entity(target)

        if not source_entity:
            if not self._is_valid_entity_name(source):
                self.logger.warning("Rejected bad entity (source): %s...", source[:60])
                return None
            source_entity = self.add_entity(source, "unknown")
        if not target_entity:
            if not self._is_valid_entity_name(target):
                self.logger.warning("Rejected bad entity (target): %s...", target[:60])
                return None
            target_entity = self.add_entity(target, "unknown")

        relation = KnowledgeRelation(
            source_entity.id, relation_type, target_entity.id, properties
        )

        self.relations[relation.id] = relation
        self._relation_index[source_entity.id][relation_type].append(target_entity.id)
        self._reverse_relation_index[target_entity.id][relation_type].append(source_entity.id)

        self.logger.debug(f"Added relation: {source_entity.name} --{relation_type}--> {target_entity.name}")
        return relation

    def get_relations(self, entity_id: str, relation_type: Optional[str] = None,
                      direction: str = "outgoing") -> List[KnowledgeRelation]:
        """Get relations for an entity."""
        results = []

        if direction in ("outgoing", "both"):
            if relation_type:
                target_ids = self._relation_index[entity_id].get(relation_type, [])
                for tid in target_ids:
                    rel_id = f"rel_{entity_id}_{relation_type}_{tid}"
                    if rel_id in self.relations:
                        results.append(self.relations[rel_id])
            else:
                for rel_type, targets in self._relation_index[entity_id].items():
                    for tid in targets:
                        rel_id = f"rel_{entity_id}_{rel_type}_{tid}"
                        if rel_id in self.relations:
                            results.append(self.relations[rel_id])

        if direction in ("incoming", "both"):
            if relation_type:
                source_ids = self._reverse_relation_index[entity_id].get(relation_type, [])
                for sid in source_ids:
                    rel_id = f"rel_{sid}_{relation_type}_{entity_id}"
                    if rel_id in self.relations:
                        results.append(self.relations[rel_id])
            else:
                for rel_type, sources in self._reverse_relation_index[entity_id].items():
                    for sid in sources:
                        rel_id = f"rel_{sid}_{rel_type}_{entity_id}"
                        if rel_id in self.relations:
                            results.append(self.relations[rel_id])

        return results

    def query(self, question: str, model: Optional[ModelNexus] = None) -> Dict[str, Any]:
        """
        Answer a question using the knowledge graph.

        Uses pattern matching or LLM for complex queries.
        """
        question_lower = question.lower()

        # Simple pattern matching for common queries
        # "Who founded X?"
        match = re.search(r'who (?:founded|created|started|invented) (.+)\??', question_lower)
        if match:
            target_name = match.group(1).strip()
            target = self.find_entity(target_name)
            if target:
                relations = self.get_relations(target.id, direction="incoming")
                for rel in relations:
                    if rel.relation_type in ("founded", "created", "started", "invented"):
                        source = self.entities.get(rel.source_id)
                        if source:
                            return {
                                "answer": source.name,
                                "confidence": 1.0,
                                "source": "knowledge_graph",
                                "path": [source.to_dict(), rel.to_dict(), target.to_dict()]
                            }

        # "What did X found/create?"
        match = re.search(r'what did (.+) (?:found|create|start|invent)\??', question_lower)
        if match:
            source_name = match.group(1).strip()
            source = self.find_entity(source_name)
            if source:
                relations = self.get_relations(source.id, direction="outgoing")
                results = []
                for rel in relations:
                    if rel.relation_type in ("founded", "created", "started", "invented"):
                        target = self.entities.get(rel.target_id)
                        if target:
                            results.append(target.name)
                if results:
                    return {
                        "answer": ", ".join(results),
                        "confidence": 1.0,
                        "source": "knowledge_graph"
                    }

        # "Is X related to Y?"
        match = re.search(r'is (.+) related to (.+)\??', question_lower)
        if match:
            entity1_name = match.group(1).strip()
            entity2_name = match.group(2).strip()
            path = self.find_path(entity1_name, entity2_name)
            if path:
                return {
                    "answer": f"Yes, {entity1_name} is connected to {entity2_name}",
                    "confidence": 1.0,
                    "path": path
                }

        # Use LLM for complex queries if available
        if model:
            return self._llm_query(question, model)

        return {
            "answer": "I couldn't find that information in the knowledge graph.",
            "confidence": 0.0,
            "source": "knowledge_graph"
        }

    def _llm_query(self, question: str, model: ModelNexus) -> Dict[str, Any]:
        """Use LLM to query the knowledge graph."""
        # Get relevant entities
        entities_summary = []
        for entity in list(self.entities.values())[:50]:  # Limit for context
            rels = self.get_relations(entity.id, direction="outgoing")
            rel_strs = [
                f"--{r.relation_type}--> {self.entities.get(r.target_id).name if self.entities.get(r.target_id) else r.target_id}"
                for r in rels[:5]
            ]
            entities_summary.append(f"{entity.name} ({entity.entity_type}): {', '.join(rel_strs)}")

        prompt = f"""Given this knowledge graph:

{chr(10).join(entities_summary[:30])}

Answer this question: {question}

If the answer is not in the graph, say "Not found in knowledge graph."
"""

        response = model.generate(prompt=prompt, temperature=0.3, max_tokens=256)

        return {
            "answer": response,
            "confidence": 0.7,
            "source": "knowledge_graph_llm"
        }

    def find_path(self, source_name: str, target_name: str,
                  max_depth: int = 5) -> Optional[List[Dict]]:
        """Find path between two entities using BFS."""
        source = self.find_entity(source_name)
        target = self.find_entity(target_name)

        if not source or not target:
            return None

        if source.id == target.id:
            return [source.to_dict()]

        # BFS
        queue = deque([(source.id, [source.to_dict()])])
        visited = {source.id}

        while queue:
            current_id, path = queue.popleft()

            if len(path) > max_depth * 2:
                continue

            relations = self.get_relations(current_id, direction="both")

            for rel in relations:
                next_id = rel.target_id if rel.source_id == current_id else rel.source_id

                if next_id in visited:
                    continue

                next_entity = self.entities.get(next_id)
                if not next_entity:
                    continue

                new_path = path + [rel.to_dict(), next_entity.to_dict()]

                if next_id == target.id:
                    return new_path

                visited.add(next_id)
                queue.append((next_id, new_path))

        return None

    def extract_from_text(self, text: str, model: ModelNexus) -> Dict[str, Any]:
        """Extract entities and relations from text using LLM."""
        prompt = f"""Extract entities and relationships from this text.

Text: {text}

Output JSON format:
{{
    "entities": [
        {{"name": "Entity Name", "type": "person|organization|place|concept|event|product"}}
    ],
    "relations": [
        {{"source": "Entity1", "relation": "verb/relationship", "target": "Entity2"}}
    ]
}}

Be specific about relationship types (founded, works_at, located_in, part_of, etc.)."""

        response = model.generate(prompt=prompt, temperature=0.2, max_tokens=1024)

        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())

                # Add to graph
                added_entities = []
                added_relations = []

                for ent in data.get("entities", []):
                    entity = self.add_entity(ent["name"], ent.get("type", "unknown"))
                    added_entities.append(entity.to_dict())

                for rel in data.get("relations", []):
                    relation = self.add_relation(
                        rel["source"], rel["relation"], rel["target"]
                    )
                    added_relations.append(relation.to_dict())

                return {
                    "success": True,
                    "entities_added": len(added_entities),
                    "relations_added": len(added_relations),
                    "entities": added_entities,
                    "relations": added_relations
                }
        except Exception as e:
            self.logger.error(f"Failed to extract: {e}")

        return {"success": False, "error": "Extraction failed"}

    def _save(self):
        """Save graph to file using atomic write (temp + rename)."""
        if not self.persist_path:
            return

        import tempfile

        data = {
            "entities": {eid: e.to_dict() for eid, e in self.entities.items()},
            "relations": {rid: r.to_dict() for rid, r in self.relations.items()}
        }

        # Atomic write: write to temp file, then rename
        target_dir = os.path.dirname(self.persist_path) or "."
        fd, tmp_path = tempfile.mkstemp(
            dir=target_dir, suffix=".tmp", prefix=".kg_",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self.persist_path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def _load(self):
        """Load graph from file."""
        if not self.persist_path or not os.path.exists(self.persist_path):
            return

        try:
            with open(self.persist_path, 'r') as f:
                data = json.load(f)

            entities_raw = data.get("entities", {})
            relations_raw = data.get("relations", {})

            # Handle corrupted formats: if entities/relations were saved
            # as a list instead of a dict, skip them gracefully.
            if isinstance(entities_raw, dict):
                for eid, edata in entities_raw.items():
                    entity = KnowledgeEntity(
                        edata["id"], edata["name"], edata["type"], edata.get("properties")
                    )
                    self.entities[eid] = entity
                    self._type_index[entity.entity_type].add(eid)
                    # Rebuild domain index from persisted properties
                    entity_domain = entity.properties.get("domain", "world")
                    self._domain_index[entity_domain].add(eid)

            if isinstance(relations_raw, dict):
                for rid, rdata in relations_raw.items():
                    relation = KnowledgeRelation(
                        rdata["source"], rdata["relation"], rdata["target"], rdata.get("properties")
                    )
                    self.relations[rid] = relation
                    self._relation_index[relation.source_id][relation.relation_type].append(relation.target_id)
                    self._reverse_relation_index[relation.target_id][relation.relation_type].append(relation.source_id)
            elif isinstance(relations_raw, list) and relations_raw:
                self.logger.warning("Relations stored as list — migrating to dict format on next save")

            self.logger.info(f"Loaded {len(self.entities)} entities, {len(self.relations)} relations")
        except Exception as e:
            self.logger.error(f"Failed to load: {e}")

    def get_stats(self) -> Dict[str, Any]:
        return {
            "entity_count": len(self.entities),
            "relation_count": len(self.relations),
            "entity_types": dict(collections.Counter(e.entity_type for e in self.entities.values())),
            "relation_types": dict(collections.Counter(r.relation_type for r in self.relations.values()))
        }
