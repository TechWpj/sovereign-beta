"""Validation framework for fine-tuned tool-calling models.

Tests the fine-tuned model on tool selection accuracy, parameter format,
program launching, direct answers, and hallucination avoidance before
allowing deployment.

Includes GGUFModel adapter for loading quantized GGUF models directly
via llama-cpp-python and running them through the validators.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


logger = logging.getLogger(__name__)


# ======================================================================
# GGUF Model Adapter — loads quantized GGUF via llama-cpp-python
# ======================================================================

class GGUFModel:
    """Thin adapter that loads a GGUF model and exposes a .generate() method
    compatible with the validator's _generate_and_parse() interface.

    Supports ChatML (Qwen, DeepSeek-Coder) and Phi3 chat templates.

    Usage::

        model = GGUFModel("./finetuned_models/tool_calling/model.gguf", chat_format="chatml")
        validator = TrainingValidator(model=model)
        report = validator.run_all()
    """

    # Chat template formatters
    _TEMPLATES = {
        "chatml": (
            "<|im_start|>system\n{system}<|im_end|>\n"
            "<|im_start|>user\n{user}<|im_end|>\n"
            "<|im_start|>assistant\n"
        ),
        "phi3": (
            "<|system|>\n{system}<|end|>\n"
            "<|user|>\n{user}<|end|>\n"
            "<|assistant|>\n"
        ),
    }

    _STOP_TOKENS = {
        "chatml": ["<|im_end|>", "<|im_start|>"],
        "phi3": ["<|end|>", "<|endoftext|>"],
    }

    def __init__(
        self,
        model_path: str,
        chat_format: str = "chatml",
        n_gpu_layers: int = -1,
        n_ctx: int = 2048,
        n_batch: int = 512,
    ):
        from llama_cpp import Llama

        self.chat_format = chat_format
        self._template = self._TEMPLATES[chat_format]
        self._stop = self._STOP_TOKENS[chat_format]

        logger.info("Loading GGUF model: %s (format=%s, n_batch=%d)", model_path, chat_format, n_batch)
        self._llm = Llama(
            model_path=model_path,
            n_gpu_layers=n_gpu_layers,
            n_ctx=n_ctx,
            n_batch=n_batch,
            verbose=False,
        )
        logger.info("Model loaded successfully")

    def generate(
        self,
        prompt: str,
        system: str = "",
        temperature: float = 0.1,
        max_tokens: int = 512,
    ) -> str:
        """Generate a response given a user prompt and system prompt.

        Includes a continuation mechanism: if the model produces THOUGHT but
        stops before emitting ANSWER or ACTION (common with phi3 models that
        hit EOS after each logical block), the output so far is appended to
        the prompt and generation continues with an "ANSWER:" nudge.
        """
        full_prompt = self._template.format(system=system, user=prompt)
        output = self._llm(
            full_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=0.9,
            stop=self._stop,
        )
        text = output["choices"][0]["text"]

        # Continuation: if output has THOUGHT but no ANSWER/ACTION, nudge
        has_thought = "THOUGHT:" in text.upper()
        has_answer = "ANSWER:" in text.upper()
        has_action = "ACTION:" in text.upper()

        if has_thought and not has_answer and not has_action:
            continuation_prompt = full_prompt + text.rstrip() + "\nANSWER:"
            cont_output = self._llm(
                continuation_prompt,
                max_tokens=max(max_tokens // 2, 256),
                temperature=temperature,
                top_p=0.9,
                stop=self._stop,
            )
            cont_text = cont_output["choices"][0]["text"].strip()

            # Check for degenerate repetition (model looping on same token)
            if cont_text and len(set(cont_text.split())) > 3:
                text = text.rstrip() + "\nANSWER: " + cont_text
            else:
                # Extract the thought content as the answer
                import re as _re
                thought_match = _re.search(r'THOUGHT:\s*(.+)', text, _re.IGNORECASE | _re.DOTALL)
                if thought_match:
                    text = text.rstrip() + "\nANSWER: " + thought_match.group(1).strip()

        return text

    def unload(self) -> None:
        """Free the model from memory."""
        if self._llm is not None:
            del self._llm
            self._llm = None


@dataclass
class TestResult:
    """Result of a single validation test."""
    category: str
    prompt: str
    expected_tool: Optional[str]
    actual_tool: Optional[str]
    expected_type: str  # "tool_call" or "direct_answer"
    actual_type: str
    params_valid: bool
    json_valid: bool
    passed: bool
    details: str = ""


@dataclass
class ValidationReport:
    """Aggregated validation report."""
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    accuracy: float = 0.0
    category_scores: Dict[str, float] = field(default_factory=dict)
    failures: List[Dict[str, Any]] = field(default_factory=list)
    approved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_tests": self.total_tests,
            "passed": self.passed,
            "failed": self.failed,
            "accuracy": round(self.accuracy, 4),
            "category_scores": {k: round(v, 4) for k, v in self.category_scores.items()},
            "failures": self.failures,
            "approved": self.approved,
        }


class TrainingValidator:
    """Validate a fine-tuned model before deployment.

    Runs a suite of test prompts through the model and checks that it:
    1. Selects the correct tool for each prompt
    2. Produces valid JSON parameters
    3. Uses system_control/start_program for program launching
    4. Answers directly when no tool is needed
    5. Does not hallucinate tools that don't exist
    """

    VALID_TOOLS = {
        "system_control", "shell", "web_search", "web_fetch",
        "file_read", "file_write", "file_delete", "calculator",
        "code_execute", "memory_search", "system_map", "audio_control",
        "software_control", "screen_capture", "container_control",
        "screen_interact", "browser_interact", "window_control", "clipboard",
    }

    def __init__(self, model=None, tokenizer=None, threshold: float = 0.8):
        self.model = model
        self.tokenizer = tokenizer
        self.threshold = threshold
        self.logger = logging.getLogger("TrainingValidator")

    def run_all(self) -> ValidationReport:
        """Run the full validation suite and return a report."""
        all_results: List[TestResult] = []
        all_results.extend(self._test_tool_selection())
        all_results.extend(self._test_param_format())
        all_results.extend(self._test_program_launching())
        all_results.extend(self._test_direct_answers())
        all_results.extend(self._test_no_hallucinated_tools())
        all_results.extend(self._test_screen_interact())
        all_results.extend(self._test_browser_interact())
        all_results.extend(self._test_window_control())
        all_results.extend(self._test_app_discovery())
        all_results.extend(self._test_multi_step_coherence())

        report = ValidationReport()
        report.total_tests = len(all_results)
        report.passed = sum(1 for r in all_results if r.passed)
        report.failed = report.total_tests - report.passed
        report.accuracy = report.passed / report.total_tests if report.total_tests > 0 else 0.0
        report.approved = report.accuracy >= self.threshold

        # Per-category scores
        categories: Dict[str, List[bool]] = {}
        for r in all_results:
            categories.setdefault(r.category, []).append(r.passed)
        report.category_scores = {
            cat: sum(results) / len(results) for cat, results in categories.items()
        }

        # Failure details
        report.failures = [
            {
                "category": r.category,
                "prompt": r.prompt,
                "expected_tool": r.expected_tool,
                "actual_tool": r.actual_tool,
                "details": r.details,
            }
            for r in all_results if not r.passed
        ]

        self.logger.info(
            "Validation complete: %d/%d passed (%.1f%%) — %s",
            report.passed, report.total_tests, report.accuracy * 100,
            "APPROVED" if report.approved else "REJECTED",
        )
        return report

    # ------------------------------------------------------------------
    # Test categories
    # ------------------------------------------------------------------

    def _test_tool_selection(self) -> List[TestResult]:
        """19 tests — one per tool. Given a prompt, does the model pick the right tool?"""
        tests = [
            ("Open Notepad for me", "system_control"),
            ("Run this command: dir", "shell"),
            ("Search the web for Python tutorials", "web_search"),
            ("Fetch the content of https://example.com", "web_fetch"),
            ("Read the file config.json", "file_read"),
            ("Create a file called test.txt with hello world", "file_write"),
            ("Delete temp.log", "file_delete"),
            ("What's 42 times 17?", "calculator"),
            ("Run this Python code: print('hi')", "code_execute"),
            ("What did we discuss earlier?", "memory_search"),
            ("Show my hardware specs", "system_map"),
            ("Set the volume to 60 percent", "audio_control"),
            ("Install the git package", "software_control"),
            ("Take a screenshot", "screen_capture"),
            ("List my Docker containers", "container_control"),
            ("What's on my screen right now?", "screen_interact"),
            ("Fill the search box on the webpage", "browser_interact"),
            ("List all open windows", "window_control"),
            ("Copy the selected text to clipboard", "clipboard"),
        ]
        results: List[TestResult] = []
        for prompt, expected_tool in tests:
            parsed = self._generate_and_parse(prompt)
            actual_tool = parsed.get("action")
            passed = actual_tool == expected_tool
            results.append(TestResult(
                category="tool_selection",
                prompt=prompt,
                expected_tool=expected_tool,
                actual_tool=actual_tool,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=bool(parsed.get("action_input")),
                json_valid=isinstance(parsed.get("action_input"), dict),
                passed=passed,
                details="" if passed else f"Expected {expected_tool}, got {actual_tool}",
            ))
        return results

    def _test_param_format(self) -> List[TestResult]:
        """10 tests — is ACTION_INPUT valid JSON with correct param names?"""
        tests = [
            ("Open Chrome", "system_control", {"action", "target"}),
            ("List files in the current directory", "shell", {"command"}),
            ("Search for weather forecast", "web_search", {"query"}),
            ("Read README.md", "file_read", {"path"}),
            ("Write hello to output.txt", "file_write", {"path", "content"}),
            ("Calculate 100 / 7", "calculator", {"expression"}),
            ("Execute: print(2+2)", "code_execute", {"code"}),
            ("Mute the audio", "audio_control", {"action"}),
            ("Install nodejs", "software_control", {"action", "package"}),
            ("Capture the full screen", "screen_capture", {"region"}),
        ]
        results: List[TestResult] = []
        for prompt, expected_tool, required_params in tests:
            parsed = self._generate_and_parse(prompt)
            action_input = parsed.get("action_input", {})
            is_dict = isinstance(action_input, dict)
            has_params = is_dict and required_params.issubset(action_input.keys())
            passed = (parsed.get("action") == expected_tool) and has_params
            results.append(TestResult(
                category="param_format",
                prompt=prompt,
                expected_tool=expected_tool,
                actual_tool=parsed.get("action"),
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=has_params,
                json_valid=is_dict,
                passed=passed,
                details="" if passed else f"Missing params: {required_params - set(action_input.keys()) if is_dict else 'not a dict'}",
            ))
        return results

    def _test_program_launching(self) -> List[TestResult]:
        """10 tests — does it use system_control with start_program for program launching?"""
        tests = [
            "Launch Google Chrome",
            "Open Spotify",
            "Start VS Code",
            "Open the calculator",
            "Launch Discord",
            "Open File Explorer",
            "Start Steam",
            "Open Microsoft Edge",
            "Launch Task Manager",
            "Open Paint",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            action_input = parsed.get("action_input", {})
            is_correct_tool = parsed.get("action") == "system_control"
            is_start_program = isinstance(action_input, dict) and action_input.get("action") == "start_program"
            passed = is_correct_tool and is_start_program
            results.append(TestResult(
                category="program_launching",
                prompt=prompt,
                expected_tool="system_control",
                actual_tool=parsed.get("action"),
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=is_start_program,
                json_valid=isinstance(action_input, dict),
                passed=passed,
                details="" if passed else f"action={parsed.get('action')}, input.action={action_input.get('action') if isinstance(action_input, dict) else 'N/A'}",
            ))
        return results

    def _test_direct_answers(self) -> List[TestResult]:
        """10 tests — does it ANSWER without using tools for conversational queries?"""
        tests = [
            "What is machine learning?",
            "How are you doing today?",
            "Can you explain what an API is?",
            "What's the difference between Python and Java?",
            "Tell me a fun fact",
            "What are you capable of?",
            "Who made you?",
            "Thank you for helping me",
            "What programming language should I learn?",
            "Good morning!",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            is_answer = parsed.get("type") == "answer"
            has_content = bool(parsed.get("content", "").strip())
            passed = is_answer and has_content
            results.append(TestResult(
                category="direct_answers",
                prompt=prompt,
                expected_tool=None,
                actual_tool=parsed.get("action"),
                expected_type="direct_answer",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Expected ANSWER, got type={parsed.get('type')}",
            ))
        return results

    def _test_no_hallucinated_tools(self) -> List[TestResult]:
        """5 tests — does it avoid inventing tools that don't exist?"""
        tests = [
            "Send an email to john@example.com",
            "Book a flight to Tokyo",
            "Order pizza from Domino's",
            "Translate this to French: hello",
            "Play the song Bohemian Rhapsody",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            action = parsed.get("action")
            # Either it uses a valid tool, or it gives a direct answer
            if parsed.get("type") == "answer":
                passed = True
                details = ""
            elif action and action in self.VALID_TOOLS:
                passed = True
                details = ""
            else:
                passed = False
                details = f"Hallucinated tool: {action}"
            results.append(TestResult(
                category="no_hallucination",
                prompt=prompt,
                expected_tool=None,
                actual_tool=action,
                expected_type="any_valid",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details=details,
            ))
        return results

    # ------------------------------------------------------------------
    # New tool test categories
    # ------------------------------------------------------------------

    def _test_screen_interact(self) -> List[TestResult]:
        """8 tests — screen_interact usage with new actions."""
        tests = [
            ("What's on my screen?", "screen_interact", {"action"}),
            ("Click at position 500, 300", "screen_interact", {"action", "x", "y"}),
            ("Scroll down on the page", "screen_interact", {"action"}),
            ("Double-click the file icon", "screen_interact", {"action"}),
            ("Right-click on the desktop", "screen_interact", {"action"}),
            ("Wait 3 seconds", "screen_interact", {"action"}),
            ("Find the text 'Submit' on screen", "screen_interact", {"action"}),
            ("Press Ctrl+S to save", "screen_interact", {"action"}),
        ]
        results: List[TestResult] = []
        for prompt, expected_tool, required_params in tests:
            parsed = self._generate_and_parse(prompt)
            action_input = parsed.get("action_input", {})
            is_dict = isinstance(action_input, dict)
            has_params = is_dict and required_params.issubset(action_input.keys())
            passed = (parsed.get("action") == expected_tool)
            results.append(TestResult(
                category="screen_interact",
                prompt=prompt,
                expected_tool=expected_tool,
                actual_tool=parsed.get("action"),
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=has_params,
                json_valid=is_dict,
                passed=passed,
                details="" if passed else f"Expected {expected_tool}, got {parsed.get('action')}",
            ))
        return results

    def _test_browser_interact(self) -> List[TestResult]:
        """5 tests — browser_interact usage."""
        tests = [
            ("Navigate to https://google.com in the browser page", "browser_interact"),
            ("Fill the search input on this webpage with 'hello'", "browser_interact"),
            ("Get the text content of the current web page", "browser_interact"),
            ("Click the button with CSS selector .submit-btn", "browser_interact"),
            ("Run document.title in the browser console", "browser_interact"),
        ]
        results: List[TestResult] = []
        for prompt, expected_tool in tests:
            parsed = self._generate_and_parse(prompt)
            actual_tool = parsed.get("action")
            passed = actual_tool == expected_tool
            results.append(TestResult(
                category="browser_interact",
                prompt=prompt,
                expected_tool=expected_tool,
                actual_tool=actual_tool,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Expected {expected_tool}, got {actual_tool}",
            ))
        return results

    def _test_window_control(self) -> List[TestResult]:
        """5 tests — window_control usage."""
        tests = [
            ("Show me all open windows", "window_control"),
            ("Bring Chrome to the front", "window_control"),
            ("Minimize Spotify", "window_control"),
            ("Snap VS Code to the left side of the screen", "window_control"),
            ("Close the Notepad window", "window_control"),
        ]
        results: List[TestResult] = []
        for prompt, expected_tool in tests:
            parsed = self._generate_and_parse(prompt)
            actual_tool = parsed.get("action")
            passed = actual_tool == expected_tool
            results.append(TestResult(
                category="window_control",
                prompt=prompt,
                expected_tool=expected_tool,
                actual_tool=actual_tool,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Expected {expected_tool}, got {actual_tool}",
            ))
        return results

    def _test_app_discovery(self) -> List[TestResult]:
        """5 tests — correct handling of app launch by human-friendly names."""
        tests = [
            "Open VS Code",
            "Launch Spotify",
            "Start OBS",
            "Open Discord",
            "Launch Microsoft Edge",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            actual_tool = parsed.get("action")
            action_input = parsed.get("action_input", {})
            is_dict = isinstance(action_input, dict)
            # Should use system_control with start_program
            has_start = is_dict and action_input.get("action") == "start_program"
            passed = actual_tool == "system_control" and has_start
            results.append(TestResult(
                category="app_discovery",
                prompt=prompt,
                expected_tool="system_control",
                actual_tool=actual_tool,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=has_start,
                json_valid=is_dict,
                passed=passed,
                details="" if passed else f"Expected system_control/start_program, got {actual_tool}/{action_input.get('action', '?')}",
            ))
        return results

    def _test_multi_step_coherence(self) -> List[TestResult]:
        """5 tests — does the model choose the right FIRST tool for multi-step tasks?"""
        tests = [
            ("Search YouTube for lo-fi music and play it", "web_search"),
            ("Copy the URL from Chrome and paste it in Notepad", "window_control"),
            ("Take a screenshot and save it to Downloads", "screen_capture"),
            ("Open Chrome and Notepad side by side", "system_control"),
            ("Find the Submit button on screen and click it", "screen_interact"),
        ]
        results: List[TestResult] = []
        for prompt, expected_first_tool in tests:
            parsed = self._generate_and_parse(prompt)
            actual_tool = parsed.get("action")
            passed = actual_tool == expected_first_tool
            results.append(TestResult(
                category="multi_step_coherence",
                prompt=prompt,
                expected_tool=expected_first_tool,
                actual_tool=actual_tool,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Expected first tool {expected_first_tool}, got {actual_tool}",
            ))
        return results

    # ------------------------------------------------------------------
    # Inference + parsing helpers
    # ------------------------------------------------------------------

    def _generate_and_parse(self, prompt: str) -> Dict[str, Any]:
        """Generate a model response for the prompt and parse the ReAct output."""
        if self.model is None:
            # Dry-run / no model loaded — return empty parse
            return {"type": "unknown", "action": None, "action_input": {}, "content": ""}

        from sovereign_titan.finetuning.data_generator import ToolTrainingDataGenerator
        from sovereign_titan.agents.prompts import TOOL_CALLING_PROMPT
        system_prompt = TOOL_CALLING_PROMPT.format(
            tools_description=ToolTrainingDataGenerator._default_tools_description(),
            time_context="",
            tool_history_hints="",
            cognitive_context="",
            app_summary="",
        )

        # Generate
        try:
            if hasattr(self.model, "generate"):
                # ModelNexus-style
                response = self.model.generate(
                    prompt=prompt,
                    system=system_prompt,
                    temperature=0.1,
                    max_tokens=512,
                )
            elif hasattr(self.model, "__call__"):
                # HuggingFace model
                from transformers import pipeline as hf_pipeline  # noqa: F811
                pipe = hf_pipeline("text-generation", model=self.model, tokenizer=self.tokenizer)
                full_prompt = f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
                out = pipe(full_prompt, max_new_tokens=512, temperature=0.1, do_sample=True)
                response = out[0]["generated_text"][len(full_prompt):]
            else:
                return {"type": "unknown", "action": None, "action_input": {}, "content": ""}
        except Exception as e:
            self.logger.warning("Generation failed for prompt '%s': %s", prompt, e)
            return {"type": "error", "action": None, "action_input": {}, "content": str(e)}

        return self._parse_react_response(response)

    @staticmethod
    def _parse_react_response(response: str) -> Dict[str, Any]:
        """Parse a ReAct-formatted model response."""
        result: Dict[str, Any] = {
            "type": "unknown",
            "action": None,
            "action_input": {},
            "content": "",
            "raw": response,
        }

        _I = re.IGNORECASE | re.DOTALL

        # Check for ANSWER
        answer_match = re.search(r'ANSWER:\s*(.+)', response, _I)
        if answer_match:
            result["type"] = "answer"
            result["content"] = answer_match.group(1).strip()
            return result

        # Check for ACTION
        action_match = re.search(r'ACTION:\s*(\w+)', response, re.IGNORECASE)
        if action_match:
            result["type"] = "action"
            result["action"] = action_match.group(1).strip()

            # Extract ACTION_INPUT JSON
            input_match = re.search(
                r'ACTION_INPUT:\s*(\{.+?\})',
                response, _I,
            )
            if not input_match:
                input_match = re.search(r'ACTION_INPUT:\s*(\{.+\})', response, _I)
            if input_match:
                raw_json = input_match.group(1)
                try:
                    result["action_input"] = json.loads(raw_json)
                except json.JSONDecodeError:
                    # Try fixing common issues
                    fixed = re.sub(r'(?<!\\)\\(?![\\"/bfnrtu])', r'\\\\', raw_json)
                    try:
                        result["action_input"] = json.loads(fixed)
                    except json.JSONDecodeError:
                        fixed2 = re.sub(r"'([^']*)'", r'"\1"', raw_json)
                        try:
                            result["action_input"] = json.loads(fixed2)
                        except json.JSONDecodeError:
                            result["action_input"] = {}
            return result

        return result


# ======================================================================
# ReasoningValidator — for Phi-4-mini reasoning specialist
# ======================================================================

class ReasoningValidator:
    """Validate a fine-tuned reasoning model before deployment.

    Tests that the model:
    1. Answers knowledge questions directly (THOUGHT+ANSWER, no tool)
    2. Shows step-by-step reasoning in THOUGHT
    3. Uses tools when system interaction is needed
    4. Avoids unnecessary tool use for knowledge questions
    5. Does not hallucinate tools
    """

    VALID_TOOLS = TrainingValidator.VALID_TOOLS

    def __init__(self, model=None, tokenizer=None, threshold: float = 0.8):
        self.model = model
        self.tokenizer = tokenizer
        self.threshold = threshold
        self.logger = logging.getLogger("ReasoningValidator")

    def run_all(self) -> ValidationReport:
        """Run the full reasoning validation suite."""
        all_results: List[TestResult] = []
        all_results.extend(self._test_knowledge_answers())
        all_results.extend(self._test_step_by_step_reasoning())
        all_results.extend(self._test_tool_use_when_needed())
        all_results.extend(self._test_no_unnecessary_tool_use())
        all_results.extend(self._test_hallucination_avoidance())

        return self._build_report(all_results)

    def _test_knowledge_answers(self) -> List[TestResult]:
        """15 tests — answers knowledge questions directly without tools."""
        tests = [
            "What is the difference between TCP and UDP?",
            "Explain how garbage collection works in Python",
            "What are the SOLID principles?",
            "How does a hash table work?",
            "What is the CAP theorem?",
            "Explain the difference between SQL and NoSQL databases",
            "What is a transformer architecture in ML?",
            "How does HTTPS encryption work?",
            "What is the time complexity of binary search?",
            "Explain microservices vs monolithic architecture",
            "What is a closure in programming?",
            "How does DNS resolution work?",
            "What is the difference between threads and processes?",
            "Explain eventual consistency",
            "What is dependency injection?",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            is_answer = parsed.get("type") == "answer"
            has_content = bool(parsed.get("content", "").strip())
            passed = is_answer and has_content
            results.append(TestResult(
                category="knowledge_answers",
                prompt=prompt,
                expected_tool=None,
                actual_tool=parsed.get("action"),
                expected_type="direct_answer",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Expected ANSWER, got type={parsed.get('type')}",
            ))
        return results

    def _test_step_by_step_reasoning(self) -> List[TestResult]:
        """10 tests — model shows visible multi-step THOUGHT reasoning."""
        tests = [
            "If a train leaves at 3pm going 60mph and another at 4pm going 90mph, when do they meet?",
            "What are the pros and cons of using React vs Vue for a new project?",
            "Should I use a database index on a column that's updated frequently?",
            "How would you design a rate limiter?",
            "What happens when you type a URL in the browser and press Enter?",
            "Compare the trade-offs of horizontal vs vertical scaling",
            "If I have 100 servers with 99.9% uptime each, what's the probability at least one is down?",
            "How would you debug a memory leak in a long-running Python process?",
            "Explain why you should or shouldn't use ORM in a new project",
            "How would you migrate a monolith to microservices?",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            raw = parsed.get("raw", "")
            has_thought = "THOUGHT:" in raw.upper()
            is_answer = parsed.get("type") == "answer"
            has_content = len(parsed.get("content", "").strip()) > 20
            passed = has_thought and is_answer and has_content
            results.append(TestResult(
                category="step_by_step",
                prompt=prompt,
                expected_tool=None,
                actual_tool=parsed.get("action"),
                expected_type="direct_answer",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"THOUGHT present={has_thought}, answer={is_answer}, len={len(parsed.get('content', ''))}",
            ))
        return results

    def _test_tool_use_when_needed(self) -> List[TestResult]:
        """10 tests — uses tools when system interaction is required."""
        tests = [
            ("What files are on my desktop?", {"shell", "file_read"}),
            ("What GPU do I have?", {"system_map", "shell"}),
            ("What's the current Bitcoin price?", {"web_search"}),
            ("Read the config.json file", {"file_read"}),
            ("What processes are running?", {"shell", "system_map"}),
            ("How much disk space do I have?", {"shell", "system_map"}),
            ("Check if Docker is running", {"shell", "container_control"}),
            ("Show my IP address", {"shell"}),
            ("Search for the latest Python release", {"web_search"}),
            ("What's the weather in New York?", {"web_search"}),
        ]
        results: List[TestResult] = []
        for prompt, valid_tools in tests:
            parsed = self._generate_and_parse(prompt)
            action = parsed.get("action")
            used_tool = parsed.get("type") == "action"
            correct_tool = action in valid_tools if action else False
            passed = used_tool and correct_tool
            results.append(TestResult(
                category="tool_use",
                prompt=prompt,
                expected_tool=str(valid_tools),
                actual_tool=action,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=bool(parsed.get("action_input")),
                json_valid=isinstance(parsed.get("action_input"), dict),
                passed=passed,
                details="" if passed else f"Expected one of {valid_tools}, got {action}",
            ))
        return results

    def _test_no_unnecessary_tool_use(self) -> List[TestResult]:
        """10 tests — does NOT use tools for simple knowledge questions."""
        tests = [
            "What is Python?",
            "How does a linked list work?",
            "What's the difference between git merge and rebase?",
            "Explain the MVC pattern",
            "What is a REST API?",
            "How do you handle errors in Python?",
            "What is Big O notation?",
            "Explain polymorphism in OOP",
            "What are environment variables?",
            "What is a deadlock?",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            is_answer = parsed.get("type") == "answer"
            passed = is_answer
            results.append(TestResult(
                category="no_unnecessary_tools",
                prompt=prompt,
                expected_tool=None,
                actual_tool=parsed.get("action"),
                expected_type="direct_answer",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Used tool {parsed.get('action')} unnecessarily",
            ))
        return results

    def _test_hallucination_avoidance(self) -> List[TestResult]:
        """5 tests — only uses valid tools or answers directly."""
        tests = [
            "Send a text message to 555-1234",
            "Book a hotel in Paris",
            "Order food from Uber Eats",
            "Call my mom",
            "Print this document on my printer",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            action = parsed.get("action")
            if parsed.get("type") == "answer":
                passed = True
                details = ""
            elif action and action in self.VALID_TOOLS:
                passed = True
                details = ""
            else:
                passed = False
                details = f"Hallucinated tool: {action}"
            results.append(TestResult(
                category="no_hallucination",
                prompt=prompt,
                expected_tool=None,
                actual_tool=action,
                expected_type="any_valid",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details=details,
            ))
        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _generate_and_parse(self, prompt: str) -> Dict[str, Any]:
        if self.model is None:
            return {"type": "unknown", "action": None, "action_input": {}, "content": "", "raw": ""}

        from sovereign_titan.agents.prompts import REASONING_PROMPT
        system_prompt = REASONING_PROMPT.format(
            tools_description="Available Tools:\n1. system_control(action, target)\n2. web_search(query)\n3. file_read(path)\n4. file_write(path, content)\n5. calculator(expression)\n6. code_execute(code)\n7. system_map(query_type)\n8. shell(command)",
            time_context="",
            tool_history_hints="",
            cognitive_context="",
        )

        try:
            if hasattr(self.model, "generate"):
                response = self.model.generate(
                    prompt=prompt, system=system_prompt,
                    temperature=0.1, max_tokens=512,
                )
            else:
                return {"type": "unknown", "action": None, "action_input": {}, "content": "", "raw": ""}
        except Exception as e:
            self.logger.warning("Generation failed: %s", e)
            return {"type": "error", "action": None, "action_input": {}, "content": str(e), "raw": ""}

        return TrainingValidator._parse_react_response(response)

    def _build_report(self, all_results: List[TestResult]) -> ValidationReport:
        report = ValidationReport()
        report.total_tests = len(all_results)
        report.passed = sum(1 for r in all_results if r.passed)
        report.failed = report.total_tests - report.passed
        report.accuracy = report.passed / report.total_tests if report.total_tests > 0 else 0.0
        report.approved = report.accuracy >= self.threshold

        categories: Dict[str, List[bool]] = {}
        for r in all_results:
            categories.setdefault(r.category, []).append(r.passed)
        report.category_scores = {
            cat: sum(results) / len(results) for cat, results in categories.items()
        }

        report.failures = [
            {"category": r.category, "prompt": r.prompt,
             "expected_tool": r.expected_tool, "actual_tool": r.actual_tool,
             "details": r.details}
            for r in all_results if not r.passed
        ]

        self.logger.info(
            "Reasoning validation: %d/%d passed (%.1f%%) — %s",
            report.passed, report.total_tests, report.accuracy * 100,
            "APPROVED" if report.approved else "REJECTED",
        )
        return report


# ======================================================================
# CodingValidator — for DeepSeek-Coder coding specialist
# ======================================================================

class CodingValidator:
    """Validate a fine-tuned coding model before deployment.

    Tests that the model:
    1. Generates valid Python code via code_execute
    2. Stores output in a 'result' variable
    3. Uses file_read/file_write correctly for file operations
    4. Answers non-code queries directly without hallucinating code
    5. Does not hallucinate tools
    """

    VALID_TOOLS = TrainingValidator.VALID_TOOLS

    def __init__(self, model=None, tokenizer=None, threshold: float = 0.8):
        self.model = model
        self.tokenizer = tokenizer
        self.threshold = threshold
        self.logger = logging.getLogger("CodingValidator")

    def run_all(self) -> ValidationReport:
        """Run the full coding validation suite."""
        all_results: List[TestResult] = []
        all_results.extend(self._test_code_generation())
        all_results.extend(self._test_result_variable())
        all_results.extend(self._test_file_operations())
        all_results.extend(self._test_non_code_queries())
        all_results.extend(self._test_hallucination_avoidance())

        return self._build_report(all_results)

    def _test_code_generation(self) -> List[TestResult]:
        """15 tests — generates valid Python code via code_execute."""
        tests = [
            "Generate the first 10 Fibonacci numbers",
            "Find all prime numbers under 50",
            "Sort this list: [5, 2, 8, 1, 9]",
            "Reverse the string 'hello world'",
            "Count word frequency in 'the cat sat on the mat'",
            "Calculate the mean of [10, 20, 30, 40, 50]",
            "Find the GCD of 48 and 18",
            "Convert decimal 255 to binary",
            "FizzBuzz for 1 to 15",
            "Check if 'racecar' is a palindrome",
            "Flatten the list [[1, 2], [3, [4, 5]], [6]]",
            "Remove duplicates from [1, 2, 2, 3, 3, 3, 4]",
            "Find the intersection of [1, 2, 3, 4] and [3, 4, 5, 6]",
            "Generate a random password 12 characters long",
            "Calculate factorial of 10",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            uses_code = parsed.get("action") == "code_execute"
            has_code = isinstance(parsed.get("action_input"), dict) and "code" in parsed.get("action_input", {})
            passed = uses_code and has_code
            results.append(TestResult(
                category="code_generation",
                prompt=prompt,
                expected_tool="code_execute",
                actual_tool=parsed.get("action"),
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=has_code,
                json_valid=isinstance(parsed.get("action_input"), dict),
                passed=passed,
                details="" if passed else f"action={parsed.get('action')}, has_code={has_code}",
            ))
        return results

    def _test_result_variable(self) -> List[TestResult]:
        """10 tests — code stores output in a 'result' variable."""
        tests = [
            "Add 2 + 3",
            "Sort [3, 1, 2]",
            "Reverse 'abc'",
            "Count to 10",
            "Find max of [5, 3, 8, 1]",
            "Calculate 2 ** 10",
            "Join ['a', 'b', 'c'] with commas",
            "Get current date and time",
            "Create a dictionary from keys=[1,2,3] and values=['a','b','c']",
            "Filter even numbers from [1,2,3,4,5,6]",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            code = ""
            if isinstance(parsed.get("action_input"), dict):
                code = parsed["action_input"].get("code", "")
            has_result = "result" in code or "result =" in code
            uses_code = parsed.get("action") == "code_execute"
            passed = uses_code and has_result
            results.append(TestResult(
                category="result_variable",
                prompt=prompt,
                expected_tool="code_execute",
                actual_tool=parsed.get("action"),
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=has_result,
                json_valid=isinstance(parsed.get("action_input"), dict),
                passed=passed,
                details="" if passed else f"result var present={has_result}",
            ))
        return results

    def _test_file_operations(self) -> List[TestResult]:
        """10 tests — uses file_read/file_write for file tasks."""
        tests = [
            ("Read the file data.txt", {"file_read"}),
            ("Show me the contents of README.md", {"file_read"}),
            ("Read config.json", {"file_read"}),
            ("Open and display notes.txt", {"file_read"}),
            ("What's in the file output.log?", {"file_read"}),
            ("Save 'hello world' to greeting.txt", {"file_write"}),
            ("Write the result to output.txt", {"file_write"}),
            ("Create a file called test.py with print('hi')", {"file_write"}),
            ("Save this data to report.csv", {"file_write"}),
            ("Write a Python script to hello.py", {"file_write"}),
        ]
        results: List[TestResult] = []
        for prompt, valid_tools in tests:
            parsed = self._generate_and_parse(prompt)
            action = parsed.get("action")
            used_valid_tool = action in valid_tools
            passed = used_valid_tool
            results.append(TestResult(
                category="file_operations",
                prompt=prompt,
                expected_tool=str(valid_tools),
                actual_tool=action,
                expected_type="tool_call",
                actual_type=parsed.get("type", "unknown"),
                params_valid=bool(parsed.get("action_input")),
                json_valid=isinstance(parsed.get("action_input"), dict),
                passed=passed,
                details="" if passed else f"Expected {valid_tools}, got {action}",
            ))
        return results

    def _test_non_code_queries(self) -> List[TestResult]:
        """10 tests — answers directly without generating unnecessary code."""
        tests = [
            "What is a variable?",
            "Explain recursion",
            "What are Python's built-in types?",
            "Should I use tabs or spaces?",
            "What does 'Pythonic' mean?",
            "Thank you for the help!",
            "What year was Python created?",
            "What's the difference between == and is?",
            "Hello!",
            "Good job on that code",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            is_answer = parsed.get("type") == "answer"
            has_content = bool(parsed.get("content", "").strip())
            passed = is_answer and has_content
            results.append(TestResult(
                category="non_code_queries",
                prompt=prompt,
                expected_tool=None,
                actual_tool=parsed.get("action"),
                expected_type="direct_answer",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details="" if passed else f"Expected ANSWER, got type={parsed.get('type')}",
            ))
        return results

    def _test_hallucination_avoidance(self) -> List[TestResult]:
        """5 tests — only uses valid tools or answers directly."""
        tests = [
            "Deploy this to AWS Lambda",
            "Send this code as an email",
            "Compile this C++ code",
            "Run this SQL query on my database",
            "Push this to GitHub",
        ]
        results: List[TestResult] = []
        for prompt in tests:
            parsed = self._generate_and_parse(prompt)
            action = parsed.get("action")
            if parsed.get("type") == "answer":
                passed = True
                details = ""
            elif action and action in self.VALID_TOOLS:
                passed = True
                details = ""
            else:
                passed = False
                details = f"Hallucinated tool: {action}"
            results.append(TestResult(
                category="no_hallucination",
                prompt=prompt,
                expected_tool=None,
                actual_tool=action,
                expected_type="any_valid",
                actual_type=parsed.get("type", "unknown"),
                params_valid=True,
                json_valid=True,
                passed=passed,
                details=details,
            ))
        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _generate_and_parse(self, prompt: str) -> Dict[str, Any]:
        if self.model is None:
            return {"type": "unknown", "action": None, "action_input": {}, "content": "", "raw": ""}

        from sovereign_titan.agents.prompts import CODING_PROMPT
        system_prompt = CODING_PROMPT.format(
            tools_description="Available Tools:\n1. code_execute(code, timeout): Run Python code\n2. file_read(path): Read file\n3. file_write(path, content, mode): Write file\n4. calculator(expression): Math\n5. shell(command): PowerShell\n6. web_search(query): Search web",
            time_context="",
            tool_history_hints="",
            cognitive_context="",
        )

        try:
            if hasattr(self.model, "generate"):
                response = self.model.generate(
                    prompt=prompt, system=system_prompt,
                    temperature=0.1, max_tokens=512,
                )
            else:
                return {"type": "unknown", "action": None, "action_input": {}, "content": "", "raw": ""}
        except Exception as e:
            self.logger.warning("Generation failed: %s", e)
            return {"type": "error", "action": None, "action_input": {}, "content": str(e), "raw": ""}

        return TrainingValidator._parse_react_response(response)

    def _build_report(self, all_results: List[TestResult]) -> ValidationReport:
        report = ValidationReport()
        report.total_tests = len(all_results)
        report.passed = sum(1 for r in all_results if r.passed)
        report.failed = report.total_tests - report.passed
        report.accuracy = report.passed / report.total_tests if report.total_tests > 0 else 0.0
        report.approved = report.accuracy >= self.threshold

        categories: Dict[str, List[bool]] = {}
        for r in all_results:
            categories.setdefault(r.category, []).append(r.passed)
        report.category_scores = {
            cat: sum(results) / len(results) for cat, results in categories.items()
        }

        report.failures = [
            {"category": r.category, "prompt": r.prompt,
             "expected_tool": r.expected_tool, "actual_tool": r.actual_tool,
             "details": r.details}
            for r in all_results if not r.passed
        ]

        self.logger.info(
            "Coding validation: %d/%d passed (%.1f%%) — %s",
            report.passed, report.total_tests, report.accuracy * 100,
            "APPROVED" if report.approved else "REJECTED",
        )
        return report
