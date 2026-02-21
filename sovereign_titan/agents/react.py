from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry


class ReActAgent:
    """
    ReAct (Reasoning + Acting) Agent.

    Implements the ReAct paradigm where the agent:
    1. Thinks about what to do
    2. Selects and executes a tool
    3. Observes the result
    4. Repeats until task is complete
    """

    REACT_SYSTEM_PROMPT = """You are a helpful AI assistant with access to tools.

When given a task, you should:
1. THINK about what you need to do
2. Use a TOOL if you need external information or to take an action
3. OBSERVE the result
4. Continue until you can provide a final ANSWER

{tools_description}

Format your response EXACTLY as follows:

THOUGHT: [Your reasoning about what to do next]
ACTION: [tool_name]
ACTION_INPUT: {{"param1": "value1", "param2": "value2"}}

OR if you have enough information:

THOUGHT: [Your final reasoning]
ANSWER: [Your final response to the user]

Important:
- Always start with THOUGHT
- Only use one ACTION per turn
- ACTION_INPUT must be valid JSON
- When you have the answer, use ANSWER instead of ACTION
"""

    def __init__(self, model_nexus: ModelNexus, tool_registry: ToolRegistry,
                 max_iterations: int = 10):
        self.model = model_nexus
        self.tools = tool_registry
        self.max_iterations = max_iterations
        self.logger = logging.getLogger("ReActAgent")

        # Execution history
        self.history: List[Dict[str, Any]] = []

    def run(self, task: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Run the ReAct loop to complete a task.

        Args:
            task: The user's task/question
            context: Optional additional context

        Returns:
            Dictionary with 'answer', 'reasoning_trace', and 'tools_used'
        """
        # Build system prompt with tool descriptions
        system_prompt = self.REACT_SYSTEM_PROMPT.format(
            tools_description=self.tools.get_tools_description()
        )

        # Initialize conversation
        messages = []
        if context:
            messages.append(f"Context: {context}\n")
        messages.append(f"Task: {task}")

        reasoning_trace = []
        tools_used = []

        for iteration in range(self.max_iterations):
            # Build prompt
            full_prompt = "\n\n".join(messages)

            # Generate response
            response = self.model.generate(
                prompt=full_prompt,
                system=system_prompt,
                temperature=0.3,  # Lower temperature for more focused reasoning
                max_tokens=1024
            )

            # Parse response
            parsed = self._parse_response(response)
            reasoning_trace.append(parsed)

            self.logger.debug(f"Iteration {iteration + 1}: {parsed['type']}")

            if parsed['type'] == 'answer':
                # Task complete
                return {
                    "answer": parsed['content'],
                    "reasoning_trace": reasoning_trace,
                    "tools_used": tools_used,
                    "iterations": iteration + 1
                }

            elif parsed['type'] == 'action':
                # Execute tool
                tool_name = parsed['action']
                tool_input = parsed['action_input']

                tools_used.append({"tool": tool_name, "input": tool_input})

                # Execute
                result = self.tools.execute(tool_name, **tool_input)

                # Add observation to messages
                observation = f"OBSERVATION: {result}"
                messages.append(response)
                messages.append(observation)

                reasoning_trace[-1]['observation'] = str(result)

            else:
                # Parsing error - add clarification
                messages.append(response)
                messages.append("Please format your response with THOUGHT, then either ACTION/ACTION_INPUT or ANSWER.")

        # Max iterations reached
        return {
            "answer": "I was unable to complete the task within the allowed iterations.",
            "reasoning_trace": reasoning_trace,
            "tools_used": tools_used,
            "iterations": self.max_iterations,
            "incomplete": True
        }

    def _parse_response(self, response: str) -> Dict[str, Any]:
        """Parse the model's response to extract thought, action, or answer."""
        result = {
            "type": "unknown",
            "raw": response
        }

        # Extract THOUGHT
        thought_match = re.search(r'THOUGHT:\s*(.+?)(?=ACTION:|ANSWER:|$)', response, re.DOTALL)
        if thought_match:
            result['thought'] = thought_match.group(1).strip()

        # Check for ANSWER
        answer_match = re.search(r'ANSWER:\s*(.+?)$', response, re.DOTALL)
        if answer_match:
            result['type'] = 'answer'
            result['content'] = answer_match.group(1).strip()
            return result

        # Check for ACTION
        action_match = re.search(r'ACTION:\s*(\w+)', response)
        if action_match:
            result['type'] = 'action'
            result['action'] = action_match.group(1).strip()

            # Extract ACTION_INPUT
            input_match = re.search(r'ACTION_INPUT:\s*(\{.+?\})', response, re.DOTALL)
            if input_match:
                try:
                    result['action_input'] = json.loads(input_match.group(1))
                except json.JSONDecodeError:
                    # Try to fix common JSON issues
                    json_str = input_match.group(1)
                    json_str = re.sub(r"'", '"', json_str)  # Replace single quotes
                    try:
                        result['action_input'] = json.loads(json_str)
                    except:
                        result['action_input'] = {}
            else:
                result['action_input'] = {}

        return result

    async def run_async(self, task: str, context: Optional[str] = None) -> Dict[str, Any]:
        """Async version of run()."""
        # For now, just wrap the sync version
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: self.run(task, context)
        )
