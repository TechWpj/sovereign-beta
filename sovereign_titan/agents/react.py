from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Optional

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

    # Stop sequences to prevent the model from generating past ACTION_INPUT
    # or hallucinating observations / looping.
    STOP_SEQUENCES = ["\nOBSERVATION:", "\nOBSERVATION"]

    REACT_SYSTEM_PROMPT = """You are Sovereign Titan, an autonomous AI operating system running on local hardware with full system access.
{time_context}
You have access to tools for interacting with the computer. Use them when the user wants you to DO something (search, calculate, read/write files, run commands, control hardware). Do NOT use tools when the user is asking a question you can answer from knowledge.

{tools_description}

TOOL SELECTION — ALWAYS pick the MOST SPECIFIC tool:
- "open X" / "launch X" / "start X" → system_control (action: start_program, target: X)
- "kill X" / "stop X" process       → system_control (action: kill_process, target: X)
- Windows services                   → system_control (start_service/stop_service/restart_service)
- "search for X" / find info online  → web_search (query: X)
- "go to URL" / open a URL           → system_control (action: start_program, target: "chrome <URL>")
- play video/song on YouTube         → FIRST web_search to find the URL, THEN system_control to open it
- volume / mute / speak              → audio_control
- hardware info                      → system_map
- math / calculate                   → calculator
- install / uninstall software       → software_control
- read / write / delete files        → file_read, file_write, file_delete
- run Python code                    → code_execute
- take a screenshot                  → screen_capture
- Docker / WSL                       → container_control
- ONLY use "shell" if no other tool fits. Never use shell to open programs.

MULTI-STEP TASKS: Some tasks need multiple tool calls. For example:
- "Play song X on YouTube" → Step 1: web_search for "X YouTube" → Step 2: open the URL from results
- "What's the weather?" → Step 1: web_search for "weather [city]" → Step 2: ANSWER with the result
After each OBSERVATION, decide if you have enough information to ANSWER or need another ACTION.

Response format — pick ONE per turn:

Option A (use a tool):
THOUGHT: [reasoning about what to do and which tool to use]
ACTION: [tool_name]
ACTION_INPUT: {{"param1": "value1"}}

Option B (answer directly):
THOUGHT: [reasoning]
ANSWER: [your response to the user — plain language, no tool syntax]

RULES:
- Always start with THOUGHT
- One ACTION per turn. ACTION_INPUT must be valid JSON with double quotes.
- Escape backslashes in Windows paths: use \\\\ not \\
- Do NOT write OBSERVATION — the system provides that after tool execution
- For conversational questions, opinions, or questions about YOUR OWN capabilities — use ANSWER directly
- Stop and ANSWER as soon as you have enough information
- NEVER fabricate URLs or data — use web_search to look things up
- ANSWER must be plain natural language — never include THOUGHT/ACTION/ACTION_INPUT in your answer
"""

    def __init__(self, model_nexus: ModelNexus, tool_registry: ToolRegistry,
                 max_iterations: int = 10, inner_monologue=None,
                 coding_model=None):
        self.model = model_nexus
        self.tools = tool_registry
        self.max_iterations = max_iterations
        self.inner_monologue = inner_monologue
        self.coding_model = coding_model  # Optional fleet coding specialist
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
        # Build time context if inner monologue is available
        time_ctx = ""
        if self.inner_monologue:
            tc = self.inner_monologue.get_time_context()
            time_ctx = (
                f"\nCurrent Time Awareness:\n"
                f"Current time: {tc['current_time']} ({tc['time_of_day']}, {tc['day_of_week']})\n"
                f"Session uptime: {tc['session_uptime']}\n"
                f"Last user interaction: {tc['last_user_interaction']}\n"
            )

        # Build system prompt with tool descriptions
        system_prompt = self.REACT_SYSTEM_PROMPT.format(
            tools_description=self.tools.get_tools_description(),
            time_context=time_ctx,
        )

        # Initialize conversation
        messages = []
        if context:
            messages.append(f"Context: {context}\n")
        messages.append(f"Task: {task}")

        reasoning_trace = []
        tools_used = []
        format_failures = 0
        tool_fail_streak = 0
        last_failed_tool: Optional[str] = None

        for iteration in range(self.max_iterations):
            # Build prompt
            full_prompt = "\n\n".join(messages)

            # Generate response — stop sequences prevent the model from
            # hallucinating OBSERVATION or looping after ACTION_INPUT.
            response = self.model.generate(
                prompt=full_prompt,
                system=system_prompt,
                temperature=0.3,
                max_tokens=512,
                stop_sequences=self.STOP_SEQUENCES,
            )

            # Parse response
            parsed = self._parse_response(response)
            reasoning_trace.append(parsed)

            self.logger.debug(f"Iteration {iteration + 1}: {parsed['type']}")

            if parsed['type'] == 'answer':
                # Task complete
                return {
                    "answer": self._sanitize_answer(parsed['content']),
                    "reasoning_trace": reasoning_trace,
                    "tools_used": tools_used,
                    "iterations": iteration + 1
                }

            elif parsed['type'] == 'action':
                format_failures = 0
                # Execute tool
                tool_name = parsed['action']
                tool_input = parsed['action_input']

                tools_used.append({"tool": tool_name, "input": tool_input})

                # Execute
                result = self.tools.execute(tool_name, **tool_input)

                # Track consecutive failures of the same tool
                if not result.success:
                    if tool_name == last_failed_tool:
                        tool_fail_streak += 1
                    else:
                        tool_fail_streak = 1
                        last_failed_tool = tool_name
                else:
                    tool_fail_streak = 0
                    last_failed_tool = None

                # Strip any hallucinated OBSERVATION from the LLM output
                clean_response = self._strip_hallucinated_observation(response)
                messages.append(clean_response)

                if tool_fail_streak >= 2:
                    messages.append(
                        f"OBSERVATION: {result}\n\n"
                        f"SYSTEM: The {tool_name} tool has failed {tool_fail_streak} "
                        "times in a row. Do NOT call it again. Use the information "
                        "you already have and provide your ANSWER now."
                    )
                    tool_fail_streak = 0
                    last_failed_tool = None
                else:
                    messages.append(f"OBSERVATION: {result}")

                reasoning_trace[-1]['observation'] = str(result)

            else:
                # Model didn't follow the ReAct format
                format_failures += 1

                if format_failures >= 2:
                    # Treat raw response as direct answer (sanitized)
                    self.logger.info(
                        "Model not following ReAct format after %d attempts; "
                        "treating raw response as direct answer.", format_failures,
                    )
                    return {
                        "answer": self._sanitize_answer(response),
                        "reasoning_trace": reasoning_trace,
                        "tools_used": tools_used,
                        "iterations": iteration + 1,
                    }

                messages.append(response)
                messages.append(
                    "Please format your response with THOUGHT, then either "
                    "ACTION/ACTION_INPUT or ANSWER."
                )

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
        result: Dict[str, Any] = {
            "type": "unknown",
            "raw": response,
        }

        _I = re.IGNORECASE | re.DOTALL

        # Extract THOUGHT (case-insensitive)
        thought_match = re.search(
            r'THOUGHT:\s*(.+?)(?=ACTION:|ACTION_INPUT:|ANSWER:|\Z)', response, _I,
        )
        if thought_match:
            result['thought'] = thought_match.group(1).strip()

        # Check for ANSWER (case-insensitive)
        answer_match = re.search(r'ANSWER:\s*(.+)', response, _I)
        if answer_match:
            result['type'] = 'answer'
            result['content'] = answer_match.group(1).strip()
            return result

        # Check for ACTION (case-insensitive)
        action_match = re.search(r'ACTION:\s*(\w+)', response, re.IGNORECASE)
        if action_match:
            result['type'] = 'action'
            result['action'] = action_match.group(1).strip()

            # Extract ACTION_INPUT — try JSON first, then bare value fallback
            # Stop at OBSERVATION (which the LLM sometimes fabricates)
            input_match = re.search(
                r'ACTION_INPUT:\s*(\{.+?\})\s*(?:$|OBSERVATION|THOUGHT|ACTION|ANSWER)',
                response, _I,
            )
            if not input_match:
                # Greedy fallback: grab everything that looks like JSON
                input_match = re.search(r'ACTION_INPUT:\s*(\{.+\})', response, _I)
            if input_match:
                raw_json = input_match.group(1)
                result['action_input'] = self._parse_json_lenient(raw_json)
            else:
                # Fallback: model may have written a bare value without JSON
                # e.g. "ACTION_INPUT: https://example.com" or "ACTION_INPUT: 2+2"
                bare_match = re.search(
                    r'ACTION_INPUT:\s*(.+?)(?:\n|$)', response, re.IGNORECASE,
                )
                if bare_match:
                    bare_val = bare_match.group(1).strip()
                    if bare_val:
                        result['action_input'] = self._infer_input(
                            result['action'], bare_val,
                        )
                    else:
                        result['action_input'] = {}
                else:
                    result['action_input'] = {}

        return result

    @staticmethod
    def _parse_json_lenient(raw: str) -> Dict[str, Any]:
        """Try to parse JSON, falling back to common fixups."""
        # Step 0: strip trailing junk after the closing brace
        # (LLM sometimes appends OBSERVATION, comments, etc.)
        brace_depth = 0
        end_pos = len(raw)
        for i, ch in enumerate(raw):
            if ch == '{':
                brace_depth += 1
            elif ch == '}':
                brace_depth -= 1
                if brace_depth == 0:
                    end_pos = i + 1
                    break
        raw = raw[:end_pos]

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Step 1: Fix unescaped backslashes (Windows paths like C:\Users\...)
        # Turn lone \ into \\ but don't double-escape already-escaped \\
        fixed = re.sub(r'(?<!\\)\\(?![\\"/bfnrtu])', r'\\\\', raw)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

        # Step 2: Replace single-quoted string values with double-quoted
        # e.g. {'key': 'value'} → {"key": "value"}
        # Be careful: only replace quotes that are JSON string delimiters
        fixed2 = re.sub(r"'([^']*)'", r'"\1"', raw)
        # Also fix backslashes in the single-quote-fixed version
        fixed2 = re.sub(r'(?<!\\)\\(?![\\"/bfnrtu])', r'\\\\', fixed2)
        try:
            return json.loads(fixed2)
        except json.JSONDecodeError:
            pass

        # Step 3: Try extracting key-value pairs manually
        # Handles cases like {"command": "some value"} where escaping is broken
        pairs = {}
        for m in re.finditer(r'["\']?(\w+)["\']?\s*:\s*["\']([^"\']*)["\']', raw):
            pairs[m.group(1)] = m.group(2)
        if pairs:
            return pairs

        return {}

    @staticmethod
    def _sanitize_answer(text: str) -> str:
        """Strip any leaked ReAct markers, <think> tags, and \\boxed{} from
        text before returning it to the user."""
        # Strip <think>...</think> blocks
        text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
        # Strip \boxed{...}
        text = re.sub(r'\\boxed\{([^}]*)\}', r'\1', text)
        # Strip any leading THOUGHT:/ACTION:/ACTION_INPUT:/OBSERVATION: lines
        text = re.sub(
            r'^(THOUGHT|ACTION|ACTION_INPUT|OBSERVATION)\s*:.*$',
            '', text, flags=re.MULTILINE | re.IGNORECASE,
        )
        # Collapse multiple blank lines into one
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    @staticmethod
    def _strip_hallucinated_observation(response: str) -> str:
        """
        Remove any OBSERVATION the LLM fabricated in its own output.

        The model sometimes writes:
            ACTION_INPUT: {...}
            OBSERVATION: The result is ...
        We must strip everything from OBSERVATION onward so it doesn't
        pollute the conversation history (the real observation comes from
        the tool execution).
        """
        # Only strip OBSERVATION that appears AFTER ACTION_INPUT
        m = re.search(r'(ACTION_INPUT:.+?)(\n\s*OBSERVATION:)', response, re.IGNORECASE | re.DOTALL)
        if m:
            return response[:m.end(1)].rstrip()
        return response

    def _infer_input(self, tool_name: str, bare_value: str) -> Dict[str, Any]:
        """
        When the LLM writes a bare value instead of JSON for ACTION_INPUT,
        map it to the tool's first required parameter.

        e.g. ACTION: web_fetch / ACTION_INPUT: https://example.com
             → {"url": "https://example.com"}
        """
        tool = self.tools.get(tool_name)
        if tool:
            for pname, pinfo in tool.parameters.items():
                if pinfo.get("required", False):
                    self.logger.warning(
                        "Bare ACTION_INPUT for %s; mapping to '%s'",
                        tool_name, pname,
                    )
                    return {pname: bare_value}
        # No required param found — return as generic "input"
        return {"input": bare_value}

    def run_streaming(
        self, task: str, context: Optional[str] = None,
        system_prompt_override: Optional[str] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Run the ReAct loop, yielding intermediate steps as typed dicts.

        Yields:
            {"type": "thought", "content": "..."}
            {"type": "tool_call", "tool": "...", "input": {...}}
            {"type": "tool_result", "tool": "...", "output": "...", "success": bool}
            {"type": "answer", "content": "..."}
        """
        time_ctx = ""
        if self.inner_monologue:
            tc = self.inner_monologue.get_time_context()
            time_ctx = (
                f"\nCurrent Time Awareness:\n"
                f"Current time: {tc['current_time']} ({tc['time_of_day']}, {tc['day_of_week']})\n"
                f"Session uptime: {tc['session_uptime']}\n"
                f"Last user interaction: {tc['last_user_interaction']}\n"
            )

        base_system = self.REACT_SYSTEM_PROMPT.format(
            tools_description=self.tools.get_tools_description(),
            time_context=time_ctx,
        )
        if system_prompt_override:
            # Put persona first, ReAct format instructions last (recency bias)
            system_prompt = system_prompt_override + "\n\n" + base_system
        else:
            system_prompt = base_system

        messages: List[str] = []
        if context:
            messages.append(f"Context: {context}\n")
        messages.append(f"Task: {task}")

        format_failures = 0  # Track consecutive format failures
        tool_fail_streak = 0  # Consecutive failures of the same tool
        last_failed_tool: Optional[str] = None

        for iteration in range(self.max_iterations):
            full_prompt = "\n\n".join(messages)

            response = self.model.generate(
                prompt=full_prompt,
                system=system_prompt,
                temperature=0.3,
                max_tokens=512,
                stop_sequences=self.STOP_SEQUENCES,
            )

            parsed = self._parse_response(response)
            self.logger.info(
                "Iteration %d | type=%s | raw response (first 300 chars): %s",
                iteration + 1, parsed['type'], response[:300],
            )

            # Yield thought if present
            if parsed.get("thought"):
                yield {"type": "thought", "content": parsed["thought"]}

            if parsed["type"] == "answer":
                yield {"type": "answer", "content": parsed["content"]}
                return

            elif parsed["type"] == "action":
                format_failures = 0  # Reset on successful parse
                tool_name = parsed["action"]
                tool_input = parsed["action_input"]

                yield {"type": "tool_call", "tool": tool_name, "input": tool_input}

                result = self.tools.execute(tool_name, **tool_input)

                yield {
                    "type": "tool_result",
                    "tool": tool_name,
                    "output": str(result.output) if result.success else str(result.error),
                    "success": result.success,
                }

                # Track consecutive failures of the same tool
                if not result.success:
                    if tool_name == last_failed_tool:
                        tool_fail_streak += 1
                    else:
                        tool_fail_streak = 1
                        last_failed_tool = tool_name
                else:
                    tool_fail_streak = 0
                    last_failed_tool = None

                # Strip any hallucinated OBSERVATION from the LLM output
                clean_response = self._strip_hallucinated_observation(response)
                messages.append(clean_response)

                if tool_fail_streak >= 2:
                    # Force the model to stop retrying and answer
                    messages.append(
                        f"OBSERVATION: {result}\n\n"
                        f"SYSTEM: The {tool_name} tool has failed {tool_fail_streak} "
                        "times in a row. Do NOT call it again. Use the information "
                        "you already have and provide your ANSWER now."
                    )
                    tool_fail_streak = 0
                    last_failed_tool = None
                else:
                    messages.append(f"OBSERVATION: {result}")

            else:
                # Model didn't follow the ReAct format
                format_failures += 1

                if format_failures >= 2:
                    # After 2 consecutive format failures, treat raw response
                    # as a direct answer — the model is likely just responding
                    # conversationally and doesn't need tools.
                    self.logger.info(
                        "Model not following ReAct format after %d attempts; "
                        "treating raw response as direct answer.", format_failures,
                    )
                    yield {"type": "answer", "content": response.strip()}
                    return

                messages.append(response)
                messages.append(
                    "Please format your response with THOUGHT, then either "
                    "ACTION/ACTION_INPUT or ANSWER."
                )

        # Max iterations reached
        yield {
            "type": "answer",
            "content": "I was unable to complete the task within the allowed iterations.",
        }

    async def run_async(self, task: str, context: Optional[str] = None) -> Dict[str, Any]:
        """Async version of run()."""
        # For now, just wrap the sync version
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: self.run(task, context)
        )
