"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 12).

Nums 3220-3239 (20 examples).
Focus: UI automation, verify_screen, claude_code, complex multi-step chains.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3220: ui_inspect — list buttons in a window
    _tc(3220, "What buttons are visible in the Settings window?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- UI element state is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ui_inspect Settings window for button elements. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen with question about buttons. (Risk: Low, less structured)\n"
        "Selection: Option A --- ui_inspect returns structured element tree.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of button elements visible in Settings window.\n\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Settings", "element_type": "button"}'),

    # 3221: verify_screen — check if a dialog appeared
    _tc(3221, "Did the 'Save As' dialog open?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen state is live visual data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen with Save As dialog query. (Risk: Low, Time: Fast)\n"
        "Option B: ui_inspect for Save As window. (Risk: Low, but verify_screen uses vision)\n"
        "Selection: Option A --- verify_screen uses VLM for visual confirmation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns yes/no with description of what is visible on screen.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is a Save As dialog box visible on screen?"}'),

    # 3222: claude_code — refactor a module
    _tc(3222, "Refactor the authentication module to use JWT tokens",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- JWT patterns are well-known but refactoring is complex\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: claude_code for multi-file refactoring task. (Risk: Low, Time: Minutes)\n"
        "Option B: Manual file_read + file_write across files. (Risk: Medium, error-prone)\n"
        "Selection: Option A --- claude_code handles complex multi-file code changes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Claude Code refactors auth module to JWT across relevant files.\n\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor sovereign_titan/auth module to use JWT tokens instead of session-based auth. Update login, logout, and token validation endpoints."}'),

    # 3223: multi-step — inspect UI then click
    _mt(3223, "Find the OK button in the dialog and click it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- UI element positions are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ui_inspect to find OK button coordinates, then screen_interact click. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen to find, then click. (Risk: Low, less precise coordinates)\n"
        "Selection: Option A --- ui_inspect gives exact element coordinates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ui_inspect finds OK button with coordinates.\n\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "", "element_type": "button", "name_filter": "OK"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found button 'OK' at coordinates (540, 380) in window 'Confirm Save'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- button coordinates confirmed at (540, 380)\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact click at (540, 380). (Risk: Low, Time: Instant)\n"
        "Option B: browser_interact click. (Risk: Low, but this is a native dialog)\n"
        "Selection: Option A --- screen_interact handles native dialog clicks.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: OK button clicked, dialog closes.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 540, "y": 380}<|im_end|>'),

    # 3224: shell — create a virtual environment
    _tc(3224, "Create a Python virtual environment called myenv",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- python -m venv is standard Python tooling\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell python -m venv myenv. (Risk: Low, Time: Seconds)\n"
        "Option B: code_execute subprocess. (Risk: Low, but shell is simpler)\n"
        "Selection: Option A --- shell is the natural tool for CLI commands.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Virtual environment created at ./myenv with Scripts directory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m venv myenv"}'),

    # 3225: web_search — job market research
    _tc(3225, "What are the most in-demand programming languages in 2026?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- job market trends change annually\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for 2026 programming language demand. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, may be outdated)\n"
        "Selection: Option A --- web_search gives current job market data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results with programming language rankings and demand data.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "most in-demand programming languages 2026 job market", "max_results": 5}'),

    # 3226: file_read — check environment file
    _tc(3226, "Show me what's in my .env file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- .env file contents are runtime project data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read .env. (Risk: Low, Time: Instant)\n"
        "Option B: shell Get-Content .env. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns key-value pairs from .env file.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": ".env"}'),

    # 3227: multi-step — verify screen then take action
    _mt(3227, "Check if the download finished and then open the downloaded file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- download status is live screen state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen for download complete, then system_control open file. (Risk: Low, Time: Fast)\n"
        "Option B: shell check Downloads folder. (Risk: Low, but verify_screen confirms visually)\n"
        "Selection: Option A --- verify_screen uses vision to check download bar status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: verify_screen reports download complete or in progress.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is there a download complete notification or progress bar showing 100%?"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Yes, the browser shows 'report.pdf - Download complete' in the download bar at the bottom of the screen.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- download confirmed complete, file path is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch the downloaded PDF. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control handles file opening natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: report.pdf opens in default PDF viewer.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "C:\\\\Users\\\\treyd\\\\Downloads\\\\report.pdf"}<|im_end|>'),

    # 3228: code_execute — file hash comparison
    _tc(3228, "Calculate the SHA-256 hash of the file README.md",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- hashlib usage is core Python stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with hashlib.sha256 file read. (Risk: Low, Time: Instant)\n"
        "Option B: shell certutil -hashfile. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python hashlib is clean and portable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints the 64-character hex SHA-256 digest of README.md.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\nwith open(\\"README.md\\", \\"rb\\") as f:\\n    sha256 = hashlib.sha256(f.read()).hexdigest()\\nprint(f\\"SHA-256: {sha256}\\")"}'),

    # 3229: shell — find processes using high CPU
    _tc(3229, "What process is using the most CPU right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process CPU usage is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-Process sorted by CPU descending. (Risk: Low, Time: Fast)\n"
        "Option B: system_map processes. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Process with Sort gives top CPU consumers with memory.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 processes by CPU time with memory usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"}'),

    # 3230: browser_interact — fill in a form field
    _tc(3230, "Type my email address into the login form",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- email input selectors are common but page-dependent\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact type into email field with multiple selectors. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact type at visual position. (Risk: Medium, needs coordinates)\n"
        "Selection: Option A --- CSS selectors cover common email input patterns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Email typed into the login form's email field.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "type", "selector": "input[type=email], input[name=email], #email", "text": "treyd@example.com"}'),

    # 3231: ANSWER — explain environment variables
    _tc(3231, "What are environment variables used for?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- environment variables are a foundational OS concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- env vars are stable OS-level knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Environment variables** are key-value pairs stored at the OS level that configure how programs behave without hardcoding values. Common uses: `PATH` tells the OS where to find executables, `HOME` points to your user directory, and custom vars like `DATABASE_URL` or `API_KEY` let you configure apps differently per environment (dev, staging, production) without changing code. Access them in Python with `os.environ['KEY']` or in PowerShell with `$env:KEY`."),

    # 3232: network_monitor — bandwidth usage
    _tc(3232, "How much bandwidth am I currently using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- bandwidth usage is live network telemetry\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor bandwidth. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-NetAdapterStatistics. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor is the dedicated bandwidth tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current upload and download bandwidth usage.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "bandwidth"}'),

    # 3233: multi-step — 3-step: git status -> add -> commit
    _mt(3233, "Commit all my changes with the message 'fix: resolve login timeout'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- working tree state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git status, then git add specific files, then git commit. (Risk: Low, Time: Fast)\n"
        "Option B: shell git add -A && git commit. (Risk: Medium, may stage unintended files)\n"
        "Selection: Option A --- 3-step with specific files avoids staging unwanted changes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: git status shows modified and untracked files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git status --short"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: M  src/auth/login.py\n M src/auth/session.py\n?? src/auth/timeout.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- 3 files identified, git add is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git add the 3 specific files. (Risk: Low, Time: Instant)\n"
        "Option B: git add -A. (Risk: Medium, may stage unintended files)\n"
        "Selection: Option A --- add specific files to avoid staging unwanted changes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 3 files staged for commit.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git add src/auth/login.py src/auth/session.py src/auth/timeout.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- files staged, commit is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git commit with user's message. (Risk: Low, Time: Instant)\n"
        "Option B: git commit --amend. (Risk: High, would modify previous commit)\n"
        "Selection: Option A --- new commit with the specified message.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Commit created with message 'fix: resolve login timeout'.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git commit -m \\"fix: resolve login timeout\\"" }<|im_end|>'),

    # 3234: system_control — lock the computer
    _tc(3234, "Lock my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- lock action is a well-defined system operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control lock. (Risk: Low, Time: Instant)\n"
        "Option B: shell rundll32 user32.dll LockWorkStation. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the dedicated system power tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Computer locked, user returns to lock screen.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "lock"}'),

    # 3235: shell — pip list outdated packages
    _tc(3235, "Which of my Python packages are outdated?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed package versions are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell pip list --outdated. (Risk: Low, Time: Seconds)\n"
        "Option B: code_execute pkg_resources. (Risk: Low, more complex)\n"
        "Selection: Option A --- pip list --outdated is the standard check.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of outdated packages with current and latest versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --outdated --format=columns"}'),

    # 3236: calculator — unit conversion
    _tc(3236, "How many kilometers is 26.2 miles?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- miles-to-km conversion factor is a fixed constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator 26.2 * 1.60934. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Low, simple multiplication)\n"
        "Selection: Option A --- calculator gives exact result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately 42.16 km (marathon distance).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "26.2 * 1.60934"}'),

    # 3237: file_write — create a Dockerfile
    _tc(3237, "Create a Dockerfile for a FastAPI Python app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- FastAPI Dockerfile patterns are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write production-ready Dockerfile. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for best practices. (Risk: Low, unnecessary for standard pattern)\n"
        "Selection: Option A --- standard FastAPI Dockerfile pattern is well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dockerfile created with Python slim base, requirements install, uvicorn CMD.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "Dockerfile", "content": "FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\nCOPY . .\\n\\nEXPOSE 8000\\n\\nCMD [\\"uvicorn\\", \\"main:app\\", \\"--host\\", \\"0.0.0.0\\", \\"--port\\", \\"8000\\"]\\n"}'),

    # 3238: dns_intel — reverse DNS lookup
    _tc(3238, "Do a reverse DNS lookup on 8.8.8.8",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I know 8.8.8.8 is Google DNS but PTR record needs live lookup\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel PTR record lookup. (Risk: Low, Time: Fast)\n"
        "Option B: shell nslookup. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the dedicated DNS intelligence tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PTR record for 8.8.8.8, likely dns.google.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "8.8.8.8", "record_type": "PTR"}'),

    # 3239: code_execute — sort a list of dictionaries
    _tc(3239, "Sort this list by age: [{'name': 'Alice', 'age': 30}, {'name': 'Bob', 'age': 25}, {'name': 'Charlie', 'age': 35}]",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- sorted() with lambda key is core Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with sorted() and lambda. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer with explanation only. (Risk: Low, but code confirms output)\n"
        "Selection: Option A --- code_execute shows the actual sorted result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints Bob (25), Alice (30), Charlie (35) in ascending age order.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [{\'name\': \'Alice\', \'age\': 30}, {\'name\': \'Bob\', \'age\': 25}, {\'name\': \'Charlie\', \'age\': 35}]\\nsorted_data = sorted(data, key=lambda x: x[\'age\'])\\nfor item in sorted_data:\\n    print(f\\"{item[\'name\']}: {item[\'age\']}\\")" }'),
]
