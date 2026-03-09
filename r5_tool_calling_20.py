"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 20).

Nums 3380-3399 (20 examples).
Focus: natural conversational requests, multi-modal tasks, automation workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3380: shell --- disk speed benchmark
    _tc(3380, "How fast is my SSD?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk speed is runtime hardware measurement\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with winsat disk benchmark. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with Python disk I/O timing. (Risk: Low, Time: Fast but less accurate)\n"
        "Selection: Option A --- winsat is the Windows built-in disk benchmark.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns sequential and random read speeds for C: drive in MB/s.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "winsat disk -drive c -ran -read -count 5 2>$null | Select-String \'Disk Random\'"}'),

    # 3381: code_execute --- matrix multiplication
    _tc(3381, "Multiply these matrices: [[1,2],[3,4]] and [[5,6],[7,8]]",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- matrix multiplication is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with numpy matrix multiply. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual element computation. (Risk: Medium, tedious for larger matrices)\n"
        "Selection: Option A --- numpy handles matrix operations cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Result matrix [[19,22],[43,50]].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy as np\\nA = np.array([[1,2],[3,4]])\\nB = np.array([[5,6],[7,8]])\\nresult = A @ B\\nprint(f\'A =\\\\n{A}\')\\nprint(f\'\\\\nB =\\\\n{B}\')\\nprint(f\'\\\\nA × B =\\\\n{result}\')"}'),

    # 3382: web_search --- current events
    _tc(3382, "What's the latest news about AI regulation?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- AI regulation landscape changes frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest AI regulation news. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a specific news site. (Risk: Medium, might miss broader coverage)\n"
        "Selection: Option A --- web_search gives breadth across multiple sources.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent news articles about AI regulation from 2026.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "AI regulation news latest 2026"}'),

    # 3383: ANSWER --- explain Docker vs virtual machines
    _tc(3383, "What's the difference between Docker and a VM?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Docker vs VM is well-established conceptual knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for current Docker docs. (Risk: Low, but unnecessary for fundamentals)\n"
        "Selection: Option A --- this is stable foundational knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Docker containers** and **VMs** both isolate workloads, but at different levels:\n\n"
        "| Aspect | Docker Container | Virtual Machine |\n"
        "|--------|-----------------|----------------|\n"
        "| Isolation | Process-level (shared kernel) | Hardware-level (own kernel) |\n"
        "| Startup | Milliseconds | Minutes |\n"
        "| Size | MBs (just app + deps) | GBs (full OS) |\n"
        "| Overhead | ~1-5% CPU | ~10-20% CPU |\n"
        "| Security | Weaker (shared kernel) | Stronger (hypervisor boundary) |\n"
        "| Portability | Runs anywhere Docker is installed | Needs compatible hypervisor |\n\n"
        "**Use containers** for: microservices, CI/CD, dev environments, stateless apps.\n"
        "**Use VMs** for: running different OS (Linux on Windows), strong security isolation, legacy applications that need a full OS.\n\n"
        "In practice, many teams use both --- VMs for infrastructure isolation, containers for application deployment within those VMs."),

    # 3384: multi-step --- search, fetch, and summarize
    _tc(3384, "Find and summarize the Python 3.12 release highlights",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I have parametric knowledge of 3.12, but official docs are authoritative\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for official Python 3.12 release notes. (Risk: Low, Time: Fast)\n"
        "Option B: Direct answer from training data. (Risk: Medium, may miss nuance)\n"
        "Selection: Option A --- fetching the official source is more authoritative.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns link to docs.python.org whatsnew/3.12 page.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python 3.12 release highlights new features official"}'),

    # 3385: shell --- check GPU utilization
    _tc(3385, "How much VRAM am I using right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- VRAM usage is real-time runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with rocm-smi for AMD GPU stats. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with Python GPU bindings. (Risk: Medium, heavier dependency)\n"
        "Selection: Option A --- rocm-smi is the standard AMD GPU monitoring tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns VRAM used and total in MB for the RX 7900 XT.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showmeminfo vram"}'),

    # 3386: file_write --- create a Makefile
    _tc(3386, "Create a Makefile for my Python project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Makefile format and Python project conventions are stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with standard Python project Makefile targets. (Risk: Low, Time: Fast)\n"
        "Option B: shell with echo redirect. (Risk: Low, but harder to maintain formatting)\n"
        "Selection: Option A --- file_write handles multi-line content cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Makefile created with install, test, lint, format, clean, and run targets.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\Makefile", "content": ".PHONY: install test lint format clean run\\n\\ninstall:\\n\\tpip install -e .[dev]\\n\\ntest:\\n\\tpytest tests/ -x -v\\n\\nlint:\\n\\truff check sovereign_titan/\\n\\nformat:\\n\\truff format sovereign_titan/ tests/\\n\\nclean:\\n\\tfind . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true\\n\\tfind . -type f -name \'*.pyc\' -delete 2>/dev/null || true\\n\\nrun:\\n\\tpython -m sovereign_titan --api\\n"}'),

    # 3387: calculator --- tip calculation
    _tc(3387, "Bill is $86.50, split 4 ways with 20% tip",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- arithmetic is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with bill * 1.20 / 4. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with formatted breakdown. (Risk: Low, Time: Fast but overkill)\n"
        "Selection: Option A --- single expression handles this cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Each person pays $25.95.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(86.50 * 1.20) / 4"}'),

    # 3388: system_control --- open a specific folder
    _tc(3388, "Open my Downloads folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- standard Windows path for Downloads folder\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch with explorer. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Start-Process. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the canonical app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File Explorer opens showing the Downloads directory.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer C:\\\\Users\\\\treyd\\\\Downloads"}'),

    # 3389: code_execute --- date arithmetic
    _tc(3389, "How many days until Christmas?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I do not know the current date without checking\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with datetime delta to Dec 25. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual day count. (Risk: High, I do not know today's date)\n"
        "Selection: Option A --- Python datetime gives the exact current date.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns number of days remaining until December 25, 2026.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date.today()\\nchristmas = date(today.year, 12, 25)\\nif today > christmas:\\n    christmas = date(today.year + 1, 12, 25)\\ndelta = (christmas - today).days\\nprint(f\\\"{delta} days until Christmas ({christmas.strftime(\'%A, %B %d, %Y\')})\\\")"}'),

    # 3390: shell --- check firewall rules
    _tc(3390, "What firewall rules do I have for Python?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- firewall rules are system-specific runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetFirewallRule filtering for Python. (Risk: Low, Time: Fast)\n"
        "Option B: shell with netsh advfirewall. (Risk: Low, Time: Fast but older syntax)\n"
        "Selection: Option A --- PowerShell cmdlets are more readable and structured.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns firewall rules with Python in the display name, showing direction and action.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule | Where-Object { $_.DisplayName -like \'*Python*\' -or $_.DisplayName -like \'*python*\' } | Select-Object DisplayName, Direction, Action, Enabled | Format-Table -AutoSize"}'),

    # 3391: multi-step --- create and run a test
    _tc(3391, "Write a quick unit test for a function that checks if a string is a palindrome",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- palindrome logic is deterministic and well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with function definition and inline asserts. (Risk: Low, Time: Fast)\n"
        "Option B: file_write a test file then shell pytest. (Risk: Low, Time: Slower two-step)\n"
        "Selection: Option A --- inline asserts give immediate pass/fail feedback.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All assertions pass, prints success message.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def is_palindrome(s):\\n    cleaned = \\\"\\\".join(c.lower() for c in s if c.isalnum())\\n    return cleaned == cleaned[::-1]\\n\\n# Unit tests\\nassert is_palindrome(\\\"racecar\\\") == True\\nassert is_palindrome(\\\"hello\\\") == False\\nassert is_palindrome(\\\"A man, a plan, a canal: Panama\\\") == True\\nassert is_palindrome(\\\"\\\") == True\\nassert is_palindrome(\\\"a\\\") == True\\nassert is_palindrome(\\\"ab\\\") == False\\nprint(\\\"All 6 tests passed!\\\")"}'),

    # 3392: web_fetch --- check API status
    _tc(3392, "Is GitHub's API working right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- API status is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch GitHub status API endpoint. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for GitHub status. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- direct API call to the status endpoint is fastest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with status indicator (none/minor/major/critical).\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.githubstatus.com/api/v2/status.json"}'),

    # 3393: shell --- count lines of code
    _tc(3393, "How many lines of Python code are in my project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- codebase size is runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell recursive file scan. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with os.walk. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PowerShell handles this natively with pipeline.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total line count and file count for .py files under sovereign_titan.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\sovereign_titan -Recurse -Filter *.py | ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } | Measure-Object -Sum | Select-Object @{N=\'TotalPythonLines\';E={$_.Sum}}, @{N=\'FileCount\';E={$_.Count}}"}'),

    # 3394: ANSWER --- explain what REST is
    _tc(3394, "What does REST mean in APIs?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- REST is a foundational, well-established concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for REST documentation. (Risk: Low, but unnecessary)\n"
        "Selection: Option A --- REST is stable, well-documented foundational knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **REST** (Representational State Transfer) is an architectural style for designing web APIs. It's not a protocol --- it's a set of constraints:\n\n"
        "1. **Client-server**: Client and server are separate; client doesn't need to know implementation details\n"
        "2. **Stateless**: Each request contains all information needed; server doesn't store session state\n"
        "3. **Uniform interface**: Resources identified by URLs, manipulated through standard HTTP methods\n"
        "4. **Resource-based**: Everything is a resource with a URL (`/users/123`, `/orders/456`)\n\n"
        "**HTTP methods map to operations**:\n"
        "- `GET /users` --- list all users\n"
        "- `GET /users/123` --- get user 123\n"
        "- `POST /users` --- create a new user\n"
        "- `PUT /users/123` --- replace user 123\n"
        "- `PATCH /users/123` --- partially update user 123\n"
        "- `DELETE /users/123` --- delete user 123\n\n"
        "**Status codes**: 200 (OK), 201 (Created), 404 (Not Found), 500 (Server Error)\n\n"
        "REST APIs typically use JSON for request/response bodies. The alternative is **GraphQL**, which uses a single endpoint with query language instead of multiple URLs."),

    # 3395: shell --- check for running Jupyter notebooks
    _tc(3395, "Are any Jupyter notebooks running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running processes are real-time state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with jupyter notebook list and process check. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Process filtering. (Risk: Low, Time: Fast but less detail)\n"
        "Selection: Option A --- jupyter list gives port and URL info if servers are running.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of running Jupyter servers with ports, or empty if none.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "jupyter notebook list 2>$null; jupyter lab list 2>$null; if (-not $?) { Get-Process -Name \'jupyter*\' -ErrorAction SilentlyContinue | Select-Object ProcessName, Id }"}'),

    # 3396: code_execute --- text analysis
    _tc(3396, "Analyze the sentiment of this text: 'The product is amazing but the customer service was terrible'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- TextBlob sentiment is a stable API\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with TextBlob sentiment analysis. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with VADER sentiment. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- TextBlob gives both polarity and subjectivity per sentence.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Mixed polarity --- positive for product, negative for service.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from textblob import TextBlob\\ntext = \'The product is amazing but the customer service was terrible\'\\nblob = TextBlob(text)\\nprint(f\'Text: {text}\')\\nprint(f\'Polarity: {blob.sentiment.polarity:.2f} (-1=negative, +1=positive)\')\\nprint(f\'Subjectivity: {blob.sentiment.subjectivity:.2f} (0=objective, 1=subjective)\')\\nfor sentence in blob.sentences:\\n    print(f\'  \\\"{sentence}\\\" → polarity={sentence.sentiment.polarity:.2f}\')"}'),

    # 3397: shell --- environment variable management
    _tc(3397, "What's my PATH environment variable?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- environment variables are system-specific runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell splitting PATH by semicolon. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.environ. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell handles this natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns each PATH entry on its own line.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH -split \';\' | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne \'\' }"}'),

    # 3398: multi-step --- backup and modify a config
    _tc(3398, "Update the model_threads setting to 12 in the config",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- config file exists, but current value is unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read to check current value, then shell to backup and update. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with direct sed-style replacement. (Risk: Medium, might clobber other settings)\n"
        "Selection: Option A --- read first to verify current state before modifying.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: .env file contains MODEL_THREADS with current value, likely 8.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.env"}'),

    # 3399: screen_capture --- take screenshot for documentation
    _tc(3399, "Take a screenshot for my documentation",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- screen_capture API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture with save path in docs folder. (Risk: Low, Time: Instant)\n"
        "Option B: shell with PowerShell screenshot script. (Risk: Medium, more complex)\n"
        "Selection: Option A --- screen_capture is the dedicated tool for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Screenshot saved to docs/screenshot.png.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"action": "screenshot", "save_path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\docs\\\\screenshot.png"}'),
]
