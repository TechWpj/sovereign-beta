"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 01).

Hand-crafted examples of flawless single-step tool execution using the
full System 2 cognitive loop (ECE, TTC, Integrity Check, Predictive Anchor).

Nums 3000-3019 (20 examples).
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc

EXAMPLES: List[Dict] = [

    # 3000: web_search --- weather query
    _tc(3000, "What's the weather like in Tokyo right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- weather is real-time data, not in training weights\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current Tokyo weather. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a weather API endpoint. (Risk: Medium, needs specific URL)\n"
        "Selection: Option A --- general search is most reliable for current conditions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns 3 results with Tokyo temperature and conditions.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Tokyo weather right now", "max_results": 3}'),

    # 3001: shell --- disk usage summary
    _tc(3001, "How much disk space do I have left?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is runtime data, must query system\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PSDrive for filesystem summary. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=storage. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-PSDrive gives precise free/used GB per drive.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table with drive names, UsedGB, and FreeGB columns.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,1)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}"}'),

    # 3002: system_control --- launch Discord
    _tc(3002, "Open Discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a known application, launch command is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process discord. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord application window opens successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "discord"}'),

    # 3003: calculator --- unit conversion
    _tc(3003, "How many kilometers is 26.2 miles?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- conversion factor 1.60934 is stable mathematical constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with 26.2 * 1.60934. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with Python math. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator is purpose-built for arithmetic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns 42.16 (approximately).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "26.2 * 1.60934"}'),

    # 3004: file_write --- create a Python script
    _tc(3004, "Create a Python script that reads a CSV and prints the first 5 rows",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- CSV reading is well-known Python stdlib pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a script using csv module. (Risk: Low, Time: Fast)\n"
        "Option B: file_write using pandas. (Risk: Medium, pandas may not be installed)\n"
        "Selection: Option A --- stdlib csv module has zero dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File read_csv.py created successfully on disk.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "read_csv.py", "content": "import csv\\nimport sys\\n\\nif len(sys.argv) < 2:\\n    print(\'Usage: python read_csv.py <file.csv>\')\\n    sys.exit(1)\\n\\nwith open(sys.argv[1], newline=\'\') as f:\\n    reader = csv.reader(f)\\n    for i, row in enumerate(reader):\\n        if i >= 5:\\n            break\\n        print(row)\\n"}'),

    # 3005: audio_control --- set volume
    _tc(3005, "Turn the volume down to 30%",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- audio_control API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control set_volume 30. (Risk: Low, Time: Instant)\n"
        "Option B: shell with PowerShell audio COM objects. (Risk: Medium, complex)\n"
        "Selection: Option A --- dedicated tool is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System volume set to 30%.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 30}'),

    # 3006: clock --- get current time
    _tc(3006, "What time is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is purely runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock tool. (Risk: Zero, Time: Instant)\n"
        "Option B: shell Get-Date. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- clock is the dedicated tool for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current date and time in local timezone.\n\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),

    # 3007: system_map --- hardware info
    _tc(3007, "What GPU do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I may know the user's GPU from prior sessions, but must verify\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map with query_type=gpu. (Risk: Low, Time: Fast)\n"
        "Option B: shell rocm-smi or Get-CimInstance. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map provides structured GPU info.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GPU model name, VRAM, and driver info.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "gpu"}'),

    # 3008: clipboard --- copy text
    _tc(3008, "Copy this to my clipboard: Hello, World!",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- clipboard API is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy action. (Risk: Low, Time: Instant)\n"
        "Option B: shell Set-Clipboard. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dedicated clipboard tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Text 'Hello, World!' placed on system clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "Hello, World!"}'),

    # 3009: file_read --- check a log file
    _tc(3009, "Show me the contents of my SSH config",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- SSH config path is standard but file may not exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read the standard SSH config path. (Risk: Low, Time: Fast)\n"
        "Option B: shell cat ~/.ssh/config. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns SSH config file contents or file-not-found error.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\.ssh\\\\config"}'),

    # 3010: code_execute --- fibonacci sequence
    _tc(3010, "Calculate the first 20 Fibonacci numbers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- Fibonacci algorithm is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with iterative Fibonacci. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator with repeated expressions. (Risk: High, 20 separate calls)\n"
        "Selection: Option A --- code_execute handles loops natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints list of 20 Fibonacci numbers starting [0, 1, 1, 2, 3, 5, ...].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "fib = [0, 1]\\nfor _ in range(18):\\n    fib.append(fib[-1] + fib[-2])\\nprint(fib)"}'),

    # 3011: screen_capture --- take a screenshot
    _tc(3011, "Take a screenshot of my screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- screen_capture API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture with no region (full screen). (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell screenshot script. (Risk: Medium, complex)\n"
        "Selection: Option A --- dedicated tool is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a full-screen screenshot image.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}'),

    # 3012: window_control --- minimize a window
    _tc(3012, "Minimize all Firefox windows",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window_control minimize is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control minimize Firefox. (Risk: Low, Time: Instant)\n"
        "Option B: shell PowerShell Win32 API call. (Risk: Medium, complex)\n"
        "Selection: Option A --- window_control is the dedicated window management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All Firefox windows minimized to taskbar.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "minimize", "window_name": "Firefox"}'),

    # 3013: network_monitor --- list active connections
    _tc(3013, "Show me all active network connections",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network state is purely runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor connections action. (Risk: Low, Time: Fast)\n"
        "Option B: shell netstat or Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dedicated tool provides structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of active TCP/UDP connections with remote IPs and ports.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 3014: software_control --- install a package
    _tc(3014, "Install VLC media player",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VLC winget package ID is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control install VideoLAN.VLC. (Risk: Low, Time: Minutes)\n"
        "Option B: shell winget install. (Risk: Low, Time: Minutes)\n"
        "Selection: Option A --- software_control wraps winget with proper error handling.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VLC installed successfully via winget.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "VideoLAN.VLC"}'),

    # 3015: dns_intel --- lookup a domain
    _tc(3015, "Look up the DNS records for github.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- DNS records change frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel full check on github.com. (Risk: Low, Time: Fast)\n"
        "Option B: shell nslookup or Resolve-DnsName. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel provides comprehensive DNS analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns A, AAAA, MX, NS, and TXT records for github.com.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "github.com", "check_type": "full"}'),

    # 3016: memory_search --- recall past conversation
    _tc(3016, "What did we talk about regarding the training pipeline?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- session history requires episodic recall\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for training pipeline. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, may hallucinate)\n"
        "Selection: Option A --- must use memory_search for episodic recall.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not fabricate session history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: memory_search returns prior conversation snippets about training pipeline.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "training pipeline"}'),

    # 3017: document_create --- create a Word doc
    _tc(3017, "Create a Word document titled 'Meeting Notes' with today's agenda",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document_create API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with markdown content. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute using python-docx. (Risk: Medium, library may not be installed)\n"
        "Selection: Option A --- dedicated tool handles format conversion.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Meeting_Notes.docx created with agenda template.\n\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "Meeting_Notes.docx", "title": "Meeting Notes", "content": "# Meeting Notes\\n\\n## Agenda\\n\\n1. Project status update\\n2. Action items review\\n3. Next steps\\n\\n## Attendees\\n\\n- (fill in)\\n\\n## Discussion\\n\\n(notes here)"}'),

    # 3018: container_control --- list Docker containers
    _tc(3018, "Show me all running Docker containers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- container state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control list docker. (Risk: Low, Time: Fast)\n"
        "Option B: shell docker ps. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- container_control provides structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of running containers with names, images, and ports.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list", "target": "docker"}'),

    # 3019: port_scanner --- scan localhost
    _tc(3019, "Check what ports are open on my machine",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- open ports are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner on 127.0.0.1 common ports. (Risk: Low, Time: Seconds)\n"
        "Option B: shell Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- port_scanner provides comprehensive port analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of open ports on localhost in the 1-1024 range.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "1-1024"}'),
]
