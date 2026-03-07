"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 44).

Nums 3860-3879 (20 examples).
Focus: advanced shell commands, system admin, process management.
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

    # 3860: find process by port
    _tc(3860, "What's running on port 8000?",
        "THOUGHT: G:find process on port 8000 | H:none | N:port lookup | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -LocalPort 8000 | Select-Object LocalPort, OwningProcess, @{N='Name';E={(Get-Process -Id $_.OwningProcess).ProcessName}}, @{N='CommandLine';E={(Get-CimInstance Win32_Process -Filter \\\"ProcessId=$($_.OwningProcess)\\\").CommandLine}} | Format-List\"}\n"
        "OBSERVATION: LocalPort   : 8000\nOwningProcess: 12456\nName         : python\nCommandLine  : python -m sovereign_titan --api\n"
        "ANSWER: Port 8000 is used by **python** (PID 12456) — that's your Sovereign Titan API server."),

    # 3861: monitor a directory for changes
    _tc(3861, "Watch the src folder for file changes",
        "THOUGHT: G:watch directory for changes | H:src folder | N:filesystem monitor | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$watcher = New-Object IO.FileSystemWatcher; $watcher.Path = 'src'; $watcher.IncludeSubdirectories = $true; $watcher.EnableRaisingEvents = $true; Register-ObjectEvent $watcher Changed -Action { Write-Host \\\"Changed: $($Event.SourceEventArgs.FullPath)\\\" } | Select-Object Id; echo 'Watching src/ for changes...'\"}\n"
        "OBSERVATION: Id\n--\n1\nWatching src/ for changes...\n"
        "ANSWER: File watcher active on `src/` — you'll see notifications when files change. Stop with `Unregister-Event 1`."),

    # 3862: rsync/copy with progress
    _tc(3862, "Copy the project to a backup drive",
        "THOUGHT: G:backup project to drive | H:project dir | N:robocopy | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"robocopy C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign D:\\\\backups\\\\sovereign_20250307 /MIR /XD node_modules .venv __pycache__ .git /NP /NFL /NDL\"}\n"
        "OBSERVATION: -------------------------------------------------------------------------------\n   ROBOCOPY     ::     Robust File Copy for Windows\n\n  Dirs :       125     42      0      0      83\n Files :      2400    180      0      0    2220\n Bytes :   15.2 g  420.0 m      0      0   14.8 g\n Speed :  850 MB/sec\n"
        "ANSWER: Backup complete to `D:\\backups\\sovereign_20250307`:\n- 2,400 files (180 new/updated)\n- 15.2 GB mirrored at 850 MB/s\n- Excluded: node_modules, .venv, __pycache__, .git"),

    # 3863: check which process has a file locked
    _tc(3863, "Something has model.gguf locked, find out what",
        "THOUGHT: G:find file lock holder | H:locked file | N:handle check | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Where-Object { $_.Modules.FileName -like '*model*' -or $_.Name -eq 'python' } | Select-Object Id, ProcessName, @{N='Handles';E={$_.HandleCount}} | Format-Table\"}\n"
        "OBSERVATION:   Id ProcessName Handles\n   -- ----------- -------\n12456 python         1420\n"
        "ANSWER: **python** (PID 12456) has the model file locked — that's your Titan server which has the GGUF memory-mapped. Stop the server first if you need to replace the model file."),

    # 3864: check TCP connections for a process
    _tc(3864, "Show me all network connections from Chrome",
        "THOUGHT: G:Chrome network connections | H:none | N:process connections | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$pids = (Get-Process chrome -ErrorAction SilentlyContinue).Id; Get-NetTCPConnection | Where-Object { $pids -contains $_.OwningProcess -and $_.State -eq 'Established' } | Select-Object RemoteAddress, RemotePort, @{N='Remote';E={try{[System.Net.Dns]::GetHostEntry($_.RemoteAddress).HostName}catch{$_.RemoteAddress}}} | Select-Object -First 10 | Format-Table\"}\n"
        "OBSERVATION: RemoteAddress    RemotePort Remote\n-------------    ---------- ------\n140.82.112.4           443 github.com\n162.159.135.234        443 discord.com\n142.250.80.14          443 www.google.com\n151.101.1.69           443 cdn.jsdelivr.net\n"
        "ANSWER: Chrome's active connections:\n\n| Remote Host | Port |\n|-------------|------|\n| github.com | 443 |\n| discord.com | 443 |\n| www.google.com | 443 |\n| cdn.jsdelivr.net | 443 |\n\nAll HTTPS (port 443) — normal browsing traffic."),

    # 3865: check memory usage by process
    _tc(3865, "Which processes are using the most memory?",
        "THOUGHT: G:top memory consumers | H:none | N:process memory | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 8 Name, Id, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB)}} | Format-Table\"}\n"
        "OBSERVATION: Name      Id  MemMB\n----      --  -----\npython 12456   2048\nchrome  8900   1200\nchrome  8905    450\nchrome  8910    380\ndiscord 14200    890\nsteam   23400    650\nCode     5500    520\nsvchost  1040    180\n"
        "ANSWER: Top memory consumers:\n\n| Process | PID | Memory |\n|---------|-----|--------|\n| Python (Titan) | 12456 | 2,048 MB |\n| Chrome (main) | 8900 | 1,200 MB |\n| Discord | 14200 | 890 MB |\n| Steam | 23400 | 650 MB |\n| VS Code | 5500 | 520 MB |\n\nChrome has 3 processes totaling ~2 GB. Python (Titan) uses 2 GB for model inference."),

    # 3866: batch file operations
    _tc(3866, "Move all .log files from the project root to the logs folder",
        "THOUGHT: G:move log files to logs dir | H:project root | N:move files | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$files = Get-ChildItem *.log; if ($files) { Move-Item *.log logs/ -Force; \\\"Moved $($files.Count) log files to logs/\\\" } else { 'No .log files found' }\"}\n"
        "OBSERVATION: Moved 4 log files to logs/\n"
        "ANSWER: Moved **4 .log files** to the `logs/` directory."),

    # 3867: check certificate expiry dates
    _tc(3867, "When do my local SSL certificates expire?",
        "THOUGHT: G:check local cert expiry | H:none | N:cert store query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem Cert:\\\\LocalMachine\\\\My, Cert:\\\\CurrentUser\\\\My | Where-Object NotAfter -lt (Get-Date).AddDays(90) | Select-Object Subject, NotAfter, @{N='DaysLeft';E={($_.NotAfter - (Get-Date)).Days}} | Format-Table\"}\n"
        "OBSERVATION: Subject           NotAfter              DaysLeft\n-------           --------              --------\nCN=localhost      6/15/2025 12:00:00 AM       99\n"
        "ANSWER: One certificate expiring within 90 days:\n\n| Certificate | Expires | Days Left |\n|------------|---------|----------|\n| CN=localhost | June 15, 2025 | 99 days |\n\nYou have time, but consider renewing before it expires."),

    # 3868: run a database query
    _tc(3868, "How many records are in each table in the SQLite database?",
        "THOUGHT: G:count records per table | H:SQLite DB | N:SQL query | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ntables = conn.execute(\\\"SELECT name FROM sqlite_master WHERE type='table'\\\").fetchall()\\ncounts = {}\\nfor (table,) in tables:\\n    count = conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]\\n    counts[table] = count\\nconn.close()\\n'\\\\n'.join(f'{t}: {c:,} rows' for t, c in sorted(counts.items(), key=lambda x: -x[1]))\"}\n"
        "OBSERVATION: users: 1,500 rows\\nevents: 12,340 rows\\nsessions: 8,200 rows\\nsettings: 45 rows\\nmigrations: 12 rows\n"
        "ANSWER: Database table sizes:\n\n| Table | Rows |\n|-------|------|\n| events | 12,340 |\n| sessions | 8,200 |\n| users | 1,500 |\n| settings | 45 |\n| migrations | 12 |"),

    # 3869: check node version
    _tc(3869, "What versions of Node and npm do I have?",
        "THOUGHT: G:Node and npm versions | H:none | N:version check | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"node --version; npm --version\"}\n"
        "OBSERVATION: v22.14.0\n10.5.0\n"
        "ANSWER: **Node.js v22.14.0** (LTS) with **npm 10.5.0**."),

    # 3870: find recently modified files
    _tc(3870, "Show me files changed in the last hour",
        "THOUGHT: G:recently modified files | H:project | N:time-based search | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem sovereign_titan/ -Recurse -File | Where-Object LastWriteTime -gt (Get-Date).AddHours(-1) | Select-Object @{N='Modified';E={$_.LastWriteTime.ToString('HH:mm')}}, FullName | Format-Table\"}\n"
        "OBSERVATION: Modified FullName\n-------- --------\n15:30    C:\\...\\sovereign_titan\\agents\\prompts.py\n15:45    C:\\...\\sovereign_titan\\agents\\react.py\n16:02    C:\\...\\sovereign_titan\\tools\\registry.py\n"
        "ANSWER: Files modified in the last hour:\n\n| Time | File |\n|------|------|\n| 3:30 PM | agents/prompts.py |\n| 3:45 PM | agents/react.py |\n| 4:02 PM | tools/registry.py |"),

    # 3871: create a cron-like recurring task
    _tc(3871, "Run a health check script every 5 minutes",
        "THOUGHT: G:schedule recurring health check | H:none | N:scheduled task | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$action = New-ScheduledTaskAction -Execute 'python' -Argument 'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\health_check.py'\\n$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration ([TimeSpan]::MaxValue)\\nRegister-ScheduledTask -TaskName 'TitanHealthCheck' -Action $action -Trigger $trigger\"}\n"
        "OBSERVATION: TaskPath TaskName           State\n-------- --------           -----\n\\        TitanHealthCheck   Ready\n"
        "ANSWER: Health check scheduled — runs every **5 minutes** indefinitely. Delete with `Unregister-ScheduledTask TitanHealthCheck`."),

    # 3872: export environment variables
    _tc(3872, "Export my current environment variables to a file",
        "THOUGHT: G:export env vars | H:none | N:save to file | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem Env: | Sort-Object Name | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value } | Out-File env_export.txt; (Get-Item env_export.txt).Length / 1KB\"}\n"
        "OBSERVATION: 8.5\n"
        "ANSWER: Exported all environment variables to `env_export.txt` (8.5 KB). Contains PATH, HOME, and all other env vars."),

    # 3873: test an API endpoint
    _tc(3873, "Test if my Titan API is responding correctly",
        "THOUGHT: G:test Titan API health | H:API on port 8000 | N:HTTP request | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json, time\\nstart = time.time()\\ntry:\\n    resp = urllib.request.urlopen('http://localhost:8000/v1/models', timeout=5)\\n    data = json.loads(resp.read())\\n    elapsed = (time.time() - start) * 1000\\n    models = [m['id'] for m in data.get('data', [])]\\n    f'Status: {resp.status} OK\\\\nResponse time: {elapsed:.0f}ms\\\\nModels: {models}'\\nexcept Exception as e:\\n    f'Error: {e}'\"}\n"
        "OBSERVATION: Status: 200 OK\\nResponse time: 15ms\\nModels: ['qwen2.5-14b-instruct']\n"
        "ANSWER: Titan API is **healthy**:\n\n| Check | Result |\n|-------|--------|\n| Status | 200 OK |\n| Response time | 15ms |\n| Model | qwen2.5-14b-instruct |"),

    # 3874: compress images in bulk
    _tc(3874, "Compress all PNG images in the assets folder",
        "THOUGHT: G:bulk compress PNGs | H:assets directory | N:image compression | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimport glob, os\\ntotal_saved = 0\\ncount = 0\\nfor f in glob.glob('assets/*.png'):\\n    img = Image.open(f)\\n    old_size = os.path.getsize(f)\\n    img.save(f, optimize=True)\\n    new_size = os.path.getsize(f)\\n    total_saved += old_size - new_size\\n    count += 1\\nf'Compressed {count} PNG files, saved {total_saved//1024} KB total'\"}\n"
        "OBSERVATION: Compressed 18 PNG files, saved 2450 KB total\n"
        "ANSWER: Compressed **18 PNG files** — saved **2.4 MB** total (lossless optimization)."),

    # 3875: check git blame
    _tc(3875, "Who last modified line 342 of react.py?",
        "THOUGHT: G:git blame for specific line | H:git repo | N:blame | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git blame -L 340,345 sovereign_titan/agents/react.py --date=short\"}\n"
        "OBSERVATION: abc1234 (Trey D 2025-03-05 340)     async def run(self, user_input: str, *, context=None):\nabc1234 (Trey D 2025-03-05 341)         \"\"\"Run the ReAct agent loop.\"\"\"\nabc1234 (Trey D 2025-03-05 342)         # TODO: Add timeout for long-running tools\nabc1234 (Trey D 2025-03-05 343)         max_iterations = self.config.max_iterations\nabc1234 (Trey D 2025-03-05 344)         conversation = []\nabc1234 (Trey D 2025-03-05 345)         observation_count = 0\n"
        "ANSWER: Line 342 was last modified by **Trey D** on **March 5, 2025** (commit abc1234). It's the TODO comment about adding tool timeouts."),

    # 3876: check system PATH order
    _tc(3876, "Show my PATH in order of priority",
        "THOUGHT: G:PATH order | H:none | N:env variable | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$i = 1; $env:PATH -split ';' | Where-Object { $_ } | ForEach-Object { \\\"$i. $_\\\"; $i++ }\"}\n"
        "OBSERVATION: 1. C:\\Windows\\system32\n2. C:\\Windows\n3. C:\\Program Files\\AMD\\ROCm\\7.1\\bin\n4. C:\\Program Files\\nodejs\n5. C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python310\\Scripts\n6. C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python310\n7. C:\\Program Files\\Git\\cmd\n8. C:\\Users\\treyd\\.cargo\\bin\n"
        "ANSWER: Your PATH priority:\n\n| # | Path | Purpose |\n|---|------|--------|\n| 1 | Windows\\system32 | Windows core |\n| 2 | Windows | Windows |\n| 3 | AMD\\ROCm\\7.1\\bin | GPU tools |\n| 4 | nodejs | Node.js |\n| 5-6 | Python310 | Python |\n| 7 | Git\\cmd | Git |\n| 8 | .cargo\\bin | Rust |"),

    # 3877: multi-step: diagnose slow startup
    _mt(3877, "My server is starting slowly, help me figure out why",
        "<|im_start|>assistant\n"
        "THOUGHT: G:diagnose slow server startup | H:none | N:profile import + startup | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Measure-Command { python -c 'from sovereign_titan.cli.entry import create_enhanced_titan' } | Select-Object TotalSeconds\"}\n"
        "OBSERVATION: TotalSeconds\n------------\n      8.4200\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: 8.4s to import — slow | S:2/2 profile the imports\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -X importtime -c 'from sovereign_titan.cli.entry import create_enhanced_titan' 2>&1 | Select-String 'sovereign_titan|llama_cpp|torch|sentence' | Sort-Object { [int]($_ -replace '.*self \\[(\\d+)\\].*','$1') } -Descending | Select-Object -First 5\"}\n"
        "OBSERVATION: import time:    2800000 |    4500000 |   sovereign_titan.cognitive.model_nexus\nimport time:    1500000 |    2200000 |   sovereign_titan.routing.embeddings\nimport time:     850000 |    1200000 |     llama_cpp\nimport time:     420000 |     680000 |     sentence_transformers\nimport time:     310000 |     450000 |     torch\n"
        "ANSWER: **Startup takes 8.4 seconds.** Bottlenecks:\n\n| Module | Self Time | Total |\n|--------|----------|-------|\n| model_nexus | 2.8s | 4.5s |\n| embeddings | 1.5s | 2.2s |\n| llama_cpp | 0.85s | 1.2s |\n| sentence_transformers | 0.42s | 0.68s |\n| torch | 0.31s | 0.45s |\n\nModel loading (4.5s) and embeddings (2.2s) dominate. Fix: lazy-load these modules so they initialize on first use, not at import time.\n"
        "<|im_end|>"),

    # 3878: test network connectivity
    _tc(3878, "Test if I can reach the Lambda Labs API",
        "THOUGHT: G:test Lambda Labs connectivity | H:none | N:HTTP check | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, time\\nurl = 'https://cloud.lambdalabs.com/api/v1/instances'\\nstart = time.time()\\ntry:\\n    req = urllib.request.Request(url)\\n    resp = urllib.request.urlopen(req, timeout=10)\\n    elapsed = (time.time() - start) * 1000\\n    f'Lambda Labs API: {resp.status} ({elapsed:.0f}ms)'\\nexcept urllib.error.HTTPError as e:\\n    elapsed = (time.time() - start) * 1000\\n    f'Lambda Labs API: {e.code} {e.reason} ({elapsed:.0f}ms) — likely needs API key'\\nexcept Exception as e:\\n    f'Error: {e}'\"}\n"
        "OBSERVATION: Lambda Labs API: 403 Forbidden (120ms) — likely needs API key\n"
        "ANSWER: Lambda Labs API is **reachable** (120ms response). Got 403 Forbidden — you'll need to add your API key for authenticated requests."),

    # 3879: regex test
    _tc(3879, "Test if this regex matches email addresses: [a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}",
        "THOUGHT: G:test email regex | H:regex pattern | N:regex testing | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import re\\npattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}'\\ntests = [\\n    ('user@example.com', True),\\n    ('first.last@company.org', True),\\n    ('user+tag@gmail.com', True),\\n    ('a@b.co', True),\\n    ('invalid@', False),\\n    ('@nodomain.com', False),\\n    ('no spaces@test.com', False),\\n    ('user@.com', False),\\n]\\nresults = []\\nfor email, expected in tests:\\n    match = bool(re.fullmatch(pattern, email))\\n    status = 'PASS' if match == expected else 'FAIL'\\n    results.append(f'{status}: {email} (expected={expected}, got={match})')\\n'\\\\n'.join(results)\"}\n"
        "OBSERVATION: PASS: user@example.com (expected=True, got=True)\\nPASS: first.last@company.org (expected=True, got=True)\\nPASS: user+tag@gmail.com (expected=True, got=True)\\nPASS: a@b.co (expected=True, got=True)\\nPASS: invalid@ (expected=False, got=False)\\nPASS: @nodomain.com (expected=False, got=False)\\nFAIL: no spaces@test.com (expected=False, got=True)\\nPASS: user@.com (expected=False, got=False)\n"
        "ANSWER: Regex test results — **7/8 passed:**\n\n| Test | Expected | Result |\n|------|----------|--------|\n| user@example.com | Match | PASS |\n| first.last@company.org | Match | PASS |\n| user+tag@gmail.com | Match | PASS |\n| a@b.co | Match | PASS |\n| invalid@ | No match | PASS |\n| @nodomain.com | No match | PASS |\n| **no spaces@test.com** | No match | **FAIL** |\n| user@.com | No match | PASS |\n\nThe regex doesn't handle spaces in the local part. Add `\\S` or anchor with `^...$` and validate no whitespace."),
]
