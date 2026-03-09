"""Round 5 --- Error Recovery SFT Examples (Batch 04).

Nums 4060-4079 (20 examples).
Focus: resource conflicts, permission issues, API failures, state mismatches.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4060: file locked by another process --- inform user
    _mt(4060, "Delete the database.db file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file may be in use by a running process.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Delete directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if file is locked first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt deletion.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File deleted successfully.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "database.db"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: PermissionError: [WinError 32] The process cannot access the file because it is being used by another process: 'database.db'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. File is locked by another process.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find the locking process. (Risk: low)\n"
        "Option B: Force delete with elevated permissions. (Risk: high)\n"
        "Selection: Option A --- identify who holds the lock first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Shows which process has database.db open.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object { $_.Modules.FileName -like \'*database*\' } | Select-Object Id, ProcessName"}<|im_end|>'),

    # 4061: container port already in use --- pick different port
    _mt(4061, "Start a MySQL container on port 3306",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- port 3306 may already be in use.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Start container on port 3306. (Risk: medium, Time: fast)\n"
        "Option B: Check if port 3306 is free first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: MySQL container starts on port 3306.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name mysql -p 3306:3306 -e MYSQL_ROOT_PASSWORD=root mysql:8"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: docker: Error response from daemon: driver failed programming external connectivity: Bind for 0.0.0.0:3306 failed: port is already allocated.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Port 3306 is already in use by another service.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use alternate port 3307. (Risk: low)\n"
        "Option B: Find and stop the conflicting service. (Risk: medium)\n"
        "Selection: Option A --- map host 3307 to container 3306.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container starts on port 3307.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name mysql -p 3307:3306 -e MYSQL_ROOT_PASSWORD=root mysql:8"}<|im_end|>'),

    # 4062: git merge conflict --- inform user
    _mt(4062, "Merge the feature branch into main",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- merge conflicts are possible.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Merge directly. (Risk: medium, Time: fast)\n"
        "Option B: Preview merge with --no-commit first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt merge.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Merge completes cleanly.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git merge feature/dashboard"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging src/components/App.tsx\nCONFLICT (content): Merge conflict in src/components/App.tsx\nAutomatic merge failed; fix conflicts and then commit the result.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Merge conflict in src/components/App.tsx.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show conflicting files. (Risk: low)\n"
        "Option B: Abort merge. (Risk: low)\n"
        "Selection: Option A --- show details so user can decide.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Lists files with unresolved conflicts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git diff --name-only --diff-filter=U"}<|im_end|>'),

    # 4063: web_fetch 403 forbidden --- inform user
    _mt(4063, "Fetch the content from this private API endpoint",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- private API likely requires auth.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch without credentials. (Risk: high, Time: fast)\n"
        "Option B: Ask for credentials first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt to see what error we get.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 401 or 403 authentication error.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.company.com/v2/internal/reports"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: HTTP 403 Forbidden --- The request was understood but the server refuses to authorize it.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. 403 Forbidden as predicted --- API requires authentication.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The API returned 403 Forbidden --- it requires authentication. You'll need to provide an API key or access token. If you have credentials, I can store them securely and include them in the request header. Otherwise, check with your team for the correct authentication method (API key, OAuth token, etc.).<|im_end|>"),

    # 4064: code_execute memory error --- reduce data size
    _mt(4064, "Load the entire 8GB dataset into memory",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- 8GB may exceed available RAM.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Load entire file at once. (Risk: high, Time: slow)\n"
        "Option B: Use chunked reading. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt to honor user request.\n\n"
        "[INTEGRITY CHECK]\n"
        "8GB dataset will likely fail with MemoryError on a 31GB RAM system with other processes running.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: MemoryError due to insufficient available RAM.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"huge_dataset.csv\\")\\nprint(df.shape)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: MemoryError: Unable to allocate 7.8 GiB for an array with shape (1048576000, 12) and data type float64<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 7.8 GiB allocation failed --- dataset too large for available RAM.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use chunked reading with chunksize parameter. (Risk: low)\n"
        "Option B: Use Dask for out-of-core processing. (Risk: medium)\n"
        "Selection: Option A --- pandas chunked reading is simplest.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chunked reading processes data in 100K-row batches.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\nchunks = pd.read_csv(\\"huge_dataset.csv\\", chunksize=100000)\\ntotal_rows = 0\\nfor chunk in chunks:\\n    total_rows += len(chunk)\\nprint(f\\"Total rows: {total_rows}\\")\\nprint(\\"Tip: Use chunksize parameter to process in batches\\")"}<|im_end|>'),

    # 4065: system_control app not found --- search for it
    _mt(4065, "Open Photoshop",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- app launch is standard.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch directly. (Risk: medium, Time: fast)\n"
        "Option B: Search for installed apps first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- direct launch attempt.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Photoshop launches.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "photoshop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Application 'photoshop' not found. It may not be installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Photoshop is not installed.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Adobe Photoshop is not installed on this system. Free alternatives you can use: **GIMP** (full-featured image editor), **Paint.NET** (simpler, Windows-only), or **Photopea** (browser-based, very similar to Photoshop). Would you like me to install GIMP or open Photopea in your browser?<|im_end|>"),

    # 4066: clipboard empty when trying to paste --- inform
    _mt(4066, "Paste whatever is on my clipboard into a new file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- clipboard state is ephemeral.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read clipboard contents. (Risk: low, Time: fast)\n"
        "Option B: No alternative needed. (Risk: n/a)\n"
        "Selection: Option A --- read clipboard first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns clipboard text.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clipboard is empty --- no text content available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Clipboard is empty.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Your clipboard is empty --- there's no text to paste. Copy some text first (Ctrl+C) and then I can save it to a file for you.<|im_end|>"),

    # 4067: shell npm install fails --- clear cache and retry
    _mt(4067, "Install the project dependencies",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- npm install may have dependency conflicts.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm install. (Risk: medium, Time: moderate)\n"
        "Option B: Run npm ci for clean install. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- standard install.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dependencies install successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm install"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: npm ERR! code ERESOLVE\nnpm ERR! ERESOLVE could not resolve\nnpm ERR! While resolving: react-scripts@5.0.1\nnpm ERR! Found: react@19.0.0\nnpm ERR! node_modules/react\nnpm ERR!   react@\"^19.0.0\" from the root project<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Peer dependency conflict between react-scripts 5.0.1 and React 19.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use --legacy-peer-deps flag. (Risk: low)\n"
        "Option B: Downgrade React to 18. (Risk: medium)\n"
        "Selection: Option A --- bypasses the peer dep check.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Install succeeds with legacy peer deps.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm install --legacy-peer-deps"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: added 1247 packages in 45s<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Install succeeded with legacy peer deps.\n\n"
        "ANSWER: Dependencies installed successfully using `--legacy-peer-deps` to resolve the conflict between react-scripts 5.0.1 and React 19. The conflict exists because react-scripts hasn't been updated to declare React 19 as a peer dependency yet. Consider migrating to Vite or updating react-scripts when a compatible version is released.<|im_end|>"),

    # 4068: port_scanner connection refused --- host may be down
    _mt(4068, "Scan the server at 10.0.0.50",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- host reachability unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan common ports. (Risk: medium, Time: moderate)\n"
        "Option B: Ping first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- scan directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port scan results for common services.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "10.0.0.50", "ports": "22,80,443,3306,5432,8080"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Connection failed --- host 10.0.0.50 is unreachable (no route to host).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Host 10.0.0.50 is unreachable --- no route to host.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Test connectivity with Test-NetConnection. (Risk: low)\n"
        "Option B: Check local routing table. (Risk: low)\n"
        "Selection: Option A --- detailed connectivity test.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Shows whether host responds to any probe.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 10.0.0.50 -InformationLevel Detailed"}<|im_end|>'),

    # 4069: verify_screen model unavailable --- use screenshot instead
    _mt(4069, "Check if the installation wizard completed",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- screen state unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use verify_screen VLM. (Risk: medium, Time: moderate)\n"
        "Option B: Take screenshot for manual review. (Risk: low, Time: fast)\n"
        "Selection: Option A --- VLM can answer directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VLM reports whether installation wizard is showing completion.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is an installation complete or finish screen visible?"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: VLM model not available. Moondream2 is not loaded.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. VLM model (Moondream2) is not loaded.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fall back to screenshot capture for user review. (Risk: low)\n"
        "Option B: Try to load the VLM. (Risk: medium)\n"
        "Selection: Option A --- screenshot gives immediate visual feedback.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Screenshot captures current screen state.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}<|im_end|>'),

    # 4070: shell command produces unexpected output --- parse carefully
    _mt(4070, "How much RAM is being used?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- need live system data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use systeminfo | findstr Memory. (Risk: medium, Time: slow)\n"
        "Option B: Use WMI query. (Risk: low, Time: fast)\n"
        "Selection: Option A --- human-readable output.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns memory usage statistics.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "systeminfo | findstr Memory"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Command timed out after 120 seconds. systeminfo can be slow on some systems.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. systeminfo is too slow --- collects all system data before filtering.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use WMI/CIM query which is much faster. (Risk: low)\n"
        "Option B: Use shell free-memory calculation. (Risk: low)\n"
        "Selection: Option A --- CIM query targets memory directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total, free, and used GB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_OperatingSystem | Select-Object @{N=\'TotalGB\';E={[math]::Round($_.TotalVisibleMemorySize/1MB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.FreePhysicalMemory/1MB,2)}}, @{N=\'UsedGB\';E={[math]::Round(($_.TotalVisibleMemorySize - $_.FreePhysicalMemory)/1MB,2)}}"}<|im_end|>'),

    # 4071: ui_inspect window not found --- list available windows
    _mt(4071, "Show me the menu items in the Outlook window",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Outlook may not be running.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Inspect Outlook directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if Outlook is open first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt inspection.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Outlook menu elements.\n\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Outlook", "element_type": "menu"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Window 'Outlook' not found. No matching window is currently open.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Outlook is not running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Outlook. (Risk: low)\n"
        "Option B: Inform user. (Risk: none)\n"
        "Selection: Option A --- user wants to use Outlook.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Outlook launches.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "outlook"}<|im_end|>'),

    # 4072: code_execute syntax error in user code --- fix and run
    _mt(4072, "Run this Python code: for i in range(10) print(i)",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- code has syntax error (missing colon).\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run as-is to show the error. (Risk: medium, Time: fast)\n"
        "Option B: Fix and run. (Risk: low, Time: fast)\n"
        "Selection: Option A --- demonstrate the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SyntaxError for missing colon.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10) print(i)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: SyntaxError: expected ':' (line 1)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Missing colon as expected.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix syntax and run. (Risk: none)\n"
        "Option B: Ask user to fix. (Risk: none)\n"
        "Selection: Option A --- fix the obvious syntax error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints numbers 0-9.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10):\\n    print(i)"}<|im_end|>'),

    # 4073: encrypted_traffic no traffic captured --- inform user
    _mt(4073, "Analyze encrypted traffic patterns",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- traffic capture depends on network activity.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Analyze with encrypted_traffic tool. (Risk: medium, Time: moderate)\n"
        "Option B: Check active connections first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- direct analysis.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns TLS traffic patterns and cipher suites.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze", "interface": "default"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No encrypted traffic captured in the last 60 seconds. Network may be idle or capture interface is misconfigured.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No traffic detected --- network is idle.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: No encrypted traffic was detected in the last 60 seconds. This could mean your network is idle, or the capture interface isn't configured correctly. Try generating some traffic first (open a website) and I'll try again, or I can check which network interface is active.<|im_end|>"),

    # 4074: file_write disk full --- check space and inform
    _mt(4074, "Save this large dataset to output.json",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- disk space status unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Write file directly. (Risk: medium, Time: fast)\n"
        "Option B: Check disk space first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt write.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File written successfully.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "output.json", "content": "[very large JSON data...]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: OSError: [Errno 28] No space left on device<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Disk is full.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check available space on all drives. (Risk: low)\n"
        "Option B: Free space on current drive. (Risk: medium)\n"
        "Selection: Option A --- survey available storage.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Shows used and free space per drive.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,2)}} | Format-Table -AutoSize"}<|im_end|>'),

    # 4075: memory_search returns irrelevant results --- refine query
    _mt(4075, "What did I say about the database migration strategy?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- no session data on this topic.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search with broad terms. (Risk: low, Time: fast)\n"
        "Option B: Search with specific terms. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- broad search first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns memories about database migration.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "database migration"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found 1 result: \"Migrated to Python 3.12 on January 15\" --- relevance: 0.42<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Result is about Python migration, not database migration. Low relevance (0.42).\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Refine with SQL-specific terms. (Risk: low)\n"
        "Option B: Inform user no relevant memory found. (Risk: none)\n"
        "Selection: Option A --- try more specific query.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SQL-specific query may match database migration discussions.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "SQL database schema migration strategy alembic"}<|im_end|>'),

    # 4076: shell pip install conflict with system package --- use venv
    _mt(4076, "Install the latest version of numpy",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pip install may hit environment restrictions.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: pip install --upgrade directly. (Risk: medium, Time: moderate)\n"
        "Option B: Use a virtual environment. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try direct install.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: numpy upgrades successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install numpy --upgrade"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: error: externally-managed-environment\n\n\u00d7 This environment is externally managed\n\u2570\u2500> To install Python packages system-wide, try apt install python3-xyz<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Python environment is externally managed --- direct pip install blocked.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create a venv and install there. (Risk: low)\n"
        "Option B: Use --break-system-packages flag. (Risk: high)\n"
        "Selection: Option A --- venv is the correct approach.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: venv created and numpy installed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m venv .venv && .venv\\\\Scripts\\\\activate && pip install numpy --upgrade"}<|im_end|>'),

    # 4077: web_search rate limited --- wait and inform
    _mt(4077, "Search for the latest AI research papers",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- need current data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Web search. (Risk: low, Time: fast)\n"
        "Option B: Academic search. (Risk: low, Time: fast)\n"
        "Selection: Option A --- broadest coverage.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent AI research results.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AI research papers 2026", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Rate limited. Too many requests in the last minute. Please wait before trying again.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Web search API rate limited.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use academic_search as fallback. (Risk: low)\n"
        "Option B: Wait and retry. (Risk: low)\n"
        "Selection: Option A --- academic_search may have a separate rate limit.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Academic search returns recent AI papers.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "artificial intelligence machine learning 2026", "max_results": 5}<|im_end|>'),

    # 4078: document_create invalid format --- use supported format
    _mt(4078, "Create a document in .docx format",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- document_create format support unknown.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create as docx. (Risk: medium, Time: fast)\n"
        "Option B: Create as markdown. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try requested format.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Document created in docx format.\n\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "docx", "filename": "report.docx", "content": "Monthly Report\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Unsupported format 'docx'. Supported formats: txt, md, html, csv, json.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. docx is not a supported format.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use markdown format instead. (Risk: low)\n"
        "Option B: Use HTML format. (Risk: low)\n"
        "Selection: Option A --- markdown is closest to a document format.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Markdown document created.\n\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "md", "filename": "report.md", "content": "# Monthly Report\\n\\n## Summary\\n\\n## Key Metrics\\n\\n## Action Items\\n"}<|im_end|>'),

    # 4079: user_credentials key not found --- inform user
    _mt(4079, "Use my saved GitHub token to create a repo",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- credential may not be stored.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Retrieve stored GitHub token. (Risk: medium, Time: fast)\n"
        "Option B: Check if gh CLI is configured. (Risk: low, Time: fast)\n"
        "Selection: Option A --- check stored credentials.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored GitHub token.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "retrieve", "service": "github", "key": "token"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No credential found for service 'github' with key 'token'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No GitHub token is stored.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I don't have a GitHub token stored. To set one up: (1) Go to GitHub -> Settings -> Developer settings -> Personal access tokens -> Generate new token, (2) give me the token and I'll store it securely. Alternatively, if you already have `gh` CLI installed, you can run `gh auth login` to authenticate directly.<|im_end|>"),
]
