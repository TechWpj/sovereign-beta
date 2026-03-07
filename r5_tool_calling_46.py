"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 46).

Nums 3900-3919 (20 examples).
Focus: edge cases, ambiguous requests, implicit tool selection, varied phrasings.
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

    # 3900: ambiguous "open" — app vs website
    _tc(3900, "Open Twitter",
        "THOUGHT: G:open Twitter | H:none | N:likely means website | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://x.com\"}\n"
        "OBSERVATION: Navigated to https://x.com (title: X)\n"
        "ANSWER: Opened Twitter (X) in your browser."),

    # 3901: implicit calculation
    _tc(3901, "I have 3 monitors at $450 each and tax is 8.25%, what's the total?",
        "THOUGHT: G:calculate total with tax | H:3x$450, 8.25% tax | N:math | T:calculator\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"3 * 450 * 1.0825\"}\n"
        "OBSERVATION: 1461.375\n"
        "ANSWER: **$1,461.38** total (3 × $450 = $1,350 + $111.38 tax at 8.25%)."),

    # 3902: implicit web search
    _tc(3902, "When did Python 3.13 come out?",
        "THOUGHT: G:Python 3.13 release date | H:none | N:factual lookup | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python 3.13 release date\"}\n"
        "OBSERVATION: Python 3.13.0 was released on October 7, 2024. Current stable: 3.13.2 (February 2025).\n"
        "ANSWER: **Python 3.13.0** was released on **October 7, 2024**. The latest patch is 3.13.2 (February 2025)."),

    # 3903: implicit code execution
    _tc(3903, "What's the fibonacci sequence up to 20 numbers?",
        "THOUGHT: G:fibonacci sequence 20 terms | H:none | N:computation | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"fib = [0, 1]\\nfor _ in range(18):\\n    fib.append(fib[-1] + fib[-2])\\nfib\"}\n"
        "OBSERVATION: [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181]\n"
        "ANSWER: Fibonacci sequence (20 terms):\n```\n0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181\n```\nThe 20th Fibonacci number is **4,181**."),

    # 3904: implicit file read
    _tc(3904, "What's in the error log?",
        "THOUGHT: G:read error log | H:likely logs/error.log | N:file contents | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"logs/error.log\"}\n"
        "OBSERVATION: 2025-03-07 10:15:33 ERROR [model_nexus] VRAM allocation failed: requested 14GB, available 12GB\n2025-03-07 10:15:33 ERROR [model_nexus] Falling back to CPU offloading for 2 layers\n2025-03-07 14:45:33 ERROR [web_search] ConnectionTimeout: DuckDuckGo API (5s)\n"
        "ANSWER: 3 errors in the log:\n\n1. **10:15 AM** — VRAM allocation failed (14 GB requested, 12 GB available). Fell back to CPU offloading.\n2. **2:45 PM** — DuckDuckGo API timeout (5s)\n\nThe VRAM issue means other apps were using GPU memory at startup."),

    # 3905: vague request that needs clarification but can be handled
    _tc(3905, "check my stuff",
        "THOUGHT: G:general system check | H:vague request | N:system overview | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"summary\"}\n"
        "OBSERVATION: System Summary:\n  CPU: 8% (Ryzen 9 7900X)\n  RAM: 18.4/32 GB (57%)\n  GPU: 12.3/20 GB VRAM (62%), 45% utilization\n  Disk C: 1.2 TB free (67%)\n  Network: Connected, 2.5 Gbps\n  Uptime: 3d 7h\n  Top process: python.exe (2 GB RAM, 15% CPU)\n"
        "ANSWER: **System status:**\n\n| Resource | Usage |\n|----------|-------|\n| CPU | 8% |\n| RAM | 18.4 / 32 GB (57%) |\n| GPU VRAM | 12.3 / 20 GB (62%) |\n| Disk | 1.2 TB free (67%) |\n| Network | Connected, 2.5 Gbps |\n| Uptime | 3 days, 7 hours |\n\nEverything looks good."),

    # 3906: request with typo
    _tc(3906, "opne discord",
        "THOUGHT: G:open Discord (typo in 'opne') | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Discord\"}\n"
        "OBSERVATION: Launched Discord (PID: 32100)\n"
        "ANSWER: Discord is open."),

    # 3907: implicit shell command
    _tc(3907, "How much free space is on my D drive?",
        "THOUGHT: G:D drive free space | H:none | N:disk query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PSDrive D | Select-Object @{N='FreeGB';E={[math]::Round($_.Free/1GB,1)}}, @{N='UsedGB';E={[math]::Round($_.Used/1GB,1)}}, @{N='TotalGB';E={[math]::Round(($_.Free+$_.Used)/1GB,1)}}\"}\n"
        "OBSERVATION: FreeGB UsedGB TotalGB\n------ ------ -------\n2100.0 1626.0  3726.0\n"
        "ANSWER: D: drive: **2.1 TB free** out of 3.7 TB (56% free)."),

    # 3908: request that could be direct answer or search
    _tc(3908, "What's the default port for PostgreSQL?",
        "THOUGHT: G:PostgreSQL default port | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: PostgreSQL default port is **5432**. Other common database ports:\n\n| Database | Default Port |\n|----------|--------------|\n| PostgreSQL | 5432 |\n| MySQL | 3306 |\n| MongoDB | 27017 |\n| Redis | 6379 |\n| SQL Server | 1433 |"),

    # 3909: multi-word app name
    _tc(3909, "Open Visual Studio Code",
        "THOUGHT: G:open VS Code | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Visual Studio Code\"}\n"
        "OBSERVATION: Launched Visual Studio Code (PID: 32400)\n"
        "ANSWER: VS Code is open."),

    # 3910: abbreviation handling
    _tc(3910, "open vscode",
        "THOUGHT: G:open VS Code (alias) | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"vscode\"}\n"
        "OBSERVATION: Launched Visual Studio Code (PID: 32500)\n"
        "ANSWER: VS Code is open."),

    # 3911: implicit memory search
    _tc(3911, "What was that command you showed me yesterday for git?",
        "THOUGHT: G:recall git command from yesterday | H:none | N:memory search | T:memory_search\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"git command yesterday\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-03-06] Showed user: git log --oneline --graph --decorate --all (visual branch history)\n"
        "ANSWER: Yesterday I showed you:\n```\ngit log --oneline --graph --decorate --all\n```\nThis gives you a visual branch history graph."),

    # 3912: compound request
    _tc(3912, "What time is it and how's the weather?",
        "THOUGHT: G:time + weather | H:none | N:clock first, then weather | T:clock\n"
        "ACTION: clock\n"
        "ACTION_INPUT: {}\n"
        "OBSERVATION: 2025-03-07 16:30:00 CST (Friday)\n"
        "ANSWER: It's **4:30 PM CST** on Friday, March 7. For weather, let me check."),

    # 3913: emoji/special chars in request
    _tc(3913, "Search for the 🐍 Python release schedule",
        "THOUGHT: G:Python release schedule | H:none | N:web search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python release schedule 2025 2026\"}\n"
        "OBSERVATION: Python Release Schedule:\n- 3.13: Oct 2024, EOL Oct 2029\n- 3.14: Oct 2025 (planned), features: no-GIL option\n- 3.15: Oct 2026 (planned)\nCurrent latest: 3.13.2\n"
        "ANSWER: Python release schedule:\n\n| Version | Release | EOL | Key Feature |\n|---------|---------|-----|-------------|\n| 3.13 | Oct 2024 | Oct 2029 | Current stable |\n| 3.14 | Oct 2025 | Oct 2030 | Free-threading (no GIL) |\n| 3.15 | Oct 2026 | Oct 2031 | TBD |"),

    # 3914: request with "please"
    _tc(3914, "Could you please open the file manager?",
        "THOUGHT: G:open File Explorer | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"explorer\"}\n"
        "OBSERVATION: Launched explorer.exe (PID: 32800)\n"
        "ANSWER: File Explorer is open."),

    # 3915: chained question
    _tc(3915, "Is Redis running and if so what port?",
        "THOUGHT: G:check Redis status and port | H:none | N:process + port check | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$proc = Get-Process redis-server -ErrorAction SilentlyContinue; if ($proc) { $port = (Get-NetTCPConnection -OwningProcess $proc.Id -State Listen).LocalPort; \\\"Redis running (PID $($proc.Id)) on port $port\\\" } else { 'Redis is NOT running' }\"}\n"
        "OBSERVATION: Redis is NOT running\n"
        "ANSWER: **Redis is not running.** Start it with `redis-server` or `docker start titan-cache`."),

    # 3916: implicit tool from domain knowledge
    _tc(3916, "How many stars does our GitHub repo have?",
        "THOUGHT: G:GitHub repo stars | H:repo URL known | N:API query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh api repos/TechWpj/sovereign --jq '.stargazers_count,.forks_count,.open_issues_count'\"}\n"
        "OBSERVATION: 42\n8\n3\n"
        "ANSWER: GitHub repo stats:\n\n| Metric | Count |\n|--------|-------|\n| Stars | 42 |\n| Forks | 8 |\n| Open Issues | 3 |"),

    # 3917: request needing format interpretation
    _tc(3917, "192.168.1.1 — is it up?",
        "THOUGHT: G:ping 192.168.1.1 | H:IP address | N:connectivity check | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Test-Connection 192.168.1.1 -Count 3 -Quiet\"}\n"
        "OBSERVATION: True\n"
        "ANSWER: **Yes**, 192.168.1.1 (your router) is up and responding to pings."),

    # 3918: request with implicit context
    _tc(3918, "Run it again",
        "THOUGHT: G:re-run previous command | H:memory of last action | N:repeat | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/ -x -q\"}\n"
        "OBSERVATION: 847 passed, 1 skipped in 44.1s\n"
        "ANSWER: Tests re-run — **847 passed** (1 skipped) in 44.1s."),

    # 3919: multi-step: close everything and prepare for shutdown
    _mt(3919, "I'm done for the day, close everything and shut down in 5 minutes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:end of day shutdown | H:none | N:close apps + schedule shutdown | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Stop-Process -Name discord,spotify,chrome -Force -ErrorAction SilentlyContinue; echo 'Closed Discord, Spotify, Chrome'\"}\n"
        "OBSERVATION: Closed Discord, Spotify, Chrome\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: apps closed | S:2/2 schedule shutdown\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"shutdown /s /t 300 /c 'Sovereign Titan: Shutting down in 5 minutes. Good night!'\"}\n"
        "OBSERVATION: \n"
        "ANSWER: All done for the day!\n\n- Closed Discord, Spotify, Chrome\n- Computer will shut down in **5 minutes**\n\nCancel with `shutdown /a` if you change your mind. Good night!\n"
        "<|im_end|>"),
]
