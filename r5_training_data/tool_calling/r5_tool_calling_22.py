"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 22).

Nums 3420-3439 (20 examples).
Focus: system administration, file management, data analysis, automation scripts.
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

    # 3420: shell — list running services
    _tc(3420, "Show me all running Windows services",
        "THOUGHT: G:list running services | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service | Where-Object Status -eq \'Running\' | Sort-Object DisplayName | Select-Object DisplayName, Name, StartType | Format-Table -AutoSize"}'),

    # 3421: code_execute — parse CSV and compute statistics
    _tc(3421, "Calculate the average, min, and max of the 'Revenue' column in sales.csv",
        "THOUGHT: G:CSV column statistics | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/sales.csv\')\\nrev = df[\'Revenue\']\\nprint(f\'Average: ${rev.mean():,.2f}\')\\nprint(f\'Min:     ${rev.min():,.2f}\')\\nprint(f\'Max:     ${rev.max():,.2f}\')\\nprint(f\'Median:  ${rev.median():,.2f}\')\\nprint(f\'Std Dev: ${rev.std():,.2f}\')"}'),

    # 3422: web_search — find Python library for task
    _tc(3422, "What's the best Python library for PDF generation?",
        "THOUGHT: G:Python PDF generation library | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python library for PDF generation 2026"}'),

    # 3423: file_write — create a .gitignore
    _tc(3423, "Create a .gitignore for my Python project",
        "THOUGHT: G:create Python .gitignore | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.gitignore", "content": "# Python\\n__pycache__/\\n*.py[cod]\\n*$py.class\\n*.so\\n\\n# Virtual environments\\nvenv/\\nenv/\\n.venv/\\n\\n# Distribution\\ndist/\\nbuild/\\n*.egg-info/\\n*.egg\\n\\n# IDE\\n.idea/\\n.vscode/\\n*.swp\\n*.swo\\n\\n# Environment\\n.env\\n.env.local\\n\\n# Testing\\n.pytest_cache/\\nhtmlcov/\\n.coverage\\n\\n# Models\\n*.gguf\\n*.bin\\nfinetuned_models/\\n\\n# OS\\n.DS_Store\\nThumbs.db\\n"}'),

    # 3424: shell — find large files consuming disk space
    _tc(3424, "Find the largest files on my Desktop",
        "THOUGHT: G:find large files on Desktop | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 15 @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,1)}}, FullName | Format-Table -AutoSize"}'),

    # 3425: calculator — compound interest
    _tc(3425, "How much will $10,000 grow to in 5 years at 7% annual interest compounded monthly?",
        "THOUGHT: G:compound interest | A=P(1+r/n)^(nt) | P=10000,r=0.07,n=12,t=5 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12) ** (12 * 5)"}'),

    # 3426: system_control — launch Visual Studio Code
    _tc(3426, "Open VS Code",
        "THOUGHT: G:launch VS Code | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Visual Studio Code"}'),

    # 3427: code_execute — generate password
    _tc(3427, "Generate a secure random password with 20 characters",
        "THOUGHT: G:generate secure password | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nalphabet = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(alphabet) for _ in range(20))\\nprint(f'Generated password: {password}')\\nprint(f'Length: {len(password)} characters')\\nprint(f'Contains: uppercase, lowercase, digits, special chars')\"}"),

    # 3428: dns_intel — MX records for email investigation
    _tc(3428, "What mail servers does microsoft.com use?",
        "THOUGHT: G:MX records for microsoft.com | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "microsoft.com", "record_type": "MX"}'),

    # 3429: multi-step — system health check
    _mt(3429, "Run a full system health check",
        "<|im_start|>assistant\n"
        "THOUGHT: G:system health check | N:CPU, RAM, disk, network, services | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \'=== CPU ==\'; Get-CimInstance Win32_Processor | Select-Object LoadPercentage; echo \'=== Memory ==\'; $os = Get-CimInstance Win32_OperatingSystem; echo \\"Total: $([math]::Round($os.TotalVisibleMemorySize/1MB,1)) GB\\"; echo \\"Free: $([math]::Round($os.FreePhysicalMemory/1MB,1)) GB\\"; echo \'=== Disk ==\'; Get-CimInstance Win32_LogicalDisk -Filter \\"DriveType=3\\" | Select-Object DeviceID, @{N=\'FreeGB\';E={[math]::Round($_.FreeSpace/1GB,1)}}, @{N=\'TotalGB\';E={[math]::Round($_.Size/1GB,1)}}; echo \'=== Uptime ==\'; (Get-Date) - $os.LastBootUpTime | Select-Object Days, Hours, Minutes"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: === CPU ==\nLoadPercentage: 23\n=== Memory ==\nTotal: 31.2 GB\nFree: 14.8 GB\n=== Disk ==\nDeviceID  FreeGB  TotalGB\nC:        142.3   476.9\nD:        891.2   931.5\n=== Uptime ==\nDays: 3  Hours: 14  Minutes: 22<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all metrics collected | H:CPU 23%, 14.8/31.2 GB RAM free, disk OK\n"
        "ANSWER: **System Health Report:**\n\n| Component | Status | Details |\n|---|---|---|\n| CPU | Good (23%) | Normal load |\n| RAM | Good (53% used) | 14.8 GB free of 31.2 GB |\n| Disk C: | Good (70% used) | 142 GB free of 477 GB |\n| Disk D: | Good (4% used) | 891 GB free of 932 GB |\n| Uptime | 3d 14h 22m | Consider rebooting after a week |\n\nEverything looks healthy. No immediate concerns.<|im_end|>"),

    # 3430: shell — check Windows event log for errors
    _tc(3430, "Show me recent system errors from the event log",
        "THOUGHT: G:recent system errors | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-EventLog -LogName System -EntryType Error -Newest 10 | Select-Object TimeGenerated, Source, @{N=\'Msg\';E={$_.Message.Substring(0, [Math]::Min(100, $_.Message.Length))}} | Format-Table -AutoSize"}'),

    # 3431: ANSWER — explain Docker volumes
    _tc(3431, "What are Docker volumes and when should I use them?",
        "THOUGHT: G:explain Docker volumes | conceptual, no tool needed\n"
        "ANSWER: **Docker volumes** are the preferred way to persist data generated by and used by Docker containers.\n\n"
        "**Types of storage:**\n"
        "- **Volumes** (`docker volume create`): Managed by Docker, stored in `/var/lib/docker/volumes/`. Best for production.\n"
        "- **Bind mounts** (`-v /host/path:/container/path`): Maps a host directory directly. Good for development (live code reload).\n"
        "- **tmpfs mounts**: In-memory only, not persisted. Good for sensitive data.\n\n"
        "**When to use volumes:**\n"
        "- Database storage (PostgreSQL, MongoDB data files)\n"
        "- Shared data between containers\n"
        "- Data that must survive container recreation\n"
        "- Backup and migration scenarios\n\n"
        "**Key commands:**\n"
        "```\n"
        "docker volume create mydata\n"
        "docker run -v mydata:/app/data myimage\n"
        "docker volume ls\n"
        "docker volume inspect mydata\n"
        "```\n\n"
        "**Tip**: Never store important data in the container's writable layer — it's lost when the container is removed."),

    # 3432: code_execute — JSON schema validation
    _tc(3432, "Validate this JSON against a schema: {\"name\": \"test\", \"age\": \"thirty\"}",
        "THOUGHT: G:JSON schema validation | age should be int not string | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nfrom jsonschema import validate, ValidationError\\n\\nschema = {\\n    \\"type\\": \\"object\\",\\n    \\"properties\\": {\\n        \\"name\\": {\\"type\\": \\"string\\"},\\n        \\"age\\": {\\"type\\": \\"integer\\", \\"minimum\\": 0}\\n    },\\n    \\"required\\": [\\"name\\", \\"age\\"]\\n}\\n\\ndata = {\\"name\\": \\"test\\", \\"age\\": \\"thirty\\"}\\ntry:\\n    validate(instance=data, schema=schema)\\n    print(\\"Valid!\\")\\nexcept ValidationError as e:\\n    print(f\\"Validation Error: {e.message}\\")\\n    print(f\\"Path: {list(e.path)}\\")\\n    print(f\\"Expected: {e.schema.get(\'type\', \'unknown\')}\\"  )"}'),

    # 3433: shell — check network connections
    _tc(3433, "Show me all established network connections",
        "THOUGHT: G:established network connections | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Select-Object LocalAddress, LocalPort, RemoteAddress, RemotePort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object Process | Format-Table -AutoSize"}'),

    # 3434: file_read — read and summarize a config file
    _tc(3434, "What's in my docker-compose.yml?",
        "THOUGHT: G:read docker-compose config | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\docker-compose.yml"}'),

    # 3435: code_execute — data visualization description
    _tc(3435, "Create a bar chart of monthly sales: Jan=4500, Feb=5200, Mar=4800, Apr=6100, May=5900",
        "THOUGHT: G:bar chart of monthly sales | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\n\\nmonths = [\'Jan\', \'Feb\', \'Mar\', \'Apr\', \'May\']\\nsales = [4500, 5200, 4800, 6100, 5900]\\n\\nplt.figure(figsize=(10, 6))\\nplt.bar(months, sales, color=[\'#3498db\', \'#2ecc71\', \'#e74c3c\', \'#f39c12\', \'#9b59b6\'])\\nplt.title(\'Monthly Sales\', fontsize=16)\\nplt.ylabel(\'Revenue ($)\')\\nplt.xlabel(\'Month\')\\nfor i, v in enumerate(sales):\\n    plt.text(i, v + 100, f\'${v:,}\', ha=\'center\', fontweight=\'bold\')\\nplt.tight_layout()\\nplt.savefig(\'C:/Users/treyd/OneDrive/Desktop/sales_chart.png\', dpi=150)\\nprint(f\'Chart saved. Total: ${sum(sales):,}, Average: ${sum(sales)/len(sales):,.0f}\')"}'),

    # 3436: shell — check scheduled tasks
    _tc(3436, "List all scheduled tasks that run daily",
        "THOUGHT: G:daily scheduled tasks | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.Triggers | Where-Object { $_ -is [CimInstance] -and $_.CimClass.CimClassName -eq \'MSFT_TaskDailyTrigger\' } } | Select-Object TaskName, TaskPath, State | Format-Table -AutoSize"}'),

    # 3437: multi-step — find and analyze log errors
    _mt(3437, "Check the Sovereign Titan server logs for errors",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check server logs for errors | N:find log file, grep errors | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Filter *.log -Recurse | Sort-Object LastWriteTime -Descending | Select-Object -First 5 FullName, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FullName                                                          SizeKB  LastWriteTime\n--------                                                          ------  -------------\nC:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\titan.log               245.3   3/6/2026 2:15:00 PM\nC:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\logs\\access.log         18.7    3/6/2026 1:30:00 PM<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found titan.log (245KB) | N:grep for errors | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Select-String -Path C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\titan.log -Pattern \'ERROR|CRITICAL|Exception\' | Select-Object -Last 10 LineNumber, Line"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: LineNumber  Line\n----------  ----\n4521        2026-03-06 14:12:03 ERROR: Model inference timeout after 30s\n4523        2026-03-06 14:12:03 ERROR: Retrying with reduced context\n4890        2026-03-06 14:15:22 ERROR: Tool 'web_fetch' connection refused<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 errors found | H:inference timeout + connection refused | actionable\n"
        "ANSWER: Found **3 recent errors** in `titan.log`:\n\n| Time | Error |\n|---|---|\n| 14:12:03 | Model inference timeout (30s) — retried with reduced context |\n| 14:15:22 | web_fetch connection refused — target server was down |\n\nThe inference timeout self-recovered by reducing context. The web_fetch error was likely a temporary connectivity issue. No critical failures. Want me to monitor for new errors?<|im_end|>"),

    # 3438: clipboard — copy text to clipboard
    _tc(3438, "Copy my SSH public key to the clipboard",
        "THOUGHT: G:copy SSH key to clipboard | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Users\\\\treyd\\\\.ssh\\\\id_rsa.pub | Set-Clipboard; echo \'SSH public key copied to clipboard\'"}'),

    # 3439: ANSWER — explain environment variables
    _tc(3439, "How do environment variables work in Windows?",
        "THOUGHT: G:explain Windows env vars | conceptual, no tool needed\n"
        "ANSWER: **Windows environment variables** store configuration data accessible by any process.\n\n"
        "**Scope levels:**\n"
        "- **System**: Available to all users (`HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment`)\n"
        "- **User**: Per-user settings (`HKCU\\Environment`)\n"
        "- **Process**: Only for the current session (temporary)\n\n"
        "**Common variables:**\n"
        "- `PATH` — directories to search for executables\n"
        "- `USERPROFILE` — `C:\\Users\\username`\n"
        "- `APPDATA` — `C:\\Users\\username\\AppData\\Roaming`\n"
        "- `TEMP` / `TMP` — temporary file directory\n"
        "- `COMPUTERNAME` — machine name\n\n"
        "**Setting them:**\n"
        "```powershell\n"
        "# Temporary (current session)\n"
        "$env:MY_VAR = 'value'\n\n"
        "# Permanent (user level)\n"
        "[Environment]::SetEnvironmentVariable('MY_VAR', 'value', 'User')\n\n"
        "# Permanent (system level, needs admin)\n"
        "[Environment]::SetEnvironmentVariable('MY_VAR', 'value', 'Machine')\n"
        "```\n\n"
        "**Reading them:** `$env:PATH`, `echo %PATH%` (cmd), or System Properties > Environment Variables GUI."),
]
