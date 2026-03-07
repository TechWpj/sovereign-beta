"""Round 5 — Error Recovery SFT Examples (Batch 10).

Nums 4180-4199 (20 examples).
Focus: race conditions, memory errors, API rate limits, malformed input handling.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 4180: API rate limited → wait and retry
    _mt(4180, "Search the web for 'latest AMD ROCm release'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:web search | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AMD ROCm release"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] 429 Too Many Requests. Rate limit exceeded. Retry after 5 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rate limited | XX:web_search(429, need to wait) | retry after delay\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AMD ROCm release", "retry_after": 5}<|im_end|>'),

    # 4181: JSON parse error in API response
    _mt(4181, "Fetch data from the user API at https://api.example.com/users",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch user API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/users"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] JSONDecodeError: Expecting value: line 1 column 1 (char 0). Response body: '<html><body>502 Bad Gateway</body></html>'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got HTML error page instead of JSON | XX:web_fetch(server returned 502 Bad Gateway) | backend is down, inform user\n"
        "ANSWER: The API at `api.example.com/users` returned a **502 Bad Gateway** error — the server's backend is down or unreachable. This is a server-side issue, not something we can fix. Try again in a few minutes, or check if the API has a status page."),

    # 4182: memory error during large computation
    _mt(4182, "Load and process the 15GB dataset in dataset.csv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:load large CSV | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'dataset.csv\')\\nprint(df.shape)\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] MemoryError: Unable to allocate 15.2 GiB for an array with shape (2000000000, 1)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:15GB too large for RAM | XX:code_execute(MemoryError) | use chunked reading | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\nchunks = pd.read_csv(\'dataset.csv\', chunksize=100000)\\ntotal_rows = 0\\nfor chunk in chunks:\\n    total_rows += len(chunk)\\n    if total_rows <= 100000:\\n        print(chunk.head())\\nprint(f\'\\\\nTotal rows: {total_rows:,}\')"}'),

    # 4183: Git merge conflict → detect and report
    _mt(4183, "Pull the latest changes from origin",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git pull | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git pull origin master"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging sovereign_titan/agents/react.py\nCONFLICT (content): Merge conflict in sovereign_titan/agents/react.py\nAutomatic merge failed; fix conflicts and then commit the result.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:merge conflict in react.py | XX:shell(auto-merge failed) | show conflict details | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --name-only --diff-filter=U"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign_titan/agents/react.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:1 file with conflicts | H:react.py | need user to resolve\n"
        "ANSWER: Git pull succeeded but there's a **merge conflict** in `sovereign_titan/agents/react.py`. The remote changes overlap with your local changes.\n\nTo resolve:\n1. Open `react.py` in VS Code — conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) show both versions\n2. Choose which changes to keep (or combine them)\n3. Remove the conflict markers\n4. `git add react.py && git commit`\n\nWant me to open the file so you can review the conflicts?<|im_end|>"),

    # 4184: pip install fails due to build dependency
    _mt(4184, "Install the 'cryptography' Python package",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pip install cryptography | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install cryptography"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] error: subprocess-exited-with-error\n  Building wheel for cryptography (pyproject.toml) did not run successfully.\n  error: Can not find Rust compiler. Please install Rust from https://rustup.rs/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:cryptography needs Rust compiler | XX:shell(Rust not found) | try installing pre-built wheel | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install cryptography --only-binary=:all: --prefer-binary"}<|im_end|>'),

    # 4185: web page requires JavaScript → fallback
    _mt(4185, "Get the content from https://app.example.com/dashboard",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch dashboard page | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://app.example.com/dashboard"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <div id=\"root\"></div><script src=\"/static/app.js\"></script>\n[Page content is empty - JavaScript rendering required]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SPA, needs JS rendering | XX:web_fetch(static HTML empty, JS required) | use browser | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://app.example.com/dashboard"}<|im_end|>'),

    # 4186: file_write path doesn't exist → create directory
    _mt(4186, "Save a log file to C:\\Users\\treyd\\logs\\app\\debug.log",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write log file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\logs\\\\app\\\\debug.log", "content": "[2024-03-06 10:00:00] Application started\\n[2024-03-06 10:00:01] Loading configuration..."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] FileNotFoundError: [Errno 2] No such file or directory: \'C:\\Users\\treyd\\logs\\app\\debug.log\' — parent directory does not exist<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:directory doesn't exist | XX:file_write(parent dir missing) | create directory tree then write | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -Path C:\\\\Users\\\\treyd\\\\logs\\\\app -ItemType Directory -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Directory: C:\\Users\\treyd\\logs\nMode  LastWriteTime     Length Name\n----  -------------     ------ ----\nd---- 3/6/2024 10:00 AM        app<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:directory created | retry file write | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\logs\\\\app\\\\debug.log", "content": "[2024-03-06 10:00:00] Application started\\n[2024-03-06 10:00:01] Loading configuration..."}<|im_end|>'),

    # 4187: docker image pull fails — auth required
    _mt(4187, "Pull the private Docker image from our registry",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pull Docker image | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "pull", "image": "registry.company.com/app/backend:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] unauthorized: authentication required. Access denied to registry.company.com<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:auth required | XX:container_control(not logged in to private registry) | need docker login first\n"
        "ANSWER: Docker pull failed — you need to authenticate with your private registry first:\n\n```\ndocker login registry.company.com\n```\n\nYou'll need your registry username and password (or token). Once logged in, I'll retry the pull. Do you have the credentials?<|im_end|>"),

    # 4188: code_execute recursion depth exceeded
    _mt(4188, "Write a recursive function to compute the factorial of 5000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recursive factorial(5000) | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def factorial(n):\\n    if n <= 1: return 1\\n    return n * factorial(n - 1)\\nresult = factorial(5000)\\nprint(f\\\"5000! has {len(str(result))} digits\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] RecursionError: maximum recursion depth exceeded in comparison<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:recursion too deep for 5000 | XX:code_execute(Python default limit is 1000) | use iterative approach or math.factorial | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nresult = math.factorial(5000)\\nprint(f\\\"5000! has {len(str(result))} digits\\\")\\nprint(f\\\"First 50 digits: {str(result)[:50]}...\\\")\\nprint(f\\\"Last 50 digits: ...{str(result)[-50:]}\\\")"}<|im_end|>'),

    # 4189: shell command not found on Windows
    _mt(4189, "Check the system logs with journalctl",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check system logs | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "journalctl -xe --no-pager | tail -30"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] journalctl: The term 'journalctl' is not recognized. This is a Linux command not available on Windows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:journalctl is Linux-only | XX:shell(wrong OS command) | use Windows Event Log instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -LogName System -MaxEvents 30 | Select-Object TimeCreated, LevelDisplayName, @{N=\'Source\';E={$_.ProviderName}}, @{N=\'Message\';E={$_.Message.Substring(0, [Math]::Min(120, $_.Message.Length))}} | Format-Table -AutoSize"}<|im_end|>'),

    # 4190: calculator division by zero
    _mt(4190, "What's the average of these values: 10, 20, 30 (but divide by the count minus 3)",
        "<|im_start|>assistant\n"
        "THOUGHT: G:average with n-3 denominator | count=3, denominator=0 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(10 + 20 + 30) / (3 - 3)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ZeroDivisionError: division by zero<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:division by zero | XX:calculator(3-3=0) | mathematically undefined, inform user\n"
        "ANSWER: That calculation results in **division by zero** — you have 3 values and you're dividing by (count - 3) = 0, which is mathematically undefined.\n\nDid you mean:\n- Simple average: (10 + 20 + 30) / 3 = **20**\n- Bessel's correction (n-1): (10 + 20 + 30) / 2 = **30**<|im_end|>"),

    # 4191: web_fetch redirect loop
    _mt(4191, "Fetch the page at http://redirect-loop.example.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch page | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://redirect-loop.example.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TooManyRedirects: Exceeded 30 redirects. Redirect chain: http://redirect-loop.example.com → https://redirect-loop.example.com → http://redirect-loop.example.com → ...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:redirect loop | XX:web_fetch(HTTP→HTTPS→HTTP cycle) | server misconfiguration, can't fetch\n"
        "ANSWER: The page is stuck in a **redirect loop** — it bounces between `http://` and `https://` endlessly. This is a server misconfiguration (conflicting redirect rules). There's nothing we can do from our side. Try contacting the site administrator, or check if there's a different URL for the content you need.<|im_end|>"),

    # 4192: screen_interact target element not found → list available elements
    _mt(4192, "Click the Submit button in the form",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click Submit button | OK | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "Submit"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Element not found: no element with text 'Submit' visible on screen.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Submit not found | XX:screen_interact(element not visible) | check what's actually on screen | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"action": "screenshot"}<|im_end|>'),

    # 4193: code_execute syntax error → fix and retry
    _mt(4193, "Run this Python: for i in range(10) print(i)",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run user's Python code | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10) print(i)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SyntaxError: expected ':' (line 1)\n  for i in range(10) print(i)\n                     ^^^^^<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:missing colon | XX:code_execute(SyntaxError, needs : after range(10)) | fix and retry | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10):\\n    print(i)"}<|im_end|>'),

    # 4194: shell — PowerShell execution policy blocks script
    _mt(4194, "Run the setup.ps1 script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run PowerShell script | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\setup.ps1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] setup.ps1 cannot be loaded because running scripts is disabled on this system. For more information, see about_Execution_Policies.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:execution policy blocks scripts | XX:shell(Restricted execution policy) | bypass for this script | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powershell -ExecutionPolicy Bypass -File C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\setup.ps1"}<|im_end|>'),

    # 4195: container port conflict
    _mt(4195, "Start a PostgreSQL container on port 5432",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start PostgreSQL container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "postgres:16", "name": "my-postgres", "ports": {"5432": "5432"}, "env": {"POSTGRES_PASSWORD": "localdev"}}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Bind for 0.0.0.0:5432 failed: port is already allocated<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 5432 taken | XX:container_control(port conflict) | check what's using it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 5432 -ErrorAction SilentlyContinue | Select-Object @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess).ProcessName}}, OwningProcess; docker ps --filter \'publish=5432\' --format \'{{.Names}} {{.Ports}}\' 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Process       OwningProcess\n-------       -------------\npostgres      3456<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:native PostgreSQL running on 5432 | H:can use different port or stop native instance\n"
        "ANSWER: Port 5432 is already used by a **native PostgreSQL** instance (PID 3456). Options:\n1. Use a different port: `docker run -p 5433:5432 postgres:16`\n2. Stop the native PostgreSQL service first\n\nWhich would you prefer?<|im_end|>"),

    # 4196: web_search returns irrelevant results → refine
    _mt(4196, "Search for Python fire library documentation",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search Python fire docs | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python fire documentation"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results:\n1. 'Python Fire Safety Guidelines - NFPA'\n2. 'Fire Prevention Tips - Python County Fire Department'\n3. 'How to Start a Campfire in Python Creek'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong 'fire' | XX:web_search(results about actual fire, not the library) | refine query with 'google' prefix | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "google python-fire CLI library github documentation"}<|im_end|>'),

    # 4197: file_read on extremely large file → read partial
    _mt(4197, "Read server.log to find the latest errors",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read server log for errors | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\server.log"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] File too large to read: server.log is 1.3 GB (max: 10 MB). Use partial read or shell commands.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file too large | XX:file_read(1.3GB exceeds limit) | grep for errors in tail | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\server.log -Tail 500 | Select-String -Pattern \'ERROR|Exception|Traceback\' | Select-Object -Last 20"}<|im_end|>'),

    # 4198: system_control app not found → suggest alternatives
    _mt(4198, "Open Sublime Text",
        "<|im_start|>assistant\n"
        "THOUGHT: G:launch Sublime Text | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Sublime Text"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Application not found: 'Sublime Text' is not installed on this system.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Sublime not installed | XX:system_control(app not found) | suggest installed alternatives\n"
        "ANSWER: Sublime Text isn't installed on your system. You have these text editors available:\n- **Visual Studio Code** (`code`)\n- **Notepad++** (if installed)\n- **Notepad** (built-in)\n\nWant me to open VS Code instead, or install Sublime Text?<|im_end|>"),

    # 4199: audio_control fails — no audio device
    _mt(4199, "Set my volume to 50%",
        "<|im_start|>assistant\n"
        "THOUGHT: G:set volume 50% | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 50}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] No audio output device found. Windows Audio service may be stopped.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no audio device | XX:audio_control(no device or service stopped) | check audio service | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service Audiosrv | Select-Object Status, StartType; Get-CimInstance Win32_SoundDevice | Select-Object Name, Status"}<|im_end|>'),
]
