"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 22).

Nums 3420-3439 (20 examples).
Focus: system administration, file management, data analysis, automation scripts.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3420: shell --- list running services
    _tc(3420, "Show me all running Windows services",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running services are real-time system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Service filtered by Running. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sc query state=active. (Risk: Low, Time: Fast but noisier output)\n"
        "Selection: Option A --- Get-Service output is cleaner and sortable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns sorted list of running services with display name and start type.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service | Where-Object Status -eq \'Running\' | Sort-Object DisplayName | Select-Object DisplayName, Name, StartType | Format-Table -AutoSize"}'),

    # 3421: code_execute --- parse CSV and compute statistics
    _tc(3421, "Calculate the average, min, and max of the 'Revenue' column in sales.csv",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pandas API is stable, but file contents are unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with pandas describe on Revenue column. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with csv.reader and manual math. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- pandas provides statistics in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns mean, min, max, median, and std dev of the Revenue column.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/sales.csv\')\\nrev = df[\'Revenue\']\\nprint(f\'Average: ${rev.mean():,.2f}\')\\nprint(f\'Min:     ${rev.min():,.2f}\')\\nprint(f\'Max:     ${rev.max():,.2f}\')\\nprint(f\'Median:  ${rev.median():,.2f}\')\\nprint(f\'Std Dev: ${rev.std():,.2f}\')"}'),

    # 3422: web_search --- find Python library for task
    _tc(3422, "What's the best Python library for PDF generation?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- library landscape changes, new options emerge\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current recommendations. (Risk: Low, Time: Fast)\n"
        "Option B: Direct answer from parametric knowledge. (Risk: Medium, may be outdated)\n"
        "Selection: Option A --- web_search finds current, maintained libraries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns results mentioning ReportLab, fpdf2, WeasyPrint, and similar.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python library for PDF generation 2026"}'),

    # 3423: file_write --- create a .gitignore
    _tc(3423, "Create a .gitignore for my Python project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Python .gitignore patterns are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with comprehensive Python .gitignore. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch github/gitignore template. (Risk: Low, but unnecessary for standard patterns)\n"
        "Selection: Option A --- Python .gitignore patterns are stable and well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: .gitignore created with pycache, venv, dist, IDE, env, testing, model, and OS entries.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.gitignore", "content": "# Python\\n__pycache__/\\n*.py[cod]\\n*$py.class\\n*.so\\n\\n# Virtual environments\\nvenv/\\nenv/\\n.venv/\\n\\n# Distribution\\ndist/\\nbuild/\\n*.egg-info/\\n*.egg\\n\\n# IDE\\n.idea/\\n.vscode/\\n*.swp\\n*.swo\\n\\n# Environment\\n.env\\n.env.local\\n\\n# Testing\\n.pytest_cache/\\nhtmlcov/\\n.coverage\\n\\n# Models\\n*.gguf\\n*.bin\\nfinetuned_models/\\n\\n# OS\\n.DS_Store\\nThumbs.db\\n"}'),

    # 3424: shell --- find large files consuming disk space
    _tc(3424, "Find the largest files on my Desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem recursive sorted by length. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with os.walk. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PowerShell pipeline handles file enumeration natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 15 files by size in MB with full paths.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 15 @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,1)}}, FullName | Format-Table -AutoSize"}'),

    # 3425: calculator --- compound interest
    _tc(3425, "How much will $10,000 grow to in 5 years at 7% annual interest compounded monthly?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- compound interest formula A=P(1+r/n)^(nt) is constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with the compound interest formula. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with formatted breakdown. (Risk: Low, Time: Overkill)\n"
        "Selection: Option A --- single expression handles this cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Approximately $14,176.25.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12) ** (12 * 5)"}'),

    # 3426: system_control --- launch Visual Studio Code
    _tc(3426, "Open VS Code",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VS Code is installed as a standard app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Visual Studio Code. (Risk: Low, Time: Instant)\n"
        "Option B: shell with code command. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the canonical launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Visual Studio Code"}'),

    # 3427: code_execute --- generate password
    _tc(3427, "Generate a secure random password with 20 characters",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- secrets module is the standard for secure randomness\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with secrets.choice from full character set. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell random string. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python secrets module is cryptographically secure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 20-character password with mixed case, digits, and symbols.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nalphabet = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(alphabet) for _ in range(20))\\nprint(f'Generated password: {password}')\\nprint(f'Length: {len(password)} characters')\\nprint(f'Contains: uppercase, lowercase, digits, special chars')\"}"),

    # 3428: dns_intel --- MX records for email investigation
    _tc(3428, "What mail servers does microsoft.com use?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- DNS MX records are live data that can change\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel with MX record type. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Resolve-DnsName -Type MX. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the purpose-built DNS intelligence tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns MX records pointing to Microsoft's mail infrastructure.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "microsoft.com", "record_type": "MX"}'),

    # 3429: multi-step --- system health check
    _tc(3429, "Run a full system health check",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system metrics are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with combined CPU, RAM, disk, uptime query. (Risk: Low, Time: Moderate)\n"
        "Option B: Multiple separate shell calls. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- single command gathers all key metrics efficiently.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU load percentage, RAM used/total, disk free/total for C: and D:, and uptime.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \'=== CPU ==\'; Get-CimInstance Win32_Processor | Select-Object LoadPercentage; echo \'=== Memory ==\'; $os = Get-CimInstance Win32_OperatingSystem; echo \\"Total: $([math]::Round($os.TotalVisibleMemorySize/1MB,1)) GB\\"; echo \\"Free: $([math]::Round($os.FreePhysicalMemory/1MB,1)) GB\\"; echo \'=== Disk ==\'; Get-CimInstance Win32_LogicalDisk -Filter \\"DriveType=3\\" | Select-Object DeviceID, @{N=\'FreeGB\';E={[math]::Round($_.FreeSpace/1GB,1)}}, @{N=\'TotalGB\';E={[math]::Round($_.Size/1GB,1)}}; echo \'=== Uptime ==\'; (Get-Date) - $os.LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3430: shell --- check Windows event log for errors
    _tc(3430, "Show me recent system errors from the event log",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- event log entries are real-time system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-EventLog for System errors. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with Get-WinEvent. (Risk: Low, Time: Moderate but newer API)\n"
        "Selection: Option A --- Get-EventLog is simpler for basic error review.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 10 most recent system errors with time, source, and truncated message.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-EventLog -LogName System -EntryType Error -Newest 10 | Select-Object TimeGenerated, Source, @{N=\'Msg\';E={$_.Message.Substring(0, [Math]::Min(100, $_.Message.Length))}} | Format-Table -AutoSize"}'),

    # 3431: ANSWER --- explain Docker volumes
    _tc(3431, "What are Docker volumes and when should I use them?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Docker volumes are well-documented, stable concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for Docker docs. (Risk: Low, unnecessary for fundamentals)\n"
        "Selection: Option A --- this is stable container infrastructure knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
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
        "**Tip**: Never store important data in the container's writable layer --- it's lost when the container is removed."),

    # 3432: code_execute --- JSON schema validation
    _tc(3432, "Validate this JSON against a schema: {\"name\": \"test\", \"age\": \"thirty\"}",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- jsonschema library API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with jsonschema validate. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with manual type checking. (Risk: Low, but less thorough)\n"
        "Selection: Option A --- jsonschema provides standard-compliant validation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Validation error on age field --- string given but integer expected.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nfrom jsonschema import validate, ValidationError\\n\\nschema = {\\n    \\"type\\": \\"object\\",\\n    \\"properties\\": {\\n        \\"name\\": {\\"type\\": \\"string\\"},\\n        \\"age\\": {\\"type\\": \\"integer\\", \\"minimum\\": 0}\\n    },\\n    \\"required\\": [\\"name\\", \\"age\\"]\\n}\\n\\ndata = {\\"name\\": \\"test\\", \\"age\\": \\"thirty\\"}\\ntry:\\n    validate(instance=data, schema=schema)\\n    print(\\"Valid!\\")\\nexcept ValidationError as e:\\n    print(f\\"Validation Error: {e.message}\\")\\n    print(f\\"Path: {list(e.path)}\\")\\n    print(f\\"Expected: {e.schema.get(\'type\', \'unknown\')}\\"  )"}'),

    # 3433: shell --- check network connections
    _tc(3433, "Show me all established network connections",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network connections are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection Established. (Risk: Low, Time: Fast)\n"
        "Option B: shell with netstat -an. (Risk: Low, Time: Fast but less structured)\n"
        "Selection: Option A --- PowerShell cmdlet output is structured and sortable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns established connections with local/remote addresses, ports, and process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Select-Object LocalAddress, LocalPort, RemoteAddress, RemotePort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object Process | Format-Table -AutoSize"}'),

    # 3434: file_read --- read and summarize a config file
    _tc(3434, "What's in my docker-compose.yml?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read to display the compose file. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns YAML content with services, volumes, and networks.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\docker-compose.yml"}'),

    # 3435: code_execute --- data visualization description
    _tc(3435, "Create a bar chart of monthly sales: Jan=4500, Feb=5200, Mar=4800, Apr=6100, May=5900",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- matplotlib API is stable and well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with matplotlib bar chart. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with plotly. (Risk: Low, but heavier dependency)\n"
        "Selection: Option A --- matplotlib is lightweight and saves directly to PNG.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Bar chart saved as PNG with labeled bars and total/average printed.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\n\\nmonths = [\'Jan\', \'Feb\', \'Mar\', \'Apr\', \'May\']\\nsales = [4500, 5200, 4800, 6100, 5900]\\n\\nplt.figure(figsize=(10, 6))\\nplt.bar(months, sales, color=[\'#3498db\', \'#2ecc71\', \'#e74c3c\', \'#f39c12\', \'#9b59b6\'])\\nplt.title(\'Monthly Sales\', fontsize=16)\\nplt.ylabel(\'Revenue ($)\')\\nplt.xlabel(\'Month\')\\nfor i, v in enumerate(sales):\\n    plt.text(i, v + 100, f\'${v:,}\', ha=\'center\', fontweight=\'bold\')\\nplt.tight_layout()\\nplt.savefig(\'C:/Users/treyd/OneDrive/Desktop/sales_chart.png\', dpi=150)\\nprint(f\'Chart saved. Total: ${sum(sales):,}, Average: ${sum(sales)/len(sales):,.0f}\')"}'),

    # 3436: shell --- check scheduled tasks
    _tc(3436, "List all scheduled tasks that run daily",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- scheduled tasks are system-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ScheduledTask filtering by daily trigger. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with schtasks /query. (Risk: Low, Time: Moderate but less structured)\n"
        "Selection: Option A --- PowerShell cmdlet gives structured, filterable output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns task names, paths, and states for tasks with daily triggers.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.Triggers | Where-Object { $_ -is [CimInstance] -and $_.CimClass.CimClassName -eq \'MSFT_TaskDailyTrigger\' } } | Select-Object TaskName, TaskPath, State | Format-Table -AutoSize"}'),

    # 3437: multi-step --- find and analyze log errors
    _tc(3437, "Check the Sovereign Titan server logs for errors",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log file contents are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to find log files, then grep for errors. (Risk: Low, Time: Moderate)\n"
        "Option B: file_read the known log file directly. (Risk: Medium, log file path may vary)\n"
        "Selection: Option A --- find log files first, then search for errors.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of .log files with sizes and timestamps.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Filter *.log -Recurse | Sort-Object LastWriteTime -Descending | Select-Object -First 5 FullName, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime"}'),

    # 3438: clipboard --- copy text to clipboard
    _tc(3438, "Copy my SSH public key to the clipboard",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- standard SSH key path, but file must exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Content piped to Set-Clipboard. (Risk: Low, Time: Fast)\n"
        "Option B: clipboard tool with file_read first. (Risk: Low, Time: Two steps)\n"
        "Selection: Option A --- single pipeline handles read and copy.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSH public key content copied to clipboard with confirmation.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Users\\\\treyd\\\\.ssh\\\\id_rsa.pub | Set-Clipboard; echo \'SSH public key copied to clipboard\'"}'),

    # 3439: ANSWER --- explain environment variables
    _tc(3439, "How do environment variables work in Windows?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Windows environment variables are well-documented, stable concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for Windows env var docs. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- this is fundamental, stable OS knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Windows environment variables** store configuration data accessible by any process.\n\n"
        "**Scope levels:**\n"
        "- **System**: Available to all users (`HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment`)\n"
        "- **User**: Per-user settings (`HKCU\\Environment`)\n"
        "- **Process**: Only for the current session (temporary)\n\n"
        "**Common variables:**\n"
        "- `PATH` --- directories to search for executables\n"
        "- `USERPROFILE` --- `C:\\Users\\username`\n"
        "- `APPDATA` --- `C:\\Users\\username\\AppData\\Roaming`\n"
        "- `TEMP` / `TMP` --- temporary file directory\n"
        "- `COMPUTERNAME` --- machine name\n\n"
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
