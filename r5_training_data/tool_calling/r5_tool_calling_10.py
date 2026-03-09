"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 10).

Nums 3180-3199 (20 examples).
Focus: network diagnostics, file management, browser automation, system admin.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3180: network_monitor — current connections
    _tc(3180, "Show me all active network connections",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- active network connections are live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor connections. (Risk: Low, Time: Fast)\n"
        "Option B: shell netstat or Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor is the dedicated network tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of active TCP/UDP connections with remote addresses and ports.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 3181: dns_intel — lookup MX records
    _tc(3181, "What are the MX records for gmail.com?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- MX records can change, need live lookup\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel MX lookup for gmail.com. (Risk: Low, Time: Fast)\n"
        "Option B: shell nslookup -type=MX. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the dedicated DNS intelligence tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns MX records for gmail.com with priority values.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "gmail.com", "record_type": "MX"}'),

    # 3182: file_delete — remove a temp file
    _tc(3182, "Delete the file temp_output.log from my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- file path is specified, deletion is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete with full path. (Risk: Low, Time: Instant)\n"
        "Option B: shell Remove-Item. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- file_delete is the dedicated file removal tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: temp_output.log deleted from desktop.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\temp_output.log"}'),

    # 3183: browser_interact — navigate to URL
    _tc(3183, "Go to reddit.com in the browser",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- browser navigation is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact navigate to reddit.com. (Risk: Low, Time: Fast)\n"
        "Option B: system_control launch browser with URL. (Risk: Low, opens new window)\n"
        "Selection: Option A --- browser_interact navigates in the existing tab.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser navigates to https://www.reddit.com.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://www.reddit.com"}'),

    # 3184: shell — list running Docker containers
    _tc(3184, "Show me my running Docker containers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running containers are live runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell docker ps with formatted output. (Risk: Low, Time: Fast)\n"
        "Option B: container_control list. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- docker ps with custom format gives clean table output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of running containers with ID, names, image, status, ports.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \\"table {{.ID}}\\t{{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}\\""}'),

    # 3185: code_execute — base64 encode
    _tc(3185, "Base64 encode the string 'Hello, World!'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- base64 encoding is core Python stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with base64.b64encode. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Medium, easy to misremember encoded output)\n"
        "Selection: Option A --- code_execute gives exact encoding.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints SGVsbG8sIFdvcmxkIQ==.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import base64\\nresult = base64.b64encode(b\\"Hello, World!\\").decode()\\nprint(result)"}'),

    # 3186: multi-step — check if port is in use, then kill the process
    _mt(3186, "Something is using port 3000, find and kill it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process on port 3000 is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-NetTCPConnection to find PID, then Stop-Process. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner then shell. (Risk: Low, but shell is more direct)\n"
        "Selection: Option A --- Get-NetTCPConnection gives owning PID directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns process ID and name using port 3000.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | Select-Object OwningProcess | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  Id ProcessName\n --  -----------\n12456 node<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- PID identified, Stop-Process is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Stop-Process -Id 12456 -Force. (Risk: Low, Time: Instant)\n"
        "Option B: system_control kill. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Stop-Process with exact PID is most precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: node process 12456 terminated, port 3000 freed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 12456 -Force"}<|im_end|>'),

    # 3187: system_control — open calculator
    _tc(3187, "Open the Windows calculator",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Calculator is a standard Windows app\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch calc. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process calc. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Windows Calculator opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "calc"}'),

    # 3188: shell — get current user
    _tc(3188, "What user am I logged in as?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current user is runtime session data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell whoami. (Risk: Low, Time: Instant)\n"
        "Option B: shell $env:USERNAME. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- whoami returns domain\\username in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current username in domain\\user format.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "whoami"}'),

    # 3189: web_search — news lookup
    _tc(3189, "What's the latest news about SpaceX?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- news is highly time-sensitive\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for SpaceX latest news. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, news changes daily)\n"
        "Selection: Option A --- web_search is essential for current news.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 recent SpaceX news articles.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "SpaceX latest news March 2026", "max_results": 5}'),

    # 3190: file_read — view a log file
    _tc(3190, "Show me the last few lines of my server.log",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read with tail=30 for last lines. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-Content -Tail 30. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read with tail parameter is purpose-built.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last 30 lines of server.log.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "server.log", "tail": 30}'),

    # 3191: calculator — tip calculation
    _tc(3191, "What's a 20% tip on a $84.50 bill?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- percentage calculation is basic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator 84.50 * 0.20. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Low, simple arithmetic)\n"
        "Selection: Option A --- calculator confirms the exact result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 16.90.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "84.50 * 0.20"}'),

    # 3192: multi-step — read file, count lines, report
    _mt(3192, "How many lines of code are in my main.py?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read main.py, count lines, then ANSWER. (Risk: Low, Time: Fast)\n"
        "Option B: shell wc -l. (Risk: Low, only gives count without context)\n"
        "Selection: Option A --- file_read lets me count and describe the content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns contents of main.py showing a small script.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "main.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: import sys\nimport os\nfrom pathlib import Path\n\ndef main():\n    parser = argparse.ArgumentParser()\n    parser.add_argument('--port', type=int, default=8000)\n    args = parser.parse_args()\n    print(f'Starting on port {args.port}')\n    serve(args.port)\n\nif __name__ == '__main__':\n    main()\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- lines counted from observation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ANSWER with line count and summary. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute to count programmatically. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- file content is visible, manual count is reliable for 13 lines.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Your main.py has 13 lines of code. It's a simple entry point that parses a `--port` argument (default 8000) and calls `serve()`.<|im_end|>"),

    # 3193: screen_capture — capture specific region
    _tc(3193, "Take a screenshot of just the top-left corner of my screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- screen_capture with region is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture with custom region top-left 960x540. (Risk: Low, Time: Fast)\n"
        "Option B: Full screenshot then crop. (Risk: Low, unnecessary two steps)\n"
        "Selection: Option A --- direct region capture is more efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns screenshot of top-left 960x540 pixel region.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "custom", "x": 0, "y": 0, "width": 960, "height": 540}'),

    # 3194: shell — check if a service is running
    _tc(3194, "Is the Windows Search service running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- service status is live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-Service WSearch. (Risk: Low, Time: Instant)\n"
        "Option B: system_map services. (Risk: Low, returns all services)\n"
        "Selection: Option A --- Get-Service with specific name is targeted.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns WSearch service name, display name, and Running/Stopped status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service WSearch | Select-Object Name, DisplayName, Status"}'),

    # 3195: document_create — generate a text report
    _tc(3195, "Create a meeting notes template document",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- meeting notes templates are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with structured template. (Risk: Low, Time: Instant)\n"
        "Option B: file_write plain text. (Risk: Low, but document_create supports formatting)\n"
        "Selection: Option A --- document_create is the dedicated document tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Meeting notes template created with date, attendees, agenda, and action items.\n\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "txt", "filename": "meeting_notes_template.txt", "content": "MEETING NOTES\\n=============\\nDate: \\nAttendees: \\nAgenda:\\n  1. \\n  2. \\n  3. \\n\\nDiscussion Points:\\n- \\n\\nAction Items:\\n- [ ] \\n- [ ] \\n\\nNext Meeting: \\n"}'),

    # 3196: container_control — list Docker images
    _tc(3196, "List all my Docker images",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Docker images are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control list_images. (Risk: Low, Time: Fast)\n"
        "Option B: shell docker images. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- container_control is the dedicated Docker tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of local Docker images with repo, tag, and size.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list_images", "target": "docker"}'),

    # 3197: ANSWER — explain API
    _tc(3197, "What does API stand for and what is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- API is a foundational software concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- API is stable, universally understood terminology.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: API stands for **Application Programming Interface**. It's a defined set of rules and protocols that lets different software programs communicate with each other. When you open a weather app, it sends a request to a weather API, which returns the forecast data. The app never touches the weather database directly — the API acts as a middleman, exposing only the operations the developer intended to share."),

    # 3198: shell — git log
    _tc(3198, "Show me the last 5 git commits",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git history is runtime repository data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git log --oneline -5. (Risk: Low, Time: Instant)\n"
        "Option B: shell git log -5 with full format. (Risk: Low, verbose)\n"
        "Selection: Option A --- --oneline gives concise commit summaries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last 5 commit hashes and messages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git log --oneline -5"}'),

    # 3199: multi-step — fetch webpage then extract data
    _mt(3199, "Go to python.org and tell me the latest Python version",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- latest Python version changes with releases\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch python.org homepage, then ANSWER. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for latest Python version. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- python.org homepage always shows the latest version.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: python.org shows latest stable Python version on homepage.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.python.org"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.13.2 is now available. Download Python 3.13.2. Python 3.12.9 is also available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- version confirmed from official source\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ANSWER with version info from observation. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for more context. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- official source confirms the latest version.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: The latest Python version is **Python 3.13.2**. Python 3.12.9 is also available as a maintained release if you need the older branch.<|im_end|>"),
]
