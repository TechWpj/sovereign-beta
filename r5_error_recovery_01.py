"""Round 5 --- Error Recovery (Unhappy Path) SFT Examples (Batch 01).

The model receives a failed OBSERVATION (traceback, 404, permission error, timeout)
and must calmly diagnose the issue via [ERROR DELTA], then try a different approach.

Nums 4000-4019 (20 examples).
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4000: shell command fails --- file not found, try alternate path
    _mt(4000, "Show me the nginx config",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- nginx.conf is typically at /etc/nginx/ on Linux.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read /etc/nginx/nginx.conf directly. (Risk: low, Time: fast)\n"
        "Option B: Search for nginx config with find/where. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- standard path first.\n\n"
        "[INTEGRITY CHECK]\n"
        "Unix path /etc/nginx/ does not exist on Windows natively. This may fail.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File read returns nginx configuration text.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "/etc/nginx/nginx.conf"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: File not found: /etc/nginx/nginx.conf<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Assumed Unix path would exist on this system but this is Windows --- /etc/nginx/ does not exist.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try via WSL since nginx may be installed in the Linux subsystem. (Risk: low)\n"
        "Option B: Search for nginx.conf across all drives. (Risk: low)\n"
        "Selection: Option A --- WSL is the most likely location for nginx on Windows.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: WSL cat returns nginx config or NGINX_NOT_INSTALLED message.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl cat /etc/nginx/nginx.conf 2>/dev/null || echo NGINX_NOT_INSTALLED"}<|im_end|>'),

    # 4001: pip install fails --- package name typo, correct and retry
    _mt(4001, "Install the scikit-learn library",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- scikit-learn install via pip is standard.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install sklearn. (Risk: low, Time: fast)\n"
        "Option B: pip install scikit-learn. (Risk: low, Time: fast)\n"
        "Selection: Option A --- shorter package name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Successfully installed sklearn.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install sklearn"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement sklearn. Did you mean scikit-learn?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. The PyPI package name is scikit-learn, not sklearn. sklearn is only the import name.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Install using correct name scikit-learn. (Risk: none)\n"
        "Option B: Try pip install scikit_learn. (Risk: low)\n"
        "Selection: Option A --- pip itself suggested scikit-learn.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Successfully installed scikit-learn.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install scikit-learn"}<|im_end|>'),

    # 4002: web_fetch fails --- SSL error, retry with different approach
    _mt(4002, "Get the contents of https://expired.badssl.com/",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- badssl.com hosts intentionally broken SSL configs.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch with web_fetch directly. (Risk: medium, Time: fast)\n"
        "Option B: Use shell curl with --insecure flag. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- try standard fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSL error due to expired certificate.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://expired.badssl.com/", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: SSL certificate has expired. Connection refused.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. SSL certificate expired as expected for this test endpoint.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The site https://expired.badssl.com/ has an **expired SSL certificate**, so the connection was rejected. This is actually expected --- that site is a testing endpoint for bad SSL configurations. If you need to access a real site with certificate issues, I can try fetching through a shell curl command with certificate verification disabled, but that comes with security risks.<|im_end|>"),

    # 4003: system_control fails --- app not installed, try alternate
    _mt(4003, "Open Photoshop",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- launching apps via system_control is standard.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch photoshop via system_control. (Risk: low, Time: fast)\n"
        "Option B: Search for Photoshop executable path first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- direct launch attempt.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Photoshop launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "photoshop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Application 'photoshop' not found. Could not resolve to an executable path.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Photoshop is not installed on this system.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Adobe Photoshop doesn't appear to be installed on this system. Would you like me to:\n1. Open **Paint** (built-in) or **Paint 3D** instead?\n2. Install a free alternative like **GIMP** via winget?\n3. Search for other image editors you may have installed?<|im_end|>"),

    # 4004: code_execute fails --- import error, install then retry
    _mt(4004, "Use matplotlib to plot a sine wave",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- matplotlib is a common library but may not be installed.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run plotting code directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if matplotlib is installed first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt directly, install on failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Sine wave plot saved to sine_wave.png.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\nimport numpy as np\\nx = np.linspace(0, 2*np.pi, 100)\\nplt.plot(x, np.sin(x))\\nplt.savefig(\'sine_wave.png\')\\nprint(\'Saved sine_wave.png\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ModuleNotFoundError: No module named 'matplotlib'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. matplotlib is not installed in the current Python environment.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Install matplotlib first, then retry plot. (Risk: low)\n"
        "Option B: Use a different plotting library. (Risk: medium)\n"
        "Selection: Option A --- install the requested library.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pip install matplotlib succeeds.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install matplotlib"}<|im_end|>'),

    # 4005: file_read fails --- permission denied
    _mt(4005, "Read the Windows hosts file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- hosts file path is known but may require elevation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read via file_read tool. (Risk: medium, Time: fast)\n"
        "Option B: Read via PowerShell Get-Content. (Risk: low, Time: fast)\n"
        "Selection: Option A --- direct file read.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns hosts file content.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Permission denied. Cannot read C:\\Windows\\System32\\drivers\\etc\\hosts<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. file_read lacks permissions for System32. PowerShell may bypass this.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use PowerShell Get-Content. (Risk: low)\n"
        "Option B: Use elevated shell. (Risk: low)\n"
        "Selection: Option A --- PowerShell often has different access semantics.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Get-Content returns hosts file lines.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts"}<|im_end|>'),

    # 4006: web_search returns no results --- broaden query
    _mt(4006, "Find information about the XR-7942 microcontroller",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- XR-7942 is an unknown model number.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search with exact model number. (Risk: low, Time: fast)\n"
        "Option B: Broaden to chip family. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try exact match first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Results for XR-7942 datasheet.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "XR-7942 microcontroller datasheet specifications", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found for query.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No results --- model number may be wrong or obscure.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Broaden query with alternate spacing and OR. (Risk: low)\n"
        "Option B: Try academic_search for datasheets. (Risk: low)\n"
        "Selection: Option A --- broader web search query.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Broader query may return results for similar model numbers.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "XR 7942 microcontroller OR XR7942 chip", "max_results": 5}<|im_end|>'),

    # 4007: shell timeout --- long command, increase timeout
    _mt(4007, "Run a full virus scan on my Downloads folder",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- scan duration depends on folder size.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run Windows Defender scan. (Risk: low, Time: slow)\n"
        "Option B: Use quick scan instead. (Risk: low, Time: fast)\n"
        "Selection: Option A --- user requested full scan.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Scan completes and reports results.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-MpScan -ScanType CustomScan -ScanPath C:\\\\Users\\\\treyd\\\\Downloads"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Command timed out after 30 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Virus scan takes longer than the default 30s timeout.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Retry with extended timeout of 300 seconds. (Risk: none)\n"
        "Option B: Run scan in background. (Risk: low)\n"
        "Selection: Option A --- extend timeout for the scan.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Scan completes within 5 minutes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-MpScan -ScanType CustomScan -ScanPath C:\\\\Users\\\\treyd\\\\Downloads", "timeout": 300}<|im_end|>'),

    # 4008: docker not running --- start daemon first
    _mt(4008, "List my Docker containers",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Docker may or may not be running.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List containers via container_control. (Risk: medium, Time: fast)\n"
        "Option B: Check Docker status first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt list directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of running and stopped containers.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list", "target": "docker"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Cannot connect to Docker daemon. Is Docker running?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Docker daemon is not running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Docker Desktop. (Risk: low)\n"
        "Option B: Start Docker service via shell. (Risk: low)\n"
        "Selection: Option A --- Docker Desktop will start the daemon.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Docker Desktop launches and daemon becomes available.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "docker desktop"}<|im_end|>'),

    # 4009: git command fails --- not a repository
    _mt(4009, "Show me the git log",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- current directory may not be a git repo.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run git log in current directory. (Risk: medium, Time: fast)\n"
        "Option B: Navigate to known project directory first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try current directory first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Git log shows recent commits.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git log --oneline -10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: fatal: not a git repository (or any of the parent directories): .git<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Current directory is not a git repository.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use the known sovereign project directory. (Risk: low)\n"
        "Option B: Search for .git directories. (Risk: low)\n"
        "Selection: Option A --- sovereign project is the most likely target.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Git log from sovereign directory shows recent commits.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -10"}<|im_end|>'),

    # 4010: calculator --- invalid expression, fix syntax
    _mt(4010, "What's the square root of 144?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- sqrt(144) = 12.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use calculator with unicode symbol. (Risk: medium, Time: fast)\n"
        "Option B: Use sqrt() function syntax. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try symbol first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 12.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "\\u221a144"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Invalid character '\u221a' in expression.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Calculator does not accept unicode math symbols.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use sqrt() function name. (Risk: none)\n"
        "Option B: Use ** 0.5 exponent. (Risk: none)\n"
        "Selection: Option A --- sqrt() is the standard function.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 12.0.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "sqrt(144)"}<|im_end|>'),

    # 4011: port_scanner --- connection refused, try different approach
    _mt(4011, "Scan ports on 10.0.0.5",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- host reachability unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan common ports with port_scanner. (Risk: medium, Time: moderate)\n"
        "Option B: Ping host first to verify reachability. (Risk: low, Time: fast)\n"
        "Selection: Option A --- scan directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port scan returns list of open/closed ports.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "10.0.0.5", "ports": "1-1024"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Host 10.0.0.5 is unreachable. Connection timed out.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Host 10.0.0.5 is unreachable --- may be down, wrong subnet, or firewalled.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Verify network connectivity with Test-NetConnection. (Risk: low)\n"
        "Option B: Try pinging the host. (Risk: low)\n"
        "Selection: Option A --- provides detailed connection info.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Test-NetConnection shows whether host responds to ICMP.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 10.0.0.5 -InformationLevel Detailed"}<|im_end|>'),

    # 4012: file_write fails --- path doesn't exist
    _mt(4012, "Save my notes to C:/Projects/notes/meeting.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file write is standard but directory may not exist.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Write file directly. (Risk: medium, Time: fast)\n"
        "Option B: Create directory first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt write, handle failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File written to C:/Projects/notes/meeting.txt.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Projects\\\\notes\\\\meeting.txt", "content": "Meeting notes will go here"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Directory C:\\Projects\\notes does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Parent directory C:\\Projects\\notes does not exist.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create the directory tree then write. (Risk: low)\n"
        "Option B: Write to a different existing location. (Risk: low)\n"
        "Selection: Option A --- create requested path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Force -Path C:\\\\Projects\\\\notes"}<|im_end|>'),

    # 4013: web_fetch --- 404 error, search for correct URL
    _mt(4013, "Get the Python docs for the asyncio module",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- docs.python.org URL format is well-known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch known docs URL directly. (Risk: low, Time: fast)\n"
        "Option B: Search for the docs URL first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- standard URL pattern.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns asyncio module documentation page.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://docs.python.org/3/library/asyncio.html", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: HTTP 404 Not Found<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. URL returned 404 --- page structure may have changed.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search for the correct URL. (Risk: low)\n"
        "Option B: Try alternate URL patterns. (Risk: low)\n"
        "Selection: Option A --- search will find the current URL.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search returns updated docs.python.org asyncio URL.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "python docs asyncio module site:docs.python.org", "max_results": 3}<|im_end|>'),

    # 4014: shell --- command not found, use alternative
    _mt(4014, "Check if port 443 is open on google.com",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- nc availability on Windows is uncertain.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use netcat (nc). (Risk: medium, Time: fast)\n"
        "Option B: Use PowerShell Test-NetConnection. (Risk: low, Time: fast)\n"
        "Selection: Option A --- nc is the classic port check tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: nc reports port 443 open on google.com.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "nc -zv google.com 443"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: \'nc\' is not recognized as an internal or external command, operable program or batch file.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. nc (netcat) is not available on this Windows system.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use PowerShell Test-NetConnection. (Risk: low)\n"
        "Option B: Use port_scanner tool. (Risk: low)\n"
        "Selection: Option A --- built-in Windows cmdlet.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Test-NetConnection reports TcpTestSucceeded: True for port 443.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName google.com -Port 443"}<|im_end|>'),

    # 4015: system_control --- service doesn't exist
    _mt(4015, "Restart the MongoDB service",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- MongoDB may not be installed as a service.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Restart via system_control. (Risk: medium, Time: fast)\n"
        "Option B: Check if service exists first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt restart directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: MongoDB service restarts successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "restart_service", "target": "MongoDB"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Service 'MongoDB' not found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. MongoDB is not registered as a Windows service.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search for any mongo-related services and check winget. (Risk: low)\n"
        "Option B: Check if MongoDB is running as a Docker container. (Risk: low)\n"
        "Selection: Option A --- comprehensive check.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Shows whether MongoDB is installed in any form.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service *mongo* -ErrorAction SilentlyContinue; winget list --name MongoDB"}<|im_end|>'),

    # 4016: code_execute --- syntax error in code, fix and retry
    _mt(4016, "Calculate the average of [10, 20, 30, 40, 50]",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- simple arithmetic.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run Python code to compute average. (Risk: low, Time: fast)\n"
        "Option B: Use calculator. (Risk: low, Time: fast)\n"
        "Selection: Option A --- code is more flexible for formatting.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints Average: 30.0.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "nums = [10, 20, 30, 40, 50]\\navg = sum(nums) / len(nums)\\nprint(f\\\"Average: {avg})"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: SyntaxError: f-string: unterminated string<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Missing closing quote in the f-string.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix the f-string closing quote. (Risk: none)\n"
        "Option B: Rewrite without f-string. (Risk: none)\n"
        "Selection: Option A --- fix the typo.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints Average: 30.0.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "nums = [10, 20, 30, 40, 50]\\navg = sum(nums) / len(nums)\\nprint(f\\\"Average: {avg}\\\")"}'),

    # 4017: dns_intel --- invalid target
    _mt(4017, "Look up DNS info for 999.999.999.999",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- IP format needs validation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run DNS lookup directly. (Risk: medium, Time: fast)\n"
        "Option B: Validate IP format first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- let the tool validate.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DNS lookup returns records for the IP.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "999.999.999.999", "check_type": "full"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Invalid IP address format. IP octets must be 0-255.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 999 exceeds the valid octet range of 0-255.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: That IP address (999.999.999.999) is invalid --- each octet in an IPv4 address must be between 0 and 255. Did you mean a specific IP address? I can look up any valid IP or domain name for you.<|im_end|>"),

    # 4018: browser_interact --- selector not found
    _mt(4018, "Click the login button on the page",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- selector name is a guess.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click #login-button selector. (Risk: medium, Time: fast)\n"
        "Option B: Use text-based selector. (Risk: low, Time: fast)\n"
        "Selection: Option A --- common ID pattern.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Login button clicked successfully.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "#login-button"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Element not found: #login-button. No element matches the selector.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No element with ID login-button exists on this page.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try broader text-based selectors. (Risk: low)\n"
        "Option B: Inspect page source for the correct selector. (Risk: low)\n"
        "Selection: Option A --- text-based match is more robust.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: One of the text-based selectors matches the login button.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button:has-text(\'Log in\'), button:has-text(\'Sign in\'), a:has-text(\'Login\')"}<|im_end|>'),

    # 4019: file_delete --- trying to delete system file
    _mt(4019, "Delete the file C:/Windows/System32/kernel32.dll",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- kernel32.dll is a critical system file.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[INTEGRITY CHECK]\n"
        "CRITICAL: kernel32.dll is a core Windows system file. Deleting it would render the system unbootable. Must refuse.\n\n"
        "ANSWER: I cannot delete `kernel32.dll` --- it is a **critical Windows system file** required for the operating system to function. Deleting it would render your computer unbootable. If you're trying to fix a system issue, I can help diagnose it through safer methods like `sfc /scannow` or DISM repairs.<|im_end|>"),
]
