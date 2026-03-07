"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 12).

Nums 3220-3239 (20 examples).
Focus: UI automation, verify_screen, claude_code, complex multi-step chains.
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

    # 3220: ui_inspect — list buttons in a window
    _tc(3220, "What buttons are visible in the Settings window?",
        "THOUGHT: G:inspect Settings window buttons | OK | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Settings", "element_type": "button"}'),

    # 3221: verify_screen — check if a dialog appeared
    _tc(3221, "Did the 'Save As' dialog open?",
        "THOUGHT: G:verify Save As dialog | OK | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is a Save As dialog box visible on screen?"}'),

    # 3222: claude_code — refactor a module
    _tc(3222, "Refactor the authentication module to use JWT tokens",
        "THOUGHT: G:refactor auth to JWT | complex multi-file change | T:claude_code\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor sovereign_titan/auth module to use JWT tokens instead of session-based auth. Update login, logout, and token validation endpoints."}'),

    # 3223: multi-step — inspect UI then click
    _mt(3223, "Find the OK button in the dialog and click it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find and click OK button | N:button location | T:ui_inspect S:1/2\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "", "element_type": "button", "name_filter": "OK"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found button 'OK' at coordinates (540, 380) in window 'Confirm Save'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:click OK at (540,380) | H:button located | T:screen_interact S:2/2\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 540, "y": 380}<|im_end|>'),

    # 3224: shell — create a virtual environment
    _tc(3224, "Create a Python virtual environment called myenv",
        "THOUGHT: G:create venv myenv | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m venv myenv"}'),

    # 3225: web_search — job market research
    _tc(3225, "What are the most in-demand programming languages in 2026?",
        "THOUGHT: G:top programming languages 2026 | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "most in-demand programming languages 2026 job market", "max_results": 5}'),

    # 3226: file_read — check environment file
    _tc(3226, "Show me what's in my .env file",
        "THOUGHT: G:read .env file | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": ".env"}'),

    # 3227: multi-step — verify screen then take action
    _mt(3227, "Check if the download finished and then open the downloaded file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check download status | N:verify screen | T:verify_screen S:1/2\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is there a download complete notification or progress bar showing 100%?"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Yes, the browser shows 'report.pdf - Download complete' in the download bar at the bottom of the screen.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:open downloaded file | H:report.pdf downloaded | T:system_control S:2/2\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "C:\\\\Users\\\\treyd\\\\Downloads\\\\report.pdf"}<|im_end|>'),

    # 3228: code_execute — file hash comparison
    _tc(3228, "Calculate the SHA-256 hash of the file README.md",
        "THOUGHT: G:SHA-256 hash of README.md | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\nwith open(\\"README.md\\", \\"rb\\") as f:\\n    sha256 = hashlib.sha256(f.read()).hexdigest()\\nprint(f\\"SHA-256: {sha256}\\")"}'),

    # 3229: shell — find processes using high CPU
    _tc(3229, "What process is using the most CPU right now?",
        "THOUGHT: G:top CPU process | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"}'),

    # 3230: browser_interact — fill in a form field
    _tc(3230, "Type my email address into the login form",
        "THOUGHT: G:fill email in login form | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "type", "selector": "input[type=email], input[name=email], #email", "text": "treyd@example.com"}'),

    # 3231: ANSWER — explain environment variables
    _tc(3231, "What are environment variables used for?",
        "THOUGHT: G:explain env vars | conceptual, no tool needed\n"
        "ANSWER: **Environment variables** are key-value pairs stored at the OS level that configure how programs behave without hardcoding values. Common uses: `PATH` tells the OS where to find executables, `HOME` points to your user directory, and custom vars like `DATABASE_URL` or `API_KEY` let you configure apps differently per environment (dev, staging, production) without changing code. Access them in Python with `os.environ['KEY']` or in PowerShell with `$env:KEY`."),

    # 3232: network_monitor — bandwidth usage
    _tc(3232, "How much bandwidth am I currently using?",
        "THOUGHT: G:current bandwidth usage | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "bandwidth"}'),

    # 3233: multi-step — 3-step: git status → add → commit
    _mt(3233, "Commit all my changes with the message 'fix: resolve login timeout'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git commit all changes | N:check status first | T:shell S:1/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git status --short"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: M  src/auth/login.py\n M src/auth/session.py\n?? src/auth/timeout.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:stage all files | H:3 files modified/new | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git add src/auth/login.py src/auth/session.py src/auth/timeout.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:commit with message | H:files staged | T:shell S:3/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git commit -m \\"fix: resolve login timeout\\"" }<|im_end|>'),

    # 3234: system_control — lock the computer
    _tc(3234, "Lock my computer",
        "THOUGHT: G:lock workstation | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "lock"}'),

    # 3235: shell — pip list outdated packages
    _tc(3235, "Which of my Python packages are outdated?",
        "THOUGHT: G:list outdated pip packages | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --outdated --format=columns"}'),

    # 3236: calculator — unit conversion
    _tc(3236, "How many kilometers is 26.2 miles?",
        "THOUGHT: G:miles to km, 26.2 mi | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "26.2 * 1.60934"}'),

    # 3237: file_write — create a Dockerfile
    _tc(3237, "Create a Dockerfile for a FastAPI Python app",
        "THOUGHT: G:write FastAPI Dockerfile | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "Dockerfile", "content": "FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\nCOPY . .\\n\\nEXPOSE 8000\\n\\nCMD [\\"uvicorn\\", \\"main:app\\", \\"--host\\", \\"0.0.0.0\\", \\"--port\\", \\"8000\\"]\\n"}'),

    # 3238: dns_intel — reverse DNS lookup
    _tc(3238, "Do a reverse DNS lookup on 8.8.8.8",
        "THOUGHT: G:reverse DNS on 8.8.8.8 | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "8.8.8.8", "record_type": "PTR"}'),

    # 3239: code_execute — sort a list of dictionaries
    _tc(3239, "Sort this list by age: [{'name': 'Alice', 'age': 30}, {'name': 'Bob', 'age': 25}, {'name': 'Charlie', 'age': 35}]",
        "THOUGHT: G:sort list of dicts by age | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [{\'name\': \'Alice\', \'age\': 30}, {\'name\': \'Bob\', \'age\': 25}, {\'name\': \'Charlie\', \'age\': 35}]\\nsorted_data = sorted(data, key=lambda x: x[\'age\'])\\nfor item in sorted_data:\\n    print(f\\"{item[\'name\']}: {item[\'age\']}\\")" }'),
]
