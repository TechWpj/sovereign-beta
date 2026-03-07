"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 19).

Nums 3360-3379 (20 examples).
Focus: user credential management, system automation, data conversion, monitoring.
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

    # 3360: user_credentials — store an API key
    _tc(3360, "Save my OpenAI API key: sk-abc123def456",
        "THOUGHT: G:store API key securely | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "store", "service": "openai", "key": "api_key", "value": "sk-abc123def456"}'),

    # 3361: shell — list all installed Python packages
    _tc(3361, "Show me all installed Python packages",
        "THOUGHT: G:list pip packages | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --format=columns | Select-Object -First 50"}'),

    # 3362: code_execute — convert CSV to JSON
    _tc(3362, "Convert data.csv to JSON format",
        "THOUGHT: G:CSV to JSON conversion | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv, json\\nwith open(\'data.csv\', \'r\') as f:\\n    reader = csv.DictReader(f)\\n    data = list(reader)\\nwith open(\'data.json\', \'w\') as f:\\n    json.dump(data, f, indent=2)\\nprint(f\'Converted {len(data)} rows to data.json\')\\nprint(f\'Sample: {json.dumps(data[0], indent=2)}\')"}'),

    # 3363: web_search — find specific documentation
    _tc(3363, "Find the Python asyncio documentation for event loops",
        "THOUGHT: G:asyncio event loop docs | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python asyncio event loop documentation official"}'),

    # 3364: multi-step — monitor and report system health
    _mt(3364, "Give me a complete system health check",
        "<|im_start|>assistant\n"
        "THOUGHT: G:full system health check | N:CPU, RAM, disk, network | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $mem = Get-CimInstance Win32_OperatingSystem; $memPct = [math]::Round(($mem.TotalVisibleMemorySize - $mem.FreePhysicalMemory) / $mem.TotalVisibleMemorySize * 100, 1); $disk = Get-PSDrive C | Select-Object @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,1)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}; echo \\"CPU: $cpu%\\"; echo \\"RAM: $memPct%\\"; echo \\"Disk Used: $($disk.UsedGB) GB, Free: $($disk.FreeGB) GB\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: CPU: 23%\nRAM: 67.3%\nDisk Used: 412.5 GB, Free: 517.8 GB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all metrics normal | H:CPU 23%, RAM 67%, disk 55% used | report\n"
        "ANSWER: **System Health Report:**\n\n| Metric | Value | Status |\n|--------|-------|--------|\n| CPU | 23% | Normal |\n| RAM | 67.3% | Normal |\n| Disk (C:) | 412.5 / 930.3 GB (44%) | Healthy |\n\nEverything looks good — no immediate concerns. RAM is moderately utilized, which is normal with your workload.<|im_end|>"),

    # 3365: file_write — create a .env file
    _tc(3365, "Create a .env file for my project with database settings",
        "THOUGHT: G:create .env file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.env", "content": "# Database Configuration\\nDB_HOST=localhost\\nDB_PORT=5432\\nDB_NAME=sovereign_db\\nDB_USER=treyd\\nDB_PASSWORD=change_me\\n\\n# API Settings\\nAPI_PORT=8000\\nAPI_DEBUG=false\\nAPI_LOG_LEVEL=INFO\\n\\n# Model Configuration\\nMODEL_PATH=./finetuned_models\\nMODEL_THREADS=8\\nMODEL_GPU_LAYERS=-1\\n"}'),

    # 3366: claude_code — complex refactoring task
    _tc(3366, "Refactor the error handling in the ReAct agent to use custom exception classes",
        "THOUGHT: G:refactor error handling to custom exceptions | complex multi-file | T:claude_code\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor sovereign_titan/agents/react.py error handling: 1) Create custom exception classes (ToolExecutionError, ParseError, MaxRetriesError) in a new exceptions.py module, 2) Replace generic try/except blocks with specific exception types, 3) Add proper exception chaining with \'from\' clauses, 4) Update tests to verify exception types"}'),

    # 3367: shell — check Windows version details
    _tc(3367, "What exact version of Windows am I running?",
        "THOUGHT: G:Windows version info | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "[System.Environment]::OSVersion | Format-List; Get-ItemProperty \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion\' | Select-Object ProductName, DisplayVersion, CurrentBuild, UBR"}'),

    # 3368: code_execute — base64 encode/decode
    _tc(3368, "Encode this string in base64: 'Hello, Sovereign Titan!'",
        "THOUGHT: G:base64 encode | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import base64\\ntext = \'Hello, Sovereign Titan!\'\\nencoded = base64.b64encode(text.encode()).decode()\\nprint(f\'Original: {text}\')\\nprint(f\'Base64: {encoded}\')\\n# Verify round-trip\\ndecoded = base64.b64decode(encoded).decode()\\nprint(f\'Decoded: {decoded}\')\\nprint(f\'Match: {text == decoded}\')"}'),

    # 3369: system_control — open multiple apps for workspace
    _tc(3369, "Set up my coding workspace — open VS Code, Chrome, and Terminal",
        "THOUGHT: G:open coding workspace apps | VS Code first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Visual Studio Code"}'),

    # 3370: web_fetch — get API response and parse
    _tc(3370, "What's the current Bitcoin price?",
        "THOUGHT: G:Bitcoin price | need live data | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true"}'),

    # 3371: shell — create a symbolic link
    _tc(3371, "Create a symlink from ~/Desktop/project to the sovereign folder",
        "THOUGHT: G:create symlink | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType SymbolicLink -Path C:\\\\Users\\\\treyd\\\\Desktop\\\\project -Target C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3372: ANSWER — explain regex syntax
    _tc(3372, "How do I write a regex to match email addresses?",
        "THOUGHT: G:regex for email matching | conceptual explanation | no tool needed\n"
        "ANSWER: A practical email regex (not RFC-5322 compliant, but catches 99% of real emails):\n\n```regex\n^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$\n```\n\nBreakdown:\n- `^[a-zA-Z0-9._%+-]+` — local part: letters, digits, dots, underscores, percent, plus, hyphen\n- `@` — literal @ symbol\n- `[a-zA-Z0-9.-]+` — domain name: letters, digits, dots, hyphens\n- `\\.[a-zA-Z]{2,}$` — TLD: dot followed by 2+ letters\n\nIn Python:\n```python\nimport re\npattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$'\nre.match(pattern, 'user@example.com')  # Match\n```\n\nNote: Perfect email validation via regex is nearly impossible (the full RFC spec is 6,000+ characters). For production use, send a verification email instead."),

    # 3373: calculator — compound interest
    _tc(3373, "If I invest $10,000 at 7% annual interest compounded monthly for 10 years, how much will I have?",
        "THOUGHT: G:compound interest | P=10000, r=0.07/12, n=120 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12) ** (12 * 10)"}'),

    # 3374: file_read — check package.json
    _tc(3374, "What dependencies does my Node.js project have?",
        "THOUGHT: G:read package.json for deps | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\package.json"}'),

    # 3375: multi-step — find and kill a process by name
    _mt(3375, "Kill all Chrome processes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:kill all Chrome | N:confirm processes exist first | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process chrome -ErrorAction SilentlyContinue | Measure-Object | Select-Object @{N=\'ChromeProcesses\';E={$_.Count}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ChromeProcesses: 14<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:14 Chrome processes | terminate all | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Name chrome -Force; echo \'All Chrome processes terminated\'"}<|im_end|>'),

    # 3376: dns_intel — check MX records for email
    _tc(3376, "What mail servers does gmail.com use?",
        "THOUGHT: G:Gmail MX records | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "gmail.com", "record_type": "MX"}'),

    # 3377: code_execute — hash a file
    _tc(3377, "Calculate the SHA256 hash of requirements.txt",
        "THOUGHT: G:SHA256 hash of file | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\nwith open(\'requirements.txt\', \'rb\') as f:\\n    sha256 = hashlib.sha256(f.read()).hexdigest()\\nprint(f\'SHA256: {sha256}\')"}'),

    # 3378: shell — schedule a task
    _tc(3378, "Schedule a daily backup script to run at 2 AM",
        "THOUGHT: G:schedule daily backup at 2 AM | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$action = New-ScheduledTaskAction -Execute \'powershell.exe\' -Argument \'-File C:\\\\Users\\\\treyd\\\\scripts\\\\backup.ps1\'; $trigger = New-ScheduledTaskTrigger -Daily -At 2am; Register-ScheduledTask -TaskName \'DailyBackup\' -Action $action -Trigger $trigger -Description \'Daily backup at 2 AM\'"}'),

    # 3379: ANSWER — explain what an API gateway is
    _tc(3379, "What is an API gateway?",
        "THOUGHT: G:explain API gateway | conceptual, no tool needed\n"
        "ANSWER: An **API gateway** is a server that sits between clients and your backend services, acting as a single entry point for all API requests.\n\n**What it does:**\n- **Request routing**: Directs `/users` to the user service, `/orders` to the order service\n- **Authentication**: Validates API keys, JWT tokens, OAuth before forwarding\n- **Rate limiting**: Prevents abuse by throttling requests per client\n- **Load balancing**: Distributes traffic across service instances\n- **Response caching**: Caches frequent responses to reduce backend load\n- **Protocol translation**: Accepts REST from clients, talks gRPC to internal services\n- **Request/response transformation**: Modify headers, aggregate responses from multiple services\n\n**Popular options:**\n- **Kong**: Open-source, plugin-based, runs on NGINX\n- **AWS API Gateway**: Managed, integrates with Lambda\n- **Envoy**: High-performance proxy, used in service meshes (Istio)\n- **NGINX**: Can serve as a lightweight API gateway with proper config\n\nIn a microservices architecture, an API gateway prevents clients from needing to know about every individual service."),
]
