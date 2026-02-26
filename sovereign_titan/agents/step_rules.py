"""Step Order Rule Engine — semantic validation for step graphs.

Catches ordering errors that pure dependency graphs can't detect,
such as "open a URL in the browser" appearing before "search for the URL".

Used as a post-validation layer after StepGraph.validate() passes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from sovereign_titan.agents.step_graph import StepGraph, StepNode


@dataclass
class StepOrderViolation:
    """A semantic ordering violation found by a rule."""
    rule: str
    severity: str  # "error" | "warning"
    message: str
    step_ids: List[str] = field(default_factory=list)


class OrderRule:
    """Base class for step ordering rules."""
    name: str = "BaseRule"

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        """Check the graph and return any violations found."""
        raise NotImplementedError


# -----------------------------------------------------------------------
# Rule 1: SearchBeforeOpen
# -----------------------------------------------------------------------

class SearchBeforeOpen(OrderRule):
    """If a step uses system_control to open a URL from search results,
    the web_search step must come before it in execution order."""
    name = "SearchBeforeOpen"

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        search_steps: Dict[str, int] = {}  # step_id -> order position
        open_steps: List[Tuple[str, int]] = []

        for pos, sid in enumerate(order):
            node = graph.get_step(sid)
            if node is None:
                continue
            if node.tool == "web_search":
                search_steps[sid] = pos
            if node.tool == "system_control" and "found_url" in node.needs:
                open_steps.append((sid, pos))

        for open_id, open_pos in open_steps:
            open_node = graph.get_step(open_id)
            if open_node is None:
                continue
            # Check that at least one search step precedes this open step
            has_prior_search = any(
                spos < open_pos for spos in search_steps.values()
            )
            if not has_prior_search and search_steps:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="error",
                    message=(
                        f"Step '{open_id}' opens a URL from search results "
                        f"but no web_search step precedes it"
                    ),
                    step_ids=[open_id],
                ))
            elif not search_steps and "found_url" in open_node.needs:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="error",
                    message=(
                        f"Step '{open_id}' needs 'found_url' but no "
                        f"web_search step exists in the plan"
                    ),
                    step_ids=[open_id],
                ))
        return violations


# -----------------------------------------------------------------------
# Rule 2: ExtractBeforeUse
# -----------------------------------------------------------------------

class ExtractBeforeUse(OrderRule):
    """If a step needs a variable, at least one prior step must provide it."""
    name = "ExtractBeforeUse"

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        provided_so_far: Set[str] = set()

        for sid in order:
            node = graph.get_step(sid)
            if node is None:
                continue
            missing = node.needs - provided_so_far
            if missing:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="error",
                    message=(
                        f"Step '{sid}' needs {missing} but no prior step "
                        f"provides them at this point in execution order"
                    ),
                    step_ids=[sid],
                ))
            provided_so_far |= node.provides
        return violations


# -----------------------------------------------------------------------
# Rule 3: NoSelfDependency
# -----------------------------------------------------------------------

class NoSelfDependency(OrderRule):
    """A step cannot depend on itself."""
    name = "NoSelfDependency"

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        for sid in order:
            node = graph.get_step(sid)
            if node is None:
                continue
            if sid in node.requires:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="error",
                    message=f"Step '{sid}' depends on itself",
                    step_ids=[sid],
                ))
        return violations


# -----------------------------------------------------------------------
# Rule 4: NoDuplicateTools
# -----------------------------------------------------------------------

class NoDuplicateTools(OrderRule):
    """Warn if the same tool is called with identical params (likely error)."""
    name = "NoDuplicateTools"

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        seen: Dict[str, str] = {}  # (tool, frozen_params) -> step_id
        for sid in order:
            node = graph.get_step(sid)
            if node is None:
                continue
            key = f"{node.tool}:{sorted(node.params_template.items())}"
            if key in seen and node.params_template:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="warning",
                    message=(
                        f"Step '{sid}' calls '{node.tool}' with the same "
                        f"params as step '{seen[key]}' — possible duplicate"
                    ),
                    step_ids=[seen[key], sid],
                ))
            seen[key] = sid
        return violations


# -----------------------------------------------------------------------
# Rule 5: WriteAfterRead
# -----------------------------------------------------------------------

class WriteAfterRead(OrderRule):
    """If a step writes to a file and another reads the same file,
    flag for review (the ordering may need to be intentional)."""
    name = "WriteAfterRead"

    _WRITE_TOOLS = {"file_write"}
    _READ_TOOLS = {"file_read"}

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        # Collect file-touching steps with their order positions
        writes: List[Tuple[str, int, str]] = []  # (step_id, pos, path)
        reads: List[Tuple[str, int, str]] = []

        for pos, sid in enumerate(order):
            node = graph.get_step(sid)
            if node is None:
                continue
            path = node.params_template.get("path", "")
            if not path:
                continue
            if node.tool in self._WRITE_TOOLS:
                writes.append((sid, pos, path))
            elif node.tool in self._READ_TOOLS:
                reads.append((sid, pos, path))

        for w_id, w_pos, w_path in writes:
            for r_id, r_pos, r_path in reads:
                if w_path == r_path and r_pos < w_pos:
                    violations.append(StepOrderViolation(
                        rule=self.name,
                        severity="warning",
                        message=(
                            f"Step '{r_id}' reads '{r_path}' before "
                            f"step '{w_id}' writes to it — verify intent"
                        ),
                        step_ids=[r_id, w_id],
                    ))
        return violations


# -----------------------------------------------------------------------
# Rule 6: KillAfterLaunch
# -----------------------------------------------------------------------

class KillAfterLaunch(OrderRule):
    """If a plan has both start_program and kill_process for the same target,
    kill should come after launch."""
    name = "KillAfterLaunch"

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        launches: Dict[str, int] = {}  # target -> position
        kills: List[Tuple[str, int, str]] = []  # (step_id, pos, target)

        for pos, sid in enumerate(order):
            node = graph.get_step(sid)
            if node is None:
                continue
            action = node.params_template.get("action", "")
            target = node.params_template.get("target", "").lower()
            if not target:
                continue

            if action == "start_program":
                launches[target] = pos
            elif action == "kill_process":
                kills.append((sid, pos, target))

        for k_id, k_pos, k_target in kills:
            if k_target in launches and launches[k_target] > k_pos:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="error",
                    message=(
                        f"Step '{k_id}' kills '{k_target}' before it is "
                        f"launched — kill should come after launch"
                    ),
                    step_ids=[k_id],
                ))
        return violations


# -----------------------------------------------------------------------
# Rule 7: VerifyAfterAction
# -----------------------------------------------------------------------

class VerifyAfterAction(OrderRule):
    """If a step takes a screenshot (screen_interact:look) as verification,
    it must come after the action step it's verifying."""
    name = "VerifyAfterAction"

    _ACTION_TOOLS = {"system_control", "screen_interact"}
    _VERIFY_RE = re.compile(r'\bverif(?:y|ication|ied)\b', re.IGNORECASE)

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        last_action_pos: Optional[int] = None

        for pos, sid in enumerate(order):
            node = graph.get_step(sid)
            if node is None:
                continue
            action = node.params_template.get("action", "")

            # A "look" step that mentions verify in its description
            if (node.tool == "screen_interact" and action == "look"
                    and self._VERIFY_RE.search(node.description)):
                if last_action_pos is not None and pos < last_action_pos:
                    violations.append(StepOrderViolation(
                        rule=self.name,
                        severity="error",
                        message=(
                            f"Verification step '{sid}' appears before "
                            f"the action it should verify"
                        ),
                        step_ids=[sid],
                    ))
            elif node.tool in self._ACTION_TOOLS and action != "look":
                last_action_pos = pos

        return violations


