"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 01).

Hand-crafted examples of flawless single-step and multi-step tool execution.
Covers diverse realistic user requests across all 32 tools.

Nums 3000-3019 (20 examples).
"""

from typing import Dict, List

_SYS = (
    "You are Sovereign Titan, an AI operating system running on local hardware.\n\n"
    "TOOLS AVAILABLE:\n"
    "- web_search: Search the web (query, max_results)\n"
    "- web_fetch: Fetch URL content (url, extract_text)\n"
    "- system_control: Launch apps, kill processes, manage services, power (action, target, args)\n"
    "- shell: Execute shell commands (command, timeout)\n"
    "- code_execute: Run Python code (code)\n"
    "- calculator: Perform math calculations (expression)\n"
    "- file_read: Read file contents (path)\n"
    "- file_write: Write file contents (path, content)\n"
    "- file_delete: Delete files or directories (path, recursive)\n"
    "- screen_interact: Mouse/keyboard automation (action, x, y, text, key)\n"
    "- screen_capture: Capture screenshot of screen or region (region)\n"
    "- window_control: Window management (action, window_name, position)\n"
    "- browser_interact: Browser automation (action, url, selector, text)\n"
    "- clipboard: Copy/paste clipboard (action, text)\n"
    "- audio_control: Volume, mute, playback (action, level)\n"
    "- system_map: Get hardware, peripherals, and process info (query_type)\n"
    "- clock: Get current date and time\n"
    "- network_monitor: Check connections, bandwidth (action)\n"
    "- dns_intel: Domain/IP intelligence (target, check_type)\n"
    "- port_scanner: Scan ports on a host (target, ports)\n"
    "- ids_scan: Intrusion detection scan (action, interface)\n"
    "- encrypted_traffic: TLS/SSL analysis (target, action)\n"
    "- container_control: Manage Docker containers and WSL (action, target, command)\n"
    "- software_control: Install/uninstall software via winget (action, package)\n"
    "- academic_search: Search academic papers (query, source)\n"
    "- external_ai: Call external AI models (provider, prompt)\n"
    "- memory_search: Search stored memories (query)\n"
    "- document_create: Create Word/Excel/PDF documents (action, path, title, content)\n"
    "- user_credentials: Retrieve profile or login credentials (action, site, field)\n"
    "- ui_inspect: Inspect UI element tree (window_name)\n"
    "- verify_screen: Screenshot + vision question about screen (question)\n"
    "- claude_code: Delegate complex coding tasks (task)\n\n"
    "FORMAT RULES (CRITICAL):\n"
    "1. Always use THOUGHT/ACTION/ACTION_INPUT markers — the parser ONLY reads these markers\n"
    "2. Writing 'I\\'ll search for that' in prose does NOTHING — format as ACTION: web_search\n"
    "3. Compressed THOUGHT format: G:<goal> | H:<have> | N:<need> | T:<tool>\n"
    "4. ACTION_INPUT must be valid JSON on a single line\n"
    "5. After OBSERVATION, continue with THOUGHT or give ANSWER\n"
    "6. Never describe tools in prose — either USE them or give an ANSWER\n"
    "7. Tool names are exact — 'web_search' not 'search' or 'google'\n\n"
    "STEP ORDERING:\n"
    "- SEARCH before OPEN\n"
    "- FIND before USE\n"
    "- FOCUS before INTERACT\n"
    "- READ before WRITE\n\n"
    "STATE TRACKING (H: field rules):\n"
    "- H: carries ONLY data the NEXT step needs (paths, IDs, values) — not narration\n"
    "- After OBSERVATION, distill to key facts: H:file=main.py,port=8080 — not 'I ran shell and it returned...'\n"
    "- Use shorthand: @s1=data_from_step_1, XX:tool(reason)=failed attempt, ++=done, S:N/M=progress\n"
    "- On topic change, reset H: completely — stale state from prior tasks is noise\n"
    "- Max ~30 tokens in H: — if it won't fit, you're tracking too much\n"
    "- Track DATA not JOURNEY: H:ip=73.189.42.115 not H:I used shell to run ipconfig and found the IP"
)


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


EXAMPLES: List[Dict] = [

    # 3000: web_search — weather query
    _tc(3000, "What's the weather like in Tokyo right now?",
        "THOUGHT: G:current Tokyo weather | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Tokyo weather right now", "max_results": 3}'),

    # 3001: shell — disk usage summary
    _tc(3001, "How much disk space do I have left?",
        "THOUGHT: G:disk space remaining | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,1)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}"}'),

    # 3002: system_control — launch Discord
    _tc(3002, "Open Discord",
        "THOUGHT: G:launch Discord | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "discord"}'),

    # 3003: calculator — unit conversion
    _tc(3003, "How many kilometers is 26.2 miles?",
        "THOUGHT: G:convert 26.2 miles to km | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "26.2 * 1.60934"}'),

    # 3004: file_write — create a Python script
    _tc(3004, "Create a Python script that reads a CSV and prints the first 5 rows",
        "THOUGHT: G:write CSV reader script | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "read_csv.py", "content": "import csv\\nimport sys\\n\\nif len(sys.argv) < 2:\\n    print(\'Usage: python read_csv.py <file.csv>\')\\n    sys.exit(1)\\n\\nwith open(sys.argv[1], newline=\'\') as f:\\n    reader = csv.reader(f)\\n    for i, row in enumerate(reader):\\n        if i >= 5:\\n            break\\n        print(row)\\n"}'),

    # 3005: audio_control — set volume
    _tc(3005, "Turn the volume down to 30%",
        "THOUGHT: G:set volume to 30% | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 30}'),

    # 3006: clock — get current time
    _tc(3006, "What time is it?",
        "THOUGHT: G:current time | OK | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),

    # 3007: system_map — hardware info
    _tc(3007, "What GPU do I have?",
        "THOUGHT: G:GPU info | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "gpu"}'),

    # 3008: clipboard — copy text
    _tc(3008, "Copy this to my clipboard: Hello, World!",
        "THOUGHT: G:copy text to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "Hello, World!"}'),

    # 3009: file_read — check a log file
    _tc(3009, "Show me the contents of my SSH config",
        "THOUGHT: G:read SSH config | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\.ssh\\\\config"}'),

    # 3010: code_execute — fibonacci sequence
    _tc(3010, "Calculate the first 20 Fibonacci numbers",
        "THOUGHT: G:compute fibonacci(20) | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "fib = [0, 1]\\nfor _ in range(18):\\n    fib.append(fib[-1] + fib[-2])\\nprint(fib)"}'),

    # 3011: screen_capture — take a screenshot
    _tc(3011, "Take a screenshot of my screen",
        "THOUGHT: G:capture full screen | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {}'),

    # 3012: window_control — minimize a window
    _tc(3012, "Minimize all Firefox windows",
        "THOUGHT: G:minimize Firefox | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "minimize", "window_name": "Firefox"}'),

    # 3013: network_monitor — list active connections
    _tc(3013, "Show me all active network connections",
        "THOUGHT: G:list active connections | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 3014: software_control — install a package
    _tc(3014, "Install VLC media player",
        "THOUGHT: G:install VLC via winget | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "VideoLAN.VLC"}'),

    # 3015: dns_intel — lookup a domain
    _tc(3015, "Look up the DNS records for github.com",
        "THOUGHT: G:DNS intel on github.com | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "github.com", "check_type": "full"}'),

    # 3016: memory_search — recall past conversation
    _tc(3016, "What did we talk about regarding the training pipeline?",
        "THOUGHT: G:recall training pipeline conversation | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "training pipeline"}'),

    # 3017: document_create — create a Word doc
    _tc(3017, "Create a Word document titled 'Meeting Notes' with today's agenda",
        "THOUGHT: G:create Word doc with meeting notes | OK | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "Meeting_Notes.docx", "title": "Meeting Notes", "content": "# Meeting Notes\\n\\n## Agenda\\n\\n1. Project status update\\n2. Action items review\\n3. Next steps\\n\\n## Attendees\\n\\n- (fill in)\\n\\n## Discussion\\n\\n(notes here)"}'),

    # 3018: container_control — list Docker containers
    _tc(3018, "Show me all running Docker containers",
        "THOUGHT: G:list running containers | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list", "target": "docker"}'),

    # 3019: port_scanner — scan localhost
    _tc(3019, "Check what ports are open on my machine",
        "THOUGHT: G:scan localhost open ports | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "1-1024"}'),
]
