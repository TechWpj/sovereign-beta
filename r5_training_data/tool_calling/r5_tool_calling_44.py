"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 44).

Nums 3860-3879 (20 examples).
Focus: advanced shell commands, system admin, process management.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3860: find process by port
    _tc(3860, "What's running on port 8000?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process/port binding is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection filtered to port 8000. (Risk: Low, Time: Fast)\n"
        "Option B: shell with netstat -ano | findstr 8000. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell cmdlet gives process name and command line directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns owning process PID, name, and command line for port 8000.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -LocalPort 8000 | Select-Object LocalPort, OwningProcess, @{N='Name';E={(Get-Process -Id $_.OwningProcess).ProcessName}}, @{N='CommandLine';E={(Get-CimInstance Win32_Process -Filter \\\"ProcessId=$($_.OwningProcess)\\\").CommandLine}} | Format-List\"}"),

    # 3861: monitor a directory for changes
    _tc(3861, "Watch the src folder for file changes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- filesystem events are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with FileSystemWatcher and Register-ObjectEvent. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with watchdog library. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- FileSystemWatcher is built into .NET and works without extra dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Registers a watcher event on src/ and returns the event subscription ID.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$watcher = New-Object IO.FileSystemWatcher; $watcher.Path = 'src'; $watcher.IncludeSubdirectories = $true; $watcher.EnableRaisingEvents = $true; Register-ObjectEvent $watcher Changed -Action { Write-Host \\\"Changed: $($Event.SourceEventArgs.FullPath)\\\" } | Select-Object Id; echo 'Watching src/ for changes...'\"}"),

    # 3862: rsync/copy with progress
    _tc(3862, "Copy the project to a backup drive",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- robocopy is a standard Windows tool\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with robocopy /MIR excluding cache dirs. (Risk: Low, Time: Medium)\n"
        "Option B: shell with Copy-Item -Recurse. (Risk: Low, no progress or exclusion control)\n"
        "Selection: Option A --- robocopy gives mirroring, exclusions, and summary statistics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Mirrors the project to D:\\backups with file/byte counts and speed.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"robocopy C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign D:\\\\backups\\\\sovereign_20250307 /MIR /XD node_modules .venv __pycache__ .git /NP /NFL /NDL\"}"),

    # 3863: check which process has a file locked
    _tc(3863, "Something has model.gguf locked, find out what",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file lock holders are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process filtering for model-related or python processes. (Risk: Low, Time: Fast)\n"
        "Option B: shell with handle.exe from Sysinternals. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- filtering Get-Process for likely lock holders avoids external tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns python.exe as the process holding the model file lock.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Where-Object { $_.Modules.FileName -like '*model*' -or $_.Name -eq 'python' } | Select-Object Id, ProcessName, @{N='Handles';E={$_.HandleCount}} | Format-Table\"}"),

    # 3864: check TCP connections for a process
    _tc(3864, "Show me all network connections from Chrome",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- active network connections are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection filtered to Chrome PIDs with DNS reverse lookup. (Risk: Low, Time: Medium)\n"
        "Option B: shell with netstat -b filtered to chrome. (Risk: Low, requires admin)\n"
        "Selection: Option A --- PowerShell pipeline gives per-connection hostname resolution.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns established connections with remote IPs, ports, and hostnames.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$pids = (Get-Process chrome -ErrorAction SilentlyContinue).Id; Get-NetTCPConnection | Where-Object { $pids -contains $_.OwningProcess -and $_.State -eq 'Established' } | Select-Object RemoteAddress, RemotePort, @{N='Remote';E={try{[System.Net.Dns]::GetHostEntry($_.RemoteAddress).HostName}catch{$_.RemoteAddress}}} | Select-Object -First 10 | Format-Table\"}"),

    # 3865: check memory usage by process
    _tc(3865, "Which processes are using the most memory?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process memory usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process sorted by WorkingSet64 descending. (Risk: Low, Time: Fast)\n"
        "Option B: system_map with process query. (Risk: Low, less granular)\n"
        "Selection: Option A --- PowerShell gives precise per-process memory in MB.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 8 processes by memory usage with PID and MB.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 8 Name, Id, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB)}} | Format-Table\"}"),

    # 3866: batch file operations
    _tc(3866, "Move all .log files from the project root to the logs folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file move operations are standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem + Move-Item with count reporting. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Move-Item *.log logs/ directly. (Risk: Low, no count feedback)\n"
        "Selection: Option A --- capturing the file list first provides an accurate count.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the number of .log files moved to logs/.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$files = Get-ChildItem *.log; if ($files) { Move-Item *.log logs/ -Force; \\\"Moved $($files.Count) log files to logs/\\\" } else { 'No .log files found' }\"}"),

    # 3867: check certificate expiry dates
    _tc(3867, "When do my local SSL certificates expire?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- certificate expiry dates are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem Cert: filtered to <90 days. (Risk: Low, Time: Fast)\n"
        "Option B: shell with certutil. (Risk: Low, verbose output)\n"
        "Selection: Option A --- PowerShell cert store query gives clean expiry data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns certificates expiring within 90 days with subject and days remaining.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem Cert:\\\\LocalMachine\\\\My, Cert:\\\\CurrentUser\\\\My | Where-Object NotAfter -lt (Get-Date).AddDays(90) | Select-Object Subject, NotAfter, @{N='DaysLeft';E={($_.NotAfter - (Get-Date)).Days}} | Format-Table\"}"),

    # 3868: run a database query
    _tc(3868, "How many records are in each table in the SQLite database?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- database contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with sqlite3 to iterate tables and COUNT(*). (Risk: Low, Time: Fast)\n"
        "Option B: shell with sqlite3 CLI. (Risk: Medium, may not be installed on Windows)\n"
        "Selection: Option A --- Python sqlite3 is stdlib and produces formatted output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table names with row counts sorted by count descending.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ntables = conn.execute(\\\"SELECT name FROM sqlite_master WHERE type='table'\\\").fetchall()\\ncounts = {}\\nfor (table,) in tables:\\n    count = conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]\\n    counts[table] = count\\nconn.close()\\n'\\\\n'.join(f'{t}: {c:,} rows' for t, c in sorted(counts.items(), key=lambda x: -x[1]))\"}"),

    # 3869: check node version
    _tc(3869, "What versions of Node and npm do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed software versions are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with node --version and npm --version. (Risk: Low, Time: Fast)\n"
        "Option B: shell with nvm list. (Risk: Medium, nvm may not be installed)\n"
        "Selection: Option A --- direct version flags work regardless of version manager.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Node.js and npm version strings.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"node --version; npm --version\"}"),

    # 3870: find recently modified files
    _tc(3870, "Show me files changed in the last hour",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file modification times are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem filtered by LastWriteTime > 1 hour ago. (Risk: Low, Time: Fast)\n"
        "Option B: shell with forfiles /D. (Risk: Low, less flexible time filtering)\n"
        "Selection: Option A --- PowerShell Where-Object with AddHours(-1) gives precise time filtering.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recently modified files with timestamps and paths.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem sovereign_titan/ -Recurse -File | Where-Object LastWriteTime -gt (Get-Date).AddHours(-1) | Select-Object @{N='Modified';E={$_.LastWriteTime.ToString('HH:mm')}}, FullName | Format-Table\"}"),

    # 3871: create a cron-like recurring task
    _tc(3871, "Run a health check script every 5 minutes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Task Scheduler API is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Register-ScheduledTask using repetition interval. (Risk: Low, Time: Fast)\n"
        "Option B: shell with schtasks /create. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell cmdlets give full control over trigger repetition.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates TitanHealthCheck task running every 5 minutes indefinitely.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$action = New-ScheduledTaskAction -Execute 'python' -Argument 'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\health_check.py'\\n$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration ([TimeSpan]::MaxValue)\\nRegister-ScheduledTask -TaskName 'TitanHealthCheck' -Action $action -Trigger $trigger\"}"),

    # 3872: export environment variables
    _tc(3872, "Export my current environment variables to a file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- environment variable state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem Env: piped to Out-File. (Risk: Low, Time: Fast)\n"
        "Option B: shell with set > env.txt via cmd. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell Env: drive gives sorted, formatted output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Writes all environment variables to env_export.txt and reports file size.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem Env: | Sort-Object Name | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value } | Out-File env_export.txt; (Get-Item env_export.txt).Length / 1KB\"}"),

    # 3873: test an API endpoint
    _tc(3873, "Test if my Titan API is responding correctly",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- API health is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib to GET /v1/models. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Invoke-RestMethod. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python gives response time measurement and JSON parsing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns HTTP 200, response time in ms, and model list.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json, time\\nstart = time.time()\\ntry:\\n    resp = urllib.request.urlopen('http://localhost:8000/v1/models', timeout=5)\\n    data = json.loads(resp.read())\\n    elapsed = (time.time() - start) * 1000\\n    models = [m['id'] for m in data.get('data', [])]\\n    f'Status: {resp.status} OK\\\\nResponse time: {elapsed:.0f}ms\\\\nModels: {models}'\\nexcept Exception as e:\\n    f'Error: {e}'\"}"),

    # 3874: compress images in bulk
    _tc(3874, "Compress all PNG images in the assets folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes and contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PIL optimize=True on each PNG. (Risk: Low, Time: Medium)\n"
        "Option B: shell with an external tool like pngquant. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- PIL is already installed and handles lossless PNG optimization.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of compressed files and total bytes saved.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimport glob, os\\ntotal_saved = 0\\ncount = 0\\nfor f in glob.glob('assets/*.png'):\\n    img = Image.open(f)\\n    old_size = os.path.getsize(f)\\n    img.save(f, optimize=True)\\n    new_size = os.path.getsize(f)\\n    total_saved += old_size - new_size\\n    count += 1\\nf'Compressed {count} PNG files, saved {total_saved//1024} KB total'\"}"),

    # 3875: check git blame
    _tc(3875, "Who last modified line 342 of react.py?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git history is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git blame -L for the specific line range. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git log -L for line history. (Risk: Low, more verbose)\n"
        "Selection: Option A --- git blame -L gives author, date, and commit for each line.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns author name, date, and commit hash for lines 340-345.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git blame -L 340,345 sovereign_titan/agents/react.py --date=short\"}"),

    # 3876: check system PATH order
    _tc(3876, "Show my PATH in order of priority",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- PATH variable is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to split PATH on semicolons with numbered output. (Risk: Low, Time: Fast)\n"
        "Option B: shell with $env:PATH raw. (Risk: Low, hard to read without splitting)\n"
        "Selection: Option A --- splitting and numbering shows priority order clearly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns numbered list of PATH entries in priority order.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$i = 1; $env:PATH -split ';' | Where-Object { $_ } | ForEach-Object { \\\"$i. $_\\\"; $i++ }\"}"),

    # 3877: multi-step: diagnose slow startup
    _mt(3877, "My server is starting slowly, help me figure out why",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- startup timing is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Measure total import time first, then profile individual imports. (Risk: Low, Time: Medium)\n"
        "Option B: Jump straight to import profiling. (Risk: Low, misses overall baseline)\n"
        "Selection: Option A --- measuring the baseline first quantifies the problem.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total import time in seconds for create_enhanced_titan.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Measure-Command { python -c 'from sovereign_titan.cli.entry import create_enhanced_titan' } | Select-Object TotalSeconds\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: TotalSeconds\n------------\n      8.4200<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- individual import times are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python -X importtime to profile per-module overhead. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with manual import timing. (Risk: Medium, less accurate)\n"
        "Selection: Option A --- -X importtime is the built-in profiler for this exact problem.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 5 slowest imports with self and cumulative times.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -X importtime -c 'from sovereign_titan.cli.entry import create_enhanced_titan' 2>&1 | Select-String 'sovereign_titan|llama_cpp|torch|sentence' | Sort-Object { [int]($_ -replace '.*self \\\\[(\\\\d+)\\\\].*','$1') } -Descending | Select-Object -First 5\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: import time:    2800000 |    4500000 |   sovereign_titan.cognitive.model_nexus\nimport time:    1500000 |    2200000 |   sovereign_titan.routing.embeddings\nimport time:     850000 |    1200000 |     llama_cpp\nimport time:     420000 |     680000 |     sentence_transformers\nimport time:     310000 |     450000 |     torch<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **Startup takes 8.4 seconds.** Bottlenecks:\n\n| Module | Self Time | Total |\n|--------|----------|-------|\n| model_nexus | 2.8s | 4.5s |\n| embeddings | 1.5s | 2.2s |\n| llama_cpp | 0.85s | 1.2s |\n| sentence_transformers | 0.42s | 0.68s |\n| torch | 0.31s | 0.45s |\n\nModel loading (4.5s) and embeddings (2.2s) dominate. Fix: lazy-load these modules so they initialize on first use, not at import time.\n"
        "<|im_end|>"),

    # 3878: test network connectivity
    _tc(3878, "Test if I can reach the Lambda Labs API",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network reachability is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib to test the API endpoint. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Test-Connection. (Risk: Low, only tests ICMP not HTTP)\n"
        "Selection: Option A --- HTTP request tests the actual API endpoint, not just ICMP.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns HTTP status code and response time; likely 403 without API key.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, time\\nurl = 'https://cloud.lambdalabs.com/api/v1/instances'\\nstart = time.time()\\ntry:\\n    req = urllib.request.Request(url)\\n    resp = urllib.request.urlopen(req, timeout=10)\\n    elapsed = (time.time() - start) * 1000\\n    f'Lambda Labs API: {resp.status} ({elapsed:.0f}ms)'\\nexcept urllib.error.HTTPError as e:\\n    elapsed = (time.time() - start) * 1000\\n    f'Lambda Labs API: {e.code} {e.reason} ({elapsed:.0f}ms) --- likely needs API key'\\nexcept Exception as e:\\n    f'Error: {e}'\"}"),

    # 3879: regex test
    _tc(3879, "Test if this regex matches email addresses: [a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- regex matching results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with re.fullmatch against a test suite. (Risk: Low, Time: Fast)\n"
        "Option B: shell with grep test. (Risk: Medium, less control over test cases)\n"
        "Selection: Option A --- Python re module with test cases gives PASS/FAIL per case.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PASS/FAIL for 8 test cases; the space-in-email case may fail.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import re\\npattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}'\\ntests = [\\n    ('user@example.com', True),\\n    ('first.last@company.org', True),\\n    ('user+tag@gmail.com', True),\\n    ('a@b.co', True),\\n    ('invalid@', False),\\n    ('@nodomain.com', False),\\n    ('no spaces@test.com', False),\\n    ('user@.com', False),\\n]\\nresults = []\\nfor email, expected in tests:\\n    match = bool(re.fullmatch(pattern, email))\\n    status = 'PASS' if match == expected else 'FAIL'\\n    results.append(f'{status}: {email} (expected={expected}, got={match})')\\n'\\\\n'.join(results)\"}"),
]
