"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 08).

Nums 3140-3159 (20 examples).
Focus: advanced multi-step, mixed tool chains, natural conversational requests.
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

    # 3140: multi-step — get time, then set a reminder file
    _mt(3140, "Create a reminder for 3pm today to call the dentist",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create reminder | N:current date | T:clock S:1/2\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 2026-03-06 10:42:15 (Friday)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:write reminder file | H:date=2026-03-06, time=3pm | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\reminders.txt", "content": "REMINDER: 2026-03-06 15:00\\nCall the dentist to schedule appointment\\nCreated: 2026-03-06 10:42\\n"}<|im_end|>'),

    # 3141: shell — check CPU temperature
    _tc(3141, "What's my CPU temperature?",
        "THOUGHT: G:CPU temp | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/wmi -ErrorAction SilentlyContinue | Select-Object @{N=\'TempC\';E={($_.CurrentTemperature - 2732) / 10}}"}'),

    # 3142: web_search — travel info
    _tc(3142, "What's the cheapest time to fly from LAX to Tokyo?",
        "THOUGHT: G:cheapest flights LAX to Tokyo | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "cheapest months to fly LAX to Tokyo round trip", "max_results": 5}'),

    # 3143: code_execute — password strength checker
    _tc(3143, "Check how strong this password is: 'MyP@ss2025!'",
        "THOUGHT: G:password strength analysis | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\npw = \\\"MyP@ss2025!\\\"\\nscore = 0\\nif len(pw) >= 8: score += 1\\nif len(pw) >= 12: score += 1\\nif re.search(r\\\"[A-Z]\\\", pw): score += 1\\nif re.search(r\\\"[a-z]\\\", pw): score += 1\\nif re.search(r\\\"[0-9]\\\", pw): score += 1\\nif re.search(r\\\"[!@#$%^&*]\\\", pw): score += 1\\nlevels = [\\\"Very Weak\\\", \\\"Weak\\\", \\\"Fair\\\", \\\"Moderate\\\", \\\"Strong\\\", \\\"Very Strong\\\", \\\"Excellent\\\"]\\nprint(f\\\"Password: {pw}\\\")\\nprint(f\\\"Score: {score}/6 — {levels[score]}\\\")\\nprint(f\\\"Length: {len(pw)} chars\\\")"}'),

    # 3144: system_control — open Task Manager
    _tc(3144, "Open Task Manager",
        "THOUGHT: G:launch Task Manager | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "taskmgr"}'),

    # 3145: multi-step — read file, extract info, write summary
    _mt(3145, "Read my requirements.txt and tell me how many packages I have, then save a count to packages_count.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:count packages in requirements.txt | N:file contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "requirements.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: numpy>=1.26\npandas>=2.2\nrequests>=2.31\nfastapi>=0.109\nuvicorn>=0.27\npydantic>=2.6\nhttpx>=0.27\npsutil>=5.9\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:write package count | H:8 packages found | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "packages_count.txt", "content": "Total packages in requirements.txt: 8\\n\\nPackages:\\n1. numpy\\n2. pandas\\n3. requests\\n4. fastapi\\n5. uvicorn\\n6. pydantic\\n7. httpx\\n8. psutil\\n"}<|im_end|>'),

    # 3146: browser_interact — scroll down
    _tc(3146, "Scroll down on the current webpage",
        "THOUGHT: G:scroll page down | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "scroll", "selector": "body", "text": "down"}'),

    # 3147: shell — grep for a pattern in files
    _tc(3147, "Search for the word 'TODO' in all Python files in my project",
        "THOUGHT: G:find TODOs in Python files | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.py | Select-String -Pattern \'TODO\' | Select-Object Filename, LineNumber, Line -First 20"}'),

    # 3148: ANSWER — explain Docker concept
    _tc(3148, "What's the difference between a Docker image and a container?",
        "THOUGHT: G:image vs container | conceptual, no tool needed\n"
        "ANSWER: A **Docker image** is a read-only template — a snapshot of an application and its dependencies, built from a Dockerfile. A **container** is a running instance of an image — it has its own filesystem, networking, and process space. You can run multiple containers from the same image. Think of an image as a class and a container as an object instance."),

    # 3149: code_execute — JSON formatting
    _tc(3149, "Pretty-print this JSON: {\"name\":\"Trey\",\"role\":\"developer\",\"skills\":[\"python\",\"rust\",\"ml\"]}",
        "THOUGHT: G:pretty-print JSON | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = {\\\"name\\\": \\\"Trey\\\", \\\"role\\\": \\\"developer\\\", \\\"skills\\\": [\\\"python\\\", \\\"rust\\\", \\\"ml\\\"]}\\nprint(json.dumps(data, indent=2))"}'),

    # 3150: system_map — display info
    _tc(3150, "How many monitors do I have connected?",
        "THOUGHT: G:monitor/display count | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "displays"}'),

    # 3151: web_search — programming tutorial
    _tc(3151, "Find a Rust tutorial for beginners",
        "THOUGHT: G:Rust beginner tutorial | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust programming language beginner tutorial 2025", "max_results": 5}'),

    # 3152: shell — running services
    _tc(3152, "Show me all running Windows services",
        "THOUGHT: G:list running services | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service | Where-Object Status -eq Running | Select-Object Name, DisplayName | Sort-Object DisplayName | Format-Table -AutoSize"}'),

    # 3153: file_write — create a Python test file
    _tc(3153, "Create a pytest test file for a function called 'add_numbers'",
        "THOUGHT: G:write pytest test file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "test_math.py", "content": "import pytest\\n\\n\\ndef add_numbers(a, b):\\n    return a + b\\n\\n\\ndef test_add_positive():\\n    assert add_numbers(2, 3) == 5\\n\\n\\ndef test_add_negative():\\n    assert add_numbers(-1, -1) == -2\\n\\n\\ndef test_add_zero():\\n    assert add_numbers(0, 5) == 5\\n\\n\\ndef test_add_floats():\\n    assert add_numbers(1.5, 2.5) == 4.0\\n"}'),

    # 3154: calculator — conversion
    _tc(3154, "Convert 100 Celsius to Fahrenheit",
        "THOUGHT: G:Celsius to Fahrenheit, C=100 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(100 * 9/5) + 32"}'),

    # 3155: multi-step — check IP, then port scan
    _mt(3155, "Scan the common ports on my router at 192.168.1.1",
        "<|im_start|>assistant\n"
        "THOUGHT: G:scan router ports | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.1", "ports": "22,53,80,443,8080,8443"}<|im_end|>'),

    # 3156: shell — test internet connectivity
    _tc(3156, "Am I connected to the internet?",
        "THOUGHT: G:test internet connectivity | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 8.8.8.8 -Port 443 -InformationLevel Quiet"}'),

    # 3157: container_control — build a Docker image
    _tc(3157, "Build the Docker image from my Dockerfile",
        "THOUGHT: G:docker build from Dockerfile | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "build", "target": "docker", "command": "docker build -t my-app ."}'),

    # 3158: software_control — uninstall a program
    _tc(3158, "Uninstall Skype from my computer",
        "THOUGHT: G:uninstall Skype via winget | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "uninstall", "package": "Microsoft.Skype"}'),

    # 3159: ANSWER — explain a security concept
    _tc(3159, "What is a SQL injection attack?",
        "THOUGHT: G:explain SQL injection | conceptual, no tool needed\n"
        "ANSWER: **SQL injection** occurs when an attacker inserts malicious SQL code into input fields that get concatenated into database queries. For example, entering `' OR 1=1 --` in a login form can bypass authentication. Prevention: use **parameterized queries** (prepared statements), input validation, and ORMs. Never concatenate user input directly into SQL strings."),
]
