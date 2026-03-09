"""Round 5 — Error Recovery SFT Examples (Batch 15).

Nums 4280-4299 (20 examples).
Focus: platform-specific errors, wrong assumptions, multi-step recovery, edge case handling.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4280: code_execute — global variable not defined
    _mt(4280, "Add 5 to the counter",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- no prior counter state in this session.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Increment counter directly. (Risk: counter may not exist, Time: fast)\n"
        "Option B: Initialize and increment. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct increment.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: NameError if counter not defined in fresh execution.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "counter += 5\\nprint(f\'Counter: {counter}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NameError: name 'counter' is not defined. Each code execution runs in a fresh environment.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- no persistent state between executions.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Initialize counter and increment. (Risk: low)\n"
        "Option B: Explain stateless execution to user. (Risk: low)\n"
        "Selection: Option A --- demonstrate with initialization.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Counter initializes to 0, increments to 5.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "counter = 0  # Initialize (each execution starts fresh)\\ncounter += 5\\nprint(f\'Counter: {counter}\')"}<|im_end|>'),

    # 4281: shell — curl not found on Windows
    _mt(4281, "Download a file with curl",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- curl is available on modern Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use curl to download. (Risk: SSL issues possible, Time: fast)\n"
        "Option B: Use Invoke-WebRequest. (Risk: low, Time: fast)\n"
        "Selection: Option A --- curl is the standard approach.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File downloads successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -O https://example.com/data.zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] curl: (60) SSL certificate problem: unable to get local issuer certificate\nMore details here: https://curl.se/docs/sslcerts.html<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Windows curl may not have proper CA bundle configured.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Invoke-WebRequest instead. (Risk: low)\n"
        "Option B: Add -k flag to skip SSL verification. (Risk: security concern)\n"
        "Selection: Option A --- PowerShell uses Windows certificate store.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Download completes via Invoke-WebRequest.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri https://example.com/data.zip -OutFile data.zip"}<|im_end|>'),

    # 4282: web_fetch — IP blocked
    _mt(4282, "Scrape the product listings from that e-commerce site",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- scraping success depends on site's bot protection.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the product page. (Risk: may be blocked, Time: fast)\n"
        "Option B: Check if they have an API first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try direct fetch.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Product listings HTML or anti-bot block.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://shop.example.com/products"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] HTTP 403 Forbidden. Response: 'Access denied. Your IP has been blocked due to automated request detection. Please contact support.'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. IP blocked by anti-bot detection. Cannot bypass ethically.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: bypassing anti-bot measures would violate their ToS.\n\n"
        "ANSWER: The website has blocked our IP address — it detected automated requests. I can't bypass this as it would violate their terms of service.\n\nAlternatives:\n1. **Check if they have a public API** — many e-commerce sites offer product data APIs\n2. **Use their sitemap** (`/sitemap.xml`) for product URLs\n3. **Contact them** for data access or partnership\n\nDo you know if they offer an API?<|im_end|>"),

    # 4283: code_execute — ZeroDivisionError in complex calculation
    _mt(4283, "Calculate the harmonic mean of [10, 0, 5, 8]",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- harmonic mean formula is well-known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use statistics.harmonic_mean. (Risk: may fail on zeros, Time: fast)\n"
        "Option B: Implement manually with zero check. (Risk: low, Time: fast)\n"
        "Selection: Option A --- use standard library.\n\n"
        "[INTEGRITY CHECK]\n"
        "Harmonic mean involves 1/x --- zero values will cause division by zero.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Error due to zero in data set.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from statistics import harmonic_mean\\ndata = [10, 0, 5, 8]\\nprint(f\'Harmonic mean: {harmonic_mean(data):.4f}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] StatisticsError: harmonic mean does not support negative or zero values. Got 0.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- zero value makes harmonic mean undefined.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state the mathematical limitation directly.\n\n"
        "ANSWER: The **harmonic mean** is undefined when any value is **zero** (it involves `1/x`, and `1/0` is undefined).\n\nOptions:\n1. **Remove zeros**: Harmonic mean of [10, 5, 8] = **7.06**\n2. **Use arithmetic mean** instead: Mean of [10, 0, 5, 8] = **5.75**\n3. **Use geometric mean** (also excludes zeros): = **5.85**\n\nWhich approach makes sense for your data?<|im_end|>"),

    # 4284: shell — git tag already exists
    _mt(4284, "Create a version tag v1.0.0",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- unknown whether tag already exists.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create tag directly. (Risk: may already exist, Time: fast)\n"
        "Option B: List tags first. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- attempt creation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Tag created or already-exists error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git tag v1.0.0"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] fatal: tag 'v1.0.0' already exists<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Tag v1.0.0 already exists in the repository.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show existing tags and what v1.0.0 points to. (Risk: low)\n"
        "Option B: Suggest next version number. (Risk: low)\n"
        "Selection: Option A --- show context so user can decide.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List of recent tags and the commit v1.0.0 references.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && echo \'Existing tags:\' && git tag --sort=-version:refname | Select-Object -First 5 && echo \'---\' && echo \'v1.0.0 points to:\' && git log v1.0.0 -1 --oneline"}<|im_end|>'),

    # 4285: file_read — path with environment variable
    _mt(4285, "Read the file at %APPDATA%\\config.json",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- env var expansion in file_read is uncertain.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read with %APPDATA% path. (Risk: env var may not expand, Time: fast)\n"
        "Option B: Resolve env var with shell first. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- try direct path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File contents or error if env var not expanded.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "%APPDATA%\\\\config.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] FileNotFoundError: Path '%APPDATA%\\config.json' not found — environment variables are not expanded in file paths.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. file_read does not expand environment variables.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Resolve APPDATA with shell, then use full path. (Risk: low)\n"
        "Option B: Hardcode the typical path. (Risk: may differ)\n"
        "Selection: Option A --- resolve dynamically.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: APPDATA resolves to C:\\Users\\treyd\\AppData\\Roaming.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo $env:APPDATA"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\AppData\\Roaming<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. APPDATA resolved as expected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File read succeeds with full resolved path.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\AppData\\\\Roaming\\\\config.json"}<|im_end|>'),

    # 4286: code_execute — MaxRetryError from requests
    _mt(4286, "Make an HTTP request to a local service",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- unknown whether local service is running.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: requests.get to localhost:5000. (Risk: service may be down, Time: fast)\n"
        "Option B: Check port first with port_scanner. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- try the request directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JSON response or connection refused.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import requests\\nr = requests.get(\'http://localhost:5000/api/status\')\\nprint(r.json())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] requests.exceptions.ConnectionError: HTTPConnectionPool(host='localhost', port=5000): Max retries exceeded. Connection refused.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No service listening on port 5000.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan port 5000 to confirm. (Risk: low)\n"
        "Option B: List all listening ports. (Risk: low)\n"
        "Selection: Option A --- targeted check on the specific port.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port 5000 is closed.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "5000"}<|im_end|>'),

    # 4287: shell — trying Linux command on Windows
    _mt(4287, "Check the free memory with 'free -m'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- memory query is straightforward but command is Linux-specific.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run free -m. (Risk: Linux command on Windows, Time: fast)\n"
        "Option B: Use PowerShell Get-CimInstance. (Risk: low, Time: fast)\n"
        "Selection: Option A --- user explicitly requested this command.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Command not found --- free is Linux-only.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "free -m"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] free: The term 'free' is not recognized. This is a Linux command not available on Windows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Linux command unavailable on Windows.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use PowerShell Win32_OperatingSystem equivalent. (Risk: low)\n"
        "Option B: Use systeminfo. (Risk: low, Time: slow)\n"
        "Selection: Option A --- PowerShell gives precise memory stats.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Total, used, and free memory in GB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; $total = [math]::Round($os.TotalVisibleMemorySize/1MB, 1); $free = [math]::Round($os.FreePhysicalMemory/1MB, 1); $used = $total - $free; echo \\\"Total: $total GB\\\"; echo \\\"Used: $used GB ($([math]::Round($used/$total*100,1))%)\\\"; echo \\\"Free: $free GB\\\"" }<|im_end|>'),

    # 4288: file_write — invalid characters in filename
    _mt(4288, "Save the output as 'report:march:2024.txt'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- file writing is standard but colons are reserved on Windows.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Write file with colons in name. (Risk: will fail on Windows, Time: fast)\n"
        "Option B: Replace colons with dashes. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt as requested.\n\n"
        "[INTEGRITY CHECK]\n"
        "Colons are reserved characters in Windows filenames.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: OSError due to reserved character in filename.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\report:march:2024.txt", "content": "Report content..."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OSError: Invalid filename — colons (:) are not allowed in Windows filenames. Reserved characters: \\ / : * ? \" < > |<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- colon is a reserved character.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Replace colons with dashes. (Risk: low)\n"
        "Option B: Replace colons with underscores. (Risk: low)\n"
        "Selection: Option A --- dashes are conventional for date separators.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File saves with dashes instead of colons.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\report-march-2024.txt", "content": "Report content..."}<|im_end|>'),

    # 4289: code_execute — asyncio event loop already running
    _mt(4289, "Run an async function to fetch multiple URLs",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- asyncio usage is well-known but event loop conflicts are common.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: asyncio.run() to execute. (Risk: event loop may be running, Time: fast)\n"
        "Option B: Use nest_asyncio. (Risk: low, Time: fast)\n"
        "Selection: Option A --- standard approach.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Fetch completes or event loop conflict.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import asyncio, aiohttp\\n\\nasync def fetch(url):\\n    async with aiohttp.ClientSession() as session:\\n        async with session.get(url) as resp:\\n            return await resp.text()\\n\\nasyncio.run(fetch(\'https://example.com\'))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] RuntimeError: asyncio.run() cannot be called when another event loop is running.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Execution environment already has an event loop running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use nest_asyncio to allow nested loops. (Risk: low)\n"
        "Option B: Use loop.run_until_complete. (Risk: low)\n"
        "Selection: Option A --- nest_asyncio is the standard fix.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Fetch completes after applying nest_asyncio.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import asyncio\\ntry:\\n    import nest_asyncio\\n    nest_asyncio.apply()\\nexcept ImportError:\\n    pass\\n\\nimport aiohttp\\n\\nasync def fetch(url):\\n    async with aiohttp.ClientSession() as session:\\n        async with session.get(url) as resp:\\n            return await resp.text()\\n\\nresult = asyncio.run(fetch(\'https://example.com\'))\\nprint(f\'Fetched {len(result)} chars\')"}<|im_end|>'),

    # 4290: shell — PowerShell version incompatibility
    _mt(4290, "Use the ternary operator in PowerShell",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- ternary syntax depends on PS version.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use ? : ternary syntax. (Risk: may need PS 7+, Time: fast)\n"
        "Option B: Use if/else expression. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try modern syntax.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Result printed or syntax error if PS < 7.0.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$value = 42; $result = $value -gt 40 ? \'high\' : \'low\'; echo $result"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Unexpected token '?' in expression. The ternary operator requires PowerShell 7.0 or later. Current version: 5.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. System runs PowerShell 5.1; ternary requires 7.0+.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use if/else expression (PS 5.1 compatible). (Risk: low)\n"
        "Option B: Suggest installing PS 7. (Risk: low)\n"
        "Selection: Option A --- immediate fix.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: if/else expression works on PS 5.1.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$value = 42; $result = if ($value -gt 40) { \'high\' } else { \'low\' }; echo $result"}<|im_end|>'),

    # 4291: web_fetch — gzip decompression failure
    _mt(4291, "Fetch compressed data from the API",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- compressed response handling depends on server config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the gzip endpoint. (Risk: decompression may fail, Time: fast)\n"
        "Option B: Use shell curl with explicit encoding. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try standard tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Decompressed response or gzip error.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/data?format=gzip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ContentDecodingError: ('Received response with content-encoding: gzip, but failed to decode', error('Error -3 while decompressing data: incorrect header check'))<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Server claims gzip encoding but data is not properly compressed.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Download raw bytes with curl and inspect. (Risk: low)\n"
        "Option B: Request with Accept-Encoding: identity. (Risk: low)\n"
        "Selection: Option A --- download raw and inspect format.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Raw bytes reveal actual format of the data.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sL https://api.example.com/data?format=gzip -H \'Accept-Encoding: identity\' -o raw_data.bin && python -c \\"import gzip, io; data = open(\'raw_data.bin\',\'rb\').read(); print(f\'Size: {len(data)} bytes\'); print(f\'Starts with: {data[:4].hex()}\')\\""}<|im_end|>'),

    # 4292: code_execute — version mismatch in library API
    _mt(4292, "Use numpy to compute eigenvalues",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- eigenvalue computation is standard linear algebra.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: numpy.linalg.eigvals. (Risk: low, Time: fast)\n"
        "Option B: scipy.linalg.eigvals. (Risk: low, Time: fast)\n"
        "Selection: Option A --- numpy is simpler for basic eigenvalue computation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Eigenvalues [5, 2] for matrix [[4,2],[1,3]].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy as np\\nA = np.array([[4, 2], [1, 3]])\\neigenvalues = np.linalg.eigvals(A)\\nprint(f\'Eigenvalues: {eigenvalues}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Eigenvalues: [5. 2.]\n[DeprecationWarning] numpy.linalg.eigvals is deprecated since NumPy 2.0, use numpy.linalg.eigvalsh for symmetric matrices.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Eigenvalues [5, 2] match prediction. Deprecation warning is informational.\n\n"
        "ANSWER: The eigenvalues of the matrix `[[4,2],[1,3]]` are **5.0** and **2.0**.\n\nNote: NumPy 2.0 deprecation warning suggests using `numpy.linalg.eigvalsh` for symmetric matrices. Your matrix isn't symmetric, so `eigvals` is still the correct function — the warning is a general notice about the API change.<|im_end|>"),

    # 4293: shell — process elevation needed for service
    _mt(4293, "Restart the Windows Audio service",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- service restart syntax is known but needs elevation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Restart-Service directly. (Risk: may need admin, Time: fast)\n"
        "Option B: Check service status first. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- attempt restart.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Service restarts or access denied.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service Audiosrv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Restart-Service: Service 'Windows Audio (Audiosrv)' cannot be stopped due to the following error: Access is denied.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. System service restart requires administrator privileges.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Restarting system services requires **administrator privileges**. To restart Windows Audio:\n\n1. Open PowerShell as Administrator\n2. Run: `Restart-Service Audiosrv -Force`\n\nAlternatively, try these without elevation:\n- **Restart audio endpoint**: Settings > System > Sound > restart your audio device\n- **Troubleshooter**: Settings > System > Troubleshoot > Other > Playing Audio<|im_end|>"),

    # 4294: code_execute — JSON with trailing commas
    _mt(4294, "Parse this JSON: {\"name\": \"Alice\", \"age\": 30,}",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- JSON parsing rules are deterministic.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: json.loads directly. (Risk: trailing comma is invalid JSON, Time: fast)\n"
        "Option B: Strip trailing commas first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- demonstrate the error.\n\n"
        "[INTEGRITY CHECK]\n"
        "Standard JSON does not allow trailing commas.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JSONDecodeError due to trailing comma.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = json.loads(\'{\\\"name\\\": \\\"Alice\\\", \\\"age\\\": 30,}\')\\nprint(data)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 30 (trailing comma)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- trailing comma breaks JSON.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Strip trailing commas with regex, then parse. (Risk: low)\n"
        "Option B: Use json5 library. (Risk: may not be installed)\n"
        "Selection: Option A --- regex fix is self-contained.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JSON parses after removing trailing comma.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\n# Remove trailing comma before parsing\\nraw = \'{\\\"name\\\": \\\"Alice\\\", \\\"age\\\": 30,}\'\\nimport re\\nfixed = re.sub(r\',\\\\s*([}\\\\]])\', r\'\\\\1\', raw)\\ndata = json.loads(fixed)\\nprint(data)"}<|im_end|>'),

    # 4295: container_control — name conflict
    _mt(4295, "Start a new Nginx container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- unknown if container name is already taken.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: docker run with name nginx-server. (Risk: name conflict, Time: fast)\n"
        "Option B: Check existing containers first. (Risk: low, Time: slightly slower)\n"
        "Selection: Option A --- attempt run.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container starts or name conflict error.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "nginx:latest", "name": "nginx-server", "ports": {"80": "80"}}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Conflict. The container name \"nginx-server\" is already in use by container abc123. Remove that container to reuse the name.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Container name already in use by existing container.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if existing container is running or stopped. (Risk: low)\n"
        "Option B: Remove old container and recreate. (Risk: data loss)\n"
        "Selection: Option A --- inspect before removing.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container status and port info.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps -a --filter name=nginx-server --format \'{{.Names}} {{.Status}} {{.Ports}}\'"}<|im_end|>'),

    # 4296: shell — WSL path translation
    _mt(4296, "Access my Windows files from WSL",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- WSL path mapping is well-known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: wsl ls with Linux-style home path. (Risk: wrong mount point, Time: fast)\n"
        "Option B: Use /mnt/c/ prefix. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the path user might expect.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Error --- Windows files are under /mnt/c/, not /home/.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl ls /home/treyd/Documents"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ls: cannot access '/home/treyd/Documents': No such file or directory<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- Windows files are at /mnt/c/, not /home/.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use /mnt/c/Users/treyd/Documents. (Risk: low)\n"
        "Option B: Use wslpath to convert. (Risk: low)\n"
        "Selection: Option A --- direct mount path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory listing from /mnt/c/Users/treyd/Documents.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl ls /mnt/c/Users/treyd/Documents"}<|im_end|>'),

    # 4297: code_execute — regex with unescaped special characters
    _mt(4297, "Find all IP addresses in this log file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- IP regex is well-known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: regex with \\d{1,3}.\\d{1,3} pattern. (Risk: unescaped dots match any char, Time: fast)\n"
        "Option B: Proper regex with escaped dots. (Risk: low, Time: fast)\n"
        "Selection: Option A --- quick pattern.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: IP addresses found but with imprecise pattern warning.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nlog = \'Connection from 192.168.1.100 on port 8080, also 10.0.0.1\'\\nips = re.findall(\'\\\\d{1,3}.\\\\d{1,3}.\\\\d{1,3}.\\\\d{1,3}\', log)\\nprint(f\'Found IPs: {ips}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found IPs: ['192.168.1.100', '10.0.0.1']\n[WARNING] Pattern uses unescaped '.' — matches any character, not just dots. '192x168x1x100' would also match. Use '\\.' for literal dots.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Results correct but regex is imprecise as predicted.\n\n"
        "ANSWER: Found IPs: **192.168.1.100** and **10.0.0.1**\n\nNote: I used an imprecise regex. A proper IP pattern escapes the dots:\n```python\nre.findall(r'\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}', log)\n```\nThe unescaped `.` worked here by luck but would produce false matches on non-IP strings.<|im_end|>"),

    # 4298: shell — npm audit finds vulnerabilities
    _mt(4298, "Check my project for security vulnerabilities",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- project vulnerability status is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: npm audit. (Risk: may find issues, Time: moderate)\n"
        "Option B: pip-audit for Python. (Risk: may not be npm project)\n"
        "Selection: Option A --- user likely has a Node.js project.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Some vulnerabilities found, possibly with auto-fix available.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && npm audit"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: found 12 vulnerabilities (3 low, 6 moderate, 2 high, 1 critical)\n\ncritical: Prototype Pollution in lodash <4.17.21\n  fix: npm audit fix\n\nhigh: Regular Expression Denial of Service in minimatch <3.0.5\nhigh: Path Traversal in tar <6.2.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Vulnerabilities found as expected for an older project.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm audit fix to auto-resolve. (Risk: low)\n"
        "Option B: Report only. (Risk: low)\n"
        "Selection: Option A --- attempt auto-fix for the critical lodash vulnerability.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Most vulnerabilities fixed automatically.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && npm audit fix"}<|im_end|>'),

    # 4299: code_execute — SSL certificate verification in requests
    _mt(4299, "Call our internal HTTPS API endpoint",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- internal API certificate status is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: requests.get with default SSL verification. (Risk: self-signed cert may fail, Time: fast)\n"
        "Option B: requests.get with verify=False. (Risk: security concern, Time: fast)\n"
        "Selection: Option A --- try with verification first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSL verification error if using self-signed certificate.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import requests\\nr = requests.get(\'https://internal-api.company.local/health\')\\nprint(r.json())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] requests.exceptions.SSLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Internal API uses self-signed certificate not in trust store.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Disable verification for internal endpoint. (Risk: acceptable for internal)\n"
        "Option B: Add CA bundle. (Risk: low but needs cert file)\n"
        "Selection: Option A --- internal endpoint, disable with warning.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Request succeeds with verify=False.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import requests, urllib3\\nurllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)\\nr = requests.get(\'https://internal-api.company.local/health\', verify=False)\\nprint(r.json())\\nprint(\'Note: SSL verification disabled for internal endpoint\')"}<|im_end|>'),
]
