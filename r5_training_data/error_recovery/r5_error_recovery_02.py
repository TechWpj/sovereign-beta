"""Round 5 — Error Recovery (Unhappy Path) SFT Examples (Batch 02).

More failed OBSERVATION scenarios: network errors, encoding issues, resource conflicts,
unexpected output formats. Model must diagnose and adapt.

Nums 4020-4039 (20 examples).
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 4020: JSON parse error in code — fix malformed JSON
    _mt(4020, "Parse this JSON file: data.json",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read and parse data.json | N:file contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "data.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"users": [{"name": "Alice", "age": 30,}, {"name": "Bob" "age": 25}]}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "THOUGHT: G:JSON is malformed | H:trailing comma after 30, missing comma between Bob fields | fix and parse | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\n# Fix the malformed JSON: remove trailing comma, add missing comma\\nraw = \'{\\\"users\\\": [{\\\"name\\\": \\\"Alice\\\", \\\"age\\\": 30}, {\\\"name\\\": \\\"Bob\\\", \\\"age\\\": 25}]}\'\\ndata = json.loads(raw)\\nfor u in data[\\\"users\\\"]:\\n    print(f\\\"{u[\\\'name\\\']}: {u[\\\'age\\\']} years old\\\")"}'),

    # 4021: winget install fails — package ID mismatch
    _mt(4021, "Install 7-Zip",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install 7-Zip via winget | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "7-Zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No package found matching '7-Zip'. Multiple matches: 7zip.7zip, 7zip.7zip.Alpha<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:package ID needs exact match | H:XX:software_control(ambiguous) | use exact ID 7zip.7zip | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "7zip.7zip"}<|im_end|>'),

    # 4022: screen_interact — coordinates out of bounds
    _mt(4022, "Click at the bottom-right corner of my secondary monitor",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click bottom-right of second monitor | OK | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 3840, "y": 2160}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Coordinates (3840, 2160) are outside the virtual screen bounds (0,0)-(3840,1080).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:coords out of bounds | H:XX:screen_interact(OOB) | screen height is 1080, not 2160, secondary monitor is side-by-side | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 3820, "y": 1060}<|im_end|>'),

    # 4023: shell — access denied running admin command
    _mt(4023, "Clear the DNS cache",
        "<|im_start|>assistant\n"
        "THOUGHT: G:flush DNS cache | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ipconfig /flushdns"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: The requested operation requires elevation (Run as administrator).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:needs admin rights | H:XX:shell(elevation required) | use PowerShell with elevation | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Process powershell -ArgumentList \\"Clear-DnsClientCache\\" -Verb RunAs -Wait"}<|im_end|>'),

    # 4024: web_search — rate limited
    _mt(4024, "Search for the latest GPU benchmarks",
        "<|im_start|>assistant\n"
        "THOUGHT: G:latest GPU benchmarks | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest GPU benchmarks 2025 comparison", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Rate limit exceeded. Please wait before making another request.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rate limited on web_search | H:XX:web_search(rate limit) | try memory first, may have cached results | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "GPU benchmark comparison performance"}<|im_end|>'),

    # 4025: container_control — container doesn't exist
    _mt(4025, "Start the mysql container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start mysql container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "mysql"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No such container: mysql<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:mysql container doesn\'t exist | H:XX:container_control(not found) | need to create it first | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name mysql -e MYSQL_ROOT_PASSWORD=root -p 3306:3306 mysql:8"}<|im_end|>'),

    # 4026: file_read — binary file, can't display
    _mt(4026, "Show me what's in screenshot.png",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read screenshot.png | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "screenshot.png"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Cannot display binary file contents. File is a PNG image (2.4 MB).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:binary file, can\'t read as text | H:XX:file_read(binary) | use verify_screen to analyze the image instead | T:verify_screen\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Describe the contents of the image at screenshot.png in detail."}<|im_end|>'),

    # 4027: shell — PowerShell cmdlet returns error for missing module
    _mt(4027, "Check my Exchange mailbox status",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Exchange mailbox status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Mailbox -Identity treyd"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Get-Mailbox : The term \'Get-Mailbox\' is not recognized. The Exchange module is not installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Exchange module not available | H:XX:shell(module missing) | this is a local PC, not an Exchange server\n"
        "ANSWER: The Exchange PowerShell module isn't installed on this machine — that cmdlet is only available on Exchange servers or systems with the Exchange Management Tools. If you need to check your email, I can open Outlook or navigate to your webmail in the browser instead.<|im_end|>"),

    # 4028: code_execute — recursion depth exceeded
    _mt(4028, "Calculate factorial of 5000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:factorial(5000) | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def factorial(n):\\n    if n <= 1: return 1\\n    return n * factorial(n-1)\\nprint(factorial(5000))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: RecursionError: maximum recursion depth exceeded in comparison<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:recursion depth exceeded | H:XX:code_execute(RecursionError) | use math.factorial or iterative approach | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nresult = math.factorial(5000)\\nprint(f\\\"Factorial of 5000 has {len(str(result))} digits\\\")\\nprint(f\\\"First 50 digits: {str(result)[:50]}...\\\")"}'),

    # 4029: web_fetch — connection timeout
    _mt(4029, "Fetch the content from https://slow-api.example.com/data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch slow API data | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://slow-api.example.com/data", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Connection timed out after 10 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:connection timed out | H:XX:web_fetch(timeout) | try shell curl with longer timeout | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sS --max-time 30 https://slow-api.example.com/data", "timeout": 60}<|im_end|>'),

    # 4030: memory_search — no results found
    _mt(4030, "What did we discuss about quantum computing?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recall quantum computing discussion | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "quantum computing discussion"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No matching memories found for query: quantum computing discussion<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no memories about quantum computing | H:XX:memory_search(no results) | we haven\'t discussed this topic before\n"
        "ANSWER: I don't have any stored memories about quantum computing — it seems we haven't discussed that topic before. Would you like me to research it now? I can search the web for the latest developments in quantum computing.<|im_end|>"),

    # 4031: shell — python script fails with traceback
    _mt(4031, "Run my data processing script: python process_data.py",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run process_data.py | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python process_data.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Traceback (most recent call last):\n  File \"process_data.py\", line 12, in <module>\n    df = pd.read_csv(\"input.csv\")\nFileNotFoundError: [Errno 2] No such file or directory: 'input.csv'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:script failed — input.csv missing | H:XX:shell(FileNotFoundError at line 12) | check what CSV files exist | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem *.csv | Select-Object Name, Length, LastWriteTime"}<|im_end|>'),

    # 4032: browser_interact — no browser session
    _mt(4032, "Click the search button in Chrome",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click search button in Chrome | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button[type=submit]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No active browser session. Launch a browser first.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no browser session | H:XX:browser_interact(no session) | launch Chrome first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "chrome"}<|im_end|>'),

    # 4033: system_control — process already running
    _mt(4033, "Open Discord",
        "<|im_start|>assistant\n"
        "THOUGHT: G:launch Discord | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "discord"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Discord is already running (PID 14523). Window brought to foreground.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Discord already running | H:pid=14523, already foregrounded | done\n"
        "ANSWER: Discord is already running and I've brought it to the foreground for you.<|im_end|>"),

    # 4034: clipboard — empty clipboard
    _mt(4034, "Paste what's on my clipboard",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clipboard is empty.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard is empty | H:no data on clipboard\n"
        "ANSWER: Your clipboard is currently empty — there's nothing copied to paste. Would you like me to copy something for you?<|im_end|>"),

    # 4035: code_execute — ZeroDivisionError
    _mt(4035, "What's the average score if total is 0 and count is 0?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:compute average 0/0 | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "total = 0\\ncount = 0\\navg = total / count\\nprint(f\\\"Average: {avg}\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ZeroDivisionError: division by zero<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:division by zero | H:XX:code_execute(ZeroDivisionError) | count is 0, average is undefined\n"
        "ANSWER: The average is **undefined** when the count is 0 — you can't divide by zero. If there are no scores, there's no meaningful average to compute. In code, you'd typically handle this with a check: `avg = total / count if count > 0 else 0`.<|im_end|>"),

    # 4036: shell — disk full when writing
    _mt(4036, "Download this large file to my hard drive",
        "<|im_start|>assistant\n"
        "THOUGHT: G:download large file | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri https://example.com/large-dataset.zip -OutFile C:\\\\Users\\\\treyd\\\\Downloads\\\\large-dataset.zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: There is not enough space on the disk. Required: 15.2 GB, Available: 3.1 GB on C:\\\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:not enough disk space | H:XX:shell(disk full), need=15.2GB, free=3.1GB on C: | check other drives | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Where-Object {$_.Free -gt 16GB} | Select-Object Name, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}"}<|im_end|>'),

    # 4037: encrypted_traffic — host not reachable
    _mt(4037, "Analyze TLS traffic to internal.corp.local",
        "<|im_start|>assistant\n"
        "THOUGHT: G:TLS analysis on internal host | OK | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "internal.corp.local", "action": "analyze"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: DNS resolution failed for internal.corp.local. Host not found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS failed for internal host | H:XX:encrypted_traffic(DNS fail) | .local domain suggests this is internal, check if on VPN | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object {$_.InterfaceDescription -like \'*VPN*\' -or $_.InterfaceDescription -like \'*Tunnel*\'} | Select-Object Name, Status"}<|im_end|>'),

    # 4038: window_control — window not found
    _mt(4038, "Maximize the Slack window",
        "<|im_start|>assistant\n"
        "THOUGHT: G:maximize Slack | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Slack"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No window found with name 'Slack'. Available windows: Chrome, VS Code, Windows Terminal, File Explorer<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Slack not open | H:XX:window_control(not found) | need to launch it first | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "slack"}<|im_end|>'),

    # 4039: shell — git push rejected, need to pull first
    _mt(4039, "Push my changes to GitHub",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git push | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git push origin master"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ! [rejected]        master -> master (non-fast-forward)\nerror: failed to push some refs\nhint: Updates were rejected because the tip of your current branch is behind its remote counterpart.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:push rejected, remote has new commits | H:XX:shell(non-fast-forward) | need to pull and merge first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git pull --rebase origin master"}<|im_end|>'),
]
