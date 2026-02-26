"""Step DAG with Dependency Validation.

Provides a directed acyclic graph of execution steps that enforces
ordering constraints at build-time and tracks completion at run-time.

Used by:
  - ExecutionPathRouter (deterministic multi-step workflows)
  - ReActAgent (structured plan tracking)
  - AgentOrchestrator (topological step execution)
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set


class StepOrderError(Exception):
    """Raised when step ordering constraints are violated."""


@dataclass
class StepNode:
    """A single step in the execution DAG.

    Attributes:
        id: Unique step identifier (e.g. "s1", "s2").
        tool: Tool name to call.
        description: Human-readable step description.
        params_template: Static params known at plan time.
        requires: Step IDs that MUST complete before this step runs.
        provides: Variable names this step produces after completion.
        needs: Variable names this step consumes at execution time.
        status: pending | running | completed | failed | skipped.
        result: Stored result after completion.
        error: Error message if failed.
    """
    id: str
    tool: str
    description: str = ""
    params_template: Dict[str, Any] = field(default_factory=dict)
    requires: Set[str] = field(default_factory=set)
    provides: Set[str] = field(default_factory=set)
    needs: Set[str] = field(default_factory=set)
    status: str = "pending"
    result: Optional[Any] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "tool": self.tool,
            "description": self.description,
            "params_template": self.params_template,
            "requires": sorted(self.requires),
            "provides": sorted(self.provides),
            "needs": sorted(self.needs),
            "status": self.status,
            "result": self.result,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> StepNode:
        return cls(
            id=d["id"],
            tool=d["tool"],
            description=d.get("description", ""),
            params_template=d.get("params_template", {}),
            requires=set(d.get("requires", [])),
            provides=set(d.get("provides", [])),
            needs=set(d.get("needs", [])),
            status=d.get("status", "pending"),
            result=d.get("result"),
            error=d.get("error"),
        )


class StepGraph:
    """Directed acyclic graph of execution steps.

    Enforces ordering constraints at build-time via ``validate()``
    and tracks step completion at run-time.
    """

    def __init__(self) -> None:
        self._nodes: Dict[str, StepNode] = {}
        self._insertion_order: List[str] = []

    # ------------------------------------------------------------------
    # Building the graph
    # ------------------------------------------------------------------

    def add_step(self, node: StepNode) -> None:
        """Add a step node to the graph.

        Raises StepOrderError if the step ID is already present.
        Auto-infers ``requires`` edges from needs/provides matching:
        if *node.needs* contains a variable that an existing node
        *provides*, the existing node's ID is added to *node.requires*.
        """
        if node.id in self._nodes:
            raise StepOrderError(f"Duplicate step ID: '{node.id}'")

        # Auto-infer dependency edges from needs ↔ provides
        for existing in self._nodes.values():
            if node.needs & existing.provides:
                node.requires.add(existing.id)

        self._nodes[node.id] = node
        self._insertion_order.append(node.id)

    @property
    def nodes(self) -> Dict[str, StepNode]:
        return self._nodes

    def __len__(self) -> int:
        return len(self._nodes)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self) -> None:
        """Validate the graph.

        Raises ``StepOrderError`` if:
          - A circular dependency is detected (Kahn's algorithm).
          - A step *needs* a variable that no other step *provides*.
          - A step's *requires* references a non-existent step ID.
        """
        # 1. Check for references to non-existent step IDs
        all_ids = set(self._nodes)
        for node in self._nodes.values():
            bad = node.requires - all_ids
            if bad:
                raise StepOrderError(
                    f"Step '{node.id}' requires non-existent step(s): {bad}"
                )

        # 2. Check that every needed variable is provided by some step
        all_provided: Set[str] = set()
        for n in self._nodes.values():
            all_provided |= n.provides
        for node in self._nodes.values():
            missing = node.needs - all_provided
            if missing:
                raise StepOrderError(
                    f"Step '{node.id}' needs variable(s) {missing} "
                    f"but no step provides them"
                )

        # 3. Cycle detection via Kahn's algorithm
        in_degree: Dict[str, int] = {nid: 0 for nid in self._nodes}
        for node in self._nodes.values():
            for req in node.requires:
                in_degree[node.id] += 1  # one incoming edge per requirement

        queue: deque[str] = deque()
        for nid, deg in in_degree.items():
            if deg == 0:
                queue.append(nid)

        visited = 0
        while queue:
            current = queue.popleft()
            visited += 1
            # For each node that depends on *current*, decrement in-degree
            for node in self._nodes.values():
                if current in node.requires:
                    in_degree[node.id] -= 1
                    if in_degree[node.id] == 0:
                        queue.append(node.id)

        if visited != len(self._nodes):
            raise StepOrderError("Circular dependency detected in step graph")

    # ------------------------------------------------------------------
    # Topological ordering
    # ------------------------------------------------------------------

    def topological_order(self) -> List[str]:
        """Return step IDs in a valid topological execution order.

        Among steps with equal dependency depth, preserves insertion order.
        Raises ``StepOrderError`` if a cycle exists.
        """
        in_degree: Dict[str, int] = {nid: 0 for nid in self._nodes}
        for node in self._nodes.values():
            for req in node.requires:
                in_degree[node.id] += 1

        # Seed with zero-in-degree nodes, in insertion order for stability
        queue: deque[str] = deque()
        for nid in self._insertion_order:
            if in_degree[nid] == 0:
                queue.append(nid)

        order: List[str] = []
        while queue:
            current = queue.popleft()
            order.append(current)
            # Decrement dependents — add to queue in insertion order
            newly_ready: List[str] = []
            for nid in self._insertion_order:
                node = self._nodes[nid]
                if current in node.requires:
                    in_degree[nid] -= 1
                    if in_degree[nid] == 0:
                        newly_ready.append(nid)
            queue.extend(newly_ready)

        if len(order) != len(self._nodes):
            raise StepOrderError("Circular dependency detected in step graph")
        return order

    # ------------------------------------------------------------------
    # Runtime tracking
    # ------------------------------------------------------------------

    def get_ready_steps(self) -> List[str]:
        """Return IDs of steps whose *requires* are all completed."""
        ready = []
        for node in self._nodes.values():
            if node.status != "pending":
                continue
            deps_met = all(
                self._nodes[r].status == "completed"
                for r in node.requires
                if r in self._nodes
            )
            if deps_met:
                ready.append(node.id)
        return ready

    def mark_completed(self, step_id: str, result: Any = None) -> None:
        """Mark a step as completed and store its result."""
        node = self._nodes.get(step_id)
        if node is None:
            raise KeyError(f"Unknown step ID: '{step_id}'")
        node.status = "completed"
        node.result = result

    def mark_failed(self, step_id: str, error: str = "") -> None:
        """Mark a step as failed and store the error."""
        node = self._nodes.get(step_id)
        if node is None:
            raise KeyError(f"Unknown step ID: '{step_id}'")
        node.status = "failed"
        node.error = error

    def mark_running(self, step_id: str) -> None:
        """Mark a step as currently running."""
        node = self._nodes.get(step_id)
        if node is None:
            raise KeyError(f"Unknown step ID: '{step_id}'")
        node.status = "running"

    def all_completed(self) -> bool:
        """Return True if every step is completed."""
        return all(n.status == "completed" for n in self._nodes.values())

    def get_step(self, step_id: str) -> Optional[StepNode]:
        """Return a step node by ID, or None."""
        return self._nodes.get(step_id)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [self._nodes[nid].to_dict() for nid in self._insertion_order],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> StepGraph:
        graph = cls()
        for nd in d.get("nodes", []):
            node = StepNode.from_dict(nd)
            # Bypass auto-inference — requires already populated from serialization
            if node.id in graph._nodes:
                raise StepOrderError(f"Duplicate step ID: '{node.id}'")
            graph._nodes[node.id] = node
            graph._insertion_order.append(node.id)
        return graph

    def __repr__(self) -> str:
        steps = ", ".join(
            f"{n.id}({n.tool})" for n in
            (self._nodes[nid] for nid in self._insertion_order)
        )
        return f"StepGraph([{steps}])"
