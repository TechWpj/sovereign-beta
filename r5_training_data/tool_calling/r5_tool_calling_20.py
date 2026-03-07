"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 20).

Nums 3380-3399 (20 examples).
Focus: natural conversational requests, multi-modal tasks, automation workflows.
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

    # 3380: shell — disk speed benchmark
    _tc(3380, "How fast is my SSD?",
        "THOUGHT: G:SSD benchmark | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "winsat disk -drive c -ran -read -count 5 2>$null | Select-String \'Disk Random\'"}'),

    # 3381: code_execute — matrix multiplication
    _tc(3381, "Multiply these matrices: [[1,2],[3,4]] and [[5,6],[7,8]]",
        "THOUGHT: G:matrix multiplication | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy as np\\nA = np.array([[1,2],[3,4]])\\nB = np.array([[5,6],[7,8]])\\nresult = A @ B\\nprint(f\'A =\\\\n{A}\')\\nprint(f\'\\\\nB =\\\\n{B}\')\\nprint(f\'\\\\nA × B =\\\\n{result}\')"}'),

    # 3382: web_search — current events
    _tc(3382, "What's the latest news about AI regulation?",
        "THOUGHT: G:AI regulation news | need current data | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "AI regulation news latest 2026"}'),

    # 3383: ANSWER — explain Docker vs virtual machines
    _tc(3383, "What's the difference between Docker and a VM?",
        "THOUGHT: G:Docker vs VM comparison | conceptual, no tool needed\n"
        "ANSWER: **Docker containers** and **VMs** both isolate workloads, but at different levels:\n\n"
        "| Aspect | Docker Container | Virtual Machine |\n"
        "|--------|-----------------|----------------|\n"
        "| Isolation | Process-level (shared kernel) | Hardware-level (own kernel) |\n"
        "| Startup | Milliseconds | Minutes |\n"
        "| Size | MBs (just app + deps) | GBs (full OS) |\n"
        "| Overhead | ~1-5% CPU | ~10-20% CPU |\n"
        "| Security | Weaker (shared kernel) | Stronger (hypervisor boundary) |\n"
        "| Portability | Runs anywhere Docker is installed | Needs compatible hypervisor |\n\n"
        "**Use containers** for: microservices, CI/CD, dev environments, stateless apps.\n"
        "**Use VMs** for: running different OS (Linux on Windows), strong security isolation, legacy applications that need a full OS.\n\n"
        "In practice, many teams use both — VMs for infrastructure isolation, containers for application deployment within those VMs."),

    # 3384: multi-step — search, fetch, and summarize
    _mt(3384, "Find and summarize the Python 3.12 release highlights",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python 3.12 release highlights | N:find official source | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python 3.12 release highlights new features official"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. 'What's New In Python 3.12 — Python documentation' - https://docs.python.org/3/whatsnew/3.12.html\n2. 'Python 3.12: Cool New Features - Real Python'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found official docs | fetch and summarize | T:web_fetch S:2/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://docs.python.org/3/whatsnew/3.12.html"}<|im_end|>'),

    # 3385: shell — check GPU utilization
    _tc(3385, "How much VRAM am I using right now?",
        "THOUGHT: G:GPU VRAM usage | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showmeminfo vram"}'),

    # 3386: file_write — create a Makefile
    _tc(3386, "Create a Makefile for my Python project",
        "THOUGHT: G:create Python project Makefile | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\Makefile", "content": ".PHONY: install test lint format clean run\\n\\ninstall:\\n\\tpip install -e .[dev]\\n\\ntest:\\n\\tpytest tests/ -x -v\\n\\nlint:\\n\\truff check sovereign_titan/\\n\\nformat:\\n\\truff format sovereign_titan/ tests/\\n\\nclean:\\n\\tfind . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true\\n\\tfind . -type f -name \'*.pyc\' -delete 2>/dev/null || true\\n\\nrun:\\n\\tpython -m sovereign_titan --api\\n"}'),

    # 3387: calculator — tip calculation
    _tc(3387, "Bill is $86.50, split 4 ways with 20% tip",
        "THOUGHT: G:bill split with tip | bill=86.50, tip=20%, split=4 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(86.50 * 1.20) / 4"}'),

    # 3388: system_control — open a specific folder
    _tc(3388, "Open my Downloads folder",
        "THOUGHT: G:open Downloads folder | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer C:\\\\Users\\\\treyd\\\\Downloads"}'),

    # 3389: code_execute — date arithmetic
    _tc(3389, "How many days until Christmas?",
        "THOUGHT: G:days until Christmas | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date.today()\\nchristmas = date(today.year, 12, 25)\\nif today > christmas:\\n    christmas = date(today.year + 1, 12, 25)\\ndelta = (christmas - today).days\\nprint(f\\\"{delta} days until Christmas ({christmas.strftime(\'%A, %B %d, %Y\')})\\\")"}'),

    # 3390: shell — check firewall rules
    _tc(3390, "What firewall rules do I have for Python?",
        "THOUGHT: G:firewall rules for Python | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule | Where-Object { $_.DisplayName -like \'*Python*\' -or $_.DisplayName -like \'*python*\' } | Select-Object DisplayName, Direction, Action, Enabled | Format-Table -AutoSize"}'),

    # 3391: multi-step — create and run a test
    _mt(3391, "Write a quick unit test for a function that checks if a string is a palindrome",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write palindrome checker + test | N:function and test | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def is_palindrome(s):\\n    cleaned = \\\"\\\".join(c.lower() for c in s if c.isalnum())\\n    return cleaned == cleaned[::-1]\\n\\n# Unit tests\\nassert is_palindrome(\\\"racecar\\\") == True\\nassert is_palindrome(\\\"hello\\\") == False\\nassert is_palindrome(\\\"A man, a plan, a canal: Panama\\\") == True\\nassert is_palindrome(\\\"\\\") == True\\nassert is_palindrome(\\\"a\\\") == True\\nassert is_palindrome(\\\"ab\\\") == False\\nprint(\\\"All 6 tests passed!\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: All 6 tests passed!<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all tests passed | H:function handles edge cases (punctuation, spaces, empty string)\n"
        "ANSWER: Palindrome checker with 6 tests — all passing:\n\n```python\ndef is_palindrome(s):\n    cleaned = \"\".join(c.lower() for c in s if c.isalnum())\n    return cleaned == cleaned[::-1]\n```\n\nHandles: mixed case, punctuation, spaces, empty strings, single characters.<|im_end|>"),

    # 3392: web_fetch — check API status
    _tc(3392, "Is GitHub's API working right now?",
        "THOUGHT: G:check GitHub API status | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.githubstatus.com/api/v2/status.json"}'),

    # 3393: shell — count lines of code
    _tc(3393, "How many lines of Python code are in my project?",
        "THOUGHT: G:count Python lines | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\sovereign_titan -Recurse -Filter *.py | ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } | Measure-Object -Sum | Select-Object @{N=\'TotalPythonLines\';E={$_.Sum}}, @{N=\'FileCount\';E={$_.Count}}"}'),

    # 3394: ANSWER — explain what REST is
    _tc(3394, "What does REST mean in APIs?",
        "THOUGHT: G:explain REST | conceptual, no tool needed\n"
        "ANSWER: **REST** (Representational State Transfer) is an architectural style for designing web APIs. It's not a protocol — it's a set of constraints:\n\n"
        "1. **Client-server**: Client and server are separate; client doesn't need to know implementation details\n"
        "2. **Stateless**: Each request contains all information needed; server doesn't store session state\n"
        "3. **Uniform interface**: Resources identified by URLs, manipulated through standard HTTP methods\n"
        "4. **Resource-based**: Everything is a resource with a URL (`/users/123`, `/orders/456`)\n\n"
        "**HTTP methods map to operations**:\n"
        "- `GET /users` — list all users\n"
        "- `GET /users/123` — get user 123\n"
        "- `POST /users` — create a new user\n"
        "- `PUT /users/123` — replace user 123\n"
        "- `PATCH /users/123` — partially update user 123\n"
        "- `DELETE /users/123` — delete user 123\n\n"
        "**Status codes**: 200 (OK), 201 (Created), 404 (Not Found), 500 (Server Error)\n\n"
        "REST APIs typically use JSON for request/response bodies. The alternative is **GraphQL**, which uses a single endpoint with query language instead of multiple URLs."),

    # 3395: shell — check for running Jupyter notebooks
    _tc(3395, "Are any Jupyter notebooks running?",
        "THOUGHT: G:check for Jupyter servers | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "jupyter notebook list 2>$null; jupyter lab list 2>$null; if (-not $?) { Get-Process -Name \'jupyter*\' -ErrorAction SilentlyContinue | Select-Object ProcessName, Id }"}'),

    # 3396: code_execute — text analysis
    _tc(3396, "Analyze the sentiment of this text: 'The product is amazing but the customer service was terrible'",
        "THOUGHT: G:sentiment analysis | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from textblob import TextBlob\\ntext = \'The product is amazing but the customer service was terrible\'\\nblob = TextBlob(text)\\nprint(f\'Text: {text}\')\\nprint(f\'Polarity: {blob.sentiment.polarity:.2f} (-1=negative, +1=positive)\')\\nprint(f\'Subjectivity: {blob.sentiment.subjectivity:.2f} (0=objective, 1=subjective)\')\\nfor sentence in blob.sentences:\\n    print(f\'  \\\"{sentence}\\\" → polarity={sentence.sentiment.polarity:.2f}\')"}'),

    # 3397: shell — environment variable management
    _tc(3397, "What's my PATH environment variable?",
        "THOUGHT: G:show PATH | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH -split \';\' | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne \'\' }"}'),

    # 3398: multi-step — backup and modify a config
    _mt(3398, "Update the model_threads setting to 12 in the config",
        "<|im_start|>assistant\n"
        "THOUGHT: G:update config setting | N:read current config first | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.env"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: # Model Configuration\nMODEL_PATH=./finetuned_models\nMODEL_THREADS=8\nMODEL_GPU_LAYERS=-1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found THREADS=8, changing to 12 | backup then update | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Copy-Item .env .env.bak && (Get-Content .env) -replace \'MODEL_THREADS=8\', \'MODEL_THREADS=12\' | Set-Content .env && echo \'Updated MODEL_THREADS from 8 to 12 (backup saved as .env.bak)\'"}<|im_end|>'),

    # 3399: screen_capture — take screenshot for documentation
    _tc(3399, "Take a screenshot for my documentation",
        "THOUGHT: G:capture screenshot | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"action": "screenshot", "save_path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\docs\\\\screenshot.png"}'),
]
