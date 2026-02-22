"""Validation framework for fine-tuned tool-calling models.

Tests the fine-tuned model on tool selection accuracy, parameter format,
program launching, direct answers, and hallucination avoidance before
allowing deployment.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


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
        """15 tests — one per tool. Given a prompt, does the model pick the right tool?"""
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
    # Inference + parsing helpers
    # ------------------------------------------------------------------

    def _generate_and_parse(self, prompt: str) -> Dict[str, Any]:
        """Generate a model response for the prompt and parse the ReAct output."""
        if self.model is None:
            # Dry-run / no model loaded — return empty parse
            return {"type": "unknown", "action": None, "action_input": {}, "content": ""}

        from sovereign_titan.finetuning.data_generator import ToolTrainingDataGenerator
        system_prompt = ToolTrainingDataGenerator._default_tools_description()
        system_prompt = (
            "You are Sovereign Titan, an autonomous AI operating system.\n\n"
            + system_prompt
            + "\n\nResponse format — pick ONE:\n\n"
            "Option A (use a tool):\n"
            "THOUGHT: [reasoning]\n"
            "ACTION: [tool_name]\n"
            "ACTION_INPUT: {\"param1\": \"value1\"}\n\n"
            "Option B (answer directly):\n"
            "THOUGHT: [reasoning]\n"
            "ANSWER: [your response]\n"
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