# -----------------------------------------------------------------------
# Rule 8: FocusBeforeInteract
# -----------------------------------------------------------------------

class FocusBeforeInteract(OrderRule):
    """If a step uses screen_interact (click/type) and another step
    focuses a window, focus must come first."""
    name = "FocusBeforeInteract"

    _INTERACT_ACTIONS = {"click", "type", "double_click", "right_click", "drag"}

    def check(self, graph: StepGraph, order: List[str]) -> List[StepOrderViolation]:
        violations = []
        focus_steps: Dict[str, int] = {}  # step_id -> position
        interact_steps: List[Tuple[str, int]] = []

        for pos, sid in enumerate(order):
            node = graph.get_step(sid)
            if node is None:
                continue
            action = node.params_template.get("action", "")

            if node.tool == "window_control" and action == "focus":
                focus_steps[sid] = pos
            elif (node.tool == "screen_interact"
                    and action in self._INTERACT_ACTIONS):
                interact_steps.append((sid, pos))

        if not focus_steps or not interact_steps:
            return violations

        earliest_focus_pos = min(focus_steps.values())
        for i_id, i_pos in interact_steps:
            if i_pos < earliest_focus_pos:
                violations.append(StepOrderViolation(
                    rule=self.name,
                    severity="warning",
                    message=(
                        f"Step '{i_id}' interacts with UI before any "
                        f"window focus step — focus should come first"
                    ),
                    step_ids=[i_id],
                ))
        return violations


# -----------------------------------------------------------------------
# StepOrderValidator
# -----------------------------------------------------------------------

# Default set of rules
DEFAULT_RULES: List[OrderRule] = [
    SearchBeforeOpen(),
    ExtractBeforeUse(),
    NoSelfDependency(),
    NoDuplicateTools(),
    WriteAfterRead(),
    KillAfterLaunch(),
    VerifyAfterAction(),
    FocusBeforeInteract(),
]


class StepOrderValidator:
    """Validates a StepGraph against a set of semantic ordering rules.

    Usage::

        validator = StepOrderValidator()
        violations = validator.validate(graph)
        errors = [v for v in violations if v.severity == "error"]
        if errors:
            raise StepOrderError(str(errors[0].message))
    """

    def __init__(self, rules: Optional[List[OrderRule]] = None) -> None:
        self.rules = rules if rules is not None else list(DEFAULT_RULES)

    def validate(self, graph: StepGraph) -> List[StepOrderViolation]:
        """Run all rules against the graph and return violations."""
        if len(graph) == 0:
            return []

        try:
            order = graph.topological_order()
        except Exception:
            # If topological sort fails, skip semantic checks
            return []

        violations: List[StepOrderViolation] = []
        for rule in self.rules:
            violations.extend(rule.check(graph, order))
        return violations

    def has_errors(self, graph: StepGraph) -> bool:
        """Return True if any error-severity violations exist."""
        return any(v.severity == "error" for v in self.validate(graph))
