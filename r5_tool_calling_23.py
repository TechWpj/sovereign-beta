"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 23).

Nums 3440-3459 (20 examples).
Focus: multimedia, security analysis, cloud operations, data processing.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3440: shell — check GPU utilization
    _tc(3440, "How much VRAM is my GPU using?",
        "THOUGHT: G:GPU VRAM usage | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "& \'C:\\\\Program Files\\\\AMD\\\\ROCm\\\\7.1\\\\bin\\\\rocm-smi\' --showmemuse --showmeminfo vram 2>$null; if (-not $?) { Get-CimInstance Win32_VideoController | Select-Object Name, @{N=\'VRAM_GB\';E={[math]::Round($_.AdapterRAM/1GB,1)}} }"}'),

    # 3441: code_execute — text encryption
    _tc(3441, "Encrypt this message with AES: 'The eagle has landed'",
        "THOUGHT: G:AES encrypt message | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from cryptography.fernet import Fernet\\nkey = Fernet.generate_key()\\nf = Fernet(key)\\nmessage = b\'The eagle has landed\'\\nencrypted = f.encrypt(message)\\nprint(f\'Key: {key.decode()}\')\\nprint(f\'Encrypted: {encrypted.decode()}\')\\nprint(f\'Decrypted: {f.decrypt(encrypted).decode()}\')"}'),

    # 3442: web_search — research a technology
    _tc(3442, "What are the latest developments in WebGPU?",
        "THOUGHT: G:WebGPU developments | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "WebGPU latest developments 2026 browser support"}'),

    # 3443: file_write — create a Dockerfile
    _tc(3443, "Create a Dockerfile for a Python FastAPI application",
        "THOUGHT: G:create FastAPI Dockerfile | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\Dockerfile", "content": "FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\n# Install dependencies first for better layer caching\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\n# Copy application code\\nCOPY . .\\n\\nEXPOSE 8000\\n\\nCMD [\\"uvicorn\\", \\"main:app\\", \\"--host\\", \\"0.0.0.0\\", \\"--port\\", \\"8000\\"]\\n"}'),

    # 3444: shell — scan for malware with Defender
    _tc(3444, "Run a quick antivirus scan on my Downloads folder",
        "THOUGHT: G:scan Downloads for malware | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-MpScan -ScanType CustomScan -ScanPath \'C:\\\\Users\\\\treyd\\\\Downloads\'; echo \\"Scan initiated. Checking recent threats:\\"; Get-MpThreatDetection | Select-Object -First 5 ThreatName, DomainUser, ProcessName, InitialDetectionTime | Format-Table -AutoSize"}'),

    # 3445: code_execute — image manipulation
    _tc(3445, "Resize all PNG images in my Desktop folder to 800x600",
        "THOUGHT: G:batch resize PNGs | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from PIL import Image\\nimport glob, os\\n\\npngs = glob.glob(\'C:/Users/treyd/OneDrive/Desktop/*.png\')\\nresized = 0\\nfor path in pngs:\\n    img = Image.open(path)\\n    if img.size != (800, 600):\\n        img_resized = img.resize((800, 600), Image.LANCZOS)\\n        name = os.path.splitext(path)[0] + \'_resized.png\'\\n        img_resized.save(name)\\n        resized += 1\\n        print(f\'Resized: {os.path.basename(path)} ({img.size} -> 800x600)\')\\nprint(f\'\\\\nTotal: {resized}/{len(pngs)} images resized\')"}'),

    # 3446: port_scanner — scan local network
    _tc(3446, "Scan my local machine for open ports",
        "THOUGHT: G:port scan localhost | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "1-1024"}'),

    # 3447: multi-step — investigate suspicious process
    _mt(3447, "There's a process using a lot of CPU, what is it?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find high CPU process | N:identify and investigate | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 ProcessName, Id, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB)}}, Path | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id    CPU_Min  MemMB  Path\n-----------  --    -------  -----  ----\nchrome       4521  125.3    2150   C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe\npython       9102  45.8     1850   C:\\Users\\treyd\\.venv\\Scripts\\python.exe\nCode         7233  12.4     850    C:\\Users\\treyd\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe\nmsedge       3012  8.2      720    C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe\nsteam        6789  3.1      450    C:\\Program Files (x86)\\Steam\\steam.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Chrome 125 CPU-min, Python 45 CPU-min | N:check Chrome tabs count | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Process chrome).Count; echo \' Chrome processes (tabs + workers)\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 34 Chrome processes (tabs + workers)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:34 Chrome processes | H:lots of tabs consuming CPU\n"
        "ANSWER: **Top CPU consumers:**\n\n| Process | CPU Time | Memory | Notes |\n|---|---|---|---|\n| **Chrome** | 125 min | 2.1 GB | **34 processes** (tabs + workers) |\n| Python | 46 min | 1.9 GB | Titan server |\n| VS Code | 12 min | 850 MB | Normal |\n\nChrome is the biggest CPU consumer with **34 active processes**. Each tab and extension runs as a separate process. Consider:\n- Closing unused tabs\n- Using a tab suspender extension (like The Great Suspender)\n- Checking `chrome://extensions` for resource-heavy extensions<|im_end|>"),

    # 3448: ANSWER — explain WebSocket protocol
    _tc(3448, "How do WebSockets work compared to regular HTTP?",
        "THOUGHT: G:WebSocket vs HTTP | conceptual, no tool needed\n"
        "ANSWER: **HTTP** is request-response: client sends a request, server responds, connection closes (or stays idle in keep-alive).\n\n"
        "**WebSocket** is a persistent, full-duplex connection:\n\n"
        "**The handshake:**\n"
        "```\n"
        "Client → Server:  GET /chat HTTP/1.1\n"
        "                  Upgrade: websocket\n"
        "                  Connection: Upgrade\n"
        "                  Sec-WebSocket-Key: dGhlIHNhbXBsZQ==\n"
        "\n"
        "Server → Client:  HTTP/1.1 101 Switching Protocols\n"
        "                  Upgrade: websocket\n"
        "                  Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=\n"
        "```\n"
        "After the 101 handshake, both sides can send messages **at any time** without waiting for a request.\n\n"
        "**Key differences:**\n"
        "| Feature | HTTP | WebSocket |\n"
        "|---|---|---|\n"
        "| Direction | Client → Server | Bidirectional |\n"
        "| Connection | Short-lived | Persistent |\n"
        "| Overhead | Headers per request (~800B) | 2-14 bytes per frame |\n"
        "| Use case | REST APIs, web pages | Chat, gaming, live data |\n\n"
        "**When to use WebSockets:**\n"
        "- Real-time chat (Slack, Discord)\n"
        "- Live dashboards and stock tickers\n"
        "- Multiplayer games\n"
        "- Collaborative editing (Google Docs)\n\n"
        "**When NOT to use WebSockets:**\n"
        "- Simple CRUD operations → REST is simpler\n"
        "- Server-sent only → Server-Sent Events (SSE) is simpler\n"
        "- Infrequent updates → polling or long-polling is fine"),

    # 3449: shell — system information summary
    _tc(3449, "Give me a complete system information summary",
        "THOUGHT: G:comprehensive system info | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; $cpu = Get-CimInstance Win32_Processor; $gpu = Get-CimInstance Win32_VideoController; $ram = Get-CimInstance Win32_PhysicalMemory; echo \\"=== OS ==\\"; echo \\"$($os.Caption) Build $($os.BuildNumber)\\"; echo \\"=== CPU ==\\"; echo \\"$($cpu.Name) ($($cpu.NumberOfCores)c/$($cpu.NumberOfLogicalProcessors)t)\\"; echo \\"=== GPU ==\\"; echo \\"$($gpu.Name) $([math]::Round($gpu.AdapterRAM/1GB))GB\\"; echo \\"=== RAM ==\\"; echo \\"$([math]::Round(($ram | Measure-Object Capacity -Sum).Sum/1GB)) GB ($($ram.Count) sticks)\\"; echo \\"=== Disk ==\\"; Get-CimInstance Win32_DiskDrive | Select-Object Model, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB)}}"}'),

    # 3450: code_execute — generate UUID
    _tc(3450, "Generate 5 unique UUIDs for me",
        "THOUGHT: G:generate UUIDs | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nfor i in range(1, 6):\\n    print(f\'{i}. {uuid.uuid4()}\')"}'),

    # 3451: shell — check certificate chain
    _tc(3451, "Show me the SSL certificate chain for github.com",
        "THOUGHT: G:SSL cert chain | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import ssl, socket, pprint; ctx = ssl.create_default_context(); conn = ctx.wrap_socket(socket.socket(), server_hostname=\'github.com\'); conn.connect((\'github.com\', 443)); cert = conn.getpeercert(); print(\'Subject:\', dict(x[0] for x in cert[\'subject\'])); print(\'Issuer:\', dict(x[0] for x in cert[\'issuer\'])); print(f\'Valid: {cert[\\\\\\\"notBefore\\\\\\\"]} to {cert[\\\\\\\"notAfter\\\\\\\"]}\'); print(f\'SANs: {[x[1] for x in cert.get(\\\\\\\"subjectAltName\\\\\\\", [])]}\'); conn.close()\\""}'),

    # 3452: file_read — read and analyze a JSON file
    _tc(3452, "What's in the package.json of my project?",
        "THOUGHT: G:read package.json | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp\\\\package.json"}'),

    # 3453: code_execute — data deduplication
    _tc(3453, "Remove duplicate entries from contacts.csv based on email",
        "THOUGHT: G:deduplicate CSV by email | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/contacts.csv\')\\noriginal_count = len(df)\\ndf_deduped = df.drop_duplicates(subset=[\'email\'], keep=\'last\')\\ndf_deduped.to_csv(\'C:/Users/treyd/OneDrive/Desktop/contacts_clean.csv\', index=False)\\nremoved = original_count - len(df_deduped)\\nprint(f\'Original: {original_count} rows\')\\nprint(f\'Duplicates removed: {removed}\')\\nprint(f\'Clean file: {len(df_deduped)} rows saved to contacts_clean.csv\')"}'),

    # 3454: shell — Windows Defender exclusion list
    _tc(3454, "Show me what folders are excluded from Windows Defender scanning",
        "THOUGHT: G:Defender exclusions | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath | ForEach-Object { echo $_ }; echo \'=== Process Exclusions ==\'; Get-MpPreference | Select-Object -ExpandProperty ExclusionProcess | ForEach-Object { echo $_ }"}'),

    # 3455: calculator — monthly payment calculation
    _tc(3455, "What's the monthly payment on a $300,000 mortgage at 6.5% for 30 years?",
        "THOUGHT: G:mortgage payment | M = P[r(1+r)^n] / [(1+r)^n - 1] | P=300000, r=0.065/12, n=360 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "300000 * (0.065/12 * (1 + 0.065/12)**360) / ((1 + 0.065/12)**360 - 1)"}'),

    # 3456: multi-step — find and replace in project files
    _mt(3456, "Replace all occurrences of 'api_key' with 'API_KEY' across the project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find and replace across project | N:find occurrences first, then replace | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Select-String -Path (Get-ChildItem -Recurse -Include *.py) -Pattern \'api_key\' | Group-Object Filename | Select-Object Name, Count | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                    Count\n----                    -----\nconfig.py               4\nweb_search.py           3\nweb_fetch.py            2\nacademic_search.py      1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:10 occurrences in 4 files | N:need user confirmation before replacing\n"
        "ANSWER: Found **10 occurrences** of `api_key` across 4 Python files:\n\n| File | Occurrences |\n|---|---|\n| config.py | 4 |\n| web_search.py | 3 |\n| web_fetch.py | 2 |\n| academic_search.py | 1 |\n\nWant me to proceed with replacing all `api_key` → `API_KEY`? Note: this will also change variable names, dict keys, etc. I can show a preview of each change first if you prefer.<|im_end|>"),

    # 3457: network_monitor — check bandwidth usage
    _tc(3457, "Monitor my network bandwidth for the next few seconds",
        "THOUGHT: G:network bandwidth monitoring | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"duration": 5, "interface": "all"}'),

    # 3458: shell — export environment variables
    _tc(3458, "Show me all my Python-related environment variables",
        "THOUGHT: G:Python env vars | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem env: | Where-Object { $_.Name -match \'PYTHON|PIP|VIRTUAL|CONDA|PYENV\' -or $_.Value -match \'[Pp]ython\' } | Select-Object Name, @{N=\'Value\';E={if ($_.Value.Length -gt 80) { $_.Value.Substring(0,77) + \'...\' } else { $_.Value }}} | Format-Table -AutoSize"}'),

    # 3459: ANSWER — explain rate limiting strategies
    _tc(3459, "What rate limiting strategies should I implement for my API?",
        "THOUGHT: G:API rate limiting strategies | conceptual, no tool needed\n"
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
        "- Rate limit by API key, IP, or user — not just globally\n"
        "- Differentiate tiers: free (100/hr), pro (1000/hr), enterprise (unlimited)\n"
        "- Consider cost-based limits: expensive endpoints get lower limits"),
]
