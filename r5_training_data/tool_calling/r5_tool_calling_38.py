"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 38).

Nums 3740-3759 (20 examples).
Focus: git workflows, development tasks, testing, debugging.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3740: git status
    _tc(3740, "What's my git status?",
        "THOUGHT: G:git status | H:git repo | N:working tree status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git status --short\"}\n"
        "OBSERVATION:  M sovereign_titan/agents/react.py\n M sovereign_titan/agents/prompts.py\n?? tests/test_new_feature.py\n"
        "ANSWER: Git status:\n\n| File | Status |\n|------|--------|\n| `agents/react.py` | Modified |\n| `agents/prompts.py` | Modified |\n| `tests/test_new_feature.py` | Untracked (new) |\n\n2 modified, 1 new file."),

    # 3741: git diff
    _tc(3741, "Show me what I changed",
        "THOUGHT: G:show git diff | H:git repo | N:changes | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git diff --stat\"}\n"
        "OBSERVATION:  sovereign_titan/agents/react.py   | 12 ++++++------\n sovereign_titan/agents/prompts.py | 28 ++++++++++++++++++++++++++++\n 2 files changed, 34 insertions(+), 6 deletions(+)\n"
        "ANSWER: Changes:\n\n| File | Insertions | Deletions |\n|------|-----------|----------|\n| react.py | +6 | -6 |\n| prompts.py | +28 | 0 |\n\nTotal: 34 insertions, 6 deletions."),

    # 3742: create a git branch
    _tc(3742, "Create a new branch for the login feature",
        "THOUGHT: G:create git branch | H:git repo | N:new branch | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git checkout -b feature/login\"}\n"
        "OBSERVATION: Switched to a new branch 'feature/login'\n"
        "ANSWER: Created and switched to branch **feature/login**."),

    # 3743: git commit
    _tc(3743, "Commit my changes with a good message",
        "THOUGHT: G:commit changes | H:modified files | N:stage and commit | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git add -A && git commit -m 'Add anti-bleed prompts for reasoning and coding modes'\"}\n"
        "OBSERVATION: [feature/login abc1234] Add anti-bleed prompts for reasoning and coding modes\n 2 files changed, 34 insertions(+), 6 deletions(-)\n create mode 100644 tests/test_new_feature.py\n"
        "ANSWER: Committed: **\"Add anti-bleed prompts for reasoning and coding modes\"** (2 files changed, +34/-6)."),

    # 3744: run tests
    _tc(3744, "Run the test suite",
        "THOUGHT: G:run tests | H:pytest project | N:test execution | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q\"}\n"
        "OBSERVATION: 847 passed, 1 skipped in 45.2s\n"
        "ANSWER: **847 tests passed** (1 skipped) in 45.2 seconds. All green."),

    # 3745: run specific test file
    _tc(3745, "Run just the react agent tests",
        "THOUGHT: G:run react agent tests | H:test file | N:specific test | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/test_react_agent.py -v\"}\n"
        "OBSERVATION: tests/test_react_agent.py::test_single_step_tool_call PASSED\ntests/test_react_agent.py::test_multi_step_workflow PASSED\ntests/test_react_agent.py::test_direct_answer PASSED\ntests/test_react_agent.py::test_error_recovery PASSED\ntests/test_react_agent.py::test_max_iterations PASSED\n\n5 passed in 3.1s\n"
        "ANSWER: All **5 react agent tests passed** (3.1s)."),

    # 3746: check code coverage
    _tc(3746, "What's our test coverage?",
        "THOUGHT: G:check test coverage | H:pytest project | N:coverage report | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ --cov=sovereign_titan --cov-report=term-missing -q 2>&1 | tail -20\"}\n"
        "OBSERVATION: Name                                    Stmts   Miss  Cover\n------------------------------------------------------\nsovereign_titan/agents/react.py          1245    312    75%\nsovereign_titan/agents/prompts.py         180      5    97%\nsovereign_titan/tools/registry.py         120     18    85%\nsovereign_titan/cognitive/model_nexus.py  340     89    74%\n------------------------------------------------------\nTOTAL                                    4200    980    77%\n"
        "ANSWER: Test coverage: **77%** overall\n\n| Module | Coverage |\n|--------|----------|\n| prompts.py | 97% |\n| tools/registry.py | 85% |\n| agents/react.py | 75% |\n| cognitive/model_nexus.py | 74% |\n\nPrompts has great coverage. react.py and model_nexus could use more tests."),

    # 3747: lint code
    _tc(3747, "Lint the codebase",
        "THOUGHT: G:run linter | H:Python project | N:code lint | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ruff check sovereign_titan/ --statistics\"}\n"
        "OBSERVATION: 3 E501 Line too long\n1 F401 Unused import\n1 W291 Trailing whitespace\n\n5 errors found\n"
        "ANSWER: Ruff found **5 issues**:\n\n| Rule | Count | Description |\n|------|-------|-------------|\n| E501 | 3 | Line too long |\n| F401 | 1 | Unused import |\n| W291 | 1 | Trailing whitespace |\n\nFix automatically with `ruff check --fix sovereign_titan/`."),

    # 3748: format code
    _tc(3748, "Format the code with black",
        "THOUGHT: G:format code | H:Python project | N:black formatter | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"black sovereign_titan/ --check --diff | head -5; black sovereign_titan/\"}\n"
        "OBSERVATION: reformatted sovereign_titan/agents/react.py\nreformatted sovereign_titan/tools/system_control.py\n\nAll done! ✨ 🍰 ✨\n2 files reformatted, 45 files left unchanged.\n"
        "ANSWER: Black formatted **2 files** (react.py, system_control.py). 45 files were already formatted."),

    # 3749: create a virtual environment
    _tc(3749, "Create a virtual environment for this project",
        "THOUGHT: G:create venv | H:Python project | N:virtual environment | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -m venv .venv && echo 'Created .venv'\"}\n"
        "OBSERVATION: Created .venv\n"
        "ANSWER: Virtual environment created at `.venv`. Activate with:\n```\n.venv\\Scripts\\activate\n```"),

    # 3750: install dependencies
    _tc(3750, "Install the project dependencies",
        "THOUGHT: G:install dependencies | H:requirements file | N:pip install | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install -r requirements.txt -q\"}\n"
        "OBSERVATION: Successfully installed 34 packages\n"
        "ANSWER: Installed **34 packages** from requirements.txt."),

    # 3751: check for outdated packages
    _tc(3751, "Are any of my Python packages outdated?",
        "THOUGHT: G:check outdated packages | H:pip | N:outdated list | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip list --outdated --format=columns 2>NUL | head -10\"}\n"
        "OBSERVATION: Package          Version  Latest   Type\n---------------- -------- -------- -----\nrequests         2.31.0   2.32.3   wheel\nfastapi          0.109.0  0.110.0  wheel\npydantic         2.6.0    2.7.1    wheel\nnumpy            1.26.3   1.26.4   wheel\n"
        "ANSWER: **4 outdated packages:**\n\n| Package | Current | Latest |\n|---------|---------|--------|\n| requests | 2.31.0 | 2.32.3 |\n| fastapi | 0.109.0 | 0.110.0 |\n| pydantic | 2.6.0 | 2.7.1 |\n| numpy | 1.26.3 | 1.26.4 |\n\nUpdate all with `pip install -U requests fastapi pydantic numpy`."),

    # 3752: debug a Python error
    _tc(3752, "I'm getting an ImportError for 'sovereign_titan.tools.new_tool', help me debug it",
        "THOUGHT: G:debug ImportError | H:error message | N:check module exists | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c 'import sovereign_titan.tools.new_tool' 2>&1; ls sovereign_titan/tools/new_tool.py 2>&1\"}\n"
        "OBSERVATION: Traceback (most recent call last):\n  File \"<string>\", line 1, in <module>\nModuleNotFoundError: No module named 'sovereign_titan.tools.new_tool'\nls: cannot access 'sovereign_titan/tools/new_tool.py': No such file or directory\n"
        "ANSWER: The file `sovereign_titan/tools/new_tool.py` **doesn't exist**. The module was never created. You need to either:\n\n1. Create the file: `sovereign_titan/tools/new_tool.py`\n2. Or update the import to point to the correct module name\n\nCheck what tools exist with `ls sovereign_titan/tools/`."),

    # 3753: profile code performance
    _tc(3753, "Profile the model inference to find bottlenecks",
        "THOUGHT: G:profile inference performance | H:Python code | N:cProfile | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import cProfile, pstats, io\\nfrom sovereign_titan.cognitive.model_nexus import LlamaCppBackend\\n\\ndef run_inference():\\n    backend = LlamaCppBackend()\\n    for _ in range(5):\\n        backend.generate('Test prompt', max_tokens=50)\\n\\npr = cProfile.Profile()\\npr.enable()\\nrun_inference()\\npr.disable()\\ns = io.StringIO()\\nps = pstats.Stats(pr, stream=s).sort_stats('cumulative')\\nps.print_stats(10)\\ns.getvalue()\"}\n"
        "OBSERVATION:    ncalls  tottime  percall  cumtime  percall filename:lineno(function)\n         5    2.450    0.490    2.450    0.490 model_nexus.py:180(generate)\n         5    0.120    0.024    0.120    0.024 model_nexus.py:145(_prepare_prompt)\n        25    0.080    0.003    0.080    0.003 grammar.py:45(build)\n         5    0.015    0.003    0.015    0.003 model_nexus.py:210(_parse_output)\n         1    0.001    0.001    2.666    2.666 <string>:4(run_inference)\n"
        "ANSWER: Profiling results (5 inferences):\n\n| Function | Time | % Total |\n|----------|------|---------|\n| generate() | 2.45s | 92% |\n| _prepare_prompt() | 0.12s | 4.5% |\n| grammar.build() | 0.08s | 3% |\n| _parse_output() | 0.015s | 0.5% |\n\nThe bottleneck is model generation itself (92%) — that's expected. The grammar building (3%) could be cached if it's being rebuilt each call."),

    # 3754: find files in project
    _tc(3754, "Find all Python files that import asyncio",
        "THOUGHT: G:find files importing asyncio | H:project | N:grep search | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rl 'import asyncio' sovereign_titan/ --include='*.py'\"}\n"
        "OBSERVATION: sovereign_titan/agents/react.py\nsovereign_titan/agents/dag_executor.py\nsovereign_titan/api/server.py\nsovereign_titan/api/websocket.py\nsovereign_titan/tools/network_monitor.py\n"
        "ANSWER: **5 files** import asyncio:\n\n1. `agents/react.py`\n2. `agents/dag_executor.py`\n3. `api/server.py`\n4. `api/websocket.py`\n5. `tools/network_monitor.py`"),

    # 3755: check Python version
    _tc(3755, "What Python version am I running?",
        "THOUGHT: G:Python version | H:none | N:version check | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python --version && pip --version\"}\n"
        "OBSERVATION: Python 3.10.10\npip 24.0 from C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python310\\Lib\\site-packages\\pip (python 3.10)\n"
        "ANSWER: **Python 3.10.10** with pip 24.0."),

    # 3756: git log
    _tc(3756, "Show me the last 5 commits",
        "THOUGHT: G:recent git commits | H:git repo | N:log | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git log --oneline -5\"}\n"
        "OBSERVATION: abc1234 Add anti-bleed prompts for reasoning and coding modes\ndef5678 Add AppDiscovery test suite (46 tests)\nghi9012 Fix UWP app scanning and shell URI launching\njkl3456 Add execution path for search-and-open workflow\nmno7890 Implement DAG executor for parallel task execution\n"
        "ANSWER: Last 5 commits:\n\n| Hash | Message |\n|------|---------|\n| abc1234 | Add anti-bleed prompts for reasoning and coding |\n| def5678 | Add AppDiscovery test suite (46 tests) |\n| ghi9012 | Fix UWP app scanning and shell URI launching |\n| jkl3456 | Add execution path for search-and-open workflow |\n| mno7890 | Implement DAG executor for parallel task execution |"),

    # 3757: multi-step: debug + fix + test
    _mt(3757, "The calculator tool is returning wrong results for division, fix it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:debug calculator division bug | H:bug report | N:investigate | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"from sovereign_titan.tools.calculator import CalculatorTool; t = CalculatorTool(); print(t.run({'expression': '10/3'}))\\\"\"}\n"
        "OBSERVATION: {'result': 3, 'type': 'int'}\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: integer division — 10/3 gives 3 instead of 3.333 | S:2/3 fix the eval to use float division\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -n 'eval\\|int(' sovereign_titan/tools/calculator.py\"}\n"
        "OBSERVATION: 42:        result = int(eval(expression, {\"__builtins__\": {}}, safe_dict))\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: line 42 wraps result in int() — should preserve float | S:3/3 fix and verify\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"sed -i 's/result = int(eval/result = eval/' sovereign_titan/tools/calculator.py && python -c \\\"from sovereign_titan.tools.calculator import CalculatorTool; t = CalculatorTool(); print(t.run({'expression': '10/3'}))\\\"\"}\n"
        "OBSERVATION: {'result': 3.3333333333333335, 'type': 'float'}\n"
        "ANSWER: **Fixed!** Line 42 in `calculator.py` was wrapping the result in `int()`, truncating float division. Removed the `int()` wrapper — `10/3` now correctly returns `3.333`.\n"
        "<|im_end|>"),

    # 3758: generate requirements.txt
    _tc(3758, "Generate a requirements.txt from my current environment",
        "THOUGHT: G:generate requirements.txt | H:pip environment | N:freeze | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip freeze > requirements.txt && wc -l requirements.txt\"}\n"
        "OBSERVATION: 67 requirements.txt\n"
        "ANSWER: Generated `requirements.txt` with **67 packages** from your current environment."),

    # 3759: check for type errors
    _tc(3759, "Run mypy type checking on the project",
        "THOUGHT: G:run type checker | H:Python project | N:mypy | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mypy sovereign_titan/ --ignore-missing-imports --no-error-summary 2>&1 | tail -10\"}\n"
        "OBSERVATION: sovereign_titan/agents/react.py:342: error: Argument 1 to \"append\" has incompatible type \"str | None\"; expected \"str\"  [arg-type]\nsovereign_titan/tools/system_control.py:89: error: Item \"None\" of \"str | None\" has no attribute \"lower\"  [union-attr]\nFound 2 errors in 2 files\n"
        "ANSWER: Mypy found **2 type errors**:\n\n| File | Line | Issue |\n|------|------|-------|\n| react.py | 342 | Appending `str | None` where `str` expected |\n| system_control.py | 89 | Calling `.lower()` on potentially `None` value |\n\nBoth are null-safety issues — add `if` checks or use `assert`."),
]
