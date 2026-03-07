"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 06).

Nums 3100-3119 (20 examples).
Focus: 3-step chains, browser automation, system administration, power user workflows.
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

    # 3100: multi-step 3-chain — search, fetch, summarize via code
    _mt(3100, "Find the Wikipedia page about quantum computing and extract the key dates from it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract key dates from quantum computing wiki | N:wiki URL | T:web_search S:1/3\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "quantum computing Wikipedia", "max_results": 2}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Quantum computing - Wikipedia - https://en.wikipedia.org/wiki/Quantum_computing<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch wiki page content | H:url=en.wikipedia.org/wiki/Quantum_computing | T:web_fetch S:2/3\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/wiki/Quantum_computing", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Quantum computing is a type of computation... In 1980 Paul Benioff... 1994 Peter Shor... 1996 Lov Grover... 2019 Google claimed quantum supremacy... 2023 IBM unveiled 1000+ qubit processor...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract and format key dates | H:raw text with dates | T:code_execute S:3/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "dates = [\\n    (1980, \\\"Paul Benioff proposed first quantum mechanical model of a computer\\\"),\\n    (1994, \\\"Peter Shor developed Shor\'s algorithm for factoring\\\"),\\n    (1996, \\\"Lov Grover invented Grover\'s search algorithm\\\"),\\n    (2019, \\\"Google claimed quantum supremacy with Sycamore\\\"),\\n    (2023, \\\"IBM unveiled 1000+ qubit Condor processor\\\"),\\n]\\nfor year, event in dates:\\n    print(f\\\"{year}: {event}\\\")"}'),

    # 3101: shell — check firewall rules
    _tc(3101, "Show me the current Windows Firewall rules",
        "THOUGHT: G:list firewall rules | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule -Enabled True | Select-Object DisplayName, Direction, Action -First 20 | Format-Table -AutoSize"}'),

    # 3102: system_control — launch Spotify
    _tc(3102, "Play some music, open Spotify",
        "THOUGHT: G:launch Spotify | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "spotify"}'),

    # 3103: code_execute — text analysis
    _tc(3103, "Count the word frequency in this text: 'the quick brown fox jumps over the lazy dog the fox'",
        "THOUGHT: G:word frequency analysis | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from collections import Counter\\ntext = \\\"the quick brown fox jumps over the lazy dog the fox\\\"\\nfreq = Counter(text.lower().split())\\nfor word, count in freq.most_common():\\n    print(f\\\"{word}: {count}\\\")"}'),

    # 3104: file_write — create an HTML page
    _tc(3104, "Create a simple HTML page with a heading and a paragraph",
        "THOUGHT: G:write basic HTML file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "index.html", "content": "<!DOCTYPE html>\\n<html lang=\\\"en\\\">\\n<head>\\n    <meta charset=\\\"UTF-8\\\">\\n    <meta name=\\\"viewport\\\" content=\\\"width=device-width, initial-scale=1.0\\\">\\n    <title>My Page</title>\\n</head>\\n<body>\\n    <h1>Welcome</h1>\\n    <p>This page was created by Sovereign Titan.</p>\\n</body>\\n</html>"}'),

    # 3105: multi-step — screenshot then interact
    _mt(3105, "Find the close button on the popup and click it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find and close popup | N:popup location | T:verify_screen S:1/2\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is there a popup or dialog visible? Where is the close button or X button located? Give pixel coordinates."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Yes, there is a popup dialog in the center of the screen. The X close button is at approximately (820, 230).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:click popup close button | H:close_btn=(820,230) | T:screen_interact S:2/2\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 820, "y": 230}<|im_end|>'),

    # 3106: shell — pip install a package
    _tc(3106, "Install the requests library for Python",
        "THOUGHT: G:install requests via pip | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install requests"}'),

    # 3107: calculator — trigonometry
    _tc(3107, "What's the sine of 45 degrees?",
        "THOUGHT: G:sin(45°) | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "sin(radians(45))"}'),

    # 3108: web_search — event lookup
    _tc(3108, "When is the next solar eclipse?",
        "THOUGHT: G:next solar eclipse date | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "next solar eclipse date 2025 2026", "max_results": 3}'),

    # 3109: container_control — stop a container
    _tc(3109, "Stop the redis Docker container",
        "THOUGHT: G:stop redis container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "stop", "target": "redis"}'),

    # 3110: multi-step — check processes, find heavy one, kill it
    _mt(3110, "My computer is slow. Find the process using the most CPU and kill it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find highest CPU process | N:process list | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 Id, ProcessName, CPU, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,0)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:   Id ProcessName         CPU  MemMB\n  -- -----------         ---  -----\n8432 chrome          2847.5  1240\n5120 msedgewebview   1203.2   890\n3344 python           542.1   350\n1024 explorer          98.7   120\n 756 svchost           45.2    80<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:chrome is top CPU hog at 2847s | H:pid=8432,proc=chrome | user may want to keep browser, ask first\n"
        "ANSWER: The biggest CPU consumer is **Chrome** (PID 8432) using 2847.5 seconds of CPU time and 1.2 GB of memory. Second is Edge WebView at 1203s. Would you like me to kill Chrome, or would you prefer to close some tabs manually?<|im_end|>"),

    # 3111: shell — network adapter info
    _tc(3111, "Show me my network adapter details",
        "THOUGHT: G:network adapter info | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object Status -eq Up | Select-Object Name, InterfaceDescription, LinkSpeed, MacAddress"}'),

    # 3112: file_delete — remove a directory
    _tc(3112, "Delete the old_backups folder from my Desktop",
        "THOUGHT: G:delete old_backups directory | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\old_backups", "recursive": true}'),

    # 3113: academic_search — find medical papers
    _tc(3113, "Find recent research papers on mRNA vaccine technology",
        "THOUGHT: G:search mRNA vaccine papers | OK | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "mRNA vaccine technology advances 2024", "source": "pubmed"}'),

    # 3114: web_fetch — API call
    _tc(3114, "Fetch the JSON from https://api.github.com/users/torvalds",
        "THOUGHT: G:fetch GitHub API for torvalds profile | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.github.com/users/torvalds", "extract_text": true}'),

    # 3115: code_execute — matrix multiplication
    _tc(3115, "Multiply these two matrices: [[1,2],[3,4]] and [[5,6],[7,8]]",
        "THOUGHT: G:2x2 matrix multiplication | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "a = [[1,2],[3,4]]\\nb = [[5,6],[7,8]]\\nresult = [[sum(a[i][k]*b[k][j] for k in range(2)) for j in range(2)] for i in range(2)]\\nfor row in result:\\n    print(row)"}'),

    # 3116: window_control — close a window
    _tc(3116, "Close the Calculator app",
        "THOUGHT: G:close Calculator window | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "close", "window_name": "Calculator"}'),

    # 3117: shell — check disk health
    _tc(3117, "Check the health of my hard drives",
        "THOUGHT: G:disk health SMART status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,0)}}"}'),

    # 3118: system_map — process list
    _tc(3118, "What processes are running on my system?",
        "THOUGHT: G:list running processes | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "processes"}'),

    # 3119: calculator — area of a circle
    _tc(3119, "What's the area of a circle with radius 7.5?",
        "THOUGHT: G:circle area, r=7.5 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "3.14159265 * 7.5 ** 2"}'),
]
