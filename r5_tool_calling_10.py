"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 10).

Nums 3180-3199 (20 examples).
Focus: network diagnostics, file management, browser automation, system admin.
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

    # 3180: network_monitor — current connections
    _tc(3180, "Show me all active network connections",
        "THOUGHT: G:active network connections | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 3181: dns_intel — lookup MX records
    _tc(3181, "What are the MX records for gmail.com?",
        "THOUGHT: G:MX records for gmail.com | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "gmail.com", "record_type": "MX"}'),

    # 3182: file_delete — remove a temp file
    _tc(3182, "Delete the file temp_output.log from my desktop",
        "THOUGHT: G:delete temp_output.log | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\temp_output.log"}'),

    # 3183: browser_interact — navigate to URL
    _tc(3183, "Go to reddit.com in the browser",
        "THOUGHT: G:navigate to reddit.com | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://www.reddit.com"}'),

    # 3184: shell — list running Docker containers
    _tc(3184, "Show me my running Docker containers",
        "THOUGHT: G:list running Docker containers | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \\"table {{.ID}}\\t{{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}\\""}'),

    # 3185: code_execute — base64 encode
    _tc(3185, "Base64 encode the string 'Hello, World!'",
        "THOUGHT: G:base64 encode string | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import base64\\nresult = base64.b64encode(b\\"Hello, World!\\").decode()\\nprint(result)"}'),

    # 3186: multi-step — check if port is in use, then kill the process
    _mt(3186, "Something is using port 3000, find and kill it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find process on port 3000 | N:PID | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | Select-Object OwningProcess | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  Id ProcessName\n --  -----------\n12456 node<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:kill node PID 12456 | H:PID=12456, process=node | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 12456 -Force"}<|im_end|>'),

    # 3187: system_control — open calculator
    _tc(3187, "Open the Windows calculator",
        "THOUGHT: G:launch Calculator | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "calc"}'),

    # 3188: shell — get current user
    _tc(3188, "What user am I logged in as?",
        "THOUGHT: G:current user | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "whoami"}'),

    # 3189: web_search — news lookup
    _tc(3189, "What's the latest news about SpaceX?",
        "THOUGHT: G:SpaceX latest news | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "SpaceX latest news March 2026", "max_results": 5}'),

    # 3190: file_read — view a log file
    _tc(3190, "Show me the last few lines of my server.log",
        "THOUGHT: G:read server.log | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "server.log", "tail": 30}'),

    # 3191: calculator — tip calculation
    _tc(3191, "What's a 20% tip on a $84.50 bill?",
        "THOUGHT: G:20% tip on $84.50 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "84.50 * 0.20"}'),

    # 3192: multi-step — read file, count lines, report
    _mt(3192, "How many lines of code are in my main.py?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:count lines in main.py | N:file contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "main.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: import sys\nimport os\nfrom pathlib import Path\n\ndef main():\n    parser = argparse.ArgumentParser()\n    parser.add_argument('--port', type=int, default=8000)\n    args = parser.parse_args()\n    print(f'Starting on port {args.port}')\n    serve(args.port)\n\nif __name__ == '__main__':\n    main()\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:count lines | H:file has 13 lines | no tool needed\n"
        "ANSWER: Your main.py has 13 lines of code. It's a simple entry point that parses a `--port` argument (default 8000) and calls `serve()`.<|im_end|>"),

    # 3193: screen_capture — capture specific region
    _tc(3193, "Take a screenshot of just the top-left corner of my screen",
        "THOUGHT: G:screenshot top-left region | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "custom", "x": 0, "y": 0, "width": 960, "height": 540}'),

    # 3194: shell — check if a service is running
    _tc(3194, "Is the Windows Search service running?",
        "THOUGHT: G:check Windows Search service status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service WSearch | Select-Object Name, DisplayName, Status"}'),

    # 3195: document_create — generate a text report
    _tc(3195, "Create a meeting notes template document",
        "THOUGHT: G:create meeting notes template | OK | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "txt", "filename": "meeting_notes_template.txt", "content": "MEETING NOTES\\n=============\\nDate: \\nAttendees: \\nAgenda:\\n  1. \\n  2. \\n  3. \\n\\nDiscussion Points:\\n- \\n\\nAction Items:\\n- [ ] \\n- [ ] \\n\\nNext Meeting: \\n"}'),

    # 3196: container_control — list Docker images
    _tc(3196, "List all my Docker images",
        "THOUGHT: G:list Docker images | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list_images", "target": "docker"}'),

    # 3197: ANSWER — explain API
    _tc(3197, "What does API stand for and what is it?",
        "THOUGHT: G:explain API | conceptual, no tool needed\n"
        "ANSWER: API stands for **Application Programming Interface**. It's a defined set of rules and protocols that lets different software programs communicate with each other. When you open a weather app, it sends a request to a weather API, which returns the forecast data. The app never touches the weather database directly — the API acts as a middleman, exposing only the operations the developer intended to share."),

    # 3198: shell — git log
    _tc(3198, "Show me the last 5 git commits",
        "THOUGHT: G:recent git commits | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git log --oneline -5"}'),

    # 3199: multi-step — fetch webpage then extract data
    _mt(3199, "Go to python.org and tell me the latest Python version",
        "<|im_start|>assistant\n"
        "THOUGHT: G:latest Python version | N:page content | T:web_fetch S:1/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.python.org"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.13.2 is now available. Download Python 3.13.2. Python 3.12.9 is also available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:report version | H:latest is Python 3.13.2 | no tool needed\n"
        "ANSWER: The latest Python version is **Python 3.13.2**. Python 3.12.9 is also available as a maintained release if you need the older branch.<|im_end|>"),
]
