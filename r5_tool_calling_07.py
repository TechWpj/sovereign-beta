"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 07).

Nums 3120-3139 (20 examples).
Focus: ANSWER responses (reasoning-then-answer), daily tasks, development workflows.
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

    # 3120: ANSWER — simple factual question (no tool needed)
    _tc(3120, "What does the acronym REST stand for?",
        "THOUGHT: G:define REST acronym | factual knowledge, no tool needed\n"
        "ANSWER: REST stands for **Representational State Transfer**. It's an architectural style for designing networked applications, using standard HTTP methods (GET, POST, PUT, DELETE) to interact with resources identified by URLs."),

    # 3121: ANSWER — explain a concept
    _tc(3121, "What's the difference between TCP and UDP?",
        "THOUGHT: G:TCP vs UDP comparison | factual, no tool needed\n"
        "ANSWER: **TCP** (Transmission Control Protocol) is connection-oriented — it guarantees ordered, reliable delivery via handshakes and acknowledgments. **UDP** (User Datagram Protocol) is connectionless — it sends packets without guarantees, making it faster but less reliable. TCP is used for web browsing and email; UDP is used for streaming, gaming, and DNS lookups."),

    # 3122: shell — check Windows version
    _tc(3122, "What version of Windows am I running?",
        "THOUGHT: G:Windows version info | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "[System.Environment]::OSVersion.Version; (Get-ItemProperty \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion\').DisplayVersion"}'),

    # 3123: multi-step — git diff then commit
    _mt(3123, "Show me what files I changed and then commit them with the message 'fix: resolve auth timeout'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:show changes then commit | N:diff output | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --stat"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  sovereign_titan/agents/react.py | 12 ++++++------\n sovereign_titan/api/server.py    |  3 ++-\n 2 files changed, 8 insertions(+), 7 deletions(-)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:commit the 2 changed files | H:react.py+server.py modified | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git add sovereign_titan/agents/react.py sovereign_titan/api/server.py && git commit -m \\"fix: resolve auth timeout\\""}'),

    # 3124: web_search — debugging help
    _tc(3124, "Search for how to fix 'CUDA out of memory' errors in PyTorch",
        "THOUGHT: G:fix CUDA OOM in PyTorch | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PyTorch CUDA out of memory fix solutions", "max_results": 5}'),

    # 3125: code_execute — hash a string
    _tc(3125, "Generate the SHA-256 hash of the string 'sovereign_titan'",
        "THOUGHT: G:SHA-256 hash of string | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\nh = hashlib.sha256(b\\\"sovereign_titan\\\").hexdigest()\\nprint(h)"}'),

    # 3126: file_write — create a Dockerfile
    _tc(3126, "Create a Dockerfile for a Python FastAPI app",
        "THOUGHT: G:write FastAPI Dockerfile | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "Dockerfile", "content": "FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\nCOPY . .\\n\\nEXPOSE 8000\\n\\nCMD [\\\"uvicorn\\\", \\\"main:app\\\", \\\"--host\\\", \\\"0.0.0.0\\\", \\\"--port\\\", \\\"8000\\\"]\\n"}'),

    # 3127: ANSWER — explain Python concept
    _tc(3127, "What are Python decorators?",
        "THOUGHT: G:explain Python decorators | factual, no tool needed\n"
        "ANSWER: A **decorator** in Python is a function that wraps another function to extend its behavior without modifying it. You apply it with the `@` syntax above a function definition. For example, `@staticmethod` or a custom `@timer` that logs execution time. Under the hood, `@decorator` is syntactic sugar for `func = decorator(func)`."),

    # 3128: system_control — open Slack
    _tc(3128, "Open Slack",
        "THOUGHT: G:launch Slack | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "slack"}'),

    # 3129: shell — check Docker status
    _tc(3129, "Is Docker running?",
        "THOUGHT: G:check Docker daemon status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker info --format \'{{.ServerVersion}}\' 2>&1"}'),

    # 3130: multi-step — search for package, then install it
    _mt(3130, "Find the best Python library for making charts and install it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find best Python charting library | N:recommendation | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python charting visualization library 2025", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Top results recommend matplotlib, plotly, and seaborn. Matplotlib is the most widely used for static charts. Plotly for interactive. Seaborn for statistical visualizations built on matplotlib.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:install matplotlib (most universal) | H:matplotlib recommended as most widely used | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install matplotlib"}<|im_end|>'),

    # 3131: screen_capture — capture a specific region
    _tc(3131, "Take a screenshot of just the top-left corner of my screen",
        "THOUGHT: G:capture top-left region | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": [0, 0, 960, 540]}'),

    # 3132: ANSWER — git concept
    _tc(3132, "What's the difference between git merge and git rebase?",
        "THOUGHT: G:merge vs rebase | conceptual, no tool needed\n"
        "ANSWER: **git merge** creates a merge commit that combines two branches, preserving the full history of both. **git rebase** replays your commits on top of the target branch, creating a linear history. Use merge for shared branches (preserves context), rebase for feature branches (cleaner history). Never rebase commits that have been pushed to a shared remote."),

    # 3133: shell — find a specific file
    _tc(3133, "Find all .json files in my sovereign project",
        "THOUGHT: G:find JSON files in project | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.json -File | Select-Object FullName"}'),

    # 3134: code_execute — URL encoding
    _tc(3134, "URL-encode this string: 'hello world & goodbye'",
        "THOUGHT: G:URL encode string | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from urllib.parse import quote\\nresult = quote(\\\"hello world & goodbye\\\")\\nprint(result)"}'),

    # 3135: calculator — loan payment
    _tc(3135, "What's the monthly payment on a $300,000 mortgage at 6.5% for 30 years?",
        "THOUGHT: G:mortgage payment calc | P=300000, r=6.5%/12, n=360 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "300000 * (0.065/12 * (1+0.065/12)**360) / ((1+0.065/12)**360 - 1)"}'),

    # 3136: ids_scan — full scan
    _tc(3136, "Run a full intrusion detection scan on my system",
        "THOUGHT: G:comprehensive IDS scan | OK | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "full_scan"}'),

    # 3137: shell — check Python version
    _tc(3137, "What Python version do I have?",
        "THOUGHT: G:Python version | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}'),

    # 3138: ANSWER — explain async/await
    _tc(3138, "Explain async/await in Python",
        "THOUGHT: G:explain async/await | conceptual, no tool needed\n"
        "ANSWER: `async/await` enables **cooperative multitasking** in Python. Mark a function with `async def` to make it a coroutine. Use `await` inside it to yield control while waiting for I/O (network, disk, sleep). The event loop (typically `asyncio`) schedules other coroutines during the wait. This gives you concurrency without threads — ideal for I/O-bound tasks like web servers and API calls."),

    # 3139: system_control — lock the screen
    _tc(3139, "Lock my screen",
        "THOUGHT: G:lock screen | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "lock", "target": "system"}'),
]
