"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 15).

Nums 3280-3299 (20 examples).
Focus: data processing, automation, cross-tool workflows, power user requests.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3280: code_execute --- flatten a nested list
    _tc(3280, "Flatten this nested list: [[1, 2], [3, [4, 5]], [6]]",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- recursive list flattening is a core Python pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with recursive flatten function. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute using itertools.chain. (Risk: Low, but only handles one level)\n"
        "Selection: Option A --- recursive approach handles arbitrary nesting depth.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns [1, 2, 3, 4, 5, 6].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def flatten(lst):\\n    result = []\\n    for item in lst:\\n        if isinstance(item, list):\\n            result.extend(flatten(item))\\n        else:\\n            result.append(item)\\n    return result\\n\\nnested = [[1, 2], [3, [4, 5]], [6]]\\nprint(flatten(nested))"}'),

    # 3281: shell --- find duplicate files
    _tc(3281, "Find duplicate files in my Downloads folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file system contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell grouping files by size to find candidates. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with hashlib for exact duplicate detection. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- size-based grouping is a fast first pass.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of files sharing the same size, sorted by size descending.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File -Recurse | Group-Object Length | Where-Object { $_.Count -gt 1 } | ForEach-Object { $_.Group | Select-Object FullName, @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,2)}} } | Sort-Object SizeMB -Descending | Select-Object -First 20 | Format-Table -AutoSize"}'),

    # 3282: web_search --- debugging help
    _tc(3282, "How do I fix the CORS error 'Access-Control-Allow-Origin' in FastAPI?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- FastAPI CORS middleware is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for FastAPI CORS fix with current best practices. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, but might miss recent API changes)\n"
        "Selection: Option A --- searching confirms current middleware syntax.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns results showing CORSMiddleware setup with allow_origins.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "FastAPI CORS middleware Access-Control-Allow-Origin fix 2025", "max_results": 5}'),

    # 3283: file_write --- create a docker-compose.yml
    _tc(3283, "Create a docker-compose file with PostgreSQL and Redis",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- docker-compose syntax for Postgres + Redis is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with docker-compose v3.9 spec. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for latest compose examples. (Risk: Unnecessary for standard services)\n"
        "Selection: Option A --- standard Postgres + Redis compose is well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File docker-compose.yml created with Postgres 16, Redis 7, and named volume.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "docker-compose.yml", "content": "version: \\"3.9\\"\\n\\nservices:\\n  db:\\n    image: postgres:16\\n    environment:\\n      POSTGRES_USER: app\\n      POSTGRES_PASSWORD: secret\\n      POSTGRES_DB: appdb\\n    ports:\\n      - \\"5432:5432\\"\\n    volumes:\\n      - pgdata:/var/lib/postgresql/data\\n\\n  redis:\\n    image: redis:7-alpine\\n    ports:\\n      - \\"6379:6379\\"\\n\\nvolumes:\\n  pgdata:\\n"}'),

    # 3284: multi-step --- read JSON, process, write CSV
    _tc(3284, "Convert my data.json to a CSV file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file contents are unknown, conversion logic is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read data.json first, then code_execute for conversion. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute to read and convert in one shot. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- reading first lets me verify the JSON structure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: data.json contains an array of objects with consistent keys.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "data.json"}'),

    # 3285: system_control --- open Spotify
    _tc(3285, "Open Spotify",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Spotify is a known application, launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch spotify. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process spotify. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "spotify"}'),

    # 3286: shell --- disk I/O stats
    _tc(3286, "Show me disk I/O statistics",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk I/O counters are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Counter for disk read/write rates. (Risk: Low, Time: ~1s sample)\n"
        "Option B: system_map for storage overview. (Risk: Low, but less I/O detail)\n"
        "Selection: Option A --- performance counters give live read/write rates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns disk reads/sec and writes/sec for each physical disk.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Counter -Counter \'\\\\PhysicalDisk(*)\\\\Disk Reads/sec\', \'\\\\PhysicalDisk(*)\\\\Disk Writes/sec\' -SampleInterval 1 -MaxSamples 1 | Select-Object -ExpandProperty CounterSamples | Select-Object Path, CookedValue | Format-Table -AutoSize"}'),

    # 3287: ANSWER --- explain middleware
    _tc(3287, "What is middleware in web development?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- middleware is a stable, well-defined concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for updated definitions. (Risk: Unnecessary for stable concept)\n"
        "Selection: Option A --- middleware definition is well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Middleware** is code that sits between the incoming request and your route handler, processing requests and responses as they pass through. Think of it as a pipeline of functions that each request flows through.\n\nCommon uses: authentication (reject unauthenticated requests before they reach your routes), logging (record every request), CORS headers (add cross-origin headers to every response), rate limiting (block excessive requests), and compression (gzip response bodies).\n\nIn FastAPI: `@app.middleware(\"http\")`. In Express: `app.use()`. Middleware runs in order --- the sequence matters."),

    # 3288: code_execute --- date arithmetic
    _tc(3288, "How many days until December 25, 2026?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- date arithmetic is deterministic, but depends on today's date\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with datetime delta calculation. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual day counting. (Risk: High, error-prone)\n"
        "Selection: Option A --- Python datetime handles leap years and month lengths correctly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately 294 days (from early March 2026).\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date(2026, 3, 6)\\nchristmas = date(2026, 12, 25)\\ndelta = (christmas - today).days\\nprint(f\\"Days until Christmas: {delta}\\")"}'),

    # 3289: clipboard --- copy code snippet
    _tc(3289, "Copy this code to my clipboard: print('Hello, World!')",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- clipboard copy action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy with the exact text. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Set-Clipboard. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- clipboard tool is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Text copied to system clipboard successfully.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "print(\'Hello, World!\')"}'),

    # 3290: shell --- check Python packages installed
    _tc(3290, "Is PyTorch installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip show torch. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with import check. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- pip show gives version and location details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns torch package info if installed, or error message if not.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip show torch 2>$null; if ($LASTEXITCODE -ne 0) { echo \'PyTorch is not installed\' }"}'),

    # 3291: multi-step --- 3-step dev workflow: lint, test, commit
    _tc(3291, "Lint my code, run tests, and if everything passes, commit",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- lint/test results are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Sequential pipeline: flake8 lint, pytest, then git commit. (Risk: Low, Time: Moderate)\n"
        "Option B: Single shell command chaining all three. (Risk: Medium, harder to debug failures)\n"
        "Selection: Option A --- step-by-step lets me stop if lint or tests fail.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: flake8 returns 0 errors on sovereign_titan.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -m flake8 sovereign_titan/ --count --max-line-length=120 --statistics"}'),

    # 3292: system_map --- list printers
    _tc(3292, "What printers are available on my computer?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed printers are system-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map with printers query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Printer. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map is the dedicated hardware query tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of installed printers with names and status.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "printers"}'),

    # 3293: web_fetch --- API endpoint
    _tc(3293, "Get the list of GitHub trending repositories",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- trending repos change daily\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the GitHub trending page. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for GitHub trending. (Risk: Low, but less structured)\n"
        "Selection: Option A --- direct page fetch gives the full trending list.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns HTML/markdown of today's trending repositories.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://github.com/trending"}'),

    # 3294: shell --- clear DNS cache
    _tc(3294, "Clear my DNS cache",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Clear-DnsClientCache is standard PowerShell\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Clear-DnsClientCache. (Risk: Low, Time: Instant)\n"
        "Option B: shell with ipconfig /flushdns. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- PowerShell cmdlet is idiomatic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DNS cache cleared, confirmation message printed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Clear-DnsClientCache; echo \'DNS cache cleared successfully\'"}'),

    # 3295: calculator --- BMI calculation
    _tc(3295, "Calculate my BMI. I'm 180cm tall and weigh 75kg",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- BMI = weight / height^2 is a fixed formula\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with 75 / 1.80^2. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with categorization logic. (Risk: Low, but overkill)\n"
        "Selection: Option A --- simple arithmetic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 23.15 (normal range).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "75 / (1.80 ** 2)"}'),

    # 3296: file_read --- read multiple specific lines
    _tc(3296, "Show me lines 50-60 of my Python script",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file exists, but contents are unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read with start_line and end_line parameters. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content and Select-Object. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read supports line range natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 11 lines (50 through 60) of main.py.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "main.py", "start_line": 50, "end_line": 60}'),

    # 3297: shell --- check open file handles
    _tc(3297, "What files does Python currently have open?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process file handles are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell querying Python process modules. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with /proc-style introspection. (Risk: Medium, Windows differs)\n"
        "Selection: Option A --- PowerShell Get-Process modules is the Windows way.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of DLLs and files loaded by Python process.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python -ErrorAction SilentlyContinue | ForEach-Object { $_.Modules | Select-Object FileName } | Select-Object -First 20"}'),

    # 3298: ANSWER --- explain SSH keys
    _tc(3298, "How do SSH keys work?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- SSH key authentication is a stable cryptographic concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for updated SSH docs. (Risk: Unnecessary for stable concept)\n"
        "Selection: Option A --- SSH key mechanics are well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: SSH keys use **asymmetric cryptography** --- a pair of mathematically linked keys:\n\n1. **Private key** stays on your machine (`~/.ssh/id_ed25519`) --- never share it\n2. **Public key** goes on the server (`~/.ssh/authorized_keys`) --- safe to share\n\nWhen you connect: the server sends a challenge encrypted with your public key. Only your private key can decrypt it. If you answer correctly, you're authenticated --- no password needed.\n\nGenerate a pair: `ssh-keygen -t ed25519`. Copy the public key to a server: `ssh-copy-id user@server`. Ed25519 is preferred over RSA for being faster and more secure with shorter keys."),

    # 3299: multi-step --- check system health
    _tc(3299, "Give me an overall system health report",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system metrics are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with combined CPU, RAM, disk query. (Risk: Low, Time: Fast)\n"
        "Option B: Multiple separate system_map queries. (Risk: Low, Time: Slower with multiple calls)\n"
        "Selection: Option A --- single PowerShell command gathers all metrics at once.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU percentage, RAM used/total in GB, and disk free space.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $os = Get-CimInstance Win32_OperatingSystem; $ram_used = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB, 2); $ram_total = [math]::Round($os.TotalVisibleMemorySize/1MB, 2); $disk = Get-PSDrive C; $disk_free = [math]::Round($disk.Free/1GB, 2); echo \\"CPU: ${cpu}%\\"; echo \\"RAM: ${ram_used}/${ram_total} GB\\"; echo \\"Disk C: ${disk_free} GB free\\""}'),
]
