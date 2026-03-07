"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 02).

Nums 3020-3039 (20 examples).
Multi-step chains and advanced single-step tool usage.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


EXAMPLES: List[Dict] = [

    # 3020: shell — find running python processes
    _tc(3020, "Are there any Python processes running?",
        "THOUGHT: G:find python processes | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python* -ErrorAction SilentlyContinue | Select-Object Id, ProcessName, CPU, WorkingSet"}'),

    # 3021: web_fetch — grab a specific page
    _tc(3021, "Get me the content from https://httpbin.org/get",
        "THOUGHT: G:fetch httpbin GET endpoint | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://httpbin.org/get", "extract_text": true}'),

    # 3022: system_control — kill a process
    _tc(3022, "Kill Notepad",
        "THOUGHT: G:terminate Notepad | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "notepad"}'),

    # 3023: file_delete — remove a temp file
    _tc(3023, "Delete the file temp_output.txt from my Desktop",
        "THOUGHT: G:delete temp_output.txt | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\temp_output.txt"}'),

    # 3024: ui_inspect — check UI elements
    _tc(3024, "What buttons are visible in the Settings window?",
        "THOUGHT: G:inspect Settings window UI tree | OK | T:ui_inspect\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Settings"}'),

    # 3025: verify_screen — check what's on screen
    _tc(3025, "Is there an error dialog on my screen right now?",
        "THOUGHT: G:check screen for error dialogs | OK | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is there an error dialog or warning popup visible on the screen?"}'),

    # 3026: academic_search — find papers
    _tc(3026, "Find recent papers on reinforcement learning from human feedback",
        "THOUGHT: G:search RLHF papers | OK | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "reinforcement learning from human feedback", "source": "arxiv"}'),

    # 3027: encrypted_traffic — analyze TLS
    _tc(3027, "Check the TLS certificate for google.com",
        "THOUGHT: G:TLS cert analysis for google.com | OK | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "google.com", "action": "certificate"}'),

    # 3028: ids_scan — run intrusion detection
    _tc(3028, "Run a quick intrusion detection scan",
        "THOUGHT: G:IDS quick scan | OK | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "quick_scan"}'),

    # 3029: external_ai — call another model
    _tc(3029, "Ask GPT-4 to write a haiku about programming",
        "THOUGHT: G:delegate haiku to external AI | OK | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "openai", "prompt": "Write a haiku about programming. Output only the haiku, nothing else."}'),

    # 3030: claude_code — delegate refactoring
    _tc(3030, "Refactor the logging module to use structured JSON output",
        "THOUGHT: G:refactor logging to JSON | complex multi-file | T:claude_code\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor sovereign_titan/logging to use structured JSON output with timestamps and log levels"}'),

    # 3031: user_credentials — get profile info
    _tc(3031, "What's my GitHub username?",
        "THOUGHT: G:retrieve GitHub username | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "github", "field": "username"}'),

    # 3032: browser_interact — navigate to URL
    _tc(3032, "Open YouTube in the browser",
        "THOUGHT: G:navigate browser to YouTube | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://www.youtube.com"}'),

    # 3033: shell — check system uptime
    _tc(3033, "How long has my PC been running?",
        "THOUGHT: G:system uptime | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3034: screen_interact — type text
    _tc(3034, "Type 'Hello from Sovereign Titan' into the active window",
        "THOUGHT: G:type text into active window | OK | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "type", "text": "Hello from Sovereign Titan"}'),

    # 3035: system_map — list peripherals
    _tc(3035, "What peripherals are connected to my PC?",
        "THOUGHT: G:list connected peripherals | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "peripherals"}'),

    # 3036: web_search — recipe lookup
    _tc(3036, "Find me a good chicken tikka masala recipe",
        "THOUGHT: G:find chicken tikka masala recipe | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best chicken tikka masala recipe", "max_results": 5}'),

    # 3037: code_execute — sort a list of numbers
    _tc(3037, "Sort these numbers: 42, 17, 93, 5, 61, 28, 84",
        "THOUGHT: G:sort number list | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "nums = [42, 17, 93, 5, 61, 28, 84]\\nprint(sorted(nums))"}'),

    # 3038: file_write — create .gitignore
    _tc(3038, "Create a .gitignore for a Python project",
        "THOUGHT: G:write Python .gitignore | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": ".gitignore", "content": "__pycache__/\\n*.py[cod]\\n*$py.class\\n*.egg-info/\\ndist/\\nbuild/\\n.eggs/\\n*.egg\\n.venv/\\nvenv/\\nenv/\\n.env\\n*.log\\n.pytest_cache/\\n.mypy_cache/\\n.tox/\\n"}'),

    # 3039: calculator — compound interest
    _tc(3039, "If I invest $10,000 at 7% annual return for 20 years, what will it be worth?",
        "THOUGHT: G:compound interest calc | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07) ** 20"}'),
]
