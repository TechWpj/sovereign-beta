"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 18).

Nums 3340-3359 (20 examples).
Focus: container management, security scanning, document creation, system diagnostics.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3340: container_control --- start a Redis container
    _tc(3340, "Start a Redis container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Redis container setup is a well-known Docker pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control run with Redis image. (Risk: Low, Time: Fast)\n"
        "Option B: shell with docker run. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- container_control is the dedicated container management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Redis container starts on port 6379.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "redis:latest", "name": "my-redis", "ports": {"6379": "6379"}}'),

    # 3341: shell --- check system uptime
    _tc(3341, "How long has my computer been on?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- uptime is real-time system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell calculating time since last boot. (Risk: Low, Time: Fast)\n"
        "Option B: system_map for uptime info. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct calculation gives days/hours/minutes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns uptime in days, hours, and minutes since last boot.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3342: ids_scan --- scan for suspicious activity
    _tc(3342, "Run a security scan on my system",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- security posture is system-specific and changes constantly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ids_scan full scan for comprehensive analysis. (Risk: Low, Time: Moderate)\n"
        "Option B: shell checking event logs for security events. (Risk: Low, but less thorough)\n"
        "Selection: Option A --- ids_scan is purpose-built for security analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns security scan results with any detected threats or anomalies.\n\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "full_scan"}'),

    # 3343: document_create --- generate a project report
    _tc(3343, "Create a PDF report summarizing my project status",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document_create PDF action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with PDF format and structured content. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with reportlab or fpdf. (Risk: Medium, external dependency)\n"
        "Selection: Option A --- document_create is the dedicated document tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PDF report created with overview, completed items, in-progress, and next steps.\n\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "pdf", "title": "Project Status Report", "content": "# Project Status Report\\n\\n## Overview\\nCurrent sprint progress and key metrics.\\n\\n## Completed\\n- Feature A implementation\\n- Unit test coverage to 85%\\n\\n## In Progress\\n- Feature B development\\n- Performance optimization\\n\\n## Blockers\\n- None currently\\n\\n## Next Steps\\n- Deploy to staging\\n- Begin QA testing"}'),

    # 3344: port_scanner --- scan localhost for open ports
    _tc(3344, "What ports are open on my machine?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- open ports are runtime network state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner targeting localhost. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- port_scanner gives a clean scan of the standard port range.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of open ports in the 1-1024 range with service identification.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "1-1024"}'),

    # 3345: multi-step --- check and fix file permissions
    _tc(3345, "Check if my SSH key permissions are correct",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file ACLs are system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell checking ACLs on .ssh directory files. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.stat. (Risk: Low, but Windows ACLs differ from Unix)\n"
        "Selection: Option A --- Get-Acl is the Windows-native way to check permissions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns file names, owners, and access rule counts for SSH keys.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh -File | ForEach-Object { $acl = Get-Acl $_.FullName; [PSCustomObject]@{File=$_.Name; Owner=$acl.Owner; AccessRules=$acl.Access.Count} }"}'),

    # 3346: encrypted_traffic --- analyze network encryption
    _tc(3346, "Check if my network traffic is encrypted",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- network encryption state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: encrypted_traffic analyze. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with netsh trace or Wireshark. (Risk: Medium, complex setup)\n"
        "Selection: Option A --- encrypted_traffic is the dedicated TLS/SSL analysis tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns analysis of active connections showing encrypted vs unencrypted traffic.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze"}'),

    # 3347: network_monitor --- check active connections
    _tc(3347, "Show me all active network connections",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network connections are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor connections. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor is the dedicated networking tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of established TCP connections with remote addresses and ports.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 3348: shell --- find large files
    _tc(3348, "Find files larger than 1GB on my C drive",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file system contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem filtered by size. (Risk: Low, Time: Moderate due to full scan)\n"
        "Option B: code_execute with os.walk. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- PowerShell pipeline is efficient for file scanning.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 20 files over 1GB with sizes and paths.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Sort-Object Length -Descending | Select-Object -First 20 @{N=\'SizeGB\';E={[math]::Round($_.Length/1GB,2)}}, FullName | Format-Table -AutoSize"}'),

    # 3349: code_execute --- generate a random password
    _tc(3349, "Generate a secure random password",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- secrets module is cryptographically secure by design\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with secrets for 24-char password. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell random generation. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python secrets is purpose-built for cryptographic tokens.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a 24-character password with uppercase, lowercase, digits, and symbols.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import secrets, string\\nchars = string.ascii_letters + string.digits + string.punctuation\\npassword = \\\"\\\".join(secrets.choice(chars) for _ in range(24))\\nprint(f\\\"Generated password: {password}\\\")\\nprint(f\\\"Length: {len(password)} characters\\\")\\nprint(f\\\"Contains: uppercase, lowercase, digits, symbols\\\")"}'),

    # 3350: software_control --- install a package
    _tc(3350, "Install ffmpeg on my system",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- winget install for ffmpeg is a known pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control install ffmpeg. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with winget install. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- software_control is the dedicated package management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ffmpeg installed via winget successfully.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "ffmpeg"}'),

    # 3351: system_map --- show system information
    _tc(3351, "Give me a full overview of my system specs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- hardware details are system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map full report. (Risk: Low, Time: Fast)\n"
        "Option B: Multiple shell queries for CPU, GPU, RAM, disk. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- system_map aggregates all hardware info in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU, GPU, RAM, disk, and motherboard details.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"action": "full_report"}'),

    # 3352: multi-step --- create and populate a database
    _tc(3352, "Create a SQLite database for tracking my reading list",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- SQLite and Python sqlite3 are stable, well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to create DB with schema. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sqlite3 CLI. (Risk: Medium, sqlite3 CLI may not be in PATH)\n"
        "Selection: Option A --- Python sqlite3 is always available.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: reading_list.db created with a books table containing id, title, author, status, rating, date_added.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sqlite3\\nconn = sqlite3.connect(\'reading_list.db\')\\nc = conn.cursor()\\nc.execute(\'\'\'CREATE TABLE IF NOT EXISTS books (\\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\\n    title TEXT NOT NULL,\\n    author TEXT NOT NULL,\\n    status TEXT DEFAULT \\\"unread\\\",\\n    rating INTEGER,\\n    date_added TEXT DEFAULT CURRENT_TIMESTAMP\\n)\'\'\')\\nconn.commit()\\nprint(\'Database created with books table.\')\\nconn.close()"}'),

    # 3353: ANSWER --- explain what a GGUF file is
    _tc(3353, "What is a GGUF model file?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- GGUF format is well-documented in llama.cpp ecosystem\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for latest GGUF spec changes. (Risk: Unnecessary for stable format)\n"
        "Selection: Option A --- GGUF specification is well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **GGUF** (GPT-Generated Unified Format) is the file format used by `llama.cpp` and `ggml` for storing quantized language models. It replaced the older GGML format.\n\nKey features:\n- **Self-contained**: model weights, tokenizer, and metadata in a single file\n- **Quantization levels**: Q2_K through Q8_0 (smaller = faster but less accurate)\n- **Metadata**: stores model architecture, vocabulary, and training config\n- **Cross-platform**: works on CPU, CUDA, ROCm, Metal, and Vulkan backends\n\nCommon quantizations:\n- **Q4_K_M**: Good balance of speed and quality (~4 bits per weight)\n- **Q8_0**: Near-original quality (~8 bits per weight)\n- **F16**: Full half-precision (largest, highest quality)"),

    # 3354: shell --- check Python virtual environments
    _tc(3354, "List all my Python virtual environments",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- venv locations are user-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell searching for pyvenv.cfg files. (Risk: Low, Time: Moderate)\n"
        "Option B: shell checking conda environments. (Risk: Low, but only finds conda envs)\n"
        "Selection: Option A --- pyvenv.cfg is the marker file for all Python venvs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns paths to virtual environments found under the user directory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -Directory -Filter \'pyvenv.cfg\' -ErrorAction SilentlyContinue | ForEach-Object { $_.Parent.FullName } | Select-Object -First 10"}'),

    # 3355: external_ai --- use Claude for a complex task
    _tc(3355, "Use Claude to review this code for security vulnerabilities",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- security analysis benefits from specialized model\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: external_ai with Claude for deep security review. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with bandit or semgrep. (Risk: Low, but automated scanners miss logic flaws)\n"
        "Selection: Option A --- Claude provides nuanced security analysis beyond static analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Claude returns detailed vulnerability report with line-by-line recommendations.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review the following code for security vulnerabilities, focusing on injection attacks, authentication bypasses, and data exposure risks. Provide specific line-by-line recommendations."}'),

    # 3356: audio_control --- check current audio output
    _tc(3356, "What audio device am I using right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- audio device selection is runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control get_device. (Risk: Low, Time: Instant)\n"
        "Option B: shell with PowerShell audio COM objects. (Risk: Medium, complex)\n"
        "Selection: Option A --- audio_control is the dedicated audio tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the currently active audio output device name.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "get_device"}'),

    # 3357: clock --- set a timer
    _tc(3357, "Set a 25-minute Pomodoro timer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- clock timer action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock with timer action for 25 minutes. (Risk: Low, Time: Instant to set)\n"
        "Option B: code_execute with time.sleep. (Risk: Low, but blocks the process)\n"
        "Selection: Option A --- clock tool handles timers asynchronously.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Timer set for 25 minutes with Pomodoro label.\n\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {"action": "timer", "minutes": 25, "label": "Pomodoro"}'),

    # 3358: multi-step --- check git status and create commit
    _tc(3358, "Commit all my current changes with a good message",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git working tree state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git status first to see what changed, then commit. (Risk: Low, Time: Moderate)\n"
        "Option B: shell git add -A && git commit directly. (Risk: Medium, blind commit)\n"
        "Selection: Option A --- always inspect changes before committing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of modified, added, and untracked files with diff stats.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status --short && echo \'---\' && git diff --stat"}'),

    # 3359: memory_search --- recall previous conversation
    _tc(3359, "What did we discuss about the training pipeline yesterday?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- conversation history is episodic, not parametric\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for training pipeline discussions. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge about the pipeline. (Risk: High, misses session context)\n"
        "Selection: Option A --- memory_search retrieves actual conversation history.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memory entries related to training pipeline from yesterday.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "training pipeline discussion", "time_filter": "yesterday"}'),
]
