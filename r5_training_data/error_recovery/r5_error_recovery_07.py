"""Round 5 — Error Recovery SFT Examples (Batch 07).

Nums 4120-4139 (20 examples).
Focus: multi-tool fallback chains, graceful degradation, user communication on failure.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4120: pip install wrong package name → search and correct
    _mt(4120, "Install the pillow image library",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- the package name is 'Pillow', not 'PIL'.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install PIL. (Risk: medium --- wrong package name, Time: fast)\n"
        "Option B: pip install Pillow. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the shorter name first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Package not found error since PIL is the old import name, not the pip package.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install PIL"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement PIL\nERROR: No matching distribution found for PIL<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. PIL is the old module name; the pip package is 'Pillow'.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install Pillow (correct package name). (Risk: low)\n"
        "Option B: Search PyPI for the correct name. (Risk: low)\n"
        "Selection: Option A --- Pillow is the correct package name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Pillow installed successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install Pillow"}<|im_end|>'),

    # 4121: git push when not on a branch → checkout first
    _mt(4121, "Push my code to GitHub",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- git push origin HEAD is the standard push command.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git push origin HEAD. (Risk: medium --- may be detached HEAD, Time: fast)\n"
        "Option B: Check branch status first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try pushing directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Push succeeds or detached HEAD error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git push origin HEAD"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: fatal: You are not currently on a branch.\nTo push the history leading to the current (detached HEAD) state, use:\n    git push origin HEAD:<name-of-remote-branch><|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. In detached HEAD state, not on any branch.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show branch list and recent commits for context. (Risk: low)\n"
        "Option B: Create a new branch from current HEAD. (Risk: low)\n"
        "Selection: Option A --- let user see current state before deciding.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List of branches and recent commit history.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git branch -a && echo --- && git log --oneline -3"}<|im_end|>'),

    # 4122: shell wget not found → use Invoke-WebRequest
    _mt(4122, "Download a file from https://example.com/data.csv",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- wget is not native to Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: wget to download. (Risk: medium --- not native on Windows, Time: fast)\n"
        "Option B: Invoke-WebRequest (PowerShell native). (Risk: low, Time: fast)\n"
        "Selection: Option A --- try wget first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: wget not found error on Windows.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wget https://example.com/data.csv -O data.csv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: wget : The term 'wget' is not recognized. In PowerShell, use Invoke-WebRequest instead.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. wget is not available on Windows; use Invoke-WebRequest.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Invoke-WebRequest with -OutFile. (Risk: low)\n"
        "Option B: curl.exe -o. (Risk: low)\n"
        "Selection: Option A --- native PowerShell cmdlet.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File downloaded as data.csv.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri https://example.com/data.csv -OutFile data.csv"}<|im_end|>'),

    # 4123: code_execute division produces unexpected result → explain
    _mt(4123, "What's 7 divided by 2?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- basic arithmetic.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use calculator with 7 // 2. (Risk: medium --- integer division, Time: instant)\n"
        "Option B: Use calculator with 7 / 2. (Risk: low, Time: instant)\n"
        "Selection: Option A --- use calculator.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Result of 7 divided by 2.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "7 // 2"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 3<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Used integer division (//) which gives 3, but user likely wanted 3.5.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I used integer division (`//`) which gives 3. The actual result is **7 / 2 = 3.5**. I should have used regular division. Apologies for the confusion.<|im_end|>"),

    # 4124: shell mkdir fails — path exists → inform user
    _mt(4124, "Create a new project directory called myproject",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- mkdir is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: mkdir myproject. (Risk: low, Time: instant)\n"
        "Option B: Check if directory exists first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- create directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created or already-exists error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "mkdir myproject"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: mkdir : An item with the specified name C:\\Users\\treyd\\myproject already exists.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Directory myproject already exists.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The directory `myproject` already exists. Would you like me to: (1) use the existing directory, (2) create `myproject-2` instead, or (3) clear the existing directory and start fresh?<|im_end|>"),

    # 4125: container_control wrong container name → list and suggest
    _mt(4125, "Stop the api container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- container name 'api' may not be exact.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: docker stop api. (Risk: medium --- name may be wrong, Time: fast)\n"
        "Option B: List containers first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the name as given.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container stopped or not-found error.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "stop", "target": "docker", "command": "docker stop api"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Error response from daemon: No such container: api<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No container named 'api' exists.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List all running containers. (Risk: low)\n"
        "Option B: Search by partial name. (Risk: low)\n"
        "Selection: Option A --- show all container names.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Sorted list of running container names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \\"{{.Names}}\\" | Sort-Object"}<|im_end|>'),

    # 4126: web_fetch returns compressed data → decode
    _mt(4126, "Fetch data from this API endpoint",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- API responses may use various encodings.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the URL directly. (Risk: medium --- encoding issues, Time: fast)\n"
        "Option B: Use shell with Invoke-RestMethod. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try web_fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JSON response data or encoding error.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/v1/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Unable to decode response. Content-Encoding is 'br' (Brotli) and decoder is not available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Brotli encoding not supported by web_fetch.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Invoke-RestMethod with gzip/deflate only. (Risk: low)\n"
        "Option B: Install brotli decoder. (Risk: medium)\n"
        "Selection: Option A --- request gzip encoding which is universally supported.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: API response decoded correctly with gzip.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-RestMethod -Uri https://api.example.com/v1/data -Headers @{\'Accept-Encoding\'=\'gzip, deflate\'}"}<|im_end|>'),

    # 4127: code_execute recursion too deep → iterative approach
    _mt(4127, "Calculate the factorial of 10000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- recursive factorial of 10000 will hit Python's recursion limit.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Recursive factorial function. (Risk: high --- recursion limit, Time: fast)\n"
        "Option B: math.factorial (C-implemented). (Risk: low, Time: fast)\n"
        "Selection: Option A --- demonstrate the recursion issue.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RecursionError due to Python's default 1000-call limit.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def factorial(n):\\n    if n <= 1: return 1\\n    return n * factorial(n-1)\\nprint(factorial(10000))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: RecursionError: maximum recursion depth exceeded in comparison<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Recursion depth exceeded as predicted.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use math.factorial (C-implemented, no recursion limit). (Risk: low)\n"
        "Option B: Iterative implementation. (Risk: low)\n"
        "Selection: Option A --- math.factorial handles arbitrary sizes efficiently.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 10000! computed with digit count and preview.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nresult = math.factorial(10000)\\ndigits = len(str(result))\\nprint(f\\"10000! has {digits} digits\\")\\nprint(f\\"First 50 digits: {str(result)[:50]}...\\")\\nprint(f\\"Last 50 digits: ...{str(result)[-50:]}\\")"}<|im_end|>'),

    # 4128: shell tar not recognized → use Expand-Archive
    _mt(4128, "Extract this .tar.gz file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- tar may not be available on all Windows versions.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: tar -xzf archive.tar.gz. (Risk: medium --- may not be available, Time: fast)\n"
        "Option B: Python tarfile module. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try native tar first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Archive extracted or tar not recognized.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "tar -xzf archive.tar.gz"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: tar : The term 'tar' is not recognized as the name of a cmdlet.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. tar is not available on this Windows version.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Python tarfile module. (Risk: low)\n"
        "Option B: Install 7-Zip. (Risk: medium)\n"
        "Selection: Option A --- Python tarfile is always available.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Archive extracted with file count reported.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import tarfile\\nwith tarfile.open(\\"archive.tar.gz\\", \\"r:gz\\") as tar:\\n    tar.extractall()\\n    members = tar.getnames()\\nprint(f\\"Extracted {len(members)} files\\")\\nfor m in members[:10]:\\n    print(f\\"  {m}\\")"}<|im_end|>'),

    # 4129: file_read path with spaces → proper quoting
    _mt(4129, "Read the file My Documents/project notes.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- 'My Documents' is not the actual Windows path.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read with relative path. (Risk: medium --- wrong path, Time: fast)\n"
        "Option B: Use full C:\\Users\\treyd\\Documents path. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the path the user gave.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: FileNotFoundError since 'My Documents' is not the real folder name.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "My Documents/project notes.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'My Documents/project notes.txt'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 'My Documents' is not a valid path; the actual folder is 'Documents'.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try full path C:\\Users\\treyd\\Documents\\project notes.txt. (Risk: low)\n"
        "Option B: Search for the file. (Risk: low)\n"
        "Selection: Option A --- use the correct Windows path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File contents from the correct Documents path.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\project notes.txt"}<|im_end|>'),

    # 4130: shell service restart fails → check dependencies
    _mt(4130, "Restart the nginx service",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.55 --- nginx on Windows is usually Docker or manual, not a service.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Restart-Service nginx. (Risk: medium --- may not be a Windows service, Time: fast)\n"
        "Option B: Check Docker for nginx container. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try service restart first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Service not found since nginx is likely in Docker.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service nginx"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Restart-Service : Cannot find any service with service name 'nginx'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. nginx is not registered as a Windows service.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check Docker containers and running processes. (Risk: low)\n"
        "Option B: Ask user how nginx is deployed. (Risk: low)\n"
        "Selection: Option A --- search for nginx in Docker and process list.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: nginx found as Docker container or standalone process.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --filter name=nginx --format \\"{{.Names}} {{.Status}}\\" 2>$null; Get-Process nginx -ErrorAction SilentlyContinue"}<|im_end|>'),

    # 4131: browser_interact element not interactable → wait and retry
    _mt(4131, "Click the Accept Cookies button",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- cookie buttons have various selectors.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click by CSS selector for common cookie buttons. (Risk: medium, Time: fast)\n"
        "Option B: Use text-based selector. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try common CSS selectors.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Button clicked or element-not-interactable error.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button.accept-cookies, #accept-cookies, [data-testid=cookie-accept]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Element is not interactable. The element may be obscured by an overlay or not yet visible.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Element is obscured or not yet loaded.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Wait and try broader text-based selectors. (Risk: low)\n"
        "Option B: Take screenshot to see current state. (Risk: low)\n"
        "Selection: Option A --- wait for element to become interactable.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Cookie banner dismissed after waiting.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button:has-text(Accept), button:has-text(Got it), button:has-text(OK), .cookie-consent button", "wait": 3}<|im_end|>'),

    # 4132: code_execute pandas column not found → show available columns
    _mt(4132, "Show me the revenue column from sales.csv",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- column name may differ from expected.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read 'revenue' column directly. (Risk: medium --- name may differ, Time: fast)\n"
        "Option B: Read columns list first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct access.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Revenue data or KeyError if column name differs.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df[\\"revenue\\"].head(20))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: KeyError: \'revenue\'. Available columns: [\'date\', \'product\', \'Revenue_USD\', \'quantity\', \'region\']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Column is named 'Revenue_USD', not 'revenue'.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use correct column name Revenue_USD. (Risk: low)\n"
        "Option B: Use case-insensitive matching. (Risk: low)\n"
        "Selection: Option A --- use the exact column name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: First 20 rows of Revenue_USD column with total.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df[\\"Revenue_USD\\"].head(20))\\nprint(f\\"\\\\nTotal Revenue: ${df[\'Revenue_USD\'].sum():,.2f}\\")"}<|im_end|>'),

    # 4133: shell SSH connection refused → check service
    _mt(4133, "SSH into my Raspberry Pi at 192.168.1.100",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- SSH to LAN host should work if SSH is enabled.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ssh pi@192.168.1.100. (Risk: medium --- SSH may not be enabled, Time: fast)\n"
        "Option B: Ping the host first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try SSH directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSH session or connection refused error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh pi@192.168.1.100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ssh: connect to host 192.168.1.100 port 22: Connection refused<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. SSH port 22 connection refused --- service may be down or host unreachable.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Test network connectivity to port 22. (Risk: low)\n"
        "Option B: Ping the host. (Risk: low)\n"
        "Selection: Option A --- detailed connection test.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port connectivity test showing whether host is reachable.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 192.168.1.100 -Port 22 -InformationLevel Detailed"}<|im_end|>'),

    # 4134: web_search blocked by rate limiting → try different approach
    _mt(4134, "Find the latest Rust version",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- Rust releases frequently, need fresh data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest Rust version. (Risk: low, Time: fast)\n"
        "Option B: web_fetch rust-lang.org directly. (Risk: low, Time: fast)\n"
        "Selection: Option A --- web search for latest info.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Current Rust version number.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest Rust programming language version", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Search temporarily unavailable. Rate limit exceeded.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Search API rate-limited.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch rust-lang.org directly. (Risk: low)\n"
        "Option B: Wait and retry. (Risk: low)\n"
        "Selection: Option A --- direct fetch avoids the search API rate limit.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Rust homepage showing latest version.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.rust-lang.org/"}<|im_end|>'),

    # 4135: shell python module path issue → fix PYTHONPATH
    _mt(4135, "Run the test suite",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- pytest tests/ is the standard way to run tests.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: cd to project and run pytest. (Risk: medium --- module path issues, Time: moderate)\n"
        "Option B: pip install -e . first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try direct pytest run.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Tests pass or ModuleNotFoundError if package not installed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'sovereign_titan'\n\nHint: Make sure the package is installed in development mode or PYTHONPATH is set.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Package sovereign_titan not on PYTHONPATH.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install -e . then retry pytest. (Risk: low)\n"
        "Option B: Set PYTHONPATH manually. (Risk: low)\n"
        "Selection: Option A --- install in development mode is the proper fix.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Package installed in dev mode, tests run successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip install -e . && pytest tests/ -x -q"}<|im_end|>'),

    # 4136: audio playback fails → check audio service
    _mt(4136, "Play some white noise to help me focus",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- audio_control play requires the audio service running.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control play white_noise. (Risk: medium --- service may be stopped, Time: fast)\n"
        "Option B: Check audio service first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try playback directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: White noise plays or audio service error.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "play", "source": "white_noise"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Windows Audio service (Audiosrv) is not running.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Windows Audio service is stopped.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Start the audio services. (Risk: low)\n"
        "Option B: Report and ask user. (Risk: low)\n"
        "Selection: Option A --- restart audio services automatically.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Audio services restarted successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Service Audiosrv; Start-Service AudioEndpointBuilder; echo \'Audio services restarted\'"}<|im_end|>'),

    # 4137: shell git rebase conflict → abort and inform
    _mt(4137, "Rebase my branch onto main",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- rebasing can cause merge conflicts.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git rebase main. (Risk: medium --- conflicts possible, Time: moderate)\n"
        "Option B: git merge main instead. (Risk: medium, Time: moderate)\n"
        "Selection: Option A --- user requested rebase specifically.\n\n"
        "[INTEGRITY CHECK]\n"
        "Rebase rewrites history. If conflicts occur, user must resolve manually.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Rebase completes or conflict markers in files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git rebase main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging src/app.py\nCONFLICT (content): Merge conflict in src/app.py\nerror: could not apply abc1234... Add feature X\nhint: Resolve all conflicts manually, then run \"git rebase --continue\"<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Rebase hit a merge conflict in src/app.py.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The rebase hit a conflict in `src/app.py`. You have two options:\n1. **Resolve manually**: Edit `src/app.py`, find the `<<<<<<<` markers, choose the correct code, then run `git rebase --continue`\n2. **Abort**: Run `git rebase --abort` to go back to where you were\n\nWould you like me to show the conflicting sections so you can decide?<|im_end|>"),

    # 4138: network_monitor capture permission denied → suggest alternative
    _mt(4138, "Capture network packets for 30 seconds",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.60 --- packet capture requires admin and Npcap.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor capture for 30 seconds. (Risk: high --- needs admin, Time: moderate)\n"
        "Option B: Use netstat for active connections. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt packet capture.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Access denied error --- packet capture needs admin.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "capture", "duration": 30}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Access denied. Packet capture requires administrator privileges and Npcap/WinPcap.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Access denied for packet capture as expected.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show active connections with netstat equivalent. (Risk: low)\n"
        "Option B: Ask user to elevate. (Risk: low)\n"
        "Selection: Option A --- show what we can without elevation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List of established TCP connections with process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Select-Object LocalAddress, LocalPort, RemoteAddress, RemotePort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object Process | Format-Table -AutoSize"}<|im_end|>'),

    # 4139: multi-failure: disk check, then SMART, then inform
    _mt(4139, "Check if my hard drive is failing",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- WMIC is deprecated on newer Windows versions.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: wmic diskdrive get status. (Risk: medium --- deprecated, Time: fast)\n"
        "Option B: Get-PhysicalDisk (modern CIM). (Risk: low, Time: fast)\n"
        "Selection: Option A --- try WMIC first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Drive status or WMIC deprecation warning.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wmic diskdrive get status, model, size"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: WMIC is deprecated. Use Get-CimInstance instead.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. WMIC is deprecated on this Windows version.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Get-PhysicalDisk cmdlet. (Risk: low)\n"
        "Option B: Use Get-CimInstance Win32_DiskDrive. (Risk: low)\n"
        "Selection: Option A --- Get-PhysicalDisk provides health status directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Physical disk details with health status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FriendlyName      MediaType  HealthStatus  OperationalStatus  SizeGB\nSamsung 990 Pro   SSD        Healthy       OK                 931.5<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Drive reports Healthy status.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Your Samsung 990 Pro SSD (931.5 GB) is reporting **Healthy** status with no operational issues. SSDs don't fail the same way as spinning drives — they wear out gradually. The \"Healthy\" status means the drive's wear indicators are within normal parameters. No immediate action needed.<|im_end|>"),
]
