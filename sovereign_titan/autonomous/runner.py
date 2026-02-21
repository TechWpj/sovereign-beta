from __future__ import annotations

import json
import logging
import random
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from sovereign_titan.autonomous.types import (
    ApprovalRequest,
    AutonomousTask,
    TaskCheckpoint,
    TaskStatus,
)


class AutonomousRunner:
    """
    Autonomous task execution engine.

    Features:
    - Task planning and decomposition
    - Step-by-step execution with tools
    - Automatic checkpointing
    - Human-in-the-loop approval for high-risk actions
    - Self-correction on failures
    - Resume from checkpoints
    """

    def __init__(self, model_nexus: Any, tools: Any,
                 orchestrator: Optional[Any] = None):
        self.model = model_nexus
        self.tools = tools
        self.orchestrator = orchestrator
        self.logger = logging.getLogger("AutonomousRunner")

        # Task management
        self.tasks: Dict[str, AutonomousTask] = {}
        self.active_task: Optional[str] = None

        # Checkpoint storage
        self.checkpoint_dir = Path("./titan_checkpoints")
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        # Approval callbacks
        self._approval_callback: Optional[Callable[[ApprovalRequest], bool]] = None

        # Statistics
        self._stats = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_steps_executed": 0,
            "approvals_requested": 0,
            "self_corrections": 0
        }

    def create_task(self, description: str, config: Optional[Dict] = None) -> AutonomousTask:
        """Create a new autonomous task."""
        task_id = f"task_{int(time.time())}_{random.randint(1000, 9999)}"
        task = AutonomousTask(task_id, description, config)
        self.tasks[task_id] = task
        self.logger.info(f"Created task: {task_id}")
        return task

    async def execute(self, task: Union[str, AutonomousTask],
                     callback: Optional[Callable[[Dict], None]] = None) -> Dict[str, Any]:
        """
        Execute an autonomous task.

        Args:
            task: Task ID or AutonomousTask object
            callback: Optional callback for progress updates

        Returns:
            Final result dictionary
        """
        # Get or create task
        if isinstance(task, str):
            if task in self.tasks:
                task_obj = self.tasks[task]
            else:
                task_obj = self.create_task(task)
        else:
            task_obj = task

        self.active_task = task_obj.id
        task_obj.status = TaskStatus.PLANNING
        task_obj.started_at = time.time()

        self.logger.info(f"Starting autonomous execution: {task_obj.id}")

        try:
            # Phase 1: Planning
            if callback:
                callback({"phase": "planning", "task_id": task_obj.id})

            plan = await self._create_plan(task_obj)
            if not plan:
                task_obj.status = TaskStatus.FAILED
                task_obj.errors.append({"phase": "planning", "error": "Failed to create plan"})
                return {"success": False, "error": "Planning failed"}

            task_obj.plan = plan
            task_obj.total_steps = len(plan)
            task_obj.status = TaskStatus.RUNNING

            # Phase 2: Execution
            for step_num, step in enumerate(plan):
                if task_obj.status == TaskStatus.CANCELLED:
                    break

                task_obj.current_step = step_num + 1
                self._stats["total_steps_executed"] += 1

                if callback:
                    callback({
                        "phase": "executing",
                        "step": step_num + 1,
                        "total": len(plan),
                        "action": step.get("action", "Unknown")
                    })

                # Check risk level for approval
                risk = step.get("risk_level", 0)
                if risk > task_obj.auto_approve_threshold:
                    approved = await self._request_approval(task_obj, step_num, step)
                    if not approved:
                        self.logger.info(f"Step {step_num} not approved, skipping")
                        continue

                # Execute step
                result = await self._execute_step(task_obj, step_num, step)
                task_obj.results[step_num] = result

                # Handle failure with self-correction
                if not result.get("success"):
                    corrected = await self._attempt_correction(task_obj, step_num, step, result)
                    if not corrected:
                        task_obj.errors.append({
                            "step": step_num,
                            "error": result.get("error", "Unknown error")
                        })

                # Checkpoint if needed
                if (step_num + 1) % task_obj.checkpoint_interval == 0:
                    self._save_checkpoint(task_obj)

            # Phase 3: Finalization
            task_obj.status = TaskStatus.COMPLETED
            task_obj.completed_at = time.time()
            self._stats["tasks_completed"] += 1

            # Aggregate results
            final_result = await self._aggregate_results(task_obj)

            return {
                "success": True,
                "task_id": task_obj.id,
                "result": final_result,
                "steps_completed": task_obj.current_step,
                "errors": len(task_obj.errors),
                "duration": task_obj.completed_at - task_obj.started_at
            }

        except Exception as e:
            task_obj.status = TaskStatus.FAILED
            task_obj.errors.append({"phase": "execution", "error": str(e)})
            self._stats["tasks_failed"] += 1
            self.logger.error(f"Task {task_obj.id} failed: {e}")
            return {"success": False, "error": str(e), "task_id": task_obj.id}

        finally:
            self.active_task = None

    async def _create_plan(self, task: AutonomousTask) -> Optional[List[Dict]]:
        """Create execution plan for task."""
        prompt = f"""Create a detailed execution plan for this task:

Task: {task.description}

Available Tools: {', '.join(self.tools.list_tools())}

Output a JSON array of steps:
[
    {{
        "step": 1,
        "action": "tool_name or 'think'",
        "description": "What this step does",
        "parameters": {{}},
        "risk_level": 0.0-1.0,
        "expected_output": "What we expect"
    }}
]

Keep the plan focused and achievable in {task.max_steps} steps or fewer.
Assign risk_level > 0.5 for actions that modify files, execute code, or make external requests."""

        try:
            response = self.model.generate(
                prompt=prompt,
                system="You are a task planning AI. Create detailed, actionable plans.",
                temperature=0.3,
                max_tokens=2048
            )

            # Extract JSON
            json_match = re.search(r'\[[\s\S]*\]', response)
            if json_match:
                plan = json.loads(json_match.group())
                return plan[:task.max_steps]  # Limit to max steps

            return None

        except Exception as e:
            self.logger.error(f"Planning failed: {e}")
            return None

    async def _execute_step(self, task: AutonomousTask, step_num: int,
                           step: Dict) -> Dict[str, Any]:
        """Execute a single step."""
        action = step.get("action", "think")
        params = step.get("parameters", {})

        self.logger.debug(f"Executing step {step_num}: {action}")

        if action == "think":
            # Just reasoning, no tool call
            return {"success": True, "result": "Thinking step completed"}

        # Execute tool
        result = self.tools.execute(action, **params)

        return {
            "success": result.success,
            "result": result.output,
            "error": result.error,
            "tool": action
        }

    async def _request_approval(self, task: AutonomousTask, step_num: int,
                               step: Dict) -> bool:
        """Request human approval for a step."""
        self._stats["approvals_requested"] += 1

        request = ApprovalRequest(
            task_id=task.id,
            step=step_num,
            action=step.get("action", "Unknown"),
            risk_level=step.get("risk_level", 0.5),
            details=step
        )

        task.pending_approval = request
        task.status = TaskStatus.WAITING_APPROVAL

        self.logger.info(f"Waiting for approval: {request.id}")

        # Use callback if set
        if self._approval_callback:
            try:
                approved = self._approval_callback(request)
                if approved:
                    request.approve()
                else:
                    request.reject()
            except Exception as e:
                self.logger.error(f"Approval callback failed: {e}")
                request.reject()
        else:
            # Auto-approve in non-interactive mode
            # In production, this would wait for user input
            self.logger.warning("No approval callback set, auto-approving")
            request.approve("auto")

        task.approval_history.append(request)
        task.pending_approval = None
        task.status = TaskStatus.RUNNING

        return request.approved or False

    async def _attempt_correction(self, task: AutonomousTask, step_num: int,
                                  step: Dict, error_result: Dict) -> bool:
        """Attempt to self-correct after a failure."""
        self._stats["self_corrections"] += 1

        prompt = f"""A step in the autonomous task failed. Suggest a correction.

Original Step: {json.dumps(step, indent=2)}
Error: {error_result.get('error', 'Unknown')}

Available Tools: {', '.join(self.tools.list_tools())}

Suggest either:
1. A modified version of the step that might succeed
2. An alternative approach
3. "SKIP" if this step can be safely skipped

Format as JSON:
{{"action": "corrected_action or SKIP", "parameters": {{}}, "explanation": "why"}}"""

        try:
            response = self.model.generate(prompt=prompt, temperature=0.3, max_tokens=512)

            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                correction = json.loads(json_match.group())

                if correction.get("action") == "SKIP":
                    self.logger.info(f"Skipping step {step_num} after correction analysis")
                    return True

                # Try corrected step
                corrected_result = await self._execute_step(task, step_num, correction)
                if corrected_result.get("success"):
                    task.results[step_num] = corrected_result
                    return True

            return False

        except Exception as e:
            self.logger.error(f"Self-correction failed: {e}")
            return False

    async def _aggregate_results(self, task: AutonomousTask) -> str:
        """Aggregate results into final output."""
        successful_results = [
            r for r in task.results.values() if r.get("success")
        ]

        if not successful_results:
            return "No successful results to aggregate."

        prompt = f"""Summarize the results of this autonomous task:

Task: {task.description}

Results from {len(successful_results)} successful steps:
"""
        for i, result in enumerate(successful_results[:10]):  # Limit
            prompt += f"\nStep {i+1}: {str(result.get('result', ''))[:500]}"

        prompt += "\n\nProvide a concise summary of what was accomplished."

        return self.model.generate(prompt=prompt, temperature=0.5, max_tokens=1024)

    def _save_checkpoint(self, task: AutonomousTask):
        """Save task checkpoint."""
        state = {
            "current_step": task.current_step,
            "results": task.results,
            "plan": task.plan,
            "status": task.status.value
        }

        checkpoint = TaskCheckpoint(task.id, task.current_step, state)
        task.checkpoints.append(checkpoint)
        task.last_checkpoint = checkpoint

        # Save to file
        checkpoint_path = self.checkpoint_dir / f"{checkpoint.id}.json"
        with open(checkpoint_path, 'w') as f:
            json.dump(checkpoint.to_dict(), f, indent=2)

        self.logger.debug(f"Saved checkpoint: {checkpoint.id}")

    def resume_from_checkpoint(self, task_id: str,
                              checkpoint_id: Optional[str] = None) -> Optional[AutonomousTask]:
        """Resume a task from checkpoint."""
        if task_id not in self.tasks:
            return None

        task = self.tasks[task_id]

        # Find checkpoint
        if checkpoint_id:
            checkpoint = next(
                (c for c in task.checkpoints if c.id == checkpoint_id),
                None
            )
        else:
            checkpoint = task.last_checkpoint

        if not checkpoint:
            return None

        # Restore state
        task.current_step = checkpoint.state.get("current_step", 0)
        task.results = checkpoint.state.get("results", {})
        task.status = TaskStatus.PENDING

        self.logger.info(f"Resumed task {task_id} from checkpoint {checkpoint.id}")
        return task

    def set_approval_callback(self, callback: Callable[[ApprovalRequest], bool]):
        """Set callback for approval requests."""
        self._approval_callback = callback

    def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task."""
        if task_id not in self.tasks:
            return False

        task = self.tasks[task_id]
        task.status = TaskStatus.CANCELLED
        self.logger.info(f"Cancelled task: {task_id}")
        return True

    def get_task(self, task_id: str) -> Optional[AutonomousTask]:
        """Get task by ID."""
        return self.tasks.get(task_id)

    def list_tasks(self) -> List[Dict[str, Any]]:
        """List all tasks."""
        return [t.to_dict() for t in self.tasks.values()]

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "active_task": self.active_task,
            "total_tasks": len(self.tasks)
        }
