"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 09).

Nums 3160-3179 (20 examples).
Focus: clipboard operations, audio, window management, system queries, mixed workflows.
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

    # 3160: clipboard — copy text
    _tc(3160, "Copy this to my clipboard: ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAAB",
        "THOUGHT: G:copy SSH key to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAAB"}'),

    # 3161: audio_control — set volume to 50%
    _tc(3161, "Set my volume to 50 percent",
        "THOUGHT: G:set volume 50% | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "value": 50}'),

    # 3162: window_control — minimize all windows
    _tc(3162, "Minimize all my windows",
        "THOUGHT: G:minimize all windows | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "minimize_all"}'),

    # 3163: system_map — list USB devices
    _tc(3163, "What USB devices are connected to my computer?",
        "THOUGHT: G:list USB devices | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "usb_devices"}'),

    # 3164: shell — check disk usage
    _tc(3164, "How much free space is on my C drive?",
        "THOUGHT: G:disk free space on C: | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive C | Select-Object @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,2)}}, @{N=\'TotalGB\';E={[math]::Round(($_.Used+$_.Free)/1GB,2)}}"}'),

    # 3165: web_search — recipe lookup
    _tc(3165, "Find me a good chicken tikka masala recipe",
        "THOUGHT: G:chicken tikka masala recipe | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best chicken tikka masala recipe from scratch", "max_results": 5}'),

    # 3166: file_write — create a .gitignore
    _tc(3166, "Create a .gitignore for a Python project",
        "THOUGHT: G:write Python .gitignore | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": ".gitignore", "content": "# Python\\n__pycache__/\\n*.py[cod]\\n*$py.class\\n*.so\\n\\n# Virtual environments\\nvenv/\\nenv/\\n.env\\n\\n# Distribution\\ndist/\\nbuild/\\n*.egg-info/\\n\\n# IDE\\n.vscode/\\n.idea/\\n*.swp\\n\\n# Testing\\n.pytest_cache/\\nhtmlcov/\\n.coverage\\n\\n# OS\\n.DS_Store\\nThumbs.db\\n"}'),

    # 3167: code_execute — list comprehension demo
    _tc(3167, "Generate the first 20 prime numbers using Python",
        "THOUGHT: G:generate 20 primes | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def is_prime(n):\\n    if n < 2: return False\\n    for i in range(2, int(n**0.5)+1):\\n        if n % i == 0: return False\\n    return True\\n\\nprimes = []\\nn = 2\\nwhile len(primes) < 20:\\n    if is_prime(n):\\n        primes.append(n)\\n    n += 1\\nprint(primes)"}'),

    # 3168: multi-step — copy file content to clipboard
    _mt(3168, "Copy the contents of my config.yaml to clipboard",
        "<|im_start|>assistant\n"
        "THOUGHT: G:copy config.yaml to clipboard | N:file contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: server:\n  host: 0.0.0.0\n  port: 8000\nlogging:\n  level: INFO\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:copy to clipboard | H:have file contents | T:clipboard S:2/2\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "server:\\n  host: 0.0.0.0\\n  port: 8000\\nlogging:\\n  level: INFO"}<|im_end|>'),

    # 3169: system_control — open Notepad
    _tc(3169, "Open Notepad",
        "THOUGHT: G:launch Notepad | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "notepad"}'),

    # 3170: shell — list environment variables
    _tc(3170, "Show me my PATH environment variable",
        "THOUGHT: G:display PATH | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH -split \';\' | ForEach-Object { $_ }"}'),

    # 3171: calculator — compound interest
    _tc(3171, "If I invest $10,000 at 7% annual interest compounded monthly for 10 years, how much will I have?",
        "THOUGHT: G:compound interest | P=10000, r=0.07, n=12, t=10 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12) ** (12 * 10)"}'),

    # 3172: web_fetch — check API status
    _tc(3172, "Check if the GitHub API is up",
        "THOUGHT: G:check GitHub API status | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.githubstatus.com/api/v2/status.json"}'),

    # 3173: audio_control — mute
    _tc(3173, "Mute my computer",
        "THOUGHT: G:mute audio | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "mute"}'),

    # 3174: shell — find large files
    _tc(3174, "Find files larger than 1GB on my desktop",
        "THOUGHT: G:find files > 1GB on Desktop | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Select-Object FullName, @{N=\'SizeGB\';E={[math]::Round($_.Length/1GB,2)}} | Sort-Object SizeGB -Descending"}'),

    # 3175: multi-step — search web then save result
    _mt(3175, "Look up the current Bitcoin price and save it to a file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:get Bitcoin price | N:current price | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Bitcoin current price USD", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Bitcoin (BTC) is currently trading at $87,432.15 USD as of March 6, 2026.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:save price to file | H:BTC=$87,432.15 | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "bitcoin_price.txt", "content": "Bitcoin Price Check\\nDate: 2026-03-06\\nPrice: $87,432.15 USD\\n"}<|im_end|>'),

    # 3176: window_control — focus a specific window
    _tc(3176, "Bring the Firefox window to the front",
        "THOUGHT: G:focus Firefox window | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Firefox"}'),

    # 3177: ANSWER — explain recursion
    _tc(3177, "Explain recursion to me like I'm five",
        "THOUGHT: G:explain recursion simply | conceptual, no tool needed\n"
        "ANSWER: Imagine you have a big box of toys to clean up. You pick up one toy and put it away. Then you look at the remaining pile and say \"clean up this smaller pile.\" You keep doing that — pick up one toy, then tell yourself to clean up what's left — until there are no toys left. That's recursion: solving a big problem by solving a tiny piece and then repeating the same process on what remains, until there's nothing left to do."),

    # 3178: shell — check Python version
    _tc(3178, "What version of Python do I have installed?",
        "THOUGHT: G:Python version | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}'),

    # 3179: multi-step — screenshot then describe
    _mt(3179, "Take a screenshot and tell me what's on my screen",
        "<|im_start|>assistant\n"
        "THOUGHT: G:capture and describe screen | N:screenshot | T:screen_capture S:1/2\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Screenshot saved to C:\\Users\\treyd\\screenshots\\screen_20260306_104500.png\nVisible: Firefox browser with GitHub repository page, VS Code editor in background with Python file open, Windows taskbar at bottom showing 10:45 AM<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:describe screen | H:screenshot captured | no further tool needed\n"
        "ANSWER: Your screen shows Firefox open to a GitHub repository page in the foreground, with VS Code behind it showing a Python file. The Windows taskbar at the bottom shows the time as 10:45 AM.<|im_end|>"),
]
