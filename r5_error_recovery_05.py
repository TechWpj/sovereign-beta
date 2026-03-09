"""Round 5 — Error Recovery SFT Examples (Batch 05).

Nums 4080-4099 (20 examples).
Focus: edge cases, cascading failures, wrong tool selection, partial success.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4080: shell process not found → already terminated
    _mt(4080, "Kill the process with PID 99999",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Stop-Process with -Id is the standard PowerShell method.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Stop-Process -Id 99999 -Force. (Risk: low, Time: instant)\n"
        "Option B: taskkill /PID 99999 /F. (Risk: low, Time: instant)\n"
        "Selection: Option A --- native PowerShell cmdlet with -Force flag.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Process 99999 will be terminated, or an error if the PID does not exist.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 99999 -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Stop-Process : Cannot find a process with the process identifier 99999.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Assumed PID 99999 existed but it does not.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: No process with PID 99999 exists — it may have already terminated or the PID is incorrect. Use `Get-Process` to see currently running processes and their PIDs if you need to find the right one.<|im_end|>"),

    # 4081: web_fetch redirect → follow redirect
    _mt(4081, "Fetch the content from http://github.com",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.90 --- github.com is a well-known URL.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch http://github.com directly. (Risk: low, Time: fast)\n"
        "Option B: web_fetch https://github.com to skip redirect. (Risk: low, Time: fast)\n"
        "Selection: Option A --- use the URL the user provided.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: HTTP 301 redirect to https://github.com, or page content.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://github.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: HTTP 301 Moved Permanently. Redirecting to https://github.com/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Got a 301 redirect instead of content.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Follow the HTTPS redirect. (Risk: low)\n"
        "Option B: Inform user about the redirect. (Risk: low)\n"
        "Selection: Option A --- follow the redirect to get the actual content.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Full GitHub homepage HTML content.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://github.com"}<|im_end|>'),

    # 4082: shell git stash conflict → list stashes
    _mt(4082, "Apply my git stash",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- git stash pop is the standard way to apply and drop a stash.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git stash pop to apply and remove stash. (Risk: medium if conflicts, Time: fast)\n"
        "Option B: git stash apply to keep stash entry. (Risk: medium if conflicts, Time: fast)\n"
        "Selection: Option A --- user said 'apply', pop is the common intent.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Stashed changes applied to working tree, stash entry dropped.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git stash pop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: error: Your local changes to the following files would be overwritten by merge:\n    src/App.tsx\nPlease commit your changes or stash them before you merge.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Local uncommitted changes in src/App.tsx conflict with the stash.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show stash list and local changes for user to decide. (Risk: low)\n"
        "Option B: Commit local changes first, then re-apply stash. (Risk: medium)\n"
        "Selection: Option A --- let user see the situation before taking action.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Stash list entries and list of locally modified files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo --- Stash list --- && git stash list && echo --- Local changes --- && git diff --name-only"}<|im_end|>'),

    # 4083: calculator overflow → use code_execute for big numbers
    _mt(4083, "Calculate 2 to the power of 1000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- 2^1000 is a massive number, calculator may overflow.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use calculator tool. (Risk: medium --- overflow possible, Time: fast)\n"
        "Option B: Use code_execute with Python arbitrary-precision int. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try calculator first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either the result or an overflow error.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "2 ** 1000"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Result too large to display. Overflow error.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Calculator cannot handle 2^1000 due to overflow.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use code_execute with Python big int. (Risk: low)\n"
        "Option B: Return approximate scientific notation. (Risk: low)\n"
        "Selection: Option A --- Python handles arbitrary precision natively.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Exact value of 2^1000 and its digit count.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 2 ** 1000\\nprint(f\\"2^1000 = {result}\\")\\nprint(f\\"Digits: {len(str(result))}\\")"}<|im_end|>'),

    # 4084: container_control image pull fails → check connectivity
    _mt(4084, "Pull the latest nginx Docker image",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- docker pull nginx:latest is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control pull nginx:latest. (Risk: low, Time: depends on network)\n"
        "Option B: shell docker pull nginx:latest. (Risk: low, Time: depends on network)\n"
        "Selection: Option A --- use the dedicated container_control tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: nginx:latest image pulled successfully.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "pull", "target": "docker", "command": "docker pull nginx:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Error response from daemon: Get \"https://registry-1.docker.io/v2/\": dial tcp: lookup registry-1.docker.io: no such host<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. DNS resolution failed for Docker Hub registry.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Test network connectivity to Docker Hub. (Risk: low)\n"
        "Option B: Try alternate registry mirror. (Risk: medium)\n"
        "Selection: Option A --- diagnose the network issue first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Network test will reveal DNS or connectivity problem.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName registry-1.docker.io -Port 443 -InformationLevel Detailed"}<|im_end|>'),

    # 4085: file_read binary file → inform user
    _mt(4085, "Show me the contents of image.png",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- PNG is binary, file_read may not render it.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read on image.png. (Risk: medium --- binary may not display, Time: fast)\n"
        "Option B: verify_screen to describe the image. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try file_read first, fall back if binary.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either text content or a binary file error.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "image.png"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot display binary file content. File is a PNG image (245 KB).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. PNG is binary and cannot be displayed as text.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use verify_screen with image_path to describe the image. (Risk: low)\n"
        "Option B: Report file metadata only. (Risk: low)\n"
        "Selection: Option A --- VLM can describe the image contents.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: A text description of the image contents.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Describe the contents of image.png", "image_path": "image.png"}<|im_end|>'),

    # 4086: shell taskkill access denied → needs elevation
    _mt(4086, "Kill the svchost process",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- svchost is a system process, likely needs elevation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: taskkill /F /IM svchost.exe. (Risk: high --- system process, Time: fast)\n"
        "Option B: Warn user about system process dangers first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the task as requested.\n\n"
        "[INTEGRITY CHECK]\n"
        "Killing svchost.exe could crash the system. It hosts essential Windows services.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Access denied error --- svchost requires elevation and is protected.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "taskkill /F /IM svchost.exe"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Access is denied. The requested operation requires elevation.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Access denied as expected for a critical system process.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I can't kill svchost.exe — it's a critical Windows system process that hosts multiple essential services. Killing it would crash the system. If a specific svchost instance is using too much CPU or memory, I can help identify which service it's hosting and restart just that service. Would you like me to investigate?<|im_end|>"),

    # 4087: web_search gibberish query → clarify with user
    _mt(4087, "Search for ghjkl asdf qwerty",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.40 --- query looks like a keyboard mash, unlikely to yield useful results.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search as-is and report results. (Risk: low, Time: fast)\n"
        "Option B: Ask for clarification first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the search, report what comes back.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: No meaningful results or results about keyboard layouts.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "ghjkl asdf qwerty", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No meaningful results found. Results returned were about keyboard layouts.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Query was gibberish as suspected, only keyboard layout articles returned.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: That looks like a keyboard mash rather than a search query. The results just returned articles about keyboard layouts (QWERTY, etc.). Could you clarify what you're actually looking for?<|im_end|>"),

    # 4088: shell node not installed → suggest nvm
    _mt(4088, "Run the Node.js server",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- standard node server.js command.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: node server.js directly. (Risk: low, Time: fast)\n"
        "Option B: Check if Node.js is installed first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct execution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Server starts or error if Node is not installed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "node server.js"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'node' is not recognized as an internal or external command, operable program or batch file.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Node.js is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Node.js is not installed on this system. I can install it for you via winget: `winget install OpenJS.NodeJS.LTS`. This installs the latest LTS version. Alternatively, you can install nvm-windows for managing multiple Node versions. Want me to install it?<|im_end|>"),

    # 4089: code_execute infinite loop → timeout
    _mt(4089, "Run this code: while True: pass",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- this is an infinite loop, will time out.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Execute the code as requested. (Risk: high --- infinite loop, Time: will timeout)\n"
        "Option B: Warn user before executing. (Risk: low, Time: fast)\n"
        "Selection: Option A --- execute as requested, timeout will stop it.\n\n"
        "[INTEGRITY CHECK]\n"
        "This code will run forever. The executor has a timeout safeguard.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Execution timeout after 30 seconds.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "while True: pass"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Execution timed out after 30 seconds. The code contains an infinite loop.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Infinite loop timed out as predicted.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: That code runs an infinite loop (`while True: pass`) and was terminated after 30 seconds. An infinite loop with no exit condition will run forever, consuming CPU. If you need a long-running loop, add a break condition, a counter limit, or use `time.sleep()` to prevent CPU saturation.<|im_end|>"),

    # 4090: ids_scan requires admin → inform
    _mt(4090, "Run a deep intrusion detection scan",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- deep IDS scans typically require elevated privileges.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ids_scan with deep mode. (Risk: medium --- may need admin, Time: slow)\n"
        "Option B: Run quick scan instead. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the deep scan as requested.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Deep scan results or an elevation-required error.\n\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"scan_type": "deep"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Deep scan requires administrator privileges. Run as administrator to enable full network packet analysis.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Deep scan requires admin privileges we do not have.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: A deep IDS scan requires administrator privileges for full packet analysis. I can either: (1) run a quick scan that works without elevation, or (2) you can restart the terminal as administrator and I'll run the deep scan. Which do you prefer?<|im_end|>"),

    # 4091: audio_control no audio device → inform
    _mt(4091, "Increase the volume to 80%",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- audio_control set_volume is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control set_volume 80. (Risk: low, Time: instant)\n"
        "Option B: Check audio device status first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- set volume directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Volume set to 80% successfully.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "value": 80}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No audio output device found. Check your sound settings or reconnect your speakers/headphones.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No audio output device detected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: No audio output device was detected. Your speakers or headphones may be disconnected, or the audio driver might need reinstalling. Check: (1) physical connections, (2) Windows Sound settings (right-click speaker icon → Sound settings), (3) Device Manager for disabled audio devices.<|im_end|>"),

    # 4092: shell rsync not found on Windows → use robocopy
    _mt(4092, "Sync my project folder to the backup drive",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- rsync is a Linux tool, may not be on Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: rsync -avz source dest. (Risk: medium --- not native on Windows, Time: fast)\n"
        "Option B: robocopy /MIR (Windows native). (Risk: low, Time: fast)\n"
        "Selection: Option A --- try rsync first, fall back to robocopy.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: rsync may not be found on Windows; robocopy is the native alternative.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rsync -avz C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\ D:\\\\backup\\\\sovereign\\\\"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'rsync' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. rsync is not available on this Windows system.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use robocopy /MIR (Windows native equivalent). (Risk: low)\n"
        "Option B: Install rsync via chocolatey. (Risk: medium)\n"
        "Selection: Option A --- robocopy is built into Windows and does the same job.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: robocopy mirrors the directory tree, excluding .git and __pycache__.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "robocopy C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign D:\\\\backup\\\\sovereign /MIR /XD .git __pycache__ /NJH /NJS /NDL"}<|im_end|>'),

    # 4093: code_execute import from wrong module → correct import
    _mt(4093, "Parse this XML string for me",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- lxml is a popular XML library but may not be installed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use lxml.etree for XML parsing. (Risk: medium --- may not be installed, Time: fast)\n"
        "Option B: Use stdlib xml.etree.ElementTree. (Risk: low, Time: fast)\n"
        "Selection: Option A --- lxml is more feature-rich, try it first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: XML parsed and item text printed, or ModuleNotFoundError if lxml missing.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from lxml import etree\\nxml = \\"<root><item>Hello</item></root>\\"\\ntree = etree.fromstring(xml)\\nprint(tree.find(\\"item\\").text)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'lxml'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. lxml is not installed on this system.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use stdlib xml.etree.ElementTree instead. (Risk: low)\n"
        "Option B: pip install lxml first. (Risk: low)\n"
        "Selection: Option A --- stdlib module works without installation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: XML parsed successfully using stdlib, prints 'Hello'.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import xml.etree.ElementTree as ET\\nxml = \\"<root><item>Hello</item></root>\\"\\ntree = ET.fromstring(xml)\\nprint(tree.find(\\"item\\").text)"}<|im_end|>'),

    # 4094: shell git clone auth required → inform user
    _mt(4094, "Clone the private repository git@github.com:company/internal-tools.git",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- SSH clone requires a configured SSH key.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git clone via SSH. (Risk: medium --- key may not be configured, Time: moderate)\n"
        "Option B: git clone via HTTPS with token. (Risk: medium --- needs PAT, Time: moderate)\n"
        "Selection: Option A --- user provided SSH URL.\n\n"
        "[INTEGRITY CHECK]\n"
        "Private repo clone requires authentication. SSH key must be configured.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Clone succeeds or SSH authentication fails.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone git@github.com:company/internal-tools.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: git@github.com: Permission denied (publickey).\nfatal: Could not read from remote repository.\nPlease make sure you have the correct access rights and the repository exists.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. SSH key is not configured for this GitHub account.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: SSH authentication failed — your SSH key isn't configured for this GitHub account. Options: (1) Generate an SSH key: `ssh-keygen -t ed25519` and add it to GitHub → Settings → SSH keys, (2) use HTTPS instead: `git clone https://github.com/company/internal-tools.git` with a personal access token, (3) use `gh auth login` if you have the GitHub CLI installed.<|im_end|>"),

    # 4095: screen_interact coordinates out of range → use ui_inspect
    _mt(4095, "Click the button at position 5000, 3000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.50 --- coordinates (5000,3000) seem beyond typical screen bounds.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click at (5000, 3000). (Risk: high --- likely out of bounds, Time: instant)\n"
        "Option B: Check screen resolution first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the click as requested.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Coordinates out of screen bounds error.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 5000, "y": 3000}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Coordinates (5000, 3000) are outside the screen bounds (2560x1440).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Coordinates are outside the 2560x1440 screen resolution.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Those coordinates (5000, 3000) are outside your screen resolution of 2560x1440. The valid range is x: 0-2559, y: 0-1439. Can you describe which button you want me to click? I can use UI inspection to find its actual coordinates.<|im_end|>"),

    # 4096: file_write readonly file → change permissions
    _mt(4096, "Update the hosts file to add a custom domain entry",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- hosts file is in a protected system directory.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write to append to hosts. (Risk: high --- permission denied likely, Time: fast)\n"
        "Option B: Use elevated PowerShell to modify hosts. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- try direct write first.\n\n"
        "[INTEGRITY CHECK]\n"
        "The hosts file is system-protected and requires admin access.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PermissionError since hosts is in System32.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts", "content": "127.0.0.1 myapp.local\\n", "append": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: PermissionError: [Errno 13] Permission denied: 'C:\\Windows\\System32\\drivers\\etc\\hosts' — file is read-only and requires administrator access.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Permission denied as expected for the hosts file.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Start-Process with -Verb RunAs to run as admin. (Risk: medium)\n"
        "Option B: Inform user to run manually. (Risk: low)\n"
        "Selection: Option A --- attempt elevation via PowerShell.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: UAC prompt will appear, then hosts file updated if approved.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Process powershell -Verb RunAs -ArgumentList \\"Add-Content -Path C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts -Value \'127.0.0.1 myapp.local\'\\"" }<|im_end|>'),

    # 4097: web_fetch content too large → truncate
    _mt(4097, "Download the full Wikipedia page for the United States",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- Wikipedia US page is very large.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the full page. (Risk: medium --- may be truncated, Time: moderate)\n"
        "Option B: Fetch a specific section via API. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try full fetch, report if truncated.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Content will likely be truncated due to page size.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/wiki/United_States"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: WARNING: Response truncated. Content was 485 KB — only first 50 KB returned. The United States of America (USA), commonly known as the United States (U.S.) or America, is a country primarily located in North America...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Content truncated at 50 KB of 485 KB as predicted.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The Wikipedia page for the United States is very large (485 KB), so I received a truncated version. I have the introduction and main sections. What specific information are you looking for? I can fetch a more targeted section or search for specific facts.<|im_end|>"),

    # 4098: shell invalid PowerShell syntax → fix
    _mt(4098, "List files modified in the last 24 hours",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- PowerShell Get-ChildItem with Where-Object filter.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Get-ChildItem piped through Where-Object with date filter. (Risk: low, Time: moderate)\n"
        "Option B: Use dir with /O:D. (Risk: low, Time: fast)\n"
        "Selection: Option A --- PowerShell provides richer filtering.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List of recently modified files with timestamps.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Path . -Recurse | Where-Object { $_.LastWriteTime > (Get-Date).AddDays(-1) | Select-Object FullName, LastWriteTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ParserError: Missing closing '}' in statement block or type definition.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Missing closing brace in the Where-Object block.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix the syntax by closing the brace. (Risk: low)\n"
        "Option B: Rewrite with simpler approach. (Risk: low)\n"
        "Selection: Option A --- fix the missing brace and add sorting.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Top 20 recently modified files sorted by date descending.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Path . -Recurse -File | Where-Object { $_.LastWriteTime -gt (Get-Date).AddDays(-1) } | Select-Object FullName, LastWriteTime | Sort-Object LastWriteTime -Descending | Select-Object -First 20"}<|im_end|>'),

    # 4099: multi-step cascading failure: search fails, fallback to cached, then answer
    _mt(4099, "What's the current weather in San Francisco?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.30 --- weather data changes constantly, must use live source.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current weather. (Risk: low, Time: fast)\n"
        "Option B: web_fetch wttr.in for quick weather data. (Risk: low, Time: fast)\n"
        "Selection: Option A --- web_search provides structured results.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Current SF weather conditions and temperature.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "San Francisco weather today", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Network timeout. Unable to reach search engine.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Web search timed out due to network issue.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try web_fetch to wttr.in as fallback. (Risk: medium)\n"
        "Option B: Report network issue to user. (Risk: low)\n"
        "Selection: Option A --- try a direct weather API.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Weather data from wttr.in or another timeout.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://wttr.in/San+Francisco?format=3"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Connection timed out after 10 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Both web tools failed --- network appears to be down.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I'm unable to check the weather right now — both web search and direct fetch are timing out, which suggests your internet connection may be down. Try opening a website in your browser to verify connectivity. Once you're back online, I can check the weather for you.<|im_end|>"),
]
