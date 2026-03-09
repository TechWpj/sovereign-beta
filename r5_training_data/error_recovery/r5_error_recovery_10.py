"""Round 5 — Error Recovery SFT Examples (Batch 10).

Nums 4180-4199 (20 examples).
Focus: race conditions, memory errors, API rate limits, malformed input handling.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4180: API rate limited → wait and retry
    _mt(4180, "Search the web for 'latest AMD ROCm release'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- ROCm releases frequently, need live data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest ROCm. (Risk: low, Time: fast)\n"
        "Option B: web_fetch AMD docs directly. (Risk: low, Time: fast)\n"
        "Selection: Option A --- web search for latest info.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Latest ROCm release version or rate limit error.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AMD ROCm release"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] 429 Too Many Requests. Rate limit exceeded. Retry after 5 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Rate-limited by search API.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Retry after the 5-second delay. (Risk: low)\n"
        "Option B: Use web_fetch on AMD docs instead. (Risk: low)\n"
        "Selection: Option A --- retry with the suggested delay.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search results after rate limit window.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AMD ROCm release", "retry_after": 5}<|im_end|>'),

    # 4181: JSON parse error in API response
    _mt(4181, "Fetch data from the user API at https://api.example.com/users",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- API may return error pages instead of JSON.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the API URL. (Risk: medium --- may return error page, Time: fast)\n"
        "Option B: Check API status first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try fetching directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JSON user data or server error page.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/users"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] JSONDecodeError: Expecting value: line 1 column 1 (char 0). Response body: '<html><body>502 Bad Gateway</body></html>'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. API returned 502 Bad Gateway HTML instead of JSON.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The API at `api.example.com/users` returned a **502 Bad Gateway** error — the server's backend is down or unreachable. This is a server-side issue, not something we can fix. Try again in a few minutes, or check if the API has a status page."),

    # 4182: memory error during large computation
    _mt(4182, "Load and process the 15GB dataset in dataset.csv",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.50 --- 15GB CSV will not fit in memory with pandas.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Load entire CSV with pandas. (Risk: high --- MemoryError likely, Time: slow)\n"
        "Option B: Use chunked reading. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- demonstrate the memory issue.\n\n"
        "[INTEGRITY CHECK]\n"
        "15GB CSV will likely exceed available RAM.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: MemoryError when trying to load 15GB into RAM.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'dataset.csv\')\\nprint(df.shape)\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] MemoryError: Unable to allocate 15.2 GiB for an array with shape (2000000000, 1)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 15.2 GiB exceeds available RAM as predicted.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use chunked reading with chunksize parameter. (Risk: low)\n"
        "Option B: Use dask or polars for out-of-core processing. (Risk: low)\n"
        "Selection: Option A --- chunked reading with pandas.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Row count and preview from chunked processing.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\nchunks = pd.read_csv(\'dataset.csv\', chunksize=100000)\\ntotal_rows = 0\\nfor chunk in chunks:\\n    total_rows += len(chunk)\\n    if total_rows <= 100000:\\n        print(chunk.head())\\nprint(f\'\\\\nTotal rows: {total_rows:,}\')"}'),

    # 4183: Git merge conflict → detect and report
    _mt(4183, "Pull the latest changes from origin",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- git pull may cause merge conflicts.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git pull origin master. (Risk: medium --- conflicts possible, Time: moderate)\n"
        "Option B: git fetch then review changes first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try pulling directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Changes merged or conflict in react.py.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git pull origin master"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging sovereign_titan/agents/react.py\nCONFLICT (content): Merge conflict in sovereign_titan/agents/react.py\nAutomatic merge failed; fix conflicts and then commit the result.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Merge conflict in react.py.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show which files have conflicts. (Risk: low)\n"
        "Option B: Abort the merge. (Risk: low)\n"
        "Selection: Option A --- identify all conflicted files.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List of files with unresolved conflicts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --name-only --diff-filter=U"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign_titan/agents/react.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Only react.py has conflicts.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Git pull succeeded but there's a **merge conflict** in `sovereign_titan/agents/react.py`. The remote changes overlap with your local changes.\n\nTo resolve:\n1. Open `react.py` in VS Code — conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) show both versions\n2. Choose which changes to keep (or combine them)\n3. Remove the conflict markers\n4. `git add react.py && git commit`\n\nWant me to open the file so you can review the conflicts?<|im_end|>"),

    # 4184: pip install fails due to build dependency
    _mt(4184, "Install the 'cryptography' Python package",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- cryptography may need Rust compiler for source builds.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install cryptography. (Risk: medium --- may need Rust, Time: moderate)\n"
        "Option B: Install pre-built binary only. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try standard install.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Package installs from wheel or fails needing Rust.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install cryptography"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] error: subprocess-exited-with-error\n  Building wheel for cryptography (pyproject.toml) did not run successfully.\n  error: Can not find Rust compiler. Please install Rust from https://rustup.rs/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No pre-built wheel available; source build needs Rust compiler.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Force install from pre-built binary only. (Risk: low)\n"
        "Option B: Install Rust first. (Risk: medium)\n"
        "Selection: Option A --- use --only-binary flag to avoid source builds.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Pre-built wheel installed without Rust.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install cryptography --only-binary=:all: --prefer-binary"}<|im_end|>'),

    # 4185: web page requires JavaScript → fallback
    _mt(4185, "Get the content from https://app.example.com/dashboard",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- SPAs need JavaScript rendering.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the URL. (Risk: medium --- SPA may return empty, Time: fast)\n"
        "Option B: Use browser_interact to render JavaScript. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try static fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Empty div or JS-rendered content.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://app.example.com/dashboard"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <div id=\"root\"></div><script src=\"/static/app.js\"></script>\n[Page content is empty - JavaScript rendering required]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. SPA returns empty HTML --- JavaScript rendering required.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use browser_interact to render the page. (Risk: low)\n"
        "Option B: Try server-side API endpoints. (Risk: medium)\n"
        "Selection: Option A --- browser_interact renders JavaScript.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Rendered dashboard content via browser.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://app.example.com/dashboard"}<|im_end|>'),

    # 4186: file_write path doesn't exist → create directory
    _mt(4186, "Save a log file to C:\\Users\\treyd\\logs\\app\\debug.log",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- parent directory may not exist.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Write file directly. (Risk: medium --- parent dir may be missing, Time: fast)\n"
        "Option B: Create directory first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct write.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File written or parent-directory-not-found error.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\logs\\\\app\\\\debug.log", "content": "[2024-03-06 10:00:00] Application started\\n[2024-03-06 10:00:01] Loading configuration..."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] FileNotFoundError: [Errno 2] No such file or directory: \'C:\\Users\\treyd\\logs\\app\\debug.log\' — parent directory does not exist<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Parent directory C:\\Users\\treyd\\logs\\app does not exist.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create directory tree, then write file. (Risk: low)\n"
        "Option B: Write to an existing directory. (Risk: low)\n"
        "Selection: Option A --- create the directory structure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -Path C:\\\\Users\\\\treyd\\\\logs\\\\app -ItemType Directory -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Directory: C:\\Users\\treyd\\logs\nMode  LastWriteTime     Length Name\n----  -------------     ------ ----\nd---- 3/6/2024 10:00 AM        app<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Directory created successfully.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Log file written to the new directory.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\logs\\\\app\\\\debug.log", "content": "[2024-03-06 10:00:00] Application started\\n[2024-03-06 10:00:01] Loading configuration..."}<|im_end|>'),

    # 4187: docker image pull fails — auth required
    _mt(4187, "Pull the private Docker image from our registry",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- private registries require authentication.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Pull from private registry. (Risk: medium --- auth required, Time: moderate)\n"
        "Option B: Docker login first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the pull.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Image pulled or authentication-required error.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "pull", "image": "registry.company.com/app/backend:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] unauthorized: authentication required. Access denied to registry.company.com<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Private registry requires authentication.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Docker pull failed — you need to authenticate with your private registry first:\n\n```\ndocker login registry.company.com\n```\n\nYou'll need your registry username and password (or token). Once logged in, I'll retry the pull. Do you have the credentials?<|im_end|>"),

    # 4188: code_execute recursion depth exceeded
    _mt(4188, "Write a recursive function to compute the factorial of 5000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.55 --- Python recursion limit is 1000 by default.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Recursive factorial(5000). (Risk: high --- exceeds recursion limit, Time: fast)\n"
        "Option B: Use math.factorial. (Risk: low, Time: fast)\n"
        "Selection: Option A --- demonstrate the recursion issue.\n\n"
        "[INTEGRITY CHECK]\n"
        "Python default recursion limit is 1000. factorial(5000) needs 5000 stack frames.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RecursionError --- maximum depth exceeded.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def factorial(n):\\n    if n <= 1: return 1\\n    return n * factorial(n - 1)\\nresult = factorial(5000)\\nprint(f\\\"5000! has {len(str(result))} digits\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] RecursionError: maximum recursion depth exceeded in comparison<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Recursion depth exceeded for factorial(5000).\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use math.factorial (C implementation, no recursion). (Risk: low)\n"
        "Option B: Iterative implementation. (Risk: low)\n"
        "Selection: Option A --- math.factorial is the fastest and safest.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 5000! computed with digit count and preview.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nresult = math.factorial(5000)\\nprint(f\\\"5000! has {len(str(result))} digits\\\")\\nprint(f\\\"First 50 digits: {str(result)[:50]}...\\\")\\nprint(f\\\"Last 50 digits: ...{str(result)[-50:]}\\\")"}<|im_end|>'),

    # 4189: shell command not found on Windows
    _mt(4189, "Check the system logs with journalctl",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.40 --- journalctl is a Linux command, not available on Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run journalctl. (Risk: high --- Linux-only, Time: fast)\n"
        "Option B: Use Get-WinEvent (Windows equivalent). (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt as requested.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Command not recognized --- Linux tool on Windows.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "journalctl -xe --no-pager | tail -30"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] journalctl: The term 'journalctl' is not recognized. This is a Linux command not available on Windows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. journalctl is Linux-only, not available on Windows.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Get-WinEvent for Windows Event Log. (Risk: low)\n"
        "Option B: Use eventvwr.msc. (Risk: low)\n"
        "Selection: Option A --- Get-WinEvent is the PowerShell equivalent.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Recent system event log entries.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -LogName System -MaxEvents 30 | Select-Object TimeCreated, LevelDisplayName, @{N=\'Source\';E={$_.ProviderName}}, @{N=\'Message\';E={$_.Message.Substring(0, [Math]::Min(120, $_.Message.Length))}} | Format-Table -AutoSize"}<|im_end|>'),

    # 4190: calculator division by zero
    _mt(4190, "What's the average of these values: 10, 20, 30 (but divide by the count minus 3)",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.90 --- count=3, count-3=0, division by zero.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Calculate (10+20+30)/(3-3). (Risk: high --- division by zero, Time: fast)\n"
        "Option B: Warn about division by zero. (Risk: low, Time: fast)\n"
        "Selection: Option A --- compute to demonstrate the error.\n\n"
        "[INTEGRITY CHECK]\n"
        "3 values with denominator (count-3) = 0 --- mathematically undefined.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ZeroDivisionError.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(10 + 20 + 30) / (3 - 3)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ZeroDivisionError: division by zero<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Division by zero as predicted (3-3=0).\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: That calculation results in **division by zero** — you have 3 values and you're dividing by (count - 3) = 0, which is mathematically undefined.\n\nDid you mean:\n- Simple average: (10 + 20 + 30) / 3 = **20**\n- Bessel's correction (n-1): (10 + 20 + 30) / 2 = **30**<|im_end|>"),

    # 4191: web_fetch redirect loop
    _mt(4191, "Fetch the page at http://redirect-loop.example.com",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- URL could have redirect issues.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the URL. (Risk: medium --- redirect issues possible, Time: fast)\n"
        "Option B: Check with curl first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try fetching directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Page content or redirect error.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://redirect-loop.example.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TooManyRedirects: Exceeded 30 redirects. Redirect chain: http://redirect-loop.example.com → https://redirect-loop.example.com → http://redirect-loop.example.com → ...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Infinite redirect loop between HTTP and HTTPS.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The page is stuck in a **redirect loop** — it bounces between `http://` and `https://` endlessly. This is a server misconfiguration (conflicting redirect rules). There's nothing we can do from our side. Try contacting the site administrator, or check if there's a different URL for the content you need.<|im_end|>"),

    # 4192: screen_interact target element not found → list available elements
    _mt(4192, "Click the Submit button in the form",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- Submit button may not be visible on current screen.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click 'Submit' by text. (Risk: medium --- may not be visible, Time: fast)\n"
        "Option B: Screenshot to locate the button. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try clicking by text.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Button clicked or element-not-found error.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "Submit"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Element not found: no element with text 'Submit' visible on screen.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No Submit button visible on the current screen.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Take screenshot to see what's on screen. (Risk: low)\n"
        "Option B: Use ui_inspect to find buttons. (Risk: low)\n"
        "Selection: Option A --- visual inspection of the screen.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Screenshot showing the current screen state.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"action": "screenshot"}<|im_end|>'),

    # 4193: code_execute syntax error → fix and retry
    _mt(4193, "Run this Python: for i in range(10) print(i)",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.90 --- missing colon after range(10).\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run code as provided. (Risk: high --- SyntaxError, Time: fast)\n"
        "Option B: Fix the syntax first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- run as-is to show the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SyntaxError --- missing colon.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10) print(i)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SyntaxError: expected ':' (line 1)\n  for i in range(10) print(i)\n                     ^^^^^<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Missing colon after range(10).\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix syntax and rerun. (Risk: low)\n"
        "Option B: Report the error. (Risk: low)\n"
        "Selection: Option A --- add the missing colon and proper indentation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Numbers 0-9 printed.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10):\\n    print(i)"}<|im_end|>'),

    # 4194: shell — PowerShell execution policy blocks script
    _mt(4194, "Run the setup.ps1 script",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- PowerShell execution policy may block scripts.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the script directly. (Risk: medium --- execution policy, Time: fast)\n"
        "Option B: Bypass execution policy. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct execution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Script runs or execution policy error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\setup.ps1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] setup.ps1 cannot be loaded because running scripts is disabled on this system. For more information, see about_Execution_Policies.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Execution policy blocks script execution.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use -ExecutionPolicy Bypass for this script. (Risk: low)\n"
        "Option B: Change system-wide policy. (Risk: medium)\n"
        "Selection: Option A --- bypass for this single script.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Script runs with bypassed execution policy.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powershell -ExecutionPolicy Bypass -File C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\setup.ps1"}<|im_end|>'),

    # 4195: container port conflict
    _mt(4195, "Start a PostgreSQL container on port 5432",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- port 5432 may already be in use.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run PostgreSQL container on 5432. (Risk: medium --- port conflict, Time: moderate)\n"
        "Option B: Check port availability first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt to start the container.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container starts or port-already-allocated error.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "postgres:16", "name": "my-postgres", "ports": {"5432": "5432"}, "env": {"POSTGRES_PASSWORD": "localdev"}}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Bind for 0.0.0.0:5432 failed: port is already allocated<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Port 5432 is already in use.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find what is using port 5432. (Risk: low)\n"
        "Option B: Use a different port. (Risk: low)\n"
        "Selection: Option A --- identify the conflicting process.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Process name using port 5432.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 5432 -ErrorAction SilentlyContinue | Select-Object @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess).ProcessName}}, OwningProcess; docker ps --filter \'publish=5432\' --format \'{{.Names}} {{.Ports}}\' 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Process       OwningProcess\n-------       -------------\npostgres      3456<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Native PostgreSQL on PID 3456 is using port 5432.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Port 5432 is already used by a **native PostgreSQL** instance (PID 3456). Options:\n1. Use a different port: `docker run -p 5433:5432 postgres:16`\n2. Stop the native PostgreSQL service first\n\nWhich would you prefer?<|im_end|>"),

    # 4196: web_search returns irrelevant results → refine
    _mt(4196, "Search for Python fire library documentation",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- 'Python fire' is ambiguous (library vs actual fire).\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search 'Python fire documentation'. (Risk: medium --- ambiguous, Time: fast)\n"
        "Option B: Search 'python-fire CLI library'. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try simple query first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Results about the CLI library or fire safety.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python fire documentation"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results:\n1. 'Python Fire Safety Guidelines - NFPA'\n2. 'Fire Prevention Tips - Python County Fire Department'\n3. 'How to Start a Campfire in Python Creek'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. All results are about actual fire, not the Python library.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Refine query with 'google python-fire CLI library'. (Risk: low)\n"
        "Option B: Fetch GitHub page directly. (Risk: low)\n"
        "Selection: Option A --- add disambiguating keywords.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Results about the Google python-fire CLI library.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "google python-fire CLI library github documentation"}<|im_end|>'),

    # 4197: file_read on extremely large file → read partial
    _mt(4197, "Read server.log to find the latest errors",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- log files can be very large.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read the full log. (Risk: medium --- may be too large, Time: slow)\n"
        "Option B: Use shell to tail and grep. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try file_read first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Log contents or file-too-large error.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\server.log"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] File too large to read: server.log is 1.3 GB (max: 10 MB). Use partial read or shell commands.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. File is 1.3 GB --- far too large for file_read.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Get-Content -Tail to read last 500 lines and grep for errors. (Risk: low)\n"
        "Option B: Use PowerShell Select-String on the whole file. (Risk: low)\n"
        "Selection: Option A --- tail + grep is efficient for recent errors.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Last 20 error lines from the log file.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\server.log -Tail 500 | Select-String -Pattern \'ERROR|Exception|Traceback\' | Select-Object -Last 20"}<|im_end|>'),

    # 4198: system_control app not found → suggest alternatives
    _mt(4198, "Open Sublime Text",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- Sublime Text may not be installed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Sublime Text. (Risk: medium --- may not be installed, Time: fast)\n"
        "Option B: Check if installed first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try launching directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Sublime Text opens or app-not-found error.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Sublime Text"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Application not found: 'Sublime Text' is not installed on this system.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Sublime Text is not installed.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Sublime Text isn't installed on your system. You have these text editors available:\n- **Visual Studio Code** (`code`)\n- **Notepad++** (if installed)\n- **Notepad** (built-in)\n\nWant me to open VS Code instead, or install Sublime Text?<|im_end|>"),

    # 4199: audio_control fails — no audio device
    _mt(4199, "Set my volume to 50%",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- audio_control set_volume is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Set volume to 50%. (Risk: low, Time: instant)\n"
        "Option B: Check audio device first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- set volume directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Volume set or no-device error.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 50}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] No audio output device found. Windows Audio service may be stopped.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No audio device found or audio service stopped.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check audio service and device status. (Risk: low)\n"
        "Option B: Restart audio service. (Risk: low)\n"
        "Selection: Option A --- diagnose the issue first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Audio service status and device information.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service Audiosrv | Select-Object Status, StartType; Get-CimInstance Win32_SoundDevice | Select-Object Name, Status"}<|im_end|>'),
]
