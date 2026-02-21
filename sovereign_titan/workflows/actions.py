from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional


class WorkflowAction:
    """Base class for workflow actions."""

    def __init__(self, action_type: str, config: Dict[str, Any]):
        self.action_type = action_type
        self.config = config
        self.id = f"action_{action_type}_{int(time.time())}"

    async def execute(self, context: Dict[str, Any], titan: Any) -> Dict[str, Any]:
        """Execute the action."""
        raise NotImplementedError

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.action_type,
            "config": self.config
        }


class LLMAction(WorkflowAction):
    """Use LLM to process data."""

    def __init__(self, prompt_template: str, output_var: str = "llm_response"):
        super().__init__("llm", {"prompt": prompt_template, "output_var": output_var})
        self.prompt_template = prompt_template
        self.output_var = output_var

    async def execute(self, context: Dict[str, Any], titan: Any) -> Dict[str, Any]:
        try:
            # Render template with context
            prompt = self.prompt_template
            for key, value in context.items():
                prompt = prompt.replace(f"{{{{{key}}}}}", str(value))

            if titan.cognitive_core:
                response = titan.cognitive_core.model_nexus.generate(
                    prompt=prompt, temperature=0.7, max_tokens=1024
                )
                context[self.output_var] = response
                return {"success": True, "output": response}
        except Exception as e:
            return {"success": False, "error": str(e)}

        return {"success": False, "error": "No model available"}


class ToolAction(WorkflowAction):
    """Execute a tool."""

    def __init__(self, tool_name: str, params: Dict[str, Any], output_var: str = "tool_result"):
        super().__init__("tool", {"tool": tool_name, "params": params, "output_var": output_var})
        self.tool_name = tool_name
        self.params = params
        self.output_var = output_var

    async def execute(self, context: Dict[str, Any], titan: Any) -> Dict[str, Any]:
        try:
            # Resolve params from context
            resolved_params = {}
            for key, value in self.params.items():
                if isinstance(value, str) and value.startswith("$"):
                    var_name = value[1:]
                    resolved_params[key] = context.get(var_name, value)
                else:
                    resolved_params[key] = value

            if hasattr(titan, 'tool_registry'):
                result = titan.tool_registry.execute(self.tool_name, **resolved_params)
                context[self.output_var] = result.output
                return {"success": result.success, "output": result.output}
        except Exception as e:
            return {"success": False, "error": str(e)}

        return {"success": False, "error": "Tool registry not available"}


class NotifyAction(WorkflowAction):
    """Send a notification."""

    def __init__(self, channel: str, message_template: str):
        super().__init__("notify", {"channel": channel, "message": message_template})
        self.channel = channel
        self.message_template = message_template

    async def execute(self, context: Dict[str, Any], titan: Any) -> Dict[str, Any]:
        # Render message
        message = self.message_template
        for key, value in context.items():
            message = message.replace(f"{{{{{key}}}}}", str(value))

        # Log notification (actual sending would depend on integration)
        logging.getLogger("Workflow").info(f"Notification [{self.channel}]: {message}")

        return {"success": True, "message": message, "channel": self.channel}


class ConditionalAction(WorkflowAction):
    """Conditional execution based on context."""

    def __init__(self, condition: str, if_true: List[WorkflowAction],
                 if_false: Optional[List[WorkflowAction]] = None):
        super().__init__("conditional", {"condition": condition})
        self.condition = condition
        self.if_true = if_true
        self.if_false = if_false or []

    async def execute(self, context: Dict[str, Any], titan: Any) -> Dict[str, Any]:
        # Evaluate condition
        try:
            # Simple condition evaluation (supports ==, !=, contains, >, <)
            result = self._evaluate_condition(context)

            actions = self.if_true if result else self.if_false

            for action in actions:
                await action.execute(context, titan)

            return {"success": True, "condition_result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _evaluate_condition(self, context: Dict[str, Any]) -> bool:
        condition = self.condition

        # Replace variables
        for key, value in context.items():
            condition = condition.replace(f"${key}", repr(value))

        # Safe evaluation
        try:
            return eval(condition, {"__builtins__": {}}, {})
        except:
            return False
