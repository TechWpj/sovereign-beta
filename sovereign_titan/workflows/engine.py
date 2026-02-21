from __future__ import annotations

import asyncio
import logging
import time
from queue import Queue
from typing import Any, Dict, List, Optional

from .workflow import Workflow


class WorkflowEngine:
    """
    Manages and executes workflows.

    Features:
    - Workflow CRUD
    - Event processing
    - Scheduled execution
    - Logging and monitoring
    """

    def __init__(self, titan: Any):
        self.titan = titan
        self.workflows: Dict[str, Workflow] = {}
        self.logger = logging.getLogger("WorkflowEngine")
        self.event_queue: Queue = Queue()
        self._running = False
        self._scheduler_task: Optional[asyncio.Task] = None

    def create_workflow(self, name: str, description: str = "") -> Workflow:
        """Create a new workflow."""
        workflow = Workflow(name, description)
        self.workflows[workflow.id] = workflow
        self.logger.info(f"Created workflow: {name} ({workflow.id})")
        return workflow

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        return self.workflows.get(workflow_id)

    def delete_workflow(self, workflow_id: str) -> bool:
        if workflow_id in self.workflows:
            del self.workflows[workflow_id]
            return True
        return False

    def emit_event(self, event_type: str, data: Optional[Dict] = None):
        """Emit an event for workflow processing."""
        event = {"type": event_type, "timestamp": time.time(), **(data or {})}
        self.event_queue.put(event)

    async def process_event(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process an event through all workflows."""
        results = []

        for workflow in self.workflows.values():
            if workflow.should_run(event):
                self.logger.info(f"Running workflow: {workflow.name}")
                result = await workflow.run(event, self.titan)
                results.append(result)

        return results

    async def start_scheduler(self):
        """Start the workflow scheduler."""
        self._running = True

        while self._running:
            # Process queued events
            while not self.event_queue.empty():
                event = self.event_queue.get()
                await self.process_event(event)

            # Emit schedule tick for time-based workflows
            self.emit_event("schedule_tick")

            await asyncio.sleep(1)  # Check every second

    def stop_scheduler(self):
        """Stop the workflow scheduler."""
        self._running = False

    def list_workflows(self) -> List[Dict[str, Any]]:
        return [w.to_dict() for w in self.workflows.values()]

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_workflows": len(self.workflows),
            "enabled": sum(1 for w in self.workflows.values() if w.enabled),
            "total_runs": sum(w.run_count for w in self.workflows.values()),
            "total_errors": sum(w.error_count for w in self.workflows.values())
        }
