"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 25).

Nums 3480-3499 (20 examples).
Focus: automation, data transformation, networking diagnostics, system management.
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

    # 3480: check system uptime
    _tc(3480, "How long has my computer been running?",
        "THOUGHT: G:system uptime | H:none | N:uptime info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_OperatingSystem).LastBootUpTime\"}\n"
        "OBSERVATION: Tuesday, March 4, 2025 8:32:15 AM\n"
        "THOUGHT: booted March 4 at 8:32 AM — calculate uptime\n"
        "ANSWER: Your computer has been running for about **3 days** since it last booted on Tuesday, March 4th at 8:32 AM."),

    # 3481: generate a random hex color palette
    _tc(3481, "Generate 5 random hex colors for a website palette",
        "THOUGHT: G:generate 5 hex colors | H:none | N:random colors | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import random\\ncolors = ['#' + ''.join(random.choices('0123456789ABCDEF', k=6)) for _ in range(5)]\\nresult = '\\\\n'.join(f'{c}' for c in colors)\\nresult\"}\n"
        "OBSERVATION: #3A7BD5\\n#F2A154\\n#2ECC71\\n#E74C3C\\n#9B59B6\n"
        "ANSWER: Here are 5 random hex colors:\n\n| Color | Hex |\n|-------|-----|\n| Blue | `#3A7BD5` |\n| Orange | `#F2A154` |\n| Green | `#2ECC71` |\n| Red | `#E74C3C` |\n| Purple | `#9B59B6` |"),

    # 3482: find largest files on disk
    _tc(3482, "What are the biggest files on my C drive?",
        "THOUGHT: G:find largest files on C: | H:none | N:file size scan | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 10 FullName, @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}} | Format-Table -AutoSize\"}\n"
        "OBSERVATION: FullName                                          SizeGB\\n--------                                          ------\\nC:\\pagefile.sys                                    16.00\\nC:\\hiberfil.sys                                     12.48\\nC:\\Users\\treyd\\models\\qwen2.5-14b.gguf              9.12\\nC:\\Users\\treyd\\Downloads\\dataset.zip                4.30\\nC:\\Users\\treyd\\AppData\\Local\\Docker\\vhdx             3.80\\n"
        "ANSWER: Top 5 largest files on C:\n\n| File | Size |\n|------|------|\n| `pagefile.sys` | 16.00 GB |\n| `hiberfil.sys` | 12.48 GB |\n| `qwen2.5-14b.gguf` | 9.12 GB |\n| `Downloads/dataset.zip` | 4.30 GB |\n| Docker virtual disk | 3.80 GB |\n\nThe pagefile and hibernation files are system-managed. If you need space, `dataset.zip` (4.3GB) in Downloads might be deletable."),

    # 3483: base64 encode a file
    _tc(3483, "Base64 encode my SSH public key",
        "THOUGHT: G:base64 encode SSH pubkey | H:~/.ssh/id_rsa.pub | N:encode | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import base64, os\\npath = os.path.expanduser('~/.ssh/id_rsa.pub')\\nwith open(path, 'rb') as f:\\n    content = f.read()\\nencoded = base64.b64encode(content).decode()\\nencoded\"}\n"
        "OBSERVATION: c3NoLXJzYSBBQUFBQjNOemFDMXljMkVBQUFBREFRQUJBQUFCZ1FDN...\n"
        "ANSWER: Here's your SSH public key base64-encoded:\n```\nc3NoLXJzYSBBQUFBQjNOemFDMXljMkVBQUFBREFRQUJBQUFCZ1FDN...\n```"),

    # 3484: list all running Docker containers with resource usage
    _tc(3484, "Show me what Docker containers are running and how much resources they're using",
        "THOUGHT: G:Docker container resource usage | H:Docker | N:stats | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker stats --no-stream --format 'table {{.Name}}\\t{{.CPUPerc}}\\t{{.MemUsage}}\\t{{.NetIO}}'\"}\n"
        "OBSERVATION: NAME        CPU %   MEM USAGE / LIMIT     NET I/O\\npostgres    2.31%   256MiB / 1GiB          12.4MB / 8.2MB\\nredis       0.15%   18MiB / 512MiB         1.2MB / 890kB\\nnginx       0.05%   12MiB / 256MiB         45MB / 120MB\\nworker      15.8%   1.2GiB / 4GiB          230kB / 180kB\\n"
        "ANSWER: Running Docker containers:\n\n| Container | CPU | Memory | Network I/O |\n|-----------|-----|--------|-------------|\n| postgres | 2.3% | 256MB / 1GB | 12.4MB / 8.2MB |\n| redis | 0.2% | 18MB / 512MB | 1.2MB / 890KB |\n| nginx | 0.1% | 12MB / 256MB | 45MB / 120MB |\n| worker | 15.8% | 1.2GB / 4GB | 230KB / 180KB |\n\nThe `worker` container is using the most resources — 15.8% CPU and 1.2GB RAM out of its 4GB limit."),

    # 3485: convert JSON to CSV
    _tc(3485, "Convert my data.json file to CSV format",
        "THOUGHT: G:JSON to CSV conversion | H:data.json | N:convert | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json, csv, io\\nwith open('data.json') as f:\\n    data = json.load(f)\\nif isinstance(data, list) and len(data) > 0:\\n    output = io.StringIO()\\n    writer = csv.DictWriter(output, fieldnames=data[0].keys())\\n    writer.writeheader()\\n    writer.writerows(data)\\n    csv_content = output.getvalue()\\n    with open('data.csv', 'w', newline='') as f:\\n        f.write(csv_content)\\n    f'Converted {len(data)} records with columns: {list(data[0].keys())}'\"}\n"
        "OBSERVATION: Converted 250 records with columns: ['id', 'name', 'email', 'created_at', 'status']\n"
        "ANSWER: Converted `data.json` to `data.csv` — 250 records with columns: id, name, email, created_at, status."),

    # 3486: check DNS resolution for a domain
    _tc(3486, "What IP does google.com resolve to?",
        "THOUGHT: G:DNS resolution for google.com | H:none | N:nslookup | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Resolve-DnsName google.com -Type A | Select-Object Name, IPAddress | Format-Table\"}\n"
        "OBSERVATION: Name       IPAddress\\n----       ---------\\ngoogle.com 142.250.80.46\\n"
        "ANSWER: `google.com` resolves to **142.250.80.46**."),

    # 3487: create a zip archive of a directory
    _tc(3487, "Zip up my project folder",
        "THOUGHT: G:zip project folder | H:project directory | N:create archive | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compress-Archive -Path ./project -DestinationPath ./project.zip -Force\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: archive created — check size\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-Item project.zip).Length / 1MB\"}\n"
        "OBSERVATION: 24.6\n"
        "ANSWER: Created `project.zip` (24.6 MB) from your project folder."),

    # 3488: ping test to check connectivity
    _tc(3488, "Can you check if I can reach 8.8.8.8?",
        "THOUGHT: G:connectivity check to 8.8.8.8 | H:none | N:ping | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Test-Connection 8.8.8.8 -Count 4 | Select-Object Address, Latency, Status | Format-Table\"}\n"
        "OBSERVATION: Address  Latency Status\\n-------  ------- ------\\n8.8.8.8       12 Success\\n8.8.8.8       11 Success\\n8.8.8.8       13 Success\\n8.8.8.8       11 Success\\n"
        "ANSWER: Yes, 8.8.8.8 (Google DNS) is reachable. All 4 pings succeeded with ~12ms average latency."),

    # 3489: calculate hash of a file
    _tc(3489, "What's the SHA256 hash of my installer.exe?",
        "THOUGHT: G:SHA256 hash of installer.exe | H:file | N:hash calculation | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-FileHash installer.exe -Algorithm SHA256).Hash\"}\n"
        "OBSERVATION: A3F2B8C9D1E4F5A6B7C8D9E0F1A2B3C4D5E6F7A8B9C0D1E2F3A4B5C6D7E8F9\n"
        "ANSWER: SHA256 hash of `installer.exe`:\n```\nA3F2B8C9D1E4F5A6B7C8D9E0F1A2B3C4D5E6F7A8B9C0D1E2F3A4B5C6D7E8F9\n```"),

    # 3490: multi-step: create Python virtual environment and install requirements
    _mt(3490, "Set up a new Python environment for this project and install dependencies",
        "<|im_start|>assistant\n"
        "THOUGHT: G:setup Python venv + install deps | H:project with requirements.txt | N:venv create, pip install | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -m venv .venv\"}\n"
        "OBSERVATION: \n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: venv created | S:2/3 activate and upgrade pip\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \".venv/Scripts/Activate.ps1; python -m pip install --upgrade pip\"}\n"
        "OBSERVATION: Successfully installed pip-24.0\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: pip upgraded | S:3/3 install requirements\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \".venv/Scripts/Activate.ps1; pip install -r requirements.txt\"}\n"
        "OBSERVATION: Successfully installed flask-3.0.2 requests-2.31.0 sqlalchemy-2.0.28 pytest-8.1.1 black-24.3.0\n"
        "ANSWER: Python environment is ready:\n\n1. Created virtual environment at `.venv/`\n2. Upgraded pip to latest\n3. Installed all dependencies from `requirements.txt`: Flask, Requests, SQLAlchemy, Pytest, Black\n\nActivate with: `.venv\\Scripts\\Activate.ps1`\n"
        "<|im_end|>"),

    # 3491: search for a process using high CPU
    _tc(3491, "Something is using a lot of CPU, what is it?",
        "THOUGHT: G:find high CPU process | H:none | N:process list | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 Name, @{N='CPU_Sec';E={[math]::Round($_.CPU,1)}}, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB,0)}} | Format-Table\"}\n"
        "OBSERVATION: Name           CPU_Sec MemMB\\n----           ------- -----\\nchrome          4521.3  1842\\npython          2103.7   890\\nCode            1245.1   650\\ndevenv           892.4   1200\\nWindowsTerminal  123.5    85\\n"
        "ANSWER: Top CPU consumers:\n\n| Process | CPU Time | Memory |\n|---------|----------|--------|\n| Chrome | 4,521 sec | 1.8 GB |\n| Python | 2,104 sec | 890 MB |\n| VS Code | 1,245 sec | 650 MB |\n| Visual Studio | 892 sec | 1.2 GB |\n| Terminal | 124 sec | 85 MB |\n\nChrome is the biggest CPU consumer with 1.8GB of memory. Try closing unused tabs."),

    # 3492: convert image to different format
    _tc(3492, "Convert screenshot.png to JPEG",
        "THOUGHT: G:convert PNG to JPEG | H:screenshot.png | N:image conversion | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nim = Image.open('screenshot.png')\\nim = im.convert('RGB')  # JPEG doesn't support alpha\\nim.save('screenshot.jpg', 'JPEG', quality=90)\\nimport os\\norig = os.path.getsize('screenshot.png') / 1024\\nnew = os.path.getsize('screenshot.jpg') / 1024\\nf'Converted: {orig:.0f}KB -> {new:.0f}KB ({(1-new/orig)*100:.0f}% smaller)'\"}\n"
        "OBSERVATION: Converted: 2450KB -> 380KB (84% smaller)\n"
        "ANSWER: Converted `screenshot.png` to `screenshot.jpg` — reduced from 2,450KB to 380KB (84% smaller) at 90% JPEG quality."),

    # 3493: list installed Python packages
    _tc(3493, "What Python packages do I have installed?",
        "THOUGHT: G:list Python packages | H:pip | N:package list | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip list --format columns 2>/dev/null | head -20\"}\n"
        "OBSERVATION: Package         Version\\n--------------- -------\\nflask           3.0.2\\nnumpy           1.26.4\\npandas          2.2.1\\npillow          10.2.0\\npytest          8.1.1\\nrequests        2.31.0\\nscikit-learn    1.4.1\\nsqlalchemy      2.0.28\\ntorch           2.2.1\\ntransformers    4.38.2\\n"
        "ANSWER: Here are your installed Python packages (first 20):\n\n| Package | Version |\n|---------|--------|\n| Flask | 3.0.2 |\n| NumPy | 1.26.4 |\n| Pandas | 2.2.1 |\n| Pillow | 10.2.0 |\n| Pytest | 8.1.1 |\n| Requests | 2.31.0 |\n| Scikit-learn | 1.4.1 |\n| SQLAlchemy | 2.0.28 |\n| PyTorch | 2.2.1 |\n| Transformers | 4.38.2 |"),

    # 3494: open calculator app
    _tc(3494, "Open the calculator",
        "THOUGHT: G:open calculator | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"calc.exe\"}\n"
        "OBSERVATION: Launched calc.exe (PID: 14520)\n"
        "ANSWER: Calculator is open."),

    # 3495: explain what a regex does
    _tc(3495, "What does this regex do? ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$",
        "THOUGHT: G:explain email regex | H:regex pattern | N:analysis | T:none (ANSWER directly)\n"
        "ANSWER: This regex validates **email addresses**. Breaking it down:\n\n| Part | Meaning |\n|------|--------|\n| `^` | Start of string |\n| `[a-zA-Z0-9._%+-]+` | Local part: letters, digits, dots, underscores, percent, plus, hyphen (1+) |\n| `@` | Literal @ symbol |\n| `[a-zA-Z0-9.-]+` | Domain name: letters, digits, dots, hyphens (1+) |\n| `\\.` | Literal dot before TLD |\n| `[a-zA-Z]{2,}` | TLD: at least 2 letters (com, org, io, etc.) |\n| `$` | End of string |\n\nIt matches: `user@example.com`, `first.last+tag@sub.domain.org`\nIt won't match: `@no-local.com`, `user@.com`, `user@domain.c`"),

    # 3496: check which ports are listening
    _tc(3496, "What ports are open on my machine?",
        "THOUGHT: G:check listening ports | H:none | N:netstat/port scan | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Listen | Select-Object LocalPort, OwningProcess, @{N='Process';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Name}} | Sort-Object LocalPort | Format-Table\"}\n"
        "OBSERVATION: LocalPort OwningProcess Process\\n--------- ------------- -------\\n      135          1084 svchost\\n      443          9812 nginx\\n      445             4 System\\n     3000         15230 node\\n     5432         12045 postgres\\n     8000         18320 python\\n"
        "ANSWER: Open (listening) ports:\n\n| Port | Process | Purpose |\n|------|---------|--------|\n| 135 | svchost | Windows RPC |\n| 443 | nginx | HTTPS |\n| 445 | System | SMB file sharing |\n| 3000 | node | Node.js dev server |\n| 5432 | postgres | PostgreSQL |\n| 8000 | python | Python server (likely Sovereign Titan) |"),

    # 3497: word count of a document
    _tc(3497, "How many words are in my thesis.docx?",
        "THOUGHT: G:word count of docx | H:thesis.docx | N:read and count | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from docx import Document\\ndoc = Document('thesis.docx')\\ntext = ' '.join(p.text for p in doc.paragraphs)\\nwords = len(text.split())\\npages = len(doc.sections)\\nf'Word count: {words:,}, Paragraphs: {len(doc.paragraphs)}, Characters: {len(text):,}'\"}\n"
        "OBSERVATION: Word count: 12,847, Paragraphs: 234, Characters: 78,432\n"
        "ANSWER: Your thesis has **12,847 words** across 234 paragraphs (78,432 characters)."),

    # 3498: kill a specific process
    _tc(3498, "Kill the Notepad process",
        "THOUGHT: G:kill Notepad | H:none | N:terminate process | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"kill\", \"target\": \"notepad.exe\"}\n"
        "OBSERVATION: Killed notepad.exe (PID: 8432)\n"
        "ANSWER: Notepad has been closed."),

    # 3499: multi-step: find and replace across multiple files
    _mt(3499, "Replace all instances of 'API_KEY' with 'OPENAI_API_KEY' in my Python files",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find and replace across Python files | H:Python project | N:find files, replace | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Filter '*.py' | Select-String -Pattern 'API_KEY' -SimpleMatch | Select-Object Path, LineNumber | Format-Table\"}\n"
        "OBSERVATION: Path                    LineNumber\\n----                    ----------\\nconfig.py                        5\\nconfig.py                       12\\napi/client.py                    8\\ntests/test_api.py               15\\ntests/test_api.py               22\\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: found 5 occurrences in 3 files | S:2/2 replace all\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Filter '*.py' | ForEach-Object { (Get-Content $_.FullName) -replace 'API_KEY', 'OPENAI_API_KEY' | Set-Content $_.FullName }\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Replaced all 5 instances of `API_KEY` with `OPENAI_API_KEY` across 3 files:\n- `config.py` (lines 5, 12)\n- `api/client.py` (line 8)\n- `tests/test_api.py` (lines 15, 22)\n"
        "<|im_end|>"),
]
