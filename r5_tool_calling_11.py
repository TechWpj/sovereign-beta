"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 11).

Nums 3200-3219 (20 examples).
Focus: security tools, academic search, memory operations, multi-step workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3200: memory_search — recall previous conversation
    _tc(3200, "What did we talk about yesterday regarding the API redesign?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- conversation history is episodic session data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for API redesign with yesterday time range. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, no access to past sessions)\n"
        "Selection: Option A --- memory_search is required for episodic recall.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memory entries related to API redesign discussion.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "API redesign discussion", "time_range": "yesterday"}'),

    # 3201: academic_search — research paper lookup
    _tc(3201, "Find recent papers on transformer attention mechanisms",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- recent papers require live search\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search for transformer attention papers. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for arXiv papers. (Risk: Low, but academic_search is specialized)\n"
        "Selection: Option A --- academic_search is purpose-built for paper discovery.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 recent papers on transformer attention improvements.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "transformer attention mechanism improvements 2025", "max_results": 5}'),

    # 3202: ids_scan — run intrusion detection
    _tc(3202, "Run a quick intrusion detection scan",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- IDS results depend on current system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ids_scan quick scan. (Risk: Low, Time: Fast)\n"
        "Option B: Multiple shell security checks. (Risk: Medium, incomplete coverage)\n"
        "Selection: Option A --- ids_scan provides automated comprehensive scanning.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns quick scan results with any detected anomalies or all-clear.\n\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"scan_type": "quick"}'),

    # 3203: encrypted_traffic — analyze TLS connections
    _tc(3203, "Check for any suspicious encrypted traffic on my network",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- encrypted traffic analysis requires live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: encrypted_traffic analyze on default interface. (Risk: Low, Time: Fast)\n"
        "Option B: shell Wireshark capture. (Risk: Medium, Wireshark may not be installed)\n"
        "Selection: Option A --- encrypted_traffic is the dedicated TLS analysis tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns analysis of TLS connections with any suspicious patterns flagged.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze", "interface": "default"}'),

    # 3204: external_ai — ask Claude for code review
    _tc(3204, "Ask Claude to review this function: def add(a, b): return a + b",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I can review code myself but user wants Claude specifically\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: external_ai with Claude for code review. (Risk: Low, Time: Seconds)\n"
        "Option B: ANSWER with my own review. (Risk: Low, but user wants external AI)\n"
        "Selection: Option A --- user explicitly requested Claude review.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Claude returns review with type checking and edge case suggestions.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review this Python function for correctness, edge cases, and best practices:\\n\\ndef add(a, b):\\n    return a + b"}'),

    # 3205: shell — check system uptime
    _tc(3205, "How long has my computer been running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system uptime is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell compute uptime from last boot time. (Risk: Low, Time: Fast)\n"
        "Option B: system_map uptime. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- CIM instance gives precise days, hours, minutes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns uptime in days, hours, and minutes since last boot.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3206: multi-step — search memories then web
    _mt(3206, "Remind me what I learned about Rust lifetimes, and if I haven't studied it, look it up",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- user's learning history is episodic data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search first, fall back to web_search if nothing found. (Risk: Low, Time: Fast)\n"
        "Option B: web_search directly. (Risk: Low, but skips user's past learning)\n"
        "Selection: Option A --- check memory first to honor user's request for recall.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: memory_search returns any stored notes about Rust lifetimes.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Rust lifetimes"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No relevant memories found for 'Rust lifetimes'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- no memory found, web_search needed for fresh content\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Rust lifetimes explanation. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may lack detail)\n"
        "Selection: Option A --- web_search provides community-vetted explanations.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results explaining Rust lifetimes.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust lifetimes explained simply", "max_results": 5}<|im_end|>'),

    # 3207: code_execute — data analysis
    _tc(3207, "Calculate the mean and standard deviation of these numbers: 12, 15, 18, 22, 25, 30, 35",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- statistics module is core Python stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with statistics module. (Risk: Zero, Time: Instant)\n"
        "Option B: calculator with manual formulas. (Risk: Medium, tedious for 7 values)\n"
        "Selection: Option A --- statistics module computes mean and stdev directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Mean around 22.43, stdev around 8.26.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import statistics\\ndata = [12, 15, 18, 22, 25, 30, 35]\\nmean = statistics.mean(data)\\nstdev = statistics.stdev(data)\\nprint(f\\"Mean: {mean:.2f}\\")\\nprint(f\\"Std Dev: {stdev:.2f}\\")\\nprint(f\\"Min: {min(data)}, Max: {max(data)}\\")\\nprint(f\\"Count: {len(data)}\\")" }'),

    # 3208: port_scanner — scan specific ports
    _tc(3208, "Scan localhost for common web server ports",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- port states are live system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner on 127.0.0.1 with common web ports. (Risk: Low, Time: Fast)\n"
        "Option B: shell Test-NetConnection for each port. (Risk: Low, slower for multiple ports)\n"
        "Selection: Option A --- port_scanner handles multi-port scans efficiently.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns open/closed status for ports 80, 443, 3000, 5000, 8000, 8080, 8443.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "80,443,3000,5000,8000,8080,8443"}'),

    # 3209: file_write — create a batch script
    _tc(3209, "Create a batch script to restart my development servers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- batch script patterns are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with batch script that kills and restarts services. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute to generate script. (Risk: Low, but file_write is direct)\n"
        "Selection: Option A --- file_write creates the batch file in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: restart_servers.bat created with kill, wait, and restart commands.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "restart_servers.bat", "content": "@echo off\\necho Stopping existing servers...\\ntaskkill /F /IM node.exe 2>nul\\ntaskkill /F /IM python.exe 2>nul\\necho Waiting for cleanup...\\ntimeout /t 2 /nobreak >nul\\necho Starting backend...\\nstart \\"Backend\\" cmd /k \\"cd C:\\\\Users\\\\treyd\\\\projects\\\\backend && python -m uvicorn main:app --port 8000\\"\\necho Starting frontend...\\nstart \\"Frontend\\" cmd /k \\"cd C:\\\\Users\\\\treyd\\\\projects\\\\frontend && npm run dev\\"\\necho All servers started.\\n"}'),

    # 3210: system_map — CPU information
    _tc(3210, "What CPU do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- CPU model is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map cpu query. (Risk: Low, Time: Fast)\n"
        "Option B: shell WMI Win32_Processor. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map is the dedicated hardware info tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU model name, cores, and clock speed.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "cpu"}'),

    # 3211: browser_interact — click a button
    _tc(3211, "Click the 'Submit' button on the webpage",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- Submit button selectors are common but page-dependent\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact click with multiple Submit selectors. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact click at visual position. (Risk: Medium, needs coordinates)\n"
        "Selection: Option A --- CSS selectors cover common Submit button patterns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Submit button clicked on the active webpage.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button[type=submit], button:has-text(Submit), input[type=submit]"}'),

    # 3212: shell — network adapter info
    _tc(3212, "Show me my network adapters and their IP addresses",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network adapter config is live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-NetIPAddress filtered to IPv4 non-loopback. (Risk: Low, Time: Fast)\n"
        "Option B: network_monitor interfaces. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-NetIPAddress gives adapter alias and IP in clean table.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns network adapters with their IPv4 addresses and prefix lengths.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -ne \'127.0.0.1\' } | Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table -AutoSize"}'),

    # 3213: ANSWER — explain CORS
    _tc(3213, "What is CORS and why does it cause errors?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- CORS is a well-established web security concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for explanation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- CORS is stable web platform knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **CORS** (Cross-Origin Resource Sharing) is a browser security mechanism that blocks web pages from making requests to a different domain than the one serving the page. If your frontend at `localhost:3000` calls an API at `localhost:8000`, the browser blocks it unless the API sends back `Access-Control-Allow-Origin` headers. Fix it by configuring your backend to include the correct CORS headers — in FastAPI, use `CORSMiddleware`; in Express, use the `cors` package."),

    # 3214: multi-step — 3-step: search -> fetch -> save
    _mt(3214, "Find the Python PEP 8 style guide, download it, and save a summary",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- PEP 8 URL is known but content verification needs fetch\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for PEP 8, web_fetch content, file_write summary. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, user wants file saved)\n"
        "Selection: Option A --- 3-step pipeline: search, fetch, save.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns PEP 8 URL at peps.python.org.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PEP 8 Python style guide official", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. PEP 8 – Style Guide for Python Code | peps.python.org - https://peps.python.org/pep-0008/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- URL confirmed, web_fetch will return content\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch PEP 8 page content. (Risk: Low, Time: Fast)\n"
        "Option B: Skip fetch, summarize from memory. (Risk: Medium, may miss updates)\n"
        "Selection: Option A --- web_fetch ensures current content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PEP 8 key guidelines on indentation, line length, imports.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://peps.python.org/pep-0008/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: PEP 8 – Style Guide for Python Code. Use 4 spaces per indentation level. Limit lines to 79 characters. Use blank lines to separate functions and classes. Imports should be on separate lines. Use spaces around operators. Use docstrings for all public modules, functions, classes, and methods.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- key points extracted, file_write is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write structured summary. (Risk: Low, Time: Instant)\n"
        "Option B: ANSWER only. (Risk: Low, but user requested file save)\n"
        "Selection: Option A --- user explicitly asked to save a summary.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pep8_summary.txt created with 8 key points and source URL.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "pep8_summary.txt", "content": "PEP 8 — Python Style Guide Summary\\n===================================\\n\\n1. Indentation: 4 spaces (no tabs)\\n2. Line length: 79 characters max\\n3. Blank lines: 2 between top-level definitions, 1 between methods\\n4. Imports: one per line, grouped (stdlib, third-party, local)\\n5. Whitespace: spaces around operators, after commas\\n6. Docstrings: required for all public modules, functions, classes\\n7. Naming: snake_case for functions/variables, PascalCase for classes\\n8. Comments: complete sentences, update when code changes\\n\\nSource: https://peps.python.org/pep-0008/\\n"}<|im_end|>'),

    # 3215: user_credentials — store an API key
    _tc(3215, "Save my OpenAI API key: sk-abc123def456",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- credential storage is a well-defined operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials store for openai api_key. (Risk: Low, Time: Instant)\n"
        "Option B: file_write to .env file. (Risk: Medium, less secure)\n"
        "Selection: Option A --- user_credentials provides secure credential storage.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: OpenAI API key stored securely in credential store.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "store", "service": "openai", "key": "api_key", "value": "sk-abc123def456"}'),

    # 3216: shell — disk health check
    _tc(3216, "Check the health of my hard drives",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk health is live hardware telemetry\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-PhysicalDisk for health and status. (Risk: Low, Time: Fast)\n"
        "Option B: shell SMART data via CrystalDiskInfo. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- Get-PhysicalDisk provides built-in health status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns disk names, media type, health status, and sizes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}} | Format-Table -AutoSize"}'),

    # 3217: software_control — install a package
    _tc(3217, "Install Visual Studio Code",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- winget package ID for VS Code is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control install Microsoft.VisualStudioCode. (Risk: Low, Time: Minutes)\n"
        "Option B: shell winget install. (Risk: Low, Time: Minutes)\n"
        "Selection: Option A --- software_control is the dedicated software management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code installed via winget or already-installed message.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Microsoft.VisualStudioCode"}'),

    # 3218: code_execute — regex extraction
    _tc(3218, "Extract all email addresses from this text: Contact us at support@example.com or sales@company.org for more info",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- email regex extraction is a standard pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with re.findall email pattern. (Risk: Low, Time: Instant)\n"
        "Option B: Answer by visual inspection. (Risk: Low for simple text, but code is reliable)\n"
        "Selection: Option A --- regex ensures no emails are missed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints support@example.com and sales@company.org.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\ntext = \\"Contact us at support@example.com or sales@company.org for more info\\"\\nemails = re.findall(r\\"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}\\", text)\\nfor e in emails:\\n    print(e)"}'),

    # 3219: clock — current time
    _tc(3219, "What time is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is live system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock tool. (Risk: Low, Time: Instant)\n"
        "Option B: shell Get-Date. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- clock is the dedicated time tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current date and time string.\n\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),
]
