from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sovereign_titan.agents.base import BaseAgent
from sovereign_titan.agents.specialized import (
    AnalystAgent,
    CodingAgent,
    CriticAgent,
    PlannerAgent,
    ResearchAgent,
    WriterAgent,
)
from sovereign_titan.agents.step_graph import StepGraph, StepNode, StepOrderError

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry


class AgentOrchestrator:
    """
    Orchestrates multiple agents to solve complex tasks.

    Features:
    - Task decomposition via Planner
    - Agent assignment and coordination
    - Result aggregation
    - Error recovery
    """

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        self.model = model_nexus
        self.tools = tools
        self.logger = logging.getLogger("AgentOrchestrator")

        # Initialize agents
        self.agents: Dict[str, BaseAgent] = {
            "Researcher": ResearchAgent(model_nexus, tools),
            "Coder": CodingAgent(model_nexus, tools),
            "Analyst": AnalystAgent(model_nexus, tools),
            "Writer": WriterAgent(model_nexus, tools),
            "Critic": CriticAgent(model_nexus, tools),
            "Planner": PlannerAgent(model_nexus, tools),
        }

        # Execution state
        self.current_task: Optional[str] = None
        self.execution_log: List[Dict] = []

        # Statistics
        self._stats = {
            "tasks_orchestrated": 0,
            "total_steps_executed": 0,
            "failures": 0
        }

    def _build_step_graph(self, plan: Dict) -> Optional[StepGraph]:
        """Build a StepGraph from the planner's output for validation.

        Returns None if the plan has no steps or graph construction fails.
        """
        steps = plan.get("steps", [])
        if not steps:
            return None

        try:
            graph = StepGraph()
            for step in steps:
                step_num = step.get("step", 0)
                node_id = f"o{step_num}"
                depends_on = step.get("depends_on", [])
                requires = {f"o{d}" for d in depends_on}

                node = StepNode(
                    id=node_id,
                    tool=step.get("agent", "Researcher"),
                    description=step.get("task", ""),
                    requires=requires,
                )
                graph.add_step(node)
            graph.validate()
            return graph
        except StepOrderError as exc:
            self.logger.warning("Plan graph validation failed: %s", exc)
            return None
        except Exception as exc:
            self.logger.debug("Graph construction failed: %s", exc)
            return None

    def solve(self, task: str, max_iterations: int = 10) -> Dict[str, Any]:
        """
        Solve a complex task using multiple agents.

        Args:
            task: The task to solve
            max_iterations: Maximum number of agent iterations

        Returns:
            Dictionary with final result and execution trace
        """
        self.current_task = task
        self.execution_log = []
        start_time = time.time()

        self.logger.info(f"Starting orchestration for: {task[:100]}...")
        self._stats["tasks_orchestrated"] += 1

        # Step 1: Create plan
        planner = self.agents["Planner"]
        plan_result = planner.create_plan(task, list(self.agents.keys()))

        if not plan_result.get("success") or not plan_result.get("plan"):
            # Fallback: single-agent execution
            self.logger.warning("Planning failed, using single-agent fallback")
            return self._single_agent_fallback(task)

        plan = plan_result["plan"]
        self.execution_log.append({"phase": "planning", "plan": plan})

        # Step 2: Build and validate step graph
        graph = self._build_step_graph(plan)
        if graph is not None:
            try:
                execution_order = graph.topological_order()
                # Build a lookup from node ID to plan step
                step_lookup = {}
                for step in plan.get("steps", []):
                    node_id = f"o{step.get('step', 0)}"
                    step_lookup[node_id] = step
                ordered_steps = [
                    step_lookup[nid] for nid in execution_order
                    if nid in step_lookup
                ]
            except StepOrderError as exc:
                self.logger.error("Circular dependency in plan: %s", exc)
                return {
                    "success": False,
                    "summary": f"Plan has circular dependencies: {exc}",
                    "execution_time": time.time() - start_time,
                    "execution_log": self.execution_log,
                }
        else:
            # No graph — use original step order
            ordered_steps = plan.get("steps", [])

        # Step 3: Execute plan steps in validated order
        results = {}
        iteration = 0

        for step in ordered_steps:
            if iteration >= max_iterations:
                break

            iteration += 1
            self._stats["total_steps_executed"] += 1

            agent_name = step.get("agent", "Researcher")
            step_task = step.get("task", "")
            step_num = step.get("step", iteration)

            # Check dependencies — verify all required steps completed
            depends_on = step.get("depends_on", [])
            if graph is not None:
                node_id = f"o{step_num}"
                node = graph.get_step(node_id)
                if node:
                    # Verify all requires are completed in the graph
                    for req_id in node.requires:
                        req_node = graph.get_step(req_id)
                        if req_node and req_node.status != "completed":
                            self.logger.warning(
                                "Step %s depends on %s which is not completed",
                                node_id, req_id,
                            )

            # Pass full results between dependent steps (not truncated to 500)
            context = {}
            for dep in depends_on:
                if dep in results:
                    context[f"step_{dep}_result"] = results[dep].get("result", "")[:2000]

            # Execute step
            agent = self.agents.get(agent_name)
            if not agent:
                self.logger.warning(f"Unknown agent: {agent_name}, using Researcher")
                agent = self.agents["Researcher"]

            self.logger.info(f"Step {step_num}: {agent_name} - {step_task[:50]}...")

            step_result = agent.process_task(step_task, context)
            results[step_num] = step_result

            # Update graph status
            if graph is not None:
                node_id = f"o{step_num}"
                if step_result.get("success"):
                    graph.mark_completed(node_id, step_result.get("result", ""))
                else:
                    graph.mark_failed(node_id, str(step_result.get("error", "")))

            self.execution_log.append({
                "phase": "execution",
                "step": step_num,
                "agent": agent_name,
                "task": step_task,
                "success": step_result.get("success", False),
                "result_preview": str(step_result.get("result", ""))[:200]
            })

            if not step_result.get("success"):
                self._stats["failures"] += 1

        # Step 4: Aggregate results
        final_result = self._aggregate_results(task, results, plan)

        # Step 5: Optional critic review
        if "Critic" in self.agents and len(results) > 1:
            critic = self.agents["Critic"]
            review = critic.review(final_result.get("summary", ""), "task result")
            final_result["review"] = review

        final_result["execution_time"] = time.time() - start_time
        final_result["execution_log"] = self.execution_log

        return final_result

    def _single_agent_fallback(self, task: str) -> Dict[str, Any]:
        """Fallback to single agent when planning fails."""
        # Use Researcher for general tasks
        agent = self.agents["Researcher"]
        result = agent.process_task(task)

        return {
            "success": result.get("success", False),
            "summary": result.get("result", ""),
            "method": "single_agent_fallback",
            "agent": "Researcher"
        }

    def _aggregate_results(self, task: str, results: Dict[int, Dict],
                          plan: Dict) -> Dict[str, Any]:
        """Aggregate results from multiple agents into final output."""
        # Collect all successful results
        successful_results = []
        for step_num, result in sorted(results.items()):
            if result.get("success"):
                successful_results.append({
                    "step": step_num,
                    "agent": result.get("agent", "Unknown"),
                    "result": result.get("result", "")
                })

        # Generate summary using model
        if successful_results:
            summary_prompt = f"""Original Task: {task}

Results from agents:
"""
            for r in successful_results:
                summary_prompt += f"\n--- {r['agent']} (Step {r['step']}) ---\n{r['result'][:1000]}\n"

            summary_prompt += "\nPlease synthesize these results into a coherent final answer."

            summary = self.model.generate(
                prompt=summary_prompt,
                system="You are synthesizing results from multiple AI agents into a final, coherent response.",
                temperature=0.5,
                max_tokens=2048
            )
        else:
            summary = "No successful results to aggregate."

        return {
            "success": len(successful_results) > 0,
            "summary": summary,
            "steps_completed": len(successful_results),
            "steps_total": len(results),
            "goal": plan.get("goal", task),
            "success_criteria": plan.get("success_criteria", [])
        }

    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """Get an agent by name."""
        return self.agents.get(name)

    def add_agent(self, agent: BaseAgent):
        """Add a custom agent."""
        self.agents[agent.name] = agent
        self.logger.info(f"Added agent: {agent.name}")

    def get_stats(self) -> Dict[str, Any]:
        """Get orchestrator statistics."""
        return {
            **self._stats,
            "agents": {name: agent.get_stats() for name, agent in self.agents.items()}
        }
