"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 17).

Nums 3320-3339 (20 examples).
Focus: sysadmin tasks, media handling, workspace setup, productivity.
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

    # 3320: shell — check if a Windows feature is enabled
    _tc(3320, "Is Hyper-V enabled on my system?",
        "THOUGHT: G:check Hyper-V status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V | Select-Object FeatureName, State"}'),

    # 3321: code_execute — word frequency counter
    _tc(3321, "Count word frequencies in the text: 'the cat sat on the mat the cat'",
        "THOUGHT: G:word frequency count | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from collections import Counter\\ntext = \\"the cat sat on the mat the cat\\"\\nfreqs = Counter(text.split())\\nfor word, count in freqs.most_common():\\n    print(f\\"{word}: {count}\\")"}'),

    # 3322: system_control — open Star Citizen
    _tc(3322, "Launch Star Citizen",
        "THOUGHT: G:launch Star Citizen via RSI Launcher | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "RSI Launcher"}'),

    # 3323: shell — list all network shares
    _tc(3323, "Show me all network shares on this computer",
        "THOUGHT: G:list network shares | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-SmbShare | Select-Object Name, Path, Description | Format-Table -AutoSize"}'),

    # 3324: file_write — create a Python logging config
    _tc(3324, "Create a logging configuration file for Python",
        "THOUGHT: G:write Python logging config | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "logging.conf", "content": "[loggers]\\nkeys=root\\n\\n[handlers]\\nkeys=console,file\\n\\n[formatters]\\nkeys=standard\\n\\n[logger_root]\\nlevel=INFO\\nhandlers=console,file\\n\\n[handler_console]\\nclass=StreamHandler\\nlevel=INFO\\nformatter=standard\\nargs=(sys.stdout,)\\n\\n[handler_file]\\nclass=FileHandler\\nlevel=DEBUG\\nformatter=standard\\nargs=(\'app.log\', \'a\')\\n\\n[formatter_standard]\\nformat=%(asctime)s [%(levelname)s] %(name)s: %(message)s\\ndatefmt=%Y-%m-%d %H:%M:%S\\n"}'),

    # 3325: multi-step — check disk usage and clean
    _mt(3325, "My disk is getting full. What can I clean up?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find cleanup candidates | N:disk usage analysis | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$temp = (Get-ChildItem $env:TEMP -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1MB; $downloads = (Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1MB; $recycle = (New-Object -ComObject Shell.Application).NameSpace(0x0a).Items() | Measure-Object | Select-Object -ExpandProperty Count; echo \\"Temp: $([math]::Round($temp,1)) MB\\"; echo \\"Downloads: $([math]::Round($downloads,1)) MB\\"; echo \\"Recycle Bin: $recycle items\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Temp: 2340.5 MB\nDownloads: 8500.2 MB\nRecycle Bin: 47 items<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:report findings | H:temp=2.3GB, downloads=8.5GB, recycle=47 items\n"
        "ANSWER: Here's what you can clean up:\n1. **Downloads folder**: 8.5 GB — review for files you no longer need\n2. **Temp files**: 2.3 GB — safe to clean\n3. **Recycle Bin**: 47 items — empty to reclaim space\n\nTotal potential: ~10.8 GB. Want me to clean the temp files and empty the recycle bin?<|im_end|>"),

    # 3326: ANSWER — explain WebAssembly
    _tc(3326, "What is WebAssembly?",
        "THOUGHT: G:explain WebAssembly | conceptual, no tool needed\n"
        "ANSWER: **WebAssembly (WASM)** is a binary instruction format that runs in web browsers at near-native speed. It's a compilation target — you write code in C, C++, Rust, or Go, compile it to WASM, and it runs in the browser alongside JavaScript.\n\nUse cases: browser-based games (Unreal Engine), image/video editing (Figma, Photoshop), scientific simulations, and running existing C/C++ codebases in the browser. It doesn't replace JavaScript — they work together. JavaScript handles DOM manipulation and UI, while WASM handles compute-intensive operations 10-100x faster than JS."),

    # 3327: shell — check user account details
    _tc(3327, "Show me my Windows user account details",
        "THOUGHT: G:user account info | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-LocalUser $env:USERNAME | Select-Object Name, Enabled, LastLogon, PasswordLastSet, AccountExpires | Format-List"}'),

    # 3328: code_execute — Fibonacci with memoization
    _tc(3328, "Calculate the 50th Fibonacci number",
        "THOUGHT: G:50th Fibonacci | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from functools import lru_cache\\n\\n@lru_cache(maxsize=None)\\ndef fib(n):\\n    if n <= 1: return n\\n    return fib(n-1) + fib(n-2)\\n\\nresult = fib(50)\\nprint(f\\"F(50) = {result:,}\\")"}'),

    # 3329: browser_interact — extract page title
    _tc(3329, "What page is open in my browser right now?",
        "THOUGHT: G:get current browser page | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "get_title"}'),

    # 3330: shell — Windows features list
    _tc(3330, "What optional Windows features are installed?",
        "THOUGHT: G:list Windows optional features | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WindowsOptionalFeature -Online | Where-Object State -eq Enabled | Select-Object FeatureName | Sort-Object FeatureName | Format-Table -AutoSize"}'),

    # 3331: calculator — mortgage payment
    _tc(3331, "What's the monthly payment on a $350,000 mortgage at 6.5% for 30 years?",
        "THOUGHT: G:mortgage payment | P=350000, r=6.5%/12, n=360 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "350000 * (0.065/12 * (1 + 0.065/12)**360) / ((1 + 0.065/12)**360 - 1)"}'),

    # 3332: file_read — check .gitignore
    _tc(3332, "What's in my .gitignore?",
        "THOUGHT: G:read .gitignore | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.gitignore"}'),

    # 3333: multi-step — find and open a file
    _mt(3333, "Find and open the README.md in my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find and open README | N:file path | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Filter README.md -Recurse -File | Select-Object -First 1 FullName"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FullName\n--------\nC:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\README.md<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:open README in VS Code | H:found at sovereign/README.md | T:system_control S:2/2\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "code C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\README.md"}<|im_end|>'),

    # 3334: dns_intel — check domain records
    _tc(3334, "Show me the A records for cloudflare.com",
        "THOUGHT: G:A records for cloudflare.com | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "cloudflare.com", "record_type": "A"}'),

    # 3335: code_execute — URL parser
    _tc(3335, "Parse this URL into its components: https://api.example.com:8443/v2/users?page=3&limit=20#section",
        "THOUGHT: G:parse URL components | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from urllib.parse import urlparse, parse_qs\\nurl = \\"https://api.example.com:8443/v2/users?page=3&limit=20#section\\"\\np = urlparse(url)\\nprint(f\\"Scheme: {p.scheme}\\")\\nprint(f\\"Host: {p.hostname}\\")\\nprint(f\\"Port: {p.port}\\")\\nprint(f\\"Path: {p.path}\\")\\nprint(f\\"Query: {parse_qs(p.query)}\\")\\nprint(f\\"Fragment: {p.fragment}\\")"}'),

    # 3336: window_control — snap window to left half
    _tc(3336, "Move VS Code to the left half of my screen",
        "THOUGHT: G:snap VS Code left | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "snap_left", "window_name": "Visual Studio Code"}'),

    # 3337: shell — show running Docker compose services
    _tc(3337, "Show me the status of my Docker Compose services",
        "THOUGHT: G:Docker Compose service status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose ps 2>$null || echo \'No docker-compose.yml found in current directory\'"}'),

    # 3338: ANSWER — explain what JWT is
    _tc(3338, "What is a JWT token?",
        "THOUGHT: G:explain JWT | conceptual, no tool needed\n"
        "ANSWER: A **JWT** (JSON Web Token) is a compact, self-contained token for transmitting claims between parties. It has three base64-encoded parts separated by dots: `header.payload.signature`.\n\n- **Header**: Algorithm and token type (`{\"alg\": \"HS256\", \"typ\": \"JWT\"}`)\n- **Payload**: Claims — user ID, roles, expiration (`{\"sub\": \"user123\", \"exp\": 1709763600}`)\n- **Signature**: HMAC or RSA signature that verifies the token hasn't been tampered with\n\nThe server creates the JWT on login and the client sends it with every request (`Authorization: Bearer <token>`). The server verifies the signature without hitting a database — JWTs are **stateless**. Downside: you can't revoke a JWT before it expires (unlike session tokens). Solution: use short expiration times (15 min) with refresh tokens."),

    # 3339: multi-step — git log and diff for specific file
    _mt(3339, "Show me the recent changes to react.py",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recent changes to react.py | N:git history | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -5 -- sovereign_titan/agents/react.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: abc1234 fix: handle empty observation in ReAct loop\ndef5678 feat: add DAG execution fallback\n9012345 refactor: extract tool parsing into helper<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:show latest diff | H:3 recent commits | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff abc1234~1..abc1234 -- sovereign_titan/agents/react.py | head -50"}<|im_end|>'),
]
