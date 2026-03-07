"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 05).

Nums 3080-3099 (20 examples).
Focus: security tools, advanced shell, creative coding, multi-step workflows.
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

    # 3080: port_scanner — scan a remote host
    _tc(3080, "Scan ports 80, 443, 8080, and 3389 on 192.168.1.1",
        "THOUGHT: G:scan specific ports on gateway | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.1", "ports": "80,443,8080,3389"}'),

    # 3081: shell — list large files system-wide
    _tc(3081, "Find all files larger than 1GB on my C drive",
        "THOUGHT: G:find files >1GB on C: | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Where-Object {$_.Length -gt 1GB} | Sort-Object Length -Descending | Select-Object FullName, @{N=\'GB\';E={[math]::Round($_.Length/1GB,2)}} -First 20"}'),

    # 3082: code_execute — CSV statistics
    _tc(3082, "Generate 100 random exam scores and show the mean, median, and standard deviation",
        "THOUGHT: G:generate scores and compute stats | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import random, statistics\\nscores = [random.randint(40, 100) for _ in range(100)]\\nprint(f\\\"Mean: {statistics.mean(scores):.1f}\\\")\\nprint(f\\\"Median: {statistics.median(scores):.1f}\\\")\\nprint(f\\\"Std Dev: {statistics.stdev(scores):.1f}\\\")\\nprint(f\\\"Min: {min(scores)}, Max: {max(scores)}\\\")"}'),

    # 3083: system_control — launch Steam
    _tc(3083, "Open Steam",
        "THOUGHT: G:launch Steam | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "steam"}'),

    # 3084: multi-step — search then write notes
    _mt(3084, "Research the OWASP Top 10 and save a summary to a file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:OWASP Top 10 summary | N:search results | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "OWASP Top 10 2024 vulnerabilities list", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. A01 Broken Access Control 2. A02 Cryptographic Failures 3. A03 Injection 4. A04 Insecure Design 5. A05 Security Misconfiguration 6. A06 Vulnerable Components 7. A07 Auth Failures 8. A08 Data Integrity Failures 9. A09 Logging Failures 10. A10 SSRF<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:save OWASP summary to file | H:all 10 categories | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "owasp_top10_summary.md", "content": "# OWASP Top 10 (2024)\\n\\n1. **A01 Broken Access Control** — Unauthorized access to resources\\n2. **A02 Cryptographic Failures** — Weak encryption or data exposure\\n3. **A03 Injection** — SQL, NoSQL, OS command injection\\n4. **A04 Insecure Design** — Missing security controls by design\\n5. **A05 Security Misconfiguration** — Default configs, open cloud storage\\n6. **A06 Vulnerable Components** — Outdated libraries with known CVEs\\n7. **A07 Authentication Failures** — Broken auth, weak passwords\\n8. **A08 Data Integrity Failures** — Unsigned updates, insecure deserialization\\n9. **A09 Logging Failures** — Missing audit trails\\n10. **A10 SSRF** — Server-side request forgery\\n"}<|im_end|>'),

    # 3085: encrypted_traffic — analyze traffic to a host
    _tc(3085, "Analyze the encrypted traffic to suspicious-domain.com",
        "THOUGHT: G:TLS traffic analysis on suspicious domain | OK | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "suspicious-domain.com", "action": "analyze"}'),

    # 3086: shell — git log
    _tc(3086, "Show me the last 10 git commits in my sovereign project",
        "THOUGHT: G:recent git commits | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -10"}'),

    # 3087: calculator — BMI calculation
    _tc(3087, "Calculate BMI for someone who is 5'10\" and 175 lbs",
        "THOUGHT: G:BMI calc | height=5\'10\"=70in=1.778m, weight=175lbs=79.4kg | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "79.4 / (1.778 ** 2)"}'),

    # 3088: multi-step — check connections then scan suspicious one
    _mt(3088, "Check my network connections and scan any suspicious external IPs",
        "<|im_start|>assistant\n"
        "THOUGHT: G:audit network connections | N:connection list | T:network_monitor S:1/2\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Active connections:\n- chrome.exe -> 142.250.80.46:443 (Google)\n- python.exe -> 127.0.0.1:8000 (localhost)\n- svchost.exe -> 185.45.67.12:4444 (Unknown)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:investigate suspicious connection | H:suspicious=185.45.67.12:4444 via svchost | T:dns_intel S:2/2\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "185.45.67.12", "check_type": "full"}<|im_end|>'),

    # 3089: file_read — read a Python source file
    _tc(3089, "Show me the contents of settings.py",
        "THOUGHT: G:read settings.py | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\sovereign_titan\\\\settings.py"}'),

    # 3090: system_control — shutdown the PC
    _tc(3090, "Shut down my computer",
        "THOUGHT: G:system shutdown | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "shutdown", "target": "system"}'),

    # 3091: browser_interact — click a button
    _tc(3091, "Click the 'Accept Cookies' button on the current page",
        "THOUGHT: G:click accept cookies button | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button:has-text(\'Accept\')"}'),

    # 3092: code_execute — binary conversion
    _tc(3092, "Convert the number 255 to binary, octal, and hexadecimal",
        "THOUGHT: G:base conversion for 255 | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "n = 255\\nprint(f\\\"Binary: {bin(n)}\\\")\\nprint(f\\\"Octal: {oct(n)}\\\")\\nprint(f\\\"Hex: {hex(n)}\\\")"}'),

    # 3093: shell — check DNS resolution
    _tc(3093, "Resolve the IP address for openai.com",
        "THOUGHT: G:DNS resolve openai.com | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName openai.com -Type A | Select-Object Name, IPAddress"}'),

    # 3094: software_control — list installed software
    _tc(3094, "Show me all software installed through winget",
        "THOUGHT: G:list winget packages | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "list"}'),

    # 3095: multi-step — read config, modify, write back
    _mt(3095, "Change the port in my server config from 3000 to 8080",
        "<|im_start|>assistant\n"
        "THOUGHT: G:update port in server config | N:current file contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "server.config.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"host": "0.0.0.0", "port": 3000, "debug": false, "workers": 4}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "THOUGHT: G:write updated config with port=8080 | H:current port=3000 | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "server.config.json", "content": "{\\\"host\\\": \\\"0.0.0.0\\\", \\\"port\\\": 8080, \\\"debug\\\": false, \\\"workers\\\": 4}"}<|im_end|>'),

    # 3096: audio_control — unmute
    _tc(3096, "Unmute the audio",
        "THOUGHT: G:unmute system audio | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "unmute"}'),

    # 3097: verify_screen — check app state
    _tc(3097, "Is my download finished in Chrome?",
        "THOUGHT: G:check Chrome download status | OK | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is there a completed download notification in Chrome? Look for a download bar at the bottom showing a completed file."}'),

    # 3098: user_credentials — get a stored password
    _tc(3098, "What's my Netflix login?",
        "THOUGHT: G:retrieve Netflix credentials | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "netflix", "field": "all"}'),

    # 3099: shell — create a directory structure
    _tc(3099, "Create a new project folder called 'ml-pipeline' with src, tests, and data subdirectories",
        "THOUGHT: G:create project directory structure | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Force -Path ml-pipeline/src, ml-pipeline/tests, ml-pipeline/data, ml-pipeline/models | Select-Object FullName"}'),
]
