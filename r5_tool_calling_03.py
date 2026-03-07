"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 03).

Nums 3040-3059 (20 examples).
Multi-step chains demonstrating OBSERVATION handling and state tracking.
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
    """Multi-turn: user + assistant/observation pairs."""
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3040: multi-step — search then fetch (web research chain)
    _mt(3040, "Find the latest Python release and tell me what's new",
        "<|im_start|>assistant\n"
        "THOUGHT: G:latest Python release | N:version+changelog | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest Python release changelog 2025", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results: 1. Python 3.13.1 Release | python.org - https://www.python.org/downloads/release/python-3131/ ...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:get changelog details | H:url=python.org/downloads/release/python-3131 | T:web_fetch S:2/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.python.org/downloads/release/python-3131/", "extract_text": true}<|im_end|>'),

    # 3041: multi-step — read file then modify
    _mt(3041, "Add a new entry to my todo.txt that says 'Review PR #47'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:append to todo.txt | N:current contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "todo.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Contents of todo.txt:\n- Fix login bug\n- Update docs\n- Deploy staging<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:append new entry | H:3 existing items | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "todo.txt", "content": "- Fix login bug\\n- Update docs\\n- Deploy staging\\n- Review PR #47\\n"}<|im_end|>'),

    # 3042: multi-step — screenshot then verify
    _mt(3042, "Take a screenshot and tell me if OBS is recording",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check if OBS is recording | N:screenshot | T:screen_capture S:1/2\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Screenshot saved to C:\\Users\\treyd\\screenshots\\capture_001.png<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze screenshot for OBS recording indicator | H:screenshot saved | T:verify_screen S:2/2\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is OBS Studio visible and currently recording? Look for a red recording indicator."}<|im_end|>'),

    # 3043: shell — list installed Python packages
    _tc(3043, "What Python packages do I have installed?",
        "THOUGHT: G:list installed pip packages | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --format=columns"}'),

    # 3044: system_control — launch with specific args
    _tc(3044, "Open PowerShell as admin",
        "THOUGHT: G:launch PowerShell elevated | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "powershell", "args": "-NoExit -Command Start-Process powershell -Verb RunAs"}'),

    # 3045: web_search — technical question
    _tc(3045, "How do I configure Nginx as a reverse proxy?",
        "THOUGHT: G:nginx reverse proxy setup | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "nginx reverse proxy configuration guide", "max_results": 5}'),

    # 3046: code_execute — parse JSON data
    _tc(3046, "Parse this JSON and extract all email addresses: {\"users\": [{\"name\": \"Alice\", \"email\": \"alice@example.com\"}, {\"name\": \"Bob\", \"email\": \"bob@test.org\"}]}",
        "THOUGHT: G:extract emails from JSON | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = {\\\"users\\\": [{\\\"name\\\": \\\"Alice\\\", \\\"email\\\": \\\"alice@example.com\\\"}, {\\\"name\\\": \\\"Bob\\\", \\\"email\\\": \\\"bob@test.org\\\"}]}\\nemails = [u[\\\"email\\\"] for u in data[\\\"users\\\"]]\\nprint(emails)"}'),

    # 3047: audio_control — mute
    _tc(3047, "Mute the system audio",
        "THOUGHT: G:mute system audio | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "mute"}'),

    # 3048: container_control — start a container
    _tc(3048, "Start the postgres Docker container",
        "THOUGHT: G:start postgres container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "postgres"}'),

    # 3049: multi-step — find process then kill it
    _mt(3049, "Something is using port 8080, find and kill it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find process on port 8080 | N:PID | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Select-Object OwningProcess, State"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: OwningProcess State\n------------- -----\n        12456 Listen<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:kill PID 12456 | H:pid=12456,port=8080 | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 12456 -Force"}<|im_end|>'),

    # 3050: file_read — check env file
    _tc(3050, "Show me the environment variables in my .env file",
        "THOUGHT: G:read .env file | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": ".env"}'),

    # 3051: calculator — tip calculation
    _tc(3051, "What's a 20% tip on a $87.50 bill?",
        "THOUGHT: G:calculate 20% tip on $87.50 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "87.50 * 0.20"}'),

    # 3052: shell — git status
    _tc(3052, "Show me the git status of my project",
        "THOUGHT: G:git status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status"}'),

    # 3053: software_control — update a package
    _tc(3053, "Update Node.js to the latest version",
        "THOUGHT: G:update Node.js via winget | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "upgrade", "package": "OpenJS.NodeJS"}'),

    # 3054: window_control — maximize a window
    _tc(3054, "Maximize the VS Code window",
        "THOUGHT: G:maximize VS Code | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Visual Studio Code"}'),

    # 3055: screen_interact — keyboard shortcut
    _tc(3055, "Press Ctrl+S to save the current document",
        "THOUGHT: G:send Ctrl+S hotkey | OK | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+s"}'),

    # 3056: web_search — product comparison
    _tc(3056, "Compare the RTX 4090 vs RX 7900 XTX for machine learning",
        "THOUGHT: G:GPU comparison for ML | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "RTX 4090 vs RX 7900 XTX machine learning performance comparison", "max_results": 5}'),

    # 3057: system_control — restart a service
    _tc(3057, "Restart the Windows Audio service",
        "THOUGHT: G:restart Windows Audio service | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "restart_service", "target": "AudioSrv"}'),

    # 3058: memory_search — recall previous interaction
    _tc(3058, "Do you remember what model we fine-tuned last week?",
        "THOUGHT: G:recall fine-tuning details | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "fine-tuned model last week training"}'),

    # 3059: code_execute — regex extraction
    _tc(3059, "Extract all phone numbers from this text: 'Call me at 555-123-4567 or 555-987-6543'",
        "THOUGHT: G:extract phone numbers via regex | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\ntext = \\\"Call me at 555-123-4567 or 555-987-6543\\\"\\nphones = re.findall(r\\\"\\\\d{3}-\\\\d{3}-\\\\d{4}\\\", text)\\nprint(phones)"}'),
]
