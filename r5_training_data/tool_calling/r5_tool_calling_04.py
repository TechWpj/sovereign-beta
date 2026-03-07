"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 04).

Nums 3060-3079 (20 examples).
Diverse real-world scenarios: system admin, development, security, creative.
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

    # 3060: shell — check Windows Defender status
    _tc(3060, "Is Windows Defender running?",
        "THOUGHT: G:check Defender status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object AntivirusEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated"}'),

    # 3061: file_delete — clean temp directory
    _tc(3061, "Delete all the files in my temp folder",
        "THOUGHT: G:clear temp directory | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\AppData\\\\Local\\\\Temp", "recursive": true}'),

    # 3062: web_search — find documentation
    _tc(3062, "Find the official PyTorch documentation for DataLoader",
        "THOUGHT: G:PyTorch DataLoader docs | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PyTorch DataLoader official documentation", "max_results": 3}'),

    # 3063: shell — check RAM usage
    _tc(3063, "How much RAM am I using right now?",
        "THOUGHT: G:current RAM usage | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; [PSCustomObject]@{TotalGB=[math]::Round($os.TotalVisibleMemorySize/1MB,1); UsedGB=[math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB,1); FreeGB=[math]::Round($os.FreePhysicalMemory/1MB,1)}"}'),

    # 3064: system_control — open file manager at path
    _tc(3064, "Open Explorer to my Documents folder",
        "THOUGHT: G:open Explorer at Documents | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer", "args": "C:\\\\Users\\\\treyd\\\\Documents"}'),

    # 3065: code_execute — date calculation
    _tc(3065, "How many days until Christmas?",
        "THOUGHT: G:days until Christmas | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date.today()\\nchristmas = date(today.year, 12, 25)\\nif christmas < today:\\n    christmas = date(today.year + 1, 12, 25)\\nprint(f\\\"{(christmas - today).days} days until Christmas\\\")"}'),

    # 3066: multi-step — check IP then do DNS lookup
    _mt(3066, "What's my public IP and what's the reverse DNS for it?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:get public IP then reverse DNS | N:IP address | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Invoke-WebRequest -Uri https://api.ipify.org -UseBasicParsing).Content"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 73.189.42.115<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:reverse DNS lookup | H:ip=73.189.42.115 | T:dns_intel S:2/2\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "73.189.42.115", "check_type": "reverse"}<|im_end|>'),

    # 3067: clipboard — paste from clipboard
    _tc(3067, "What's currently on my clipboard?",
        "THOUGHT: G:read clipboard contents | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}'),

    # 3068: document_create — create an Excel spreadsheet
    _tc(3068, "Create an Excel spreadsheet for tracking monthly expenses",
        "THOUGHT: G:create expense tracker Excel file | OK | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "Monthly_Expenses.xlsx", "title": "Monthly Expense Tracker", "content": "Month,Category,Amount,Description\\nJanuary,Rent,1500,Apartment rent\\nJanuary,Utilities,150,Electric and water\\nJanuary,Groceries,400,Food and household"}'),

    # 3069: shell — check GPU utilization
    _tc(3069, "What's my GPU utilization right now?",
        "THOUGHT: G:GPU utilization stats | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showuse --showmemuse --showtemp"}'),

    # 3070: web_search — stock price
    _tc(3070, "What's the current price of NVIDIA stock?",
        "THOUGHT: G:NVDA stock price | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "NVIDIA NVDA stock price today", "max_results": 3}'),

    # 3071: multi-step — search web, then copy result to clipboard
    _mt(3071, "Find the IP address of cloudflare's DNS and copy it to my clipboard",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Cloudflare DNS IP | N:IP address | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Cloudflare DNS IP address", "max_results": 2}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Cloudflare's public DNS resolver uses 1.1.1.1 and 1.0.0.1...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:copy Cloudflare DNS IPs to clipboard | H:ips=1.1.1.1,1.0.0.1 | T:clipboard S:2/2\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "1.1.1.1, 1.0.0.1"}<|im_end|>'),

    # 3072: system_map — CPU info
    _tc(3072, "What CPU do I have and how many cores?",
        "THOUGHT: G:CPU model and core count | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "cpu"}'),

    # 3073: container_control — run command in WSL
    _tc(3073, "Run 'uname -a' in WSL",
        "THOUGHT: G:execute uname in WSL | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "exec", "target": "wsl", "command": "uname -a"}'),

    # 3074: file_write — create a batch script
    _tc(3074, "Create a batch file that backs up my Documents to a backup folder",
        "THOUGHT: G:write backup batch script | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "backup_docs.bat", "content": "@echo off\\nset SRC=C:\\\\Users\\\\treyd\\\\Documents\\nset DST=C:\\\\Users\\\\treyd\\\\Backups\\\\Documents_%date:~-4,4%%date:~-7,2%%date:~-10,2%\\necho Creating backup at %DST%...\\nrobocopy \\"%SRC%\\" \\"%DST%\\" /E /XO /NJH /NJS\\necho Backup complete.\\npause"}'),

    # 3075: shell — list scheduled tasks
    _tc(3075, "Show me all my scheduled tasks",
        "THOUGHT: G:list Windows scheduled tasks | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object {$_.State -ne \'Disabled\'} | Select-Object TaskName, State, TaskPath | Format-Table -AutoSize"}'),

    # 3076: network_monitor — bandwidth usage
    _tc(3076, "Check my current bandwidth usage",
        "THOUGHT: G:current bandwidth stats | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "bandwidth"}'),

    # 3077: calculator — percentage calculation
    _tc(3077, "What percentage is 347 out of 1200?",
        "THOUGHT: G:calculate percentage 347/1200 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(347 / 1200) * 100"}'),

    # 3078: multi-step — inspect UI then interact
    _mt(3078, "Find the Save button in Notepad and click it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click Save in Notepad | N:button coordinates | T:ui_inspect S:1/2\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Notepad"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Window: Notepad - Untitled\nMenuBar: File, Edit, Format, View, Help\nEdit area: TextBox at (10, 50, 800, 600)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use Ctrl+S shortcut instead of clicking menus | H:Notepad focused | T:screen_interact S:2/2\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+s"}<|im_end|>'),

    # 3079: shell — check environment variables
    _tc(3079, "What's my PATH environment variable?",
        "THOUGHT: G:read PATH env var | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH -split \';\' | ForEach-Object { $_ }"}'),
]
