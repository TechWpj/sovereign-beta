"""Round 5 — Error Recovery SFT Examples (Batch 05).

Nums 4080-4099 (20 examples).
Focus: edge cases, cascading failures, wrong tool selection, partial success.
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

    # 4080: shell process not found → already terminated
    _mt(4080, "Kill the process with PID 99999",
        "<|im_start|>assistant\n"
        "THOUGHT: G:kill PID 99999 | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 99999 -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Stop-Process : Cannot find a process with the process identifier 99999.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:PID doesn't exist | XX:shell(process not found)\n"
        "ANSWER: No process with PID 99999 exists — it may have already terminated or the PID is incorrect. Use `Get-Process` to see currently running processes and their PIDs if you need to find the right one.<|im_end|>"),

    # 4081: web_fetch redirect → follow redirect
    _mt(4081, "Fetch the content from http://github.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch github.com | OK | T:web_fetch S:1/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://github.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: HTTP 301 Moved Permanently. Redirecting to https://github.com/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:follow HTTPS redirect | H:301 to https | T:web_fetch S:2/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://github.com"}<|im_end|>'),

    # 4082: shell git stash conflict → list stashes
    _mt(4082, "Apply my git stash",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git stash apply | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git stash pop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: error: Your local changes to the following files would be overwritten by merge:\n    src/App.tsx\nPlease commit your changes or stash them before you merge.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:local changes conflict with stash | XX:shell(stash conflict) | show stash list | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo --- Stash list --- && git stash list && echo --- Local changes --- && git diff --name-only"}<|im_end|>'),

    # 4083: calculator overflow → use code_execute for big numbers
    _mt(4083, "Calculate 2 to the power of 1000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:2^1000 | OK | T:calculator S:1/2\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "2 ** 1000"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Result too large to display. Overflow error.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use Python for big int | XX:calculator(overflow) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 2 ** 1000\\nprint(f\\"2^1000 = {result}\\")\\nprint(f\\"Digits: {len(str(result))}\\")"}<|im_end|>'),

    # 4084: container_control image pull fails → check connectivity
    _mt(4084, "Pull the latest nginx Docker image",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pull nginx image | OK | T:container_control S:1/2\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "pull", "target": "docker", "command": "docker pull nginx:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Error response from daemon: Get \"https://registry-1.docker.io/v2/\": dial tcp: lookup registry-1.docker.io: no such host<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS resolution failed for Docker Hub | XX:container_control(DNS failed) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName registry-1.docker.io -Port 443 -InformationLevel Detailed"}<|im_end|>'),

    # 4085: file_read binary file → inform user
    _mt(4085, "Show me the contents of image.png",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read image.png | OK | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "image.png"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot display binary file content. File is a PNG image (245 KB).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:binary file, use verify_screen | H:PNG image, 245KB | XX:file_read(binary) | T:verify_screen S:2/2\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Describe the contents of image.png", "image_path": "image.png"}<|im_end|>'),

    # 4086: shell taskkill access denied → needs elevation
    _mt(4086, "Kill the svchost process",
        "<|im_start|>assistant\n"
        "THOUGHT: G:kill svchost | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "taskkill /F /IM svchost.exe"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Access is denied. The requested operation requires elevation.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:svchost is a system process | XX:shell(access denied) | should not kill svchost\n"
        "ANSWER: I can't kill svchost.exe — it's a critical Windows system process that hosts multiple essential services. Killing it would crash the system. If a specific svchost instance is using too much CPU or memory, I can help identify which service it's hosting and restart just that service. Would you like me to investigate?<|im_end|>"),

    # 4087: web_search gibberish query → clarify with user
    _mt(4087, "Search for ghjkl asdf qwerty",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search gibberish | OK | T:web_search S:1/1\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "ghjkl asdf qwerty", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No meaningful results found. Results returned were about keyboard layouts.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:gibberish query | H:no meaningful results | XX:web_search(gibberish)\n"
        "ANSWER: That looks like a keyboard mash rather than a search query. The results just returned articles about keyboard layouts (QWERTY, etc.). Could you clarify what you're actually looking for?<|im_end|>"),

    # 4088: shell node not installed → suggest nvm
    _mt(4088, "Run the Node.js server",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run Node server | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "node server.js"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'node' is not recognized as an internal or external command, operable program or batch file.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Node.js not installed | XX:shell(node not found)\n"
        "ANSWER: Node.js is not installed on this system. I can install it for you via winget: `winget install OpenJS.NodeJS.LTS`. This installs the latest LTS version. Alternatively, you can install nvm-windows for managing multiple Node versions. Want me to install it?<|im_end|>"),

    # 4089: code_execute infinite loop → timeout
    _mt(4089, "Run this code: while True: pass",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run infinite loop | OK | T:code_execute S:1/1\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "while True: pass"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Execution timed out after 30 seconds. The code contains an infinite loop.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:infinite loop timed out | XX:code_execute(timeout)\n"
        "ANSWER: That code runs an infinite loop (`while True: pass`) and was terminated after 30 seconds. An infinite loop with no exit condition will run forever, consuming CPU. If you need a long-running loop, add a break condition, a counter limit, or use `time.sleep()` to prevent CPU saturation.<|im_end|>"),

    # 4090: ids_scan requires admin → inform
    _mt(4090, "Run a deep intrusion detection scan",
        "<|im_start|>assistant\n"
        "THOUGHT: G:deep IDS scan | OK | T:ids_scan S:1/1\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"scan_type": "deep"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Deep scan requires administrator privileges. Run as administrator to enable full network packet analysis.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:needs admin | XX:ids_scan(needs elevation) | offer quick scan instead\n"
        "ANSWER: A deep IDS scan requires administrator privileges for full packet analysis. I can either: (1) run a quick scan that works without elevation, or (2) you can restart the terminal as administrator and I'll run the deep scan. Which do you prefer?<|im_end|>"),

    # 4091: audio_control no audio device → inform
    _mt(4091, "Increase the volume to 80%",
        "<|im_start|>assistant\n"
        "THOUGHT: G:set volume 80% | OK | T:audio_control S:1/1\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "value": 80}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No audio output device found. Check your sound settings or reconnect your speakers/headphones.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no audio device | XX:audio_control(no device)\n"
        "ANSWER: No audio output device was detected. Your speakers or headphones may be disconnected, or the audio driver might need reinstalling. Check: (1) physical connections, (2) Windows Sound settings (right-click speaker icon → Sound settings), (3) Device Manager for disabled audio devices.<|im_end|>"),

    # 4092: shell rsync not found on Windows → use robocopy
    _mt(4092, "Sync my project folder to the backup drive",
        "<|im_start|>assistant\n"
        "THOUGHT: G:sync project to backup | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rsync -avz C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\ D:\\\\backup\\\\sovereign\\\\"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'rsync' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rsync not available, use robocopy (Windows native) | XX:shell(rsync not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "robocopy C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign D:\\\\backup\\\\sovereign /MIR /XD .git __pycache__ /NJH /NJS /NDL"}<|im_end|>'),

    # 4093: code_execute import from wrong module → correct import
    _mt(4093, "Parse this XML string for me",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse XML | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from lxml import etree\\nxml = \\"<root><item>Hello</item></root>\\"\\ntree = etree.fromstring(xml)\\nprint(tree.find(\\"item\\").text)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'lxml'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:lxml not installed, use stdlib xml.etree | XX:code_execute(no lxml) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import xml.etree.ElementTree as ET\\nxml = \\"<root><item>Hello</item></root>\\"\\ntree = ET.fromstring(xml)\\nprint(tree.find(\\"item\\").text)"}<|im_end|>'),

    # 4094: shell git clone auth required → inform user
    _mt(4094, "Clone the private repository git@github.com:company/internal-tools.git",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git clone private repo | OK | T:shell S:1/1\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone git@github.com:company/internal-tools.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: git@github.com: Permission denied (publickey).\nfatal: Could not read from remote repository.\nPlease make sure you have the correct access rights and the repository exists.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSH key auth failed | XX:shell(permission denied)\n"
        "ANSWER: SSH authentication failed — your SSH key isn't configured for this GitHub account. Options: (1) Generate an SSH key: `ssh-keygen -t ed25519` and add it to GitHub → Settings → SSH keys, (2) use HTTPS instead: `git clone https://github.com/company/internal-tools.git` with a personal access token, (3) use `gh auth login` if you have the GitHub CLI installed.<|im_end|>"),

    # 4095: screen_interact coordinates out of range → use ui_inspect
    _mt(4095, "Click the button at position 5000, 3000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click at (5000,3000) | OK | T:screen_interact S:1/2\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 5000, "y": 3000}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Coordinates (5000, 3000) are outside the screen bounds (2560x1440).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:coords out of bounds | H:screen is 2560x1440 | XX:screen_interact(out of bounds)\n"
        "ANSWER: Those coordinates (5000, 3000) are outside your screen resolution of 2560x1440. The valid range is x: 0-2559, y: 0-1439. Can you describe which button you want me to click? I can use UI inspection to find its actual coordinates.<|im_end|>"),

    # 4096: file_write readonly file → change permissions
    _mt(4096, "Update the hosts file to add a custom domain entry",
        "<|im_start|>assistant\n"
        "THOUGHT: G:edit hosts file | OK | T:file_write S:1/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts", "content": "127.0.0.1 myapp.local\\n", "append": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: PermissionError: [Errno 13] Permission denied: 'C:\\Windows\\System32\\drivers\\etc\\hosts' — file is read-only and requires administrator access.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:hosts file needs admin | XX:file_write(permission denied) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Process powershell -Verb RunAs -ArgumentList \\"Add-Content -Path C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts -Value \'127.0.0.1 myapp.local\'\\"" }<|im_end|>'),

    # 4097: web_fetch content too large → truncate
    _mt(4097, "Download the full Wikipedia page for the United States",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch Wikipedia US page | OK | T:web_fetch S:1/1\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/wiki/United_States"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: WARNING: Response truncated. Content was 485 KB — only first 50 KB returned. The United States of America (USA), commonly known as the United States (U.S.) or America, is a country primarily located in North America...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:content truncated but usable | H:got intro and major sections\n"
        "ANSWER: The Wikipedia page for the United States is very large (485 KB), so I received a truncated version. I have the introduction and main sections. What specific information are you looking for? I can fetch a more targeted section or search for specific facts.<|im_end|>"),

    # 4098: shell invalid PowerShell syntax → fix
    _mt(4098, "List files modified in the last 24 hours",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recently modified files | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Path . -Recurse | Where-Object { $_.LastWriteTime > (Get-Date).AddDays(-1) | Select-Object FullName, LastWriteTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ParserError: Missing closing '}' in statement block or type definition.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:missing closing brace | XX:shell(syntax error) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Path . -Recurse -File | Where-Object { $_.LastWriteTime -gt (Get-Date).AddDays(-1) } | Select-Object FullName, LastWriteTime | Sort-Object LastWriteTime -Descending | Select-Object -First 20"}<|im_end|>'),

    # 4099: multi-step cascading failure: search fails, fallback to cached, then answer
    _mt(4099, "What's the current weather in San Francisco?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:SF weather | OK | T:web_search S:1/3\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "San Francisco weather today", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Network timeout. Unable to reach search engine.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:web search failed, try direct fetch | XX:web_search(timeout) | T:web_fetch S:2/3\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://wttr.in/San+Francisco?format=3"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Connection timed out after 10 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:both web tools failed, network down | XX:web_fetch(timeout)\n"
        "ANSWER: I'm unable to check the weather right now — both web search and direct fetch are timing out, which suggests your internet connection may be down. Try opening a website in your browser to verify connectivity. Once you're back online, I can check the weather for you.<|im_end|>"),
]
