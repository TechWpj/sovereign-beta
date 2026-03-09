"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 19).

Nums 3360-3379 (20 examples).
Focus: user credential management, system automation, data conversion, monitoring.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3360: user_credentials --- store an API key
    _tc(3360, "Save my OpenAI API key: sk-abc123def456",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- user_credentials store action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials store with service and key. (Risk: Low, Time: Instant)\n"
        "Option B: file_write to a .env file. (Risk: Medium, less secure than credential store)\n"
        "Selection: Option A --- credential store is purpose-built for secrets.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: API key stored securely under the openai service entry.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "store", "service": "openai", "key": "api_key", "value": "sk-abc123def456"}'),

    # 3361: shell --- list all installed Python packages
    _tc(3361, "Show me all installed Python packages",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip list in columns format. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pkg_resources. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- pip list is the standard way to view packages.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns first 50 lines of installed packages with versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --format=columns | Select-Object -First 50"}'),

    # 3362: code_execute --- convert CSV to JSON
    _tc(3362, "Convert data.csv to JSON format",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- CSV and JSON are stable stdlib modules\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with csv.DictReader and json.dump. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pandas read_csv and to_json. (Risk: Low, but heavier dependency)\n"
        "Selection: Option A --- stdlib-only solution with zero dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: data.json created with array of objects from CSV rows.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv, json\\nwith open(\'data.csv\', \'r\') as f:\\n    reader = csv.DictReader(f)\\n    data = list(reader)\\nwith open(\'data.json\', \'w\') as f:\\n    json.dump(data, f, indent=2)\\nprint(f\'Converted {len(data)} rows to data.json\')\\nprint(f\'Sample: {json.dumps(data[0], indent=2)}\')"}'),

    # 3363: web_search --- find specific documentation
    _tc(3363, "Find the Python asyncio documentation for event loops",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- asyncio docs exist at docs.python.org, but URL may vary by version\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for official asyncio event loop docs. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch docs.python.org directly. (Risk: Medium, exact URL might vary)\n"
        "Selection: Option A --- search finds the correct version-specific page.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns link to docs.python.org asyncio event loop documentation.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python asyncio event loop documentation official"}'),

    # 3364: multi-step --- monitor and report system health
    _tc(3364, "Give me a complete system health check",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system metrics are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with combined CPU, RAM, disk query. (Risk: Low, Time: Fast)\n"
        "Option B: Multiple system_map calls. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- single PowerShell command gathers all metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU percentage, RAM percentage, disk used/free in GB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $mem = Get-CimInstance Win32_OperatingSystem; $memPct = [math]::Round(($mem.TotalVisibleMemorySize - $mem.FreePhysicalMemory) / $mem.TotalVisibleMemorySize * 100, 1); $disk = Get-PSDrive C | Select-Object @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,1)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}; echo \\"CPU: $cpu%\\"; echo \\"RAM: $memPct%\\"; echo \\"Disk Used: $($disk.UsedGB) GB, Free: $($disk.FreeGB) GB\\""}'),

    # 3365: file_write --- create a .env file
    _tc(3365, "Create a .env file for my project with database settings",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- .env file format is a simple key=value standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with standard .env format. (Risk: Low, Time: Fast)\n"
        "Option B: shell with echo redirects. (Risk: Low, but harder to format)\n"
        "Selection: Option A --- file_write creates clean, well-structured files.\n\n"
        "[INTEGRITY CHECK]\n"
        "Placeholder password 'change_me' included --- user should update before production.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: .env file created with DB, API, and model configuration sections.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.env", "content": "# Database Configuration\\nDB_HOST=localhost\\nDB_PORT=5432\\nDB_NAME=sovereign_db\\nDB_USER=treyd\\nDB_PASSWORD=change_me\\n\\n# API Settings\\nAPI_PORT=8000\\nAPI_DEBUG=false\\nAPI_LOG_LEVEL=INFO\\n\\n# Model Configuration\\nMODEL_PATH=./finetuned_models\\nMODEL_THREADS=8\\nMODEL_GPU_LAYERS=-1\\n"}'),

    # 3366: claude_code --- complex refactoring task
    _tc(3366, "Refactor the error handling in the ReAct agent to use custom exception classes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I know the codebase structure, but refactoring is complex\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: claude_code for multi-file refactoring. (Risk: Low, Time: Moderate)\n"
        "Option B: Manual file_read + file_write across multiple files. (Risk: High, error-prone)\n"
        "Selection: Option A --- claude_code handles complex, multi-file coding tasks.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Claude creates exceptions.py and updates react.py with custom exception classes.\n\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor sovereign_titan/agents/react.py error handling: 1) Create custom exception classes (ToolExecutionError, ParseError, MaxRetriesError) in a new exceptions.py module, 2) Replace generic try/except blocks with specific exception types, 3) Add proper exception chaining with \'from\' clauses, 4) Update tests to verify exception types"}'),

    # 3367: shell --- check Windows version details
    _tc(3367, "What exact version of Windows am I running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- OS version is system-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with registry query for detailed build info. (Risk: Low, Time: Fast)\n"
        "Option B: shell with winver. (Risk: Low, but opens a GUI popup)\n"
        "Selection: Option A --- registry gives structured output without popups.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Windows 11 with build number, display version, and UBR.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "[System.Environment]::OSVersion | Format-List; Get-ItemProperty \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion\' | Select-Object ProductName, DisplayVersion, CurrentBuild, UBR"}'),

    # 3368: code_execute --- base64 encode/decode
    _tc(3368, "Encode this string in base64: 'Hello, Sovereign Titan!'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- base64 encoding is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with base64 module. (Risk: Zero, Time: Fast)\n"
        "Option B: shell with [Convert]::ToBase64String. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python base64 includes round-trip verification.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns base64-encoded string and verified round-trip decode.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import base64\\ntext = \'Hello, Sovereign Titan!\'\\nencoded = base64.b64encode(text.encode()).decode()\\nprint(f\'Original: {text}\')\\nprint(f\'Base64: {encoded}\')\\n# Verify round-trip\\ndecoded = base64.b64decode(encoded).decode()\\nprint(f\'Decoded: {decoded}\')\\nprint(f\'Match: {text == decoded}\')"}'),

    # 3369: system_control --- open multiple apps for workspace
    _tc(3369, "Set up my coding workspace --- open VS Code, Chrome, and Terminal",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- app launch commands are standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch VS Code first, then sequentially open others. (Risk: Low, Time: Fast)\n"
        "Option B: shell launching all three in one command. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- one tool call per turn, starting with VS Code.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Visual Studio Code"}'),

    # 3370: web_fetch --- get API response and parse
    _tc(3370, "What's the current Bitcoin price?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- cryptocurrency prices are real-time financial data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch CoinGecko API for BTC price. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for Bitcoin price. (Risk: Low, but less structured)\n"
        "Selection: Option A --- CoinGecko API returns clean JSON with price and 24h change.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with current BTC price in USD and 24h percentage change.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true"}'),

    # 3371: shell --- create a symbolic link
    _tc(3371, "Create a symlink from ~/Desktop/project to the sovereign folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- New-Item SymbolicLink syntax is standard PowerShell\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with New-Item -ItemType SymbolicLink. (Risk: Low, Time: Instant)\n"
        "Option B: shell with mklink /D. (Risk: Low, Time: Instant, but cmd syntax)\n"
        "Selection: Option A --- PowerShell is the preferred shell.\n\n"
        "[INTEGRITY CHECK]\n"
        "Symbolic links may require admin privileges on some Windows configurations.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Symlink created from Desktop/project pointing to sovereign folder.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType SymbolicLink -Path C:\\\\Users\\\\treyd\\\\Desktop\\\\project -Target C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3372: ANSWER --- explain regex syntax
    _tc(3372, "How do I write a regex to match email addresses?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- email regex patterns are well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly with practical regex and explanation. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for RFC-compliant email regex. (Risk: Unnecessary for practical use)\n"
        "Selection: Option A --- practical email regex is well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "Perfect email validation via regex is nearly impossible. Flagging this upfront.\n\n"
        "ANSWER: A practical email regex (not RFC-5322 compliant, but catches 99% of real emails):\n\n```regex\n^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$\n```\n\nBreakdown:\n- `^[a-zA-Z0-9._%+-]+` --- local part: letters, digits, dots, underscores, percent, plus, hyphen\n- `@` --- literal @ symbol\n- `[a-zA-Z0-9.-]+` --- domain name: letters, digits, dots, hyphens\n- `\\.[a-zA-Z]{2,}$` --- TLD: dot followed by 2+ letters\n\nIn Python:\n```python\nimport re\npattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$'\nre.match(pattern, 'user@example.com')  # Match\n```\n\nNote: Perfect email validation via regex is nearly impossible (the full RFC spec is 6,000+ characters). For production use, send a verification email instead."),

    # 3373: calculator --- compound interest
    _tc(3373, "If I invest $10,000 at 7% annual interest compounded monthly for 10 years, how much will I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- compound interest A=P(1+r/n)^(nt) is fixed math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with the compound interest formula. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute for formatted output. (Risk: Low, but unnecessary)\n"
        "Selection: Option A --- single arithmetic expression.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately $20,096.61.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12) ** (12 * 10)"}'),

    # 3374: file_read --- check package.json
    _tc(3374, "What dependencies does my Node.js project have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- package.json likely exists, but contents are project-specific\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read the package.json. (Risk: Low, Time: Fast)\n"
        "Option B: shell with npm list. (Risk: Low, but requires npm and shows transitive deps)\n"
        "Selection: Option A --- file_read shows the declared dependencies cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns package.json with name, version, and dependencies/devDependencies.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\package.json"}'),

    # 3375: multi-step --- find and kill a process by name
    _tc(3375, "Kill all Chrome processes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running processes are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to count Chrome processes first, then kill. (Risk: Low, Time: Fast)\n"
        "Option B: system_control kill chrome directly. (Risk: Low, but no count confirmation)\n"
        "Selection: Option A --- confirm how many processes exist before terminating.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of Chrome processes (likely 10-30 due to multi-process architecture).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process chrome -ErrorAction SilentlyContinue | Measure-Object | Select-Object @{N=\'ChromeProcesses\';E={$_.Count}}"}'),

    # 3376: dns_intel --- check MX records for email
    _tc(3376, "What mail servers does gmail.com use?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- MX records can change with infrastructure updates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel with MX record type. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Resolve-DnsName -Type MX. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the dedicated DNS tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Google's MX servers (gmail-smtp-in.l.google.com and alternates).\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "gmail.com", "record_type": "MX"}'),

    # 3377: code_execute --- hash a file
    _tc(3377, "Calculate the SHA256 hash of requirements.txt",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- hashlib is stable stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with hashlib SHA256. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-FileHash. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python hashlib gives clean single-line output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 64-character hexadecimal SHA256 hash.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\nwith open(\'requirements.txt\', \'rb\') as f:\\n    sha256 = hashlib.sha256(f.read()).hexdigest()\\nprint(f\'SHA256: {sha256}\')"}'),

    # 3378: shell --- schedule a task
    _tc(3378, "Schedule a daily backup script to run at 2 AM",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Windows Task Scheduler PowerShell cmdlets are well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Register-ScheduledTask. (Risk: Low, Time: Fast)\n"
        "Option B: shell with schtasks /create. (Risk: Low, but cmd-style syntax)\n"
        "Selection: Option A --- PowerShell cmdlets are more readable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Scheduled task 'DailyBackup' registered to run at 2 AM daily.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$action = New-ScheduledTaskAction -Execute \'powershell.exe\' -Argument \'-File C:\\\\Users\\\\treyd\\\\scripts\\\\backup.ps1\'; $trigger = New-ScheduledTaskTrigger -Daily -At 2am; Register-ScheduledTask -TaskName \'DailyBackup\' -Action $action -Trigger $trigger -Description \'Daily backup at 2 AM\'"}'),

    # 3379: ANSWER --- explain what an API gateway is
    _tc(3379, "What is an API gateway?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- API gateway is a stable architecture pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for latest API gateway products. (Risk: Unnecessary for concept explanation)\n"
        "Selection: Option A --- API gateway pattern is well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: An **API gateway** is a server that sits between clients and your backend services, acting as a single entry point for all API requests.\n\n**What it does:**\n- **Request routing**: Directs `/users` to the user service, `/orders` to the order service\n- **Authentication**: Validates API keys, JWT tokens, OAuth before forwarding\n- **Rate limiting**: Prevents abuse by throttling requests per client\n- **Load balancing**: Distributes traffic across service instances\n- **Response caching**: Caches frequent responses to reduce backend load\n- **Protocol translation**: Accepts REST from clients, talks gRPC to internal services\n- **Request/response transformation**: Modify headers, aggregate responses from multiple services\n\n**Popular options:**\n- **Kong**: Open-source, plugin-based, runs on NGINX\n- **AWS API Gateway**: Managed, integrates with Lambda\n- **Envoy**: High-performance proxy, used in service meshes (Istio)\n- **NGINX**: Can serve as a lightweight API gateway with proper config\n\nIn a microservices architecture, an API gateway prevents clients from needing to know about every individual service."),
]
