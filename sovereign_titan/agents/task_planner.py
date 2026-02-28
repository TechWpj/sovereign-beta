"""LLM-Based Task Planner — decomposes complex tasks into a StepGraph DAG.

Uses the reasoning model to break multi-step tasks into parallel and
sequential steps, then builds a validated StepGraph for the DAGExecutor.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, List, Optional

from sovereign_titan.agents.step_graph import StepGraph, StepNode

logger = logging.getLogger("TaskPlanner")

# Heuristic regex for detecting complex multi-step tasks
_COMPLEX_TASK_RE = re.compile(
    r"""
    \b(?:and\s+then|then\s+also|also\s+|after\s+that|next\s+|
       simultaneously|in\s+parallel|at\s+the\s+same\s+time|
       both\s+|as\s+well\s+as|along\s+with|plus\s+|
       first\s+.+\s+then|step\s+\d|compare\s+.+\s+(?:and|with|vs|versus)|
       research\s+.+\s+(?:and|then)\s+write|
       find\s+.+\s+(?:and|then)\s+(?:open|create|send|write))
    """,
    re.IGNORECASE | re.VERBOSE,
)

_PLAN_PROMPT = """\
You are a task planner. Decompose the following task into discrete steps that can be executed by tools.

Available tools: {tool_list}

Task: {task}

Output a JSON object with this exact structure:
{{"steps": [
  {{"id": "s1", "tool": "<tool_name>", "description": "<what this step does>", "params": {{}}, "requires": [], "provides": ["<variable_name>"], "needs": []}},
  {{"id": "s2", "tool": "<tool_name>", "description": "<what this step does>", "params": {{}}, "requires": ["s1"], "provides": ["<variable_name>"], "needs": ["<variable_from_s1>"]}}
]}}

Rules:
- Each step must use exactly one tool from the available list
- Steps with no dependencies can run in parallel (empty "requires")
- "provides" lists variable names this step produces
- "needs" lists variable names this step consumes
- "requires" lists step IDs that must complete first
- Keep the plan focused — 2-6 steps maximum
- params should contain the key parameters for the tool call

Output ONLY the JSON, no explanation."""


def is_complex_task(task: str) -> bool:
    """Heuristic check: does this task warrant DAG decomposition?

    Returns True for tasks with conjunctions, parallel-implying words,
    or sufficient length (8+ words) combined with action verbs.
    """
    if len(task.split()) < 8:
        return False
    return bool(_COMPLEX_TASK_RE.search(task))


class TaskPlanner:
    """Decomposes complex tasks into StepGraph DAGs via LLM planning."""

    def __init__(self, model: Any, tool_registry: Any) -> None:
        self._model = model
        self._tool_registry = tool_registry

    def plan(self, task: str) -> Optional[StepGraph]:
        """Decompose a task into a validated StepGraph.

        Returns None if:
          - Planning fails or produces invalid output
          - The LLM output can't be parsed as JSON
          - The graph fails validation (cycles, missing deps)
        """
        tool_names = list(self._tool_registry.tools.keys())
        tool_list = ", ".join(tool_names)

        prompt = _PLAN_PROMPT.format(task=task, tool_list=tool_list)

        try:
            response = self._model.generate(
                prompt=prompt,
                system="You are a task planner that outputs only valid JSON.",
                temperature=0.1,
                max_tokens=1024,
            )

            # Extract JSON from response (may have markdown fences)
            json_str = response.strip()
            if "```" in json_str:
                match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", json_str, re.DOTALL)
                if match:
                    json_str = match.group(1).strip()

            # Try to find JSON object in response
            brace_start = json_str.find("{")
            if brace_start >= 0:
                json_str = json_str[brace_start:]

            plan_data = json.loads(json_str)
            steps = plan_data.get("steps", [])

            if not steps or len(steps) < 2:
                logger.debug("Plan has fewer than 2 steps — not worth DAG")
                return None

            if len(steps) > 10:
                logger.debug("Plan has >10 steps — likely hallucinated")
                return None

            # Build StepGraph
            graph = StepGraph()
            for step in steps:
                # Validate tool name
                tool = step.get("tool", "")
                if tool not in tool_names:
                    logger.debug("Plan references unknown tool '%s'", tool)
                    continue

                node = StepNode(
                    id=step.get("id", f"s{len(graph.nodes) + 1}"),
                    tool=tool,
                    description=step.get("description", ""),
                    params_template=step.get("params", {}),
                    requires=set(step.get("requires", [])),
                    provides=set(step.get("provides", [])),
                    needs=set(step.get("needs", [])),
                )
                graph.add_step(node)

            if len(graph.nodes) < 2:
                return None

            # Validate the graph
            graph.validate()

            n_parallel = sum(
                1 for n in graph.nodes.values() if not n.requires
            )
            logger.info(
                "Task decomposed into %d steps (%d parallelizable)",
                len(graph.nodes), n_parallel,
            )
            return graph

        except json.JSONDecodeError as exc:
            logger.debug("Plan JSON parse failed: %s", exc)
            return None
        except Exception as exc:
            logger.debug("Task planning failed: %s", exc)
            return None
