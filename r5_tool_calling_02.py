"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 02).

Nums 3020-3039 (20 examples).
Multi-step chains and advanced single-step tool usage.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3020: shell — find running python processes
    _tc(3020, "Are there any Python processes running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process list is runtime data, not in training weights\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-Process to list python processes. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=processes. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Process with filter gives precise Python-specific output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of python processes with PID, CPU, and memory, or empty if none running.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python* -ErrorAction SilentlyContinue | Select-Object Id, ProcessName, CPU, WorkingSet"}'),

    # 3021: web_fetch — grab a specific page
    _tc(3021, "Get me the content from https://httpbin.org/get",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- httpbin is a known test API but response is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the URL directly. (Risk: Low, Time: Fast)\n"
        "Option B: shell with curl or Invoke-WebRequest. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- web_fetch is the dedicated URL fetching tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with headers, origin IP, and request info from httpbin.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://httpbin.org/get", "extract_text": true}'),

    # 3022: system_control — kill a process
    _tc(3022, "Kill Notepad",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Notepad is a known Windows process, kill action is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill notepad. (Risk: Low, Time: Instant)\n"
        "Option B: shell Stop-Process -Name notepad. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for process management.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad process terminated successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "notepad"}'),

    # 3023: file_delete — remove a temp file
    _tc(3023, "Delete the file temp_output.txt from my Desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file path is user-specified, file may or may not exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete with the full Desktop path. (Risk: Low, Time: Instant)\n"
        "Option B: shell Remove-Item. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_delete is the dedicated file removal tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File temp_output.txt deleted or error if not found.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\temp_output.txt"}'),

    # 3024: ui_inspect — check UI elements
    _tc(3024, "What buttons are visible in the Settings window?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- UI state is runtime data, must inspect live window\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ui_inspect the Settings window. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen with a question about buttons. (Risk: Medium, less precise)\n"
        "Selection: Option A --- ui_inspect returns structured element tree.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns UI element tree showing buttons, text fields, and controls in Settings.\n\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Settings"}'),

    # 3025: verify_screen — check what's on screen
    _tc(3025, "Is there an error dialog on my screen right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen with question about error dialogs. (Risk: Low, Time: Fast)\n"
        "Option B: screen_capture then manually analyze. (Risk: Medium, two-step)\n"
        "Selection: Option A --- verify_screen combines capture and analysis in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns yes/no with description of any visible error dialogs.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is there an error dialog or warning popup visible on the screen?"}'),

    # 3026: academic_search — find papers
    _tc(3026, "Find recent papers on reinforcement learning from human feedback",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know RLHF concepts but recent papers require live search\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on arxiv for RLHF. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for RLHF papers. (Risk: Low, less focused results)\n"
        "Selection: Option A --- academic_search targets research databases directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of recent arxiv papers on RLHF with titles, authors, and abstracts.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "reinforcement learning from human feedback", "source": "arxiv"}'),

    # 3027: encrypted_traffic — analyze TLS
    _tc(3027, "Check the TLS certificate for google.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- TLS certificates rotate frequently, must check live\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: encrypted_traffic certificate check on google.com. (Risk: Low, Time: Fast)\n"
        "Option B: shell openssl s_client. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- encrypted_traffic provides structured cert analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns certificate details including issuer, expiry, and validity for google.com.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "google.com", "action": "certificate"}'),

    # 3028: ids_scan — run intrusion detection
    _tc(3028, "Run a quick intrusion detection scan",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- IDS results depend on current system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ids_scan quick_scan. (Risk: Low, Time: Seconds)\n"
        "Option B: shell with manual security checks. (Risk: Medium, less comprehensive)\n"
        "Selection: Option A --- ids_scan is the dedicated intrusion detection tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns scan results with any detected anomalies or all-clear status.\n\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "quick_scan"}'),

    # 3029: external_ai — call another model
    _tc(3029, "Ask GPT-4 to write a haiku about programming",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- I could write a haiku myself but user wants GPT-4 specifically\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: external_ai call to OpenAI with haiku prompt. (Risk: Low, Time: Seconds)\n"
        "Option B: Answer directly from my own generation. (Risk: Low, but user wants GPT-4)\n"
        "Selection: Option A --- user explicitly requested GPT-4.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: GPT-4 returns a 5-7-5 syllable haiku about programming.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "openai", "prompt": "Write a haiku about programming. Output only the haiku, nothing else."}'),

    # 3030: claude_code — delegate refactoring
    _tc(3030, "Refactor the logging module to use structured JSON output",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I know logging patterns but multi-file refactoring needs an agent\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: claude_code to handle the multi-file refactoring. (Risk: Low, Time: Minutes)\n"
        "Option B: Multiple file_read + file_write calls manually. (Risk: Medium, many steps)\n"
        "Selection: Option A --- claude_code excels at complex multi-file code changes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: claude_code refactors logging to JSON output across all relevant files.\n\n"
        "ACTION: claude_code\n"
        'ACTION_INPUT: {"task": "Refactor sovereign_titan/logging to use structured JSON output with timestamps and log levels"}'),

    # 3031: user_credentials — get profile info
    _tc(3031, "What's my GitHub username?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user-specific credentials are not in training data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials get GitHub username. (Risk: Low, Time: Instant)\n"
        "Option B: shell gh auth status. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- user_credentials is the dedicated credential store.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the stored GitHub username for the user.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "github", "field": "username"}'),

    # 3032: browser_interact — navigate to URL
    _tc(3032, "Open YouTube in the browser",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- YouTube URL is well-known, browser navigation is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact navigate to YouTube. (Risk: Low, Time: Fast)\n"
        "Option B: system_control launch browser with URL arg. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- browser_interact gives control over the existing browser session.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser navigates to YouTube homepage.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://www.youtube.com"}'),

    # 3033: shell — check system uptime
    _tc(3033, "How long has my PC been running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system uptime is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell uptime calculation. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct PowerShell gives precise days/hours/minutes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns uptime in days, hours, and minutes since last boot.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3034: screen_interact — type text
    _tc(3034, "Type 'Hello from Sovereign Titan' into the active window",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- screen_interact type action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact type text. (Risk: Low, Time: Instant)\n"
        "Option B: shell via PowerShell SendKeys. (Risk: Medium, less reliable)\n"
        "Selection: Option A --- screen_interact is the dedicated keyboard input tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Text typed into the currently focused input field.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "type", "text": "Hello from Sovereign Titan"}'),

    # 3035: system_map — list peripherals
    _tc(3035, "What peripherals are connected to my PC?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- connected peripherals are runtime hardware state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map query_type=peripherals. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-PnpDevice. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map provides structured peripheral listing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of connected peripherals including keyboards, mice, and USB devices.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "peripherals"}'),

    # 3036: web_search — recipe lookup
    _tc(3036, "Find me a good chicken tikka masala recipe",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know general recipes but user wants a curated link\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for top-rated recipe. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, no link or rating)\n"
        "Selection: Option A --- web_search gives curated, rated recipes with links.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 recipe results with titles and URLs from food sites.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best chicken tikka masala recipe", "max_results": 5}'),

    # 3037: code_execute — sort a list of numbers
    _tc(3037, "Sort these numbers: 42, 17, 93, 5, 61, 28, 84",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- sorting is a trivial algorithmic task\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Python sorted(). (Risk: Zero, Time: Instant)\n"
        "Option B: calculator. (Risk: High, calculator cannot sort)\n"
        "Selection: Option A --- code_execute handles list operations natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints [5, 17, 28, 42, 61, 84, 93].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "nums = [42, 17, 93, 5, 61, 28, 84]\\nprint(sorted(nums))"}'),

    # 3038: file_write — create .gitignore
    _tc(3038, "Create a .gitignore for a Python project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- standard Python .gitignore patterns are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with standard Python gitignore entries. (Risk: Low, Time: Instant)\n"
        "Option B: web_fetch from gitignore.io. (Risk: Low, but unnecessary network call)\n"
        "Selection: Option A --- standard patterns are well-established, no need to fetch.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File .gitignore created with Python-specific exclusion patterns.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": ".gitignore", "content": "__pycache__/\\n*.py[cod]\\n*$py.class\\n*.egg-info/\\ndist/\\nbuild/\\n.eggs/\\n*.egg\\n.venv/\\nvenv/\\nenv/\\n.env\\n*.log\\n.pytest_cache/\\n.mypy_cache/\\n.tox/\\n"}'),

    # 3039: calculator — compound interest
    _tc(3039, "If I invest $10,000 at 7% annual return for 20 years, what will it be worth?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- compound interest formula is a stable mathematical identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with 10000 * (1.07)^20. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with Python math. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator is purpose-built for arithmetic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 38696.84.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07) ** 20"}'),
]
