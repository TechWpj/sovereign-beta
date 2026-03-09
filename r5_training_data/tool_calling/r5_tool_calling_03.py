"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 03).

Nums 3040-3059 (20 examples).
Multi-step chains demonstrating OBSERVATION handling and state tracking.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3040: multi-step — search then fetch (web research chain)
    _mt(3040, "Find the latest Python release and tell me what's new",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know Python releases exist but current version requires live data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest Python release, then web_fetch changelog. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch python.org directly. (Risk: Medium, may not land on release page)\n"
        "Selection: Option A --- search first to find the exact release page URL.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns links to the latest Python release page on python.org.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest Python release changelog 2025", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results: 1. Python 3.13.1 Release | python.org - https://www.python.org/downloads/release/python-3131/ ...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- changelog details require fetching the actual page\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the Python 3.13.1 release page. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for changelog summary. (Risk: Low, less detailed)\n"
        "Selection: Option A --- fetching the official page gives complete changelog.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns full release notes for Python 3.13.1 with new features and bug fixes.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.python.org/downloads/release/python-3131/", "extract_text": true}<|im_end|>'),

    # 3041: multi-step — read file then modify
    _mt(3041, "Add a new entry to my todo.txt that says 'Review PR #47'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I need to read the existing file to avoid overwriting\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read first, then file_write with appended entry. (Risk: Low, Time: Fast)\n"
        "Option B: shell echo >> to append. (Risk: Low, but less control over format)\n"
        "Selection: Option A --- read first to preserve existing content and maintain format.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: file_read returns current todo.txt contents.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "todo.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Contents of todo.txt:\n- Fix login bug\n- Update docs\n- Deploy staging<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- I have the exact file contents, appending is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with all existing entries plus the new one. (Risk: Low, Time: Instant)\n"
        "Option B: shell echo append. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_write ensures exact formatting control.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: todo.txt written with 4 entries including new 'Review PR #47'.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "todo.txt", "content": "- Fix login bug\\n- Update docs\\n- Deploy staging\\n- Review PR #47\\n"}<|im_end|>'),

    # 3042: multi-step — screenshot then verify
    _mt(3042, "Take a screenshot and tell me if OBS is recording",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture then verify_screen to analyze. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen directly. (Risk: Low, but user explicitly asked for screenshot)\n"
        "Selection: Option A --- user wants a screenshot taken, then analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: screen_capture saves a full screenshot to disk.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Screenshot saved to C:\\Users\\treyd\\screenshots\\capture_001.png<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- need VLM to analyze the screenshot for OBS indicators\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen to check for OBS recording indicator. (Risk: Low, Time: Fast)\n"
        "Option B: ui_inspect OBS window. (Risk: Medium, OBS may be minimized)\n"
        "Selection: Option A --- verify_screen uses vision to detect the recording indicator.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: verify_screen reports whether OBS recording indicator (red dot) is visible.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is OBS Studio visible and currently recording? Look for a red recording indicator."}<|im_end|>'),

    # 3043: shell — list installed Python packages
    _tc(3043, "What Python packages do I have installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime environment data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell pip list. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pkg_resources. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- pip list is the standard way to view installed packages.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns formatted table of all installed Python packages with versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --format=columns"}'),

    # 3044: system_control — launch with specific args
    _tc(3044, "Open PowerShell as admin",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- PowerShell elevation via Start-Process is standard Windows pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch PowerShell with elevation args. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process -Verb RunAs. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control handles app launches with args cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Elevated PowerShell window opens with UAC prompt.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "powershell", "args": "-NoExit -Command Start-Process powershell -Verb RunAs"}'),

    # 3045: web_search — technical question
    _tc(3045, "How do I configure Nginx as a reverse proxy?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I know Nginx config patterns but user likely wants a current guide\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Nginx reverse proxy guide. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss newer directives)\n"
        "Selection: Option A --- web_search provides up-to-date guide with examples.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results with Nginx reverse proxy configuration tutorials.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "nginx reverse proxy configuration guide", "max_results": 5}'),

    # 3046: code_execute — parse JSON data
    _tc(3046, "Parse this JSON and extract all email addresses: {\"users\": [{\"name\": \"Alice\", \"email\": \"alice@example.com\"}, {\"name\": \"Bob\", \"email\": \"bob@test.org\"}]}",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- JSON parsing and list comprehension are core Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json module and list comprehension. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly by reading the JSON. (Risk: Low, but code is more reliable)\n"
        "Selection: Option A --- code_execute gives verified extraction.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints ['alice@example.com', 'bob@test.org'].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = {\\\"users\\\": [{\\\"name\\\": \\\"Alice\\\", \\\"email\\\": \\\"alice@example.com\\\"}, {\\\"name\\\": \\\"Bob\\\", \\\"email\\\": \\\"bob@test.org\\\"}]}\\nemails = [u[\\\"email\\\"] for u in data[\\\"users\\\"]]\\nprint(emails)"}'),

    # 3047: audio_control — mute
    _tc(3047, "Mute the system audio",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- audio_control mute is a well-defined action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control mute. (Risk: Low, Time: Instant)\n"
        "Option B: shell with volume COM objects. (Risk: Medium, complex)\n"
        "Selection: Option A --- dedicated audio tool is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System audio muted successfully.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "mute"}'),

    # 3048: container_control — start a container
    _tc(3048, "Start the postgres Docker container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- container named 'postgres' may or may not exist\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control start postgres. (Risk: Low, Time: Seconds)\n"
        "Option B: shell docker start postgres. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- container_control provides structured error handling.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Postgres container starts or error if container not found.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "postgres"}'),

    # 3049: multi-step — find process then kill it
    _mt(3049, "Something is using port 8080, find and kill it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- port ownership is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-NetTCPConnection to find PID, then kill. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner first. (Risk: Low, but doesn't reveal PID)\n"
        "Selection: Option A --- Get-NetTCPConnection gives the owning PID directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PID of process listening on port 8080.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Select-Object OwningProcess, State"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: OwningProcess State\n------------- -----\n        12456 Listen<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- PID 12456 confirmed on port 8080, Stop-Process is reliable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Stop-Process -Id 12456 -Force. (Risk: Low, Time: Instant)\n"
        "Option B: system_control kill by PID. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- direct Stop-Process with confirmed PID.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Process 12456 terminated, port 8080 freed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 12456 -Force"}<|im_end|>'),

    # 3050: file_read — check env file
    _tc(3050, "Show me the environment variables in my .env file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- .env contents are user-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read .env. (Risk: Low, Time: Instant)\n"
        "Option B: shell type .env. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns key=value pairs from the .env file.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": ".env"}'),

    # 3051: calculator — tip calculation
    _tc(3051, "What's a 20% tip on a $87.50 bill?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- percentage calculation is basic arithmetic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator 87.50 * 0.20. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Low, but calculator is more precise)\n"
        "Selection: Option A --- calculator ensures exact result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns 17.50.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "87.50 * 0.20"}'),

    # 3052: shell — git status
    _tc(3052, "Show me the git status of my project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git status in project directory. (Risk: Low, Time: Fast)\n"
        "Option B: shell git diff --stat. (Risk: Low, less complete)\n"
        "Selection: Option A --- git status gives full working tree overview.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns branch name, staged/unstaged changes, and untracked files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status"}'),

    # 3053: software_control — update a package
    _tc(3053, "Update Node.js to the latest version",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Node.js winget package ID is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control upgrade OpenJS.NodeJS. (Risk: Low, Time: Minutes)\n"
        "Option B: shell winget upgrade. (Risk: Low, Time: Minutes)\n"
        "Selection: Option A --- software_control wraps winget with error handling.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Node.js upgraded to latest version via winget.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "upgrade", "package": "OpenJS.NodeJS"}'),

    # 3054: window_control — maximize a window
    _tc(3054, "Maximize the VS Code window",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window_control maximize is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control maximize Visual Studio Code. (Risk: Low, Time: Instant)\n"
        "Option B: shell Win32 API call. (Risk: Medium, complex)\n"
        "Selection: Option A --- window_control is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code window maximized to full screen.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Visual Studio Code"}'),

    # 3055: screen_interact — keyboard shortcut
    _tc(3055, "Press Ctrl+S to save the current document",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Ctrl+S is a universal save shortcut\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact hotkey ctrl+s. (Risk: Low, Time: Instant)\n"
        "Option B: shell SendKeys. (Risk: Medium, less reliable)\n"
        "Selection: Option A --- screen_interact is the dedicated keyboard input tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Ctrl+S sent to active window, triggering save.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+s"}'),

    # 3056: web_search — product comparison
    _tc(3056, "Compare the RTX 4090 vs RX 7900 XTX for machine learning",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I have parametric knowledge but benchmarks evolve with drivers\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current benchmark comparisons. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, benchmarks may be outdated)\n"
        "Selection: Option A --- web_search gives current benchmark data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results with GPU benchmark comparisons for ML workloads.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "RTX 4090 vs RX 7900 XTX machine learning performance comparison", "max_results": 5}'),

    # 3057: system_control — restart a service
    _tc(3057, "Restart the Windows Audio service",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- AudioSrv is the standard Windows Audio service name\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control restart_service AudioSrv. (Risk: Low, Time: Seconds)\n"
        "Option B: shell Restart-Service AudioSrv. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- system_control handles service management.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Windows Audio service restarted successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "restart_service", "target": "AudioSrv"}'),

    # 3058: memory_search — recall previous interaction
    _tc(3058, "Do you remember what model we fine-tuned last week?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- session history requires episodic recall, not parametric\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for fine-tuning history. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, may hallucinate past sessions)\n"
        "Selection: Option A --- must use memory_search for session recall per Epistemic Humility.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not fabricate session history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: memory_search returns stored conversation about fine-tuning from last week.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "fine-tuned model last week training"}'),

    # 3059: code_execute — regex extraction
    _tc(3059, "Extract all phone numbers from this text: 'Call me at 555-123-4567 or 555-987-6543'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- regex phone extraction is well-known pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with re.findall. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer by reading the text. (Risk: Low, but code is verifiable)\n"
        "Selection: Option A --- code_execute gives verified regex extraction.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints ['555-123-4567', '555-987-6543'].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\ntext = \\\"Call me at 555-123-4567 or 555-987-6543\\\"\\nphones = re.findall(r\\\"\\\\d{3}-\\\\d{3}-\\\\d{4}\\\", text)\\nprint(phones)"}'),
]
