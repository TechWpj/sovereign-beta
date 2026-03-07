"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 15).

Nums 3280-3299 (20 examples).
Focus: data processing, automation, cross-tool workflows, power user requests.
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

    # 3280: code_execute — flatten a nested list
    _tc(3280, "Flatten this nested list: [[1, 2], [3, [4, 5]], [6]]",
        "THOUGHT: G:flatten nested list | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def flatten(lst):\\n    result = []\\n    for item in lst:\\n        if isinstance(item, list):\\n            result.extend(flatten(item))\\n        else:\\n            result.append(item)\\n    return result\\n\\nnested = [[1, 2], [3, [4, 5]], [6]]\\nprint(flatten(nested))"}'),

    # 3281: shell — find duplicate files
    _tc(3281, "Find duplicate files in my Downloads folder",
        "THOUGHT: G:find duplicate files in Downloads | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File -Recurse | Group-Object Length | Where-Object { $_.Count -gt 1 } | ForEach-Object { $_.Group | Select-Object FullName, @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,2)}} } | Sort-Object SizeMB -Descending | Select-Object -First 20 | Format-Table -AutoSize"}'),

    # 3282: web_search — debugging help
    _tc(3282, "How do I fix the CORS error 'Access-Control-Allow-Origin' in FastAPI?",
        "THOUGHT: G:fix CORS in FastAPI | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "FastAPI CORS middleware Access-Control-Allow-Origin fix 2025", "max_results": 5}'),

    # 3283: file_write — create a docker-compose.yml
    _tc(3283, "Create a docker-compose file with PostgreSQL and Redis",
        "THOUGHT: G:write docker-compose with postgres and redis | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "docker-compose.yml", "content": "version: \\"3.9\\"\\n\\nservices:\\n  db:\\n    image: postgres:16\\n    environment:\\n      POSTGRES_USER: app\\n      POSTGRES_PASSWORD: secret\\n      POSTGRES_DB: appdb\\n    ports:\\n      - \\"5432:5432\\"\\n    volumes:\\n      - pgdata:/var/lib/postgresql/data\\n\\n  redis:\\n    image: redis:7-alpine\\n    ports:\\n      - \\"6379:6379\\"\\n\\nvolumes:\\n  pgdata:\\n"}'),

    # 3284: multi-step — read JSON, process, write CSV
    _mt(3284, "Convert my data.json to a CSV file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:convert JSON to CSV | N:JSON contents | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "data.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: [{"name": "Alice", "age": 30, "city": "NYC"}, {"name": "Bob", "age": 25, "city": "LA"}, {"name": "Charlie", "age": 35, "city": "Chicago"}]<|im_end|>\n'
        "<|im_start|>assistant\n"
        "THOUGHT: G:write CSV from JSON data | H:3 records with name/age/city | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json, csv\\nwith open(\\"data.json\\") as f:\\n    data = json.load(f)\\nwith open(\\"data.csv\\", \\"w\\", newline=\\"\\") as f:\\n    writer = csv.DictWriter(f, fieldnames=data[0].keys())\\n    writer.writeheader()\\n    writer.writerows(data)\\nprint(f\\"Converted {len(data)} records to data.csv\\")"}<|im_end|>'),

    # 3285: system_control — open Spotify
    _tc(3285, "Open Spotify",
        "THOUGHT: G:launch Spotify | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "spotify"}'),

    # 3286: shell — disk I/O stats
    _tc(3286, "Show me disk I/O statistics",
        "THOUGHT: G:disk I/O stats | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Counter -Counter \'\\\\PhysicalDisk(*)\\\\Disk Reads/sec\', \'\\\\PhysicalDisk(*)\\\\Disk Writes/sec\' -SampleInterval 1 -MaxSamples 1 | Select-Object -ExpandProperty CounterSamples | Select-Object Path, CookedValue | Format-Table -AutoSize"}'),

    # 3287: ANSWER — explain middleware
    _tc(3287, "What is middleware in web development?",
        "THOUGHT: G:explain middleware | conceptual, no tool needed\n"
        "ANSWER: **Middleware** is code that sits between the incoming request and your route handler, processing requests and responses as they pass through. Think of it as a pipeline of functions that each request flows through.\n\nCommon uses: authentication (reject unauthenticated requests before they reach your routes), logging (record every request), CORS headers (add cross-origin headers to every response), rate limiting (block excessive requests), and compression (gzip response bodies).\n\nIn FastAPI: `@app.middleware(\"http\")`. In Express: `app.use()`. Middleware runs in order — the sequence matters."),

    # 3288: code_execute — date arithmetic
    _tc(3288, "How many days until December 25, 2026?",
        "THOUGHT: G:days until Christmas 2026 | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date(2026, 3, 6)\\nchristmas = date(2026, 12, 25)\\ndelta = (christmas - today).days\\nprint(f\\"Days until Christmas: {delta}\\")"}'),

    # 3289: clipboard — copy code snippet
    _tc(3289, "Copy this code to my clipboard: print('Hello, World!')",
        "THOUGHT: G:copy code to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "print(\'Hello, World!\')"}'),

    # 3290: shell — check Python packages installed
    _tc(3290, "Is PyTorch installed?",
        "THOUGHT: G:check if PyTorch installed | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip show torch 2>$null; if ($LASTEXITCODE -ne 0) { echo \'PyTorch is not installed\' }"}'),

    # 3291: multi-step — 3-step dev workflow: lint, test, commit
    _mt(3291, "Lint my code, run tests, and if everything passes, commit",
        "<|im_start|>assistant\n"
        "THOUGHT: G:lint → test → commit pipeline | N:lint results | T:shell S:1/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -m flake8 sovereign_titan/ --count --max-line-length=120 --statistics"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 0\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:lint passed, run tests | H:0 flake8 errors | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q --tb=short"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 815 passed in 42.3s<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all tests passed, commit | H:lint clean, 815 tests pass | T:shell S:3/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git add -A && git commit -m \\"chore: clean lint and passing tests\\""}<|im_end|>'),

    # 3292: system_map — list printers
    _tc(3292, "What printers are available on my computer?",
        "THOUGHT: G:list printers | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "printers"}'),

    # 3293: web_fetch — API endpoint
    _tc(3293, "Get the list of GitHub trending repositories",
        "THOUGHT: G:GitHub trending repos | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://github.com/trending"}'),

    # 3294: shell — clear DNS cache
    _tc(3294, "Clear my DNS cache",
        "THOUGHT: G:flush DNS cache | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Clear-DnsClientCache; echo \'DNS cache cleared successfully\'"}'),

    # 3295: calculator — BMI calculation
    _tc(3295, "Calculate my BMI. I'm 180cm tall and weigh 75kg",
        "THOUGHT: G:BMI calc, h=1.80m, w=75kg | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "75 / (1.80 ** 2)"}'),

    # 3296: file_read — read multiple specific lines
    _tc(3296, "Show me lines 50-60 of my Python script",
        "THOUGHT: G:read lines 50-60 of script | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "main.py", "start_line": 50, "end_line": 60}'),

    # 3297: shell — check open file handles
    _tc(3297, "What files does Python currently have open?",
        "THOUGHT: G:Python open file handles | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python -ErrorAction SilentlyContinue | ForEach-Object { $_.Modules | Select-Object FileName } | Select-Object -First 20"}'),

    # 3298: ANSWER — explain SSH keys
    _tc(3298, "How do SSH keys work?",
        "THOUGHT: G:explain SSH keys | conceptual, no tool needed\n"
        "ANSWER: SSH keys use **asymmetric cryptography** — a pair of mathematically linked keys:\n\n1. **Private key** stays on your machine (`~/.ssh/id_ed25519`) — never share it\n2. **Public key** goes on the server (`~/.ssh/authorized_keys`) — safe to share\n\nWhen you connect: the server sends a challenge encrypted with your public key. Only your private key can decrypt it. If you answer correctly, you're authenticated — no password needed.\n\nGenerate a pair: `ssh-keygen -t ed25519`. Copy the public key to a server: `ssh-copy-id user@server`. Ed25519 is preferred over RSA for being faster and more secure with shorter keys."),

    # 3299: multi-step — check system health
    _mt(3299, "Give me an overall system health report",
        "<|im_start|>assistant\n"
        "THOUGHT: G:system health report | N:CPU, RAM, disk, network | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $os = Get-CimInstance Win32_OperatingSystem; $ram_used = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB, 2); $ram_total = [math]::Round($os.TotalVisibleMemorySize/1MB, 2); $disk = Get-PSDrive C; $disk_free = [math]::Round($disk.Free/1GB, 2); echo \\"CPU: ${cpu}%\\"; echo \\"RAM: ${ram_used}/${ram_total} GB\\"; echo \\"Disk C: ${disk_free} GB free\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: CPU: 12%\nRAM: 18.5/31.2 GB\nDisk C: 145.3 GB free<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:report health | H:CPU 12%, RAM 59%, disk plenty\n"
        "ANSWER: **System Health Report:**\n- **CPU**: 12% usage — idle\n- **RAM**: 18.5 / 31.2 GB (59% used) — healthy\n- **Disk C:**: 145.3 GB free — plenty of space\n\nEverything looks good. No resource bottlenecks detected.<|im_end|>"),
]
