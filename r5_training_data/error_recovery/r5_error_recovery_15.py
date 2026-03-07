"""Round 5 — Error Recovery SFT Examples (Batch 15).

Nums 4280-4299 (20 examples).
Focus: platform-specific errors, wrong assumptions, multi-step recovery, edge case handling.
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

    # 4280: code_execute — global variable not defined
    _mt(4280, "Add 5 to the counter",
        "<|im_start|>assistant\n"
        "THOUGHT: G:increment counter | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "counter += 5\\nprint(f\'Counter: {counter}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NameError: name 'counter' is not defined. Each code execution runs in a fresh environment.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no persistent state between executions | XX:code_execute(counter not carried over) | initialize and increment | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "counter = 0  # Initialize (each execution starts fresh)\\ncounter += 5\\nprint(f\'Counter: {counter}\')"}<|im_end|>'),

    # 4281: shell — curl not found on Windows
    _mt(4281, "Download a file with curl",
        "<|im_start|>assistant\n"
        "THOUGHT: G:download with curl | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -O https://example.com/data.zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] curl: (60) SSL certificate problem: unable to get local issuer certificate\nMore details here: https://curl.se/docs/sslcerts.html<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSL cert issue with curl | XX:shell(Windows curl may not have CA bundle) | use Invoke-WebRequest instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri https://example.com/data.zip -OutFile data.zip"}<|im_end|>'),

    # 4282: web_fetch — IP blocked
    _mt(4282, "Scrape the product listings from that e-commerce site",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch product page | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://shop.example.com/products"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] HTTP 403 Forbidden. Response: 'Access denied. Your IP has been blocked due to automated request detection. Please contact support.'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:IP blocked for scraping | XX:web_fetch(anti-bot detection) | cannot bypass, inform user\n"
        "ANSWER: The website has blocked our IP address — it detected automated requests. I can't bypass this as it would violate their terms of service.\n\nAlternatives:\n1. **Check if they have a public API** — many e-commerce sites offer product data APIs\n2. **Use their sitemap** (`/sitemap.xml`) for product URLs\n3. **Contact them** for data access or partnership\n\nDo you know if they offer an API?<|im_end|>"),

    # 4283: code_execute — ZeroDivisionError in complex calculation
    _mt(4283, "Calculate the harmonic mean of [10, 0, 5, 8]",
        "<|im_start|>assistant\n"
        "THOUGHT: G:harmonic mean | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from statistics import harmonic_mean\\ndata = [10, 0, 5, 8]\\nprint(f\'Harmonic mean: {harmonic_mean(data):.4f}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] StatisticsError: harmonic mean does not support negative or zero values. Got 0.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:zero value in data | XX:code_execute(harmonic mean undefined for 0) | mathematically correct — inform user\n"
        "ANSWER: The **harmonic mean** is undefined when any value is **zero** (it involves `1/x`, and `1/0` is undefined).\n\nOptions:\n1. **Remove zeros**: Harmonic mean of [10, 5, 8] = **7.06**\n2. **Use arithmetic mean** instead: Mean of [10, 0, 5, 8] = **5.75**\n3. **Use geometric mean** (also excludes zeros): = **5.85**\n\nWhich approach makes sense for your data?<|im_end|>"),

    # 4284: shell — git tag already exists
    _mt(4284, "Create a version tag v1.0.0",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create git tag | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git tag v1.0.0"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] fatal: tag 'v1.0.0' already exists<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:tag exists | XX:shell(v1.0.0 already created) | check what it points to and suggest next version | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && echo \'Existing tags:\' && git tag --sort=-version:refname | Select-Object -First 5 && echo \'---\' && echo \'v1.0.0 points to:\' && git log v1.0.0 -1 --oneline"}<|im_end|>'),

    # 4285: file_read — path with environment variable
    _mt(4285, "Read the file at %APPDATA%\\config.json",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read config with env var path | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "%APPDATA%\\\\config.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] FileNotFoundError: Path '%APPDATA%\\config.json' not found — environment variables are not expanded in file paths.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:env var not expanded | XX:file_read(literal % not resolved) | resolve path first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo $env:APPDATA"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\AppData\\Roaming<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:resolved APPDATA | retry with full path | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\AppData\\\\Roaming\\\\config.json"}<|im_end|>'),

    # 4286: code_execute — MaxRetryError from requests
    _mt(4286, "Make an HTTP request to a local service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:HTTP request to local service | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import requests\\nr = requests.get(\'http://localhost:5000/api/status\')\\nprint(r.json())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] requests.exceptions.ConnectionError: HTTPConnectionPool(host='localhost', port=5000): Max retries exceeded. Connection refused.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:connection refused on port 5000 | XX:code_execute(service not running) | check if anything is on that port | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "5000"}<|im_end|>'),

    # 4287: shell — trying Linux command on Windows
    _mt(4287, "Check the free memory with 'free -m'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check memory | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "free -m"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] free: The term 'free' is not recognized. This is a Linux command not available on Windows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong OS command | XX:shell(Linux 'free' not on Windows) | use PowerShell equivalent | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; $total = [math]::Round($os.TotalVisibleMemorySize/1MB, 1); $free = [math]::Round($os.FreePhysicalMemory/1MB, 1); $used = $total - $free; echo \\\"Total: $total GB\\\"; echo \\\"Used: $used GB ($([math]::Round($used/$total*100,1))%)\\\"; echo \\\"Free: $free GB\\\"" }<|im_end|>'),

    # 4288: file_write — invalid characters in filename
    _mt(4288, "Save the output as 'report:march:2024.txt'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:save with colons in filename | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\report:march:2024.txt", "content": "Report content..."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OSError: Invalid filename — colons (:) are not allowed in Windows filenames. Reserved characters: \\ / : * ? \" < > |<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:colon invalid on Windows | XX:file_write(reserved character in filename) | replace with dashes | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\report-march-2024.txt", "content": "Report content..."}<|im_end|>'),

    # 4289: code_execute — asyncio event loop already running
    _mt(4289, "Run an async function to fetch multiple URLs",
        "<|im_start|>assistant\n"
        "THOUGHT: G:async URL fetch | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import asyncio, aiohttp\\n\\nasync def fetch(url):\\n    async with aiohttp.ClientSession() as session:\\n        async with session.get(url) as resp:\\n            return await resp.text()\\n\\nasyncio.run(fetch(\'https://example.com\'))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] RuntimeError: asyncio.run() cannot be called when another event loop is running.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:event loop conflict | XX:code_execute(already in async context) | use nest_asyncio or get running loop | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import asyncio\\ntry:\\n    import nest_asyncio\\n    nest_asyncio.apply()\\nexcept ImportError:\\n    pass\\n\\nimport aiohttp\\n\\nasync def fetch(url):\\n    async with aiohttp.ClientSession() as session:\\n        async with session.get(url) as resp:\\n            return await resp.text()\\n\\nresult = asyncio.run(fetch(\'https://example.com\'))\\nprint(f\'Fetched {len(result)} chars\')"}<|im_end|>'),

    # 4290: shell — PowerShell version incompatibility
    _mt(4290, "Use the ternary operator in PowerShell",
        "<|im_start|>assistant\n"
        "THOUGHT: G:use ternary in PowerShell | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$value = 42; $result = $value -gt 40 ? \'high\' : \'low\'; echo $result"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Unexpected token '?' in expression. The ternary operator requires PowerShell 7.0 or later. Current version: 5.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:ternary needs PS 7+ | XX:shell(running PS 5.1) | use if/else expression | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$value = 42; $result = if ($value -gt 40) { \'high\' } else { \'low\' }; echo $result"}<|im_end|>'),

    # 4291: web_fetch — gzip decompression failure
    _mt(4291, "Fetch compressed data from the API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch compressed API response | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/data?format=gzip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ContentDecodingError: ('Received response with content-encoding: gzip, but failed to decode', error('Error -3 while decompressing data: incorrect header check'))<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:gzip decode failed | XX:web_fetch(response claims gzip but isn't properly compressed) | download as raw bytes | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sL https://api.example.com/data?format=gzip -H \'Accept-Encoding: identity\' -o raw_data.bin && python -c \\"import gzip, io; data = open(\'raw_data.bin\',\'rb\').read(); print(f\'Size: {len(data)} bytes\'); print(f\'Starts with: {data[:4].hex()}\')\\""}<|im_end|>'),

    # 4292: code_execute — version mismatch in library API
    _mt(4292, "Use numpy to compute eigenvalues",
        "<|im_start|>assistant\n"
        "THOUGHT: G:compute eigenvalues | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy as np\\nA = np.array([[4, 2], [1, 3]])\\neigenvalues = np.linalg.eigvals(A)\\nprint(f\'Eigenvalues: {eigenvalues}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Eigenvalues: [5. 2.]\n[DeprecationWarning] numpy.linalg.eigvals is deprecated since NumPy 2.0, use numpy.linalg.eigvalsh for symmetric matrices.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got result but with deprecation warning | H:eigenvalues [5, 2] are correct | report result and note\n"
        "ANSWER: The eigenvalues of the matrix `[[4,2],[1,3]]` are **5.0** and **2.0**.\n\nNote: NumPy 2.0 deprecation warning suggests using `numpy.linalg.eigvalsh` for symmetric matrices. Your matrix isn't symmetric, so `eigvals` is still the correct function — the warning is a general notice about the API change.<|im_end|>"),

    # 4293: shell — process elevation needed for service
    _mt(4293, "Restart the Windows Audio service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:restart audio service | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service Audiosrv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Restart-Service: Service 'Windows Audio (Audiosrv)' cannot be stopped due to the following error: Access is denied.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:access denied on service restart | XX:shell(needs admin) | inform user about elevation\n"
        "ANSWER: Restarting system services requires **administrator privileges**. To restart Windows Audio:\n\n1. Open PowerShell as Administrator\n2. Run: `Restart-Service Audiosrv -Force`\n\nAlternatively, try these without elevation:\n- **Restart audio endpoint**: Settings > System > Sound > restart your audio device\n- **Troubleshooter**: Settings > System > Troubleshoot > Other > Playing Audio<|im_end|>"),

    # 4294: code_execute — JSON with trailing commas
    _mt(4294, "Parse this JSON: {\"name\": \"Alice\", \"age\": 30,}",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse JSON | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = json.loads(\'{\\\"name\\\": \\\"Alice\\\", \\\"age\\\": 30,}\')\\nprint(data)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 30 (trailing comma)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:trailing comma invalid in JSON | XX:code_execute(strict JSON doesn't allow trailing commas) | fix and parse | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\n# Remove trailing comma before parsing\\nraw = \'{\\\"name\\\": \\\"Alice\\\", \\\"age\\\": 30,}\'\\nimport re\\nfixed = re.sub(r\',\\\\s*([}\\\\]])\', r\'\\\\1\', raw)\\ndata = json.loads(fixed)\\nprint(data)"}<|im_end|>'),

    # 4295: container_control — name conflict
    _mt(4295, "Start a new Nginx container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start Nginx container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "nginx:latest", "name": "nginx-server", "ports": {"80": "80"}}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Conflict. The container name \"nginx-server\" is already in use by container abc123. Remove that container to reuse the name.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:name conflict | XX:container_control(container with same name exists) | check if it's running or stopped | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps -a --filter name=nginx-server --format \'{{.Names}} {{.Status}} {{.Ports}}\'"}<|im_end|>'),

    # 4296: shell — WSL path translation
    _mt(4296, "Access my Windows files from WSL",
        "<|im_start|>assistant\n"
        "THOUGHT: G:access Windows files in WSL context | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl ls /home/treyd/Documents"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ls: cannot access '/home/treyd/Documents': No such file or directory<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong path | XX:shell(Windows files are mounted at /mnt/c/ in WSL, not /home/) | use correct mount point | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl ls /mnt/c/Users/treyd/Documents"}<|im_end|>'),

    # 4297: code_execute — regex with unescaped special characters
    _mt(4297, "Find all IP addresses in this log file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract IPs with regex | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nlog = \'Connection from 192.168.1.100 on port 8080, also 10.0.0.1\'\\nips = re.findall(\'\\\\d{1,3}.\\\\d{1,3}.\\\\d{1,3}.\\\\d{1,3}\', log)\\nprint(f\'Found IPs: {ips}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found IPs: ['192.168.1.100', '10.0.0.1']\n[WARNING] Pattern uses unescaped '.' — matches any character, not just dots. '192x168x1x100' would also match. Use '\\.' for literal dots.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got results but regex is imprecise | H:unescaped dots match any character | fix pattern\n"
        "ANSWER: Found IPs: **192.168.1.100** and **10.0.0.1**\n\nNote: I used an imprecise regex. A proper IP pattern escapes the dots:\n```python\nre.findall(r'\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}', log)\n```\nThe unescaped `.` worked here by luck but would produce false matches on non-IP strings.<|im_end|>"),

    # 4298: shell — npm audit finds vulnerabilities
    _mt(4298, "Check my project for security vulnerabilities",
        "<|im_start|>assistant\n"
        "THOUGHT: G:security audit | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && npm audit"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: found 12 vulnerabilities (3 low, 6 moderate, 2 high, 1 critical)\n\ncritical: Prototype Pollution in lodash <4.17.21\n  fix: npm audit fix\n\nhigh: Regular Expression Denial of Service in minimatch <3.0.5\nhigh: Path Traversal in tar <6.2.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:12 vulnerabilities, 1 critical | H:lodash prototype pollution is well-known | try auto-fix\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && npm audit fix"}<|im_end|>'),

    # 4299: code_execute — SSL certificate verification in requests
    _mt(4299, "Call our internal HTTPS API endpoint",
        "<|im_start|>assistant\n"
        "THOUGHT: G:call internal HTTPS API | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import requests\\nr = requests.get(\'https://internal-api.company.local/health\')\\nprint(r.json())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] requests.exceptions.SSLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:self-signed cert on internal API | XX:code_execute(SSL verification failed) | use verify=False for internal endpoint (or provide CA bundle) | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import requests, urllib3\\nurllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)\\nr = requests.get(\'https://internal-api.company.local/health\', verify=False)\\nprint(r.json())\\nprint(\'Note: SSL verification disabled for internal endpoint\')"}<|im_end|>'),
]
