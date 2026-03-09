"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 23).

Nums 3440-3459 (20 examples).
Focus: multimedia, security analysis, cloud operations, data processing.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3440: shell --- check GPU utilization
    _tc(3440, "How much VRAM is my GPU using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GPU VRAM usage is real-time hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with rocm-smi for AMD GPU stats with fallback. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with GPU library bindings. (Risk: Medium, heavier dependency)\n"
        "Selection: Option A --- rocm-smi is the standard AMD monitoring tool with WMI fallback.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns VRAM memory usage in MB for the RX 7900 XT.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "& \'C:\\\\Program Files\\\\AMD\\\\ROCm\\\\7.1\\\\bin\\\\rocm-smi\' --showmemuse --showmeminfo vram 2>$null; if (-not $?) { Get-CimInstance Win32_VideoController | Select-Object Name, @{N=\'VRAM_GB\';E={[math]::Round($_.AdapterRAM/1GB,1)}} }"}'),

    # 3441: code_execute --- text encryption
    _tc(3441, "Encrypt this message with AES: 'The eagle has landed'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- cryptography.fernet API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Fernet symmetric encryption. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with raw AES via cryptography.hazmat. (Risk: Medium, more complex)\n"
        "Selection: Option A --- Fernet provides safe defaults with authenticated encryption.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns generated key, encrypted ciphertext, and verified decryption.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from cryptography.fernet import Fernet\\nkey = Fernet.generate_key()\\nf = Fernet(key)\\nmessage = b\'The eagle has landed\'\\nencrypted = f.encrypt(message)\\nprint(f\'Key: {key.decode()}\')\\nprint(f\'Encrypted: {encrypted.decode()}\')\\nprint(f\'Decrypted: {f.decrypt(encrypted).decode()}\')"}'),

    # 3442: web_search --- research a technology
    _tc(3442, "What are the latest developments in WebGPU?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- WebGPU is actively evolving, parametric data likely stale\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current WebGPU news. (Risk: Low, Time: Fast)\n"
        "Option B: Direct answer from training data. (Risk: High, likely outdated)\n"
        "Selection: Option A --- web_search is essential for fast-moving technology.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent articles about WebGPU browser support and spec updates.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "WebGPU latest developments 2026 browser support"}'),

    # 3443: file_write --- create a Dockerfile
    _tc(3443, "Create a Dockerfile for a Python FastAPI application",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Dockerfile best practices for Python are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with slim base, dependency-first layer caching. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch official FastAPI Docker guide. (Risk: Low, but unnecessary)\n"
        "Selection: Option A --- standard Python Dockerfile patterns are well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dockerfile created with python:3.12-slim, pip install, EXPOSE 8000, uvicorn CMD.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\Dockerfile", "content": "FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\n# Install dependencies first for better layer caching\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\n# Copy application code\\nCOPY . .\\n\\nEXPOSE 8000\\n\\nCMD [\\"uvicorn\\", \\"main:app\\", \\"--host\\", \\"0.0.0.0\\", \\"--port\\", \\"8000\\"]\\n"}'),

    # 3444: shell --- scan for malware with Defender
    _tc(3444, "Run a quick antivirus scan on my Downloads folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Defender API is known, but scan results are unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Start-MpScan custom scan path. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with MpCmdRun.exe. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PowerShell cmdlet is cleaner and shows recent threats.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Scan initiates on Downloads folder with recent threat detection summary.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-MpScan -ScanType CustomScan -ScanPath \'C:\\\\Users\\\\treyd\\\\Downloads\'; echo \\"Scan initiated. Checking recent threats:\\"; Get-MpThreatDetection | Select-Object -First 5 ThreatName, DomainUser, ProcessName, InitialDetectionTime | Format-Table -AutoSize"}'),

    # 3445: code_execute --- image manipulation
    _tc(3445, "Resize all PNG images in my Desktop folder to 800x600",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Pillow API is stable, but file existence is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PIL Image.resize and glob. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with ImageMagick convert. (Risk: Low, but ImageMagick may not be installed)\n"
        "Selection: Option A --- Pillow is a Python dependency already available.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Resized copies saved with _resized suffix, original files preserved.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from PIL import Image\\nimport glob, os\\n\\npngs = glob.glob(\'C:/Users/treyd/OneDrive/Desktop/*.png\')\\nresized = 0\\nfor path in pngs:\\n    img = Image.open(path)\\n    if img.size != (800, 600):\\n        img_resized = img.resize((800, 600), Image.LANCZOS)\\n        name = os.path.splitext(path)[0] + \'_resized.png\'\\n        img_resized.save(name)\\n        resized += 1\\n        print(f\'Resized: {os.path.basename(path)} ({img.size} -> 800x600)\')\\nprint(f\'\\\\nTotal: {resized}/{len(pngs)} images resized\')"}'),

    # 3446: port_scanner --- scan local network
    _tc(3446, "Scan my local machine for open ports",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- open ports are real-time network state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner with localhost and common port range. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with Get-NetTCPConnection. (Risk: Low, Time: Fast but less thorough)\n"
        "Selection: Option A --- port_scanner is the dedicated port scanning tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of open ports in 1-1024 range with service identification.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "1-1024"}'),

    # 3447: multi-step --- investigate suspicious process
    _tc(3447, "There's a process using a lot of CPU, what is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running processes are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process sorted by CPU descending. (Risk: Low, Time: Fast)\n"
        "Option B: system_map with process query. (Risk: Low, Time: Fast but less detail)\n"
        "Selection: Option A --- Get-Process provides CPU time, memory, and executable path.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 5 processes by CPU time with memory and executable path.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 ProcessName, Id, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB)}}, Path | Format-Table -AutoSize"}'),

    # 3448: ANSWER --- explain WebSocket protocol
    _tc(3448, "How do WebSockets work compared to regular HTTP?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- WebSocket protocol is well-established and stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for current WebSocket docs. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- WebSocket protocol is a stable, well-documented standard.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **HTTP** is request-response: client sends a request, server responds, connection closes (or stays idle in keep-alive).\n\n"
        "**WebSocket** is a persistent, full-duplex connection:\n\n"
        "**The handshake:**\n"
        "```\n"
        "Client -> Server:  GET /chat HTTP/1.1\n"
        "                  Upgrade: websocket\n"
        "                  Connection: Upgrade\n"
        "                  Sec-WebSocket-Key: dGhlIHNhbXBsZQ==\n"
        "\n"
        "Server -> Client:  HTTP/1.1 101 Switching Protocols\n"
        "                  Upgrade: websocket\n"
        "                  Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=\n"
        "```\n"
        "After the 101 handshake, both sides can send messages **at any time** without waiting for a request.\n\n"
        "**Key differences:**\n"
        "| Feature | HTTP | WebSocket |\n"
        "|---|---|---|\n"
        "| Direction | Client -> Server | Bidirectional |\n"
        "| Connection | Short-lived | Persistent |\n"
        "| Overhead | Headers per request (~800B) | 2-14 bytes per frame |\n"
        "| Use case | REST APIs, web pages | Chat, gaming, live data |\n\n"
        "**When to use WebSockets:**\n"
        "- Real-time chat (Slack, Discord)\n"
        "- Live dashboards and stock tickers\n"
        "- Multiplayer games\n"
        "- Collaborative editing (Google Docs)\n\n"
        "**When NOT to use WebSockets:**\n"
        "- Simple CRUD operations -> REST is simpler\n"
        "- Server-sent only -> Server-Sent Events (SSE) is simpler\n"
        "- Infrequent updates -> polling or long-polling is fine"),

    # 3449: shell --- system information summary
    _tc(3449, "Give me a complete system information summary",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system hardware and OS info is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with CIM instances for OS, CPU, GPU, RAM, disk. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with systeminfo command. (Risk: Low, Time: Slower and less structured)\n"
        "Selection: Option A --- CIM queries give structured, targeted output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns OS build, CPU name and core count, GPU name and VRAM, total RAM, and disk models.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; $cpu = Get-CimInstance Win32_Processor; $gpu = Get-CimInstance Win32_VideoController; $ram = Get-CimInstance Win32_PhysicalMemory; echo \\"=== OS ==\\"; echo \\"$($os.Caption) Build $($os.BuildNumber)\\"; echo \\"=== CPU ==\\"; echo \\"$($cpu.Name) ($($cpu.NumberOfCores)c/$($cpu.NumberOfLogicalProcessors)t)\\"; echo \\"=== GPU ==\\"; echo \\"$($gpu.Name) $([math]::Round($gpu.AdapterRAM/1GB))GB\\"; echo \\"=== RAM ==\\"; echo \\"$([math]::Round(($ram | Measure-Object Capacity -Sum).Sum/1GB)) GB ($($ram.Count) sticks)\\"; echo \\"=== Disk ==\\"; Get-CimInstance Win32_DiskDrive | Select-Object Model, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB)}}"}'),

    # 3450: code_execute --- generate UUID
    _tc(3450, "Generate 5 unique UUIDs for me",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- uuid4 is deterministic stdlib function\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with uuid.uuid4 in a loop. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell GUID generation. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python uuid4 produces standard RFC 4122 UUIDs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 unique version-4 UUIDs.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nfor i in range(1, 6):\\n    print(f\'{i}. {uuid.uuid4()}\')"}'),

    # 3451: shell --- check certificate chain
    _tc(3451, "Show me the SSL certificate chain for github.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- SSL certificates are live network data that rotate\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Python ssl module for cert details. (Risk: Low, Time: Fast)\n"
        "Option B: shell with openssl s_client. (Risk: Low, but may not be installed)\n"
        "Selection: Option A --- Python ssl is available on all platforms.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns subject, issuer, validity dates, and SANs for github.com certificate.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ssl, socket, pprint; ctx = ssl.create_default_context(); conn = ctx.wrap_socket(socket.socket(), server_hostname=\'github.com\'); conn.connect((\'github.com\', 443)); cert = conn.getpeercert(); print(\'Subject:\', dict(x[0] for x in cert[\'subject\'])); print(\'Issuer:\', dict(x[0] for x in cert[\'issuer\'])); print(f\'Valid: {cert[\\\\\\\"notBefore\\\\\\\"]} to {cert[\\\\\\\"notAfter\\\\\\\"]}\'); print(f\'SANs: {[x[1] for x in cert.get(\\\\\\\"subjectAltName\\\\\\\", [])]}\'); conn.close()\\""}'),

    # 3452: file_read --- read and analyze a JSON file
    _tc(3452, "What's in the package.json of my project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read to display the package.json contents. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with name, version, dependencies, scripts fields.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp\\\\package.json"}'),

    # 3453: code_execute --- data deduplication
    _tc(3453, "Remove duplicate entries from contacts.csv based on email",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pandas drop_duplicates API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with pandas drop_duplicates on email column. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with csv.DictReader and set-based dedup. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- pandas handles dedup in one call with keep='last'.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns original count, duplicates removed count, and clean file saved.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/contacts.csv\')\\noriginal_count = len(df)\\ndf_deduped = df.drop_duplicates(subset=[\'email\'], keep=\'last\')\\ndf_deduped.to_csv(\'C:/Users/treyd/OneDrive/Desktop/contacts_clean.csv\', index=False)\\nremoved = original_count - len(df_deduped)\\nprint(f\'Original: {original_count} rows\')\\nprint(f\'Duplicates removed: {removed}\')\\nprint(f\'Clean file: {len(df_deduped)} rows saved to contacts_clean.csv\')"}'),

    # 3454: shell --- Windows Defender exclusion list
    _tc(3454, "Show me what folders are excluded from Windows Defender scanning",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Defender exclusions are system-specific configuration\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-MpPreference for exclusion paths and processes. (Risk: Low, Time: Fast)\n"
        "Option B: shell with registry query. (Risk: Low, Time: More complex)\n"
        "Selection: Option A --- Get-MpPreference is the direct Defender configuration cmdlet.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of excluded folder paths and excluded process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath | ForEach-Object { echo $_ }; echo \'=== Process Exclusions ==\'; Get-MpPreference | Select-Object -ExpandProperty ExclusionProcess | ForEach-Object { echo $_ }"}'),

    # 3455: calculator --- monthly payment calculation
    _tc(3455, "What's the monthly payment on a $300,000 mortgage at 6.5% for 30 years?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- mortgage payment formula M=P[r(1+r)^n]/[(1+r)^n-1] is constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with mortgage payment formula. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with numpy-financial. (Risk: Low, Time: Overkill)\n"
        "Selection: Option A --- single expression handles this cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Monthly payment approximately $1,896.20.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "300000 * (0.065/12 * (1 + 0.065/12)**360) / ((1 + 0.065/12)**360 - 1)"}'),

    # 3456: multi-step --- find and replace in project files
    _tc(3456, "Replace all occurrences of 'api_key' with 'API_KEY' across the project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents and occurrence count are unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to find occurrences first, then confirm before replacing. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with direct replace across all .py files. (Risk: High, no preview)\n"
        "Selection: Option A --- always preview changes before bulk modification.\n\n"
        "[INTEGRITY CHECK]\n"
        "This will rename variable names, dict keys, and string literals indiscriminately. User should review.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of files and occurrence counts containing api_key.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Select-String -Path (Get-ChildItem -Recurse -Include *.py) -Pattern \'api_key\' | Group-Object Filename | Select-Object Name, Count | Format-Table -AutoSize"}'),

    # 3457: network_monitor --- check bandwidth usage
    _tc(3457, "Monitor my network bandwidth for the next few seconds",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- bandwidth usage is real-time network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor with 5 second duration. (Risk: Low, Time: 5 seconds)\n"
        "Option B: shell with Get-NetAdapterStatistics. (Risk: Low, Time: Point-in-time only)\n"
        "Selection: Option A --- network_monitor captures bandwidth over a time window.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns bytes sent/received per interface over 5 seconds.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"duration": 5, "interface": "all"}'),

    # 3458: shell --- export environment variables
    _tc(3458, "Show me all my Python-related environment variables",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- environment variables are system-specific runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with env: filter matching Python-related names and values. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.environ filter. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell env: drive gives comprehensive filtering.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns env vars with PYTHON, PIP, VIRTUAL, CONDA, or PYENV in name or value.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem env: | Where-Object { $_.Name -match \'PYTHON|PIP|VIRTUAL|CONDA|PYENV\' -or $_.Value -match \'[Pp]ython\' } | Select-Object Name, @{N=\'Value\';E={if ($_.Value.Length -gt 80) { $_.Value.Substring(0,77) + \'...\' } else { $_.Value }}} | Format-Table -AutoSize"}'),

    # 3459: ANSWER --- explain rate limiting strategies
    _tc(3459, "What rate limiting strategies should I implement for my API?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- rate limiting algorithms are well-established computer science\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for current best practices. (Risk: Low, unnecessary for fundamentals)\n"
        "Selection: Option A --- rate limiting algorithms are stable, well-documented patterns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Rate limiting** protects your API from abuse and ensures fair usage. Here are the main strategies:\n\n"
        "**1. Fixed Window**\n"
        "- Allow N requests per time window (e.g., 100/minute)\n"
        "- Simple but has edge case: 200 requests possible in 2 seconds straddling window boundary\n\n"
        "**2. Sliding Window Log**\n"
        "- Track timestamps of each request, count within rolling window\n"
        "- Precise but memory-intensive (stores every timestamp)\n\n"
        "**3. Sliding Window Counter** (recommended)\n"
        "- Weighted combination of current and previous window counts\n"
        "- Good balance of accuracy and memory efficiency\n\n"
        "**4. Token Bucket**\n"
        "- Bucket starts full (e.g., 100 tokens), each request consumes one\n"
        "- Tokens refill at a fixed rate (e.g., 10/second)\n"
        "- Allows bursts up to bucket size, then throttles to refill rate\n"
        "- Used by: AWS, Stripe\n\n"
        "**5. Leaky Bucket**\n"
        "- Requests enter a queue (bucket), processed at a fixed rate\n"
        "- Smooths traffic to a constant rate\n"
        "- Best for: protecting downstream services with fixed capacity\n\n"
        "**Implementation tips:**\n"
        "- Use Redis for distributed rate limiting (`INCR` + `EXPIRE`)\n"
        "- Return `429 Too Many Requests` with `Retry-After` header\n"
        "- Rate limit by API key, IP, or user --- not just globally\n"
        "- Differentiate tiers: free (100/hr), pro (1000/hr), enterprise (unlimited)\n"
        "- Consider cost-based limits: expensive endpoints get lower limits"),
]
