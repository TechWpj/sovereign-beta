"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 38).

Nums 3740-3759 (20 examples).
Focus: git workflows, development tasks, testing, debugging.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3740: git status
    _tc(3740, "What's my git status?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git working tree status is runtime data, must query\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git status --short. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git diff --name-status. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- git status --short gives modified, staged, and untracked in one shot.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of modified/untracked files with status codes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git status --short\"}"),

    # 3741: git diff
    _tc(3741, "Show me what I changed",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file changes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git diff --stat. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git diff for full patch. (Risk: Low, verbose output)\n"
        "Selection: Option A --- --stat gives a concise summary of insertions and deletions per file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns per-file insertion/deletion counts.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git diff --stat\"}"),

    # 3742: create a git branch
    _tc(3742, "Create a new branch for the login feature",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- git checkout -b is a stable, well-known command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git checkout -b feature/login. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git branch feature/login then git switch. (Risk: Low, two commands)\n"
        "Selection: Option A --- single command creates and switches in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Git creates the branch and switches to it.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git checkout -b feature/login\"}"),

    # 3743: git commit
    _tc(3743, "Commit my changes with a good message",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- commit mechanics are stable, message quality depends on context\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git add -A && git commit -m. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git add specific files then commit. (Risk: Lower, more precise)\n"
        "Selection: Option A --- user wants all changes committed, and the commit message should describe the staged diff.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Git stages all changes and creates a commit with the specified message.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git add -A && git commit -m 'Add anti-bleed prompts for reasoning and coding modes'\"}"),

    # 3744: run tests
    _tc(3744, "Run the test suite",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- test results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pytest tests/ -x -q. (Risk: Low, Time: Medium)\n"
        "Option B: shell with python -m pytest tests/. (Risk: Low, Time: Medium)\n"
        "Selection: Option A --- -x stops on first failure, -q gives concise output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns pass/fail count and total time.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q\"}"),

    # 3745: run specific test file
    _tc(3745, "Run just the react agent tests",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- test results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pytest tests/test_react_agent.py -v. (Risk: Low, Time: Fast)\n"
        "Option B: shell with pytest -k react. (Risk: Medium, may match unintended tests)\n"
        "Selection: Option A --- directly targets the file with verbose output per test.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns individual PASSED/FAILED status for each test in the react agent suite.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/test_react_agent.py -v\"}"),

    # 3746: check code coverage
    _tc(3746, "What's our test coverage?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- coverage percentages are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pytest --cov for coverage report. (Risk: Low, Time: Medium)\n"
        "Option B: shell with coverage run then coverage report. (Risk: Low, two commands)\n"
        "Selection: Option A --- pytest-cov gives inline coverage in one command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns per-module coverage percentages and overall total.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ --cov=sovereign_titan --cov-report=term-missing -q 2>&1 | tail -20\"}"),

    # 3747: lint code
    _tc(3747, "Lint the codebase",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- lint results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with ruff check --statistics. (Risk: Low, Time: Fast)\n"
        "Option B: shell with flake8. (Risk: Low, slower, less modern)\n"
        "Selection: Option A --- ruff is fast and gives grouped statistics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of lint violations grouped by rule code.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ruff check sovereign_titan/ --statistics\"}"),

    # 3748: format code
    _tc(3748, "Format the code with black",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- black command is stable, but outcome depends on current code state\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with black --check --diff then black to format. (Risk: Low, Time: Fast)\n"
        "Option B: shell with black directly. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- preview diff first, then format, shows what changed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of reformatted files and files left unchanged.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"black sovereign_titan/ --check --diff | head -5; black sovereign_titan/\"}"),

    # 3749: create a virtual environment
    _tc(3749, "Create a virtual environment for this project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- python -m venv is a stable stdlib command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python -m venv .venv. (Risk: Low, Time: Fast)\n"
        "Option B: shell with virtualenv .venv. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- stdlib venv has zero dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates .venv directory with isolated Python environment.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -m venv .venv && echo 'Created .venv'\"}"),

    # 3750: install dependencies
    _tc(3750, "Install the project dependencies",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- pip install is stable, but outcome depends on requirements.txt contents\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip install -r requirements.txt. (Risk: Low, Time: Medium)\n"
        "Option B: shell with pip install -e . for editable install. (Risk: Medium, needs setup.py)\n"
        "Selection: Option A --- requirements.txt is the standard dependency file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pip installs all packages listed in requirements.txt.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install -r requirements.txt -q\"}"),

    # 3751: check for outdated packages
    _tc(3751, "Are any of my Python packages outdated?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- package versions are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip list --outdated. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with pkg_resources. (Risk: Medium, less reliable)\n"
        "Selection: Option A --- pip list --outdated checks PyPI for latest versions directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of packages with current and latest versions.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip list --outdated --format=columns 2>NUL | head -10\"}"),

    # 3752: debug a Python error
    _tc(3752, "I'm getting an ImportError for 'sovereign_titan.tools.new_tool', help me debug it",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- ImportError typically means missing file, but need to verify\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to attempt the import and check if file exists. (Risk: Low, Time: Fast)\n"
        "Option B: shell with find/grep for the module. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- reproducing the error and checking the filesystem in one command confirms the root cause.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Import will fail and ls will show the file does not exist.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c 'import sovereign_titan.tools.new_tool' 2>&1; ls sovereign_titan/tools/new_tool.py 2>&1\"}"),

    # 3753: profile code performance
    _tc(3753, "Profile the model inference to find bottlenecks",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- profiling results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with cProfile for function-level timing. (Risk: Low, Time: Medium)\n"
        "Option B: shell with py-spy for sampling profiler. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- cProfile is stdlib and gives cumulative/per-call timing per function.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns sorted function timing table with generate() dominating.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import cProfile, pstats, io\\nfrom sovereign_titan.cognitive.model_nexus import LlamaCppBackend\\n\\ndef run_inference():\\n    backend = LlamaCppBackend()\\n    for _ in range(5):\\n        backend.generate('Test prompt', max_tokens=50)\\n\\npr = cProfile.Profile()\\npr.enable()\\nrun_inference()\\npr.disable()\\ns = io.StringIO()\\nps = pstats.Stats(pr, stream=s).sort_stats('cumulative')\\nps.print_stats(10)\\ns.getvalue()\"}"),

    # 3754: find files in project
    _tc(3754, "Find all Python files that import asyncio",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with grep -rl for recursive search. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.walk + open. (Risk: Low, slower)\n"
        "Selection: Option A --- grep is purpose-built for text search across files.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of .py files containing 'import asyncio'.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rl 'import asyncio' sovereign_titan/ --include='*.py'\"}"),

    # 3755: check Python version
    _tc(3755, "What Python version am I running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed version is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python --version. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with sys.version. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- also checks pip version for completeness.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Python version string and pip version.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python --version && pip --version\"}"),

    # 3756: git log
    _tc(3756, "Show me the last 5 commits",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- commit history is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git log --oneline -5. (Risk: Low, Time: Instant)\n"
        "Option B: shell with git log -5 for full details. (Risk: Low, verbose)\n"
        "Selection: Option A --- --oneline gives concise hash + message per commit.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 lines of short hash + commit message.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git log --oneline -5\"}"),

    # 3757: multi-step: debug + fix + test
    _mt(3757, "The calculator tool is returning wrong results for division, fix it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- bug report suggests a real defect, need to reproduce\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Reproduce the bug by running 10/3 through the calculator tool. (Risk: Low, Time: Fast)\n"
        "Option B: Read the calculator source code first. (Risk: Low, Time: Medium)\n"
        "Selection: Option A --- reproducing first confirms the bug exists before investigating code.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 10/3 returns 3 (integer) instead of 3.333 (float).\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"from sovereign_titan.tools.calculator import CalculatorTool; t = CalculatorTool(); print(t.run({'expression': '10/3'}))\\\"\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: {'result': 3, 'type': 'int'}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- integer truncation confirmed, likely int() wrapper in eval\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: grep for int( in calculator.py to find the wrapping. (Risk: Low, Time: Fast)\n"
        "Option B: Read the entire calculator source. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- targeted grep is faster.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: grep finds a line wrapping eval result in int().\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -n 'eval\\\\|int(' sovereign_titan/tools/calculator.py\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: 42:        result = int(eval(expression, {\"__builtins__\": {}}, safe_dict))<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- root cause confirmed: int() wrapper truncates float division\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: sed to remove int() wrapper, then verify fix. (Risk: Low, Time: Fast)\n"
        "Option B: Open in editor and manually fix. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- sed + verify in one command confirms the fix immediately.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: After removing int(), 10/3 returns 3.333.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"sed -i 's/result = int(eval/result = eval/' sovereign_titan/tools/calculator.py && python -c \\\"from sovereign_titan.tools.calculator import CalculatorTool; t = CalculatorTool(); print(t.run({'expression': '10/3'}))\\\"\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: {'result': 3.3333333333333335, 'type': 'float'}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **Fixed!** Line 42 in `calculator.py` was wrapping the result in `int()`, truncating float division. Removed the `int()` wrapper --- `10/3` now correctly returns `3.333`.\n"
        "<|im_end|>"),

    # 3758: generate requirements.txt
    _tc(3758, "Generate a requirements.txt from my current environment",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- pip freeze output depends on installed packages\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip freeze > requirements.txt. (Risk: Low, Time: Fast)\n"
        "Option B: shell with pipreqs for import-based detection. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- pip freeze captures the exact pinned environment.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Writes requirements.txt with all installed packages and their versions.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip freeze > requirements.txt && wc -l requirements.txt\"}"),

    # 3759: check for type errors
    _tc(3759, "Run mypy type checking on the project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- type checking results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with mypy on the package. (Risk: Low, Time: Medium)\n"
        "Option B: shell with pyright. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- mypy is the standard Python type checker.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns type errors with file, line, and error description.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mypy sovereign_titan/ --ignore-missing-imports --no-error-summary 2>&1 | tail -10\"}"),
]
