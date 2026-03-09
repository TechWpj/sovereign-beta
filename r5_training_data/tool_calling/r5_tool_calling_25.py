"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 25).

Nums 3480-3499 (20 examples).
Focus: automation, data transformation, networking diagnostics, system management.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3480: shell --- check system uptime
    _tc(3480, "How long has my computer been running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system uptime is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Win32_OperatingSystem LastBootUpTime. (Risk: Low, Time: Fast)\n"
        "Option B: shell with systeminfo | findstr Boot. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- CIM query returns precise boot time instantly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last boot date and time.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-CimInstance Win32_OperatingSystem).LastBootUpTime"}'),

    # 3481: code_execute --- generate a random hex color palette
    _tc(3481, "Generate 5 random hex colors for a website palette",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- random hex generation is deterministic code\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with random.choices on hex digits. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with colorsys for harmonious colors. (Risk: Low, Time: More complex)\n"
        "Selection: Option A --- random hex colors are simple and fast to generate.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 random hex color strings like #3A7BD5.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import random\\ncolors = ['#' + ''.join(random.choices('0123456789ABCDEF', k=6)) for _ in range(5)]\\nfor c in colors:\\n    print(c)\"}"),

    # 3482: shell --- find largest files on disk
    _tc(3482, "What are the biggest files on my C drive?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem recursive sorted by length. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with os.walk. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PowerShell handles file enumeration natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 files by size in GB with full paths, including pagefile and hiberfil.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 10 FullName, @{N=\'SizeGB\';E={[math]::Round($_.Length/1GB,2)}} | Format-Table -AutoSize"}'),

    # 3483: code_execute --- base64 encode a file
    _tc(3483, "Base64 encode my SSH public key",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- base64 encoding is deterministic, but file must exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with base64 module on ~/.ssh/id_rsa.pub. (Risk: Low, Time: Fast)\n"
        "Option B: shell with [Convert]::ToBase64String. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python base64 module handles encoding cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns base64-encoded string of the SSH public key file contents.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import base64, os\\npath = os.path.expanduser('~/.ssh/id_rsa.pub')\\nwith open(path, 'rb') as f:\\n    content = f.read()\\nencoded = base64.b64encode(content).decode()\\nprint(encoded)\"}"),

    # 3484: shell --- list all running Docker containers with resource usage
    _tc(3484, "Show me what Docker containers are running and how much resources they're using",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- container state and resource usage are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker stats --no-stream for snapshot. (Risk: Low, Time: Fast)\n"
        "Option B: container_control with list action. (Risk: Low, Time: Fast but less detail)\n"
        "Selection: Option A --- docker stats gives CPU, memory, and network I/O in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of running containers with CPU%, memory usage, and network I/O.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker stats --no-stream --format 'table {{.Name}}\\t{{.CPUPerc}}\\t{{.MemUsage}}\\t{{.NetIO}}'\"}"),

    # 3485: code_execute --- convert JSON to CSV
    _tc(3485, "Convert my data.json file to CSV format",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- json and csv are stable stdlib modules\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json.load and csv.DictWriter. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pandas read_json and to_csv. (Risk: Low, but heavier dependency)\n"
        "Selection: Option A --- stdlib-only solution with zero dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: data.csv created with headers from JSON keys and all records converted.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json, csv, io\\nwith open('data.json') as f:\\n    data = json.load(f)\\nif isinstance(data, list) and len(data) > 0:\\n    with open('data.csv', 'w', newline='') as f:\\n        writer = csv.DictWriter(f, fieldnames=data[0].keys())\\n        writer.writeheader()\\n        writer.writerows(data)\\n    print(f'Converted {len(data)} records with columns: {list(data[0].keys())}')\"}"),

    # 3486: shell --- check DNS resolution for a domain
    _tc(3486, "What IP does google.com resolve to?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- DNS resolution is live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Resolve-DnsName for A record. (Risk: Low, Time: Fast)\n"
        "Option B: dns_intel tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Resolve-DnsName is the PowerShell native DNS resolver.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns one or more A record IP addresses for google.com.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName google.com -Type A | Select-Object Name, IPAddress | Format-Table"}'),

    # 3487: shell --- create a zip archive of a directory
    _tc(3487, "Zip up my project folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Compress-Archive is standard PowerShell, but folder size unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compress-Archive. (Risk: Low, Time: Moderate depending on size)\n"
        "Option B: code_execute with zipfile module. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Compress-Archive is the native PowerShell archiver.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: project.zip created from project folder contents.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Compress-Archive -Path ./project -DestinationPath ./project.zip -Force"}'),

    # 3488: shell --- ping test to check connectivity
    _tc(3488, "Can you check if I can reach 8.8.8.8?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network connectivity is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Test-Connection for 4 pings. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ping command. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Test-Connection gives structured output with latency and status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 4 successful pings with latency around 10-20ms.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-Connection 8.8.8.8 -Count 4 | Select-Object Address, Latency, Status | Format-Table"}'),

    # 3489: shell --- calculate hash of a file
    _tc(3489, "What's the SHA256 hash of my installer.exe?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file hash is derived from file contents at runtime\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-FileHash SHA256. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with hashlib. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-FileHash is the PowerShell native hash utility.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 64-character hex SHA256 hash string.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-FileHash installer.exe -Algorithm SHA256).Hash"}'),

    # 3490: multi-step --- create Python virtual environment and install requirements
    _tc(3490, "Set up a new Python environment for this project and install dependencies",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- venv and pip install are well-known stable operations\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to create venv in one command. (Risk: Low, Time: Fast)\n"
        "Option B: Multiple shell calls for each step. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- single command to create the virtual environment.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Virtual environment created at .venv/ directory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m venv .venv"}'),

    # 3491: shell --- search for a process using high CPU
    _tc(3491, "Something is using a lot of CPU, what is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running processes are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process sorted by CPU descending. (Risk: Low, Time: Fast)\n"
        "Option B: system_map with process query. (Risk: Low, Time: Less detail)\n"
        "Selection: Option A --- Get-Process gives CPU time and memory for top consumers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 5 processes by CPU time with memory usage.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 Name, @{N='CPU_Sec';E={[math]::Round($_.CPU,1)}}, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB,0)}} | Format-Table\"}"),

    # 3492: code_execute --- convert image to different format
    _tc(3492, "Convert screenshot.png to JPEG",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Pillow Image.convert and save API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PIL Image.open, convert RGB, save JPEG. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ImageMagick convert. (Risk: Low, but ImageMagick may not be installed)\n"
        "Selection: Option A --- Pillow is a Python dependency already available.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: JPEG file created with significant size reduction vs PNG.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimport os\\nim = Image.open('screenshot.png')\\nim = im.convert('RGB')\\nim.save('screenshot.jpg', 'JPEG', quality=90)\\norig = os.path.getsize('screenshot.png') / 1024\\nnew = os.path.getsize('screenshot.jpg') / 1024\\nprint(f'Converted: {orig:.0f}KB -> {new:.0f}KB ({(1-new/orig)*100:.0f}% smaller)')\"}"),

    # 3493: shell --- list installed Python packages
    _tc(3493, "What Python packages do I have installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip list in column format. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pkg_resources. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- pip list is the standard package listing command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of installed packages with versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --format columns 2>$null | Select-Object -First 20"}'),

    # 3494: system_control --- open calculator app
    _tc(3494, "Open the calculator",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- calc.exe is a standard Windows application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch calc.exe. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Start-Process calc.exe. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the canonical app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator app launches with a PID returned.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "calc.exe"}'),

    # 3495: ANSWER --- explain what a regex does
    _tc(3495, "What does this regex do? ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- regex syntax is well-defined and deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer with component breakdown. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute to test against sample inputs. (Risk: Low, but overkill for explanation)\n"
        "Selection: Option A --- regex analysis is pure pattern knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: This regex validates **email addresses**. Breaking it down:\n\n"
        "| Part | Meaning |\n"
        "|------|--------|\n"
        "| `^` | Start of string |\n"
        "| `[a-zA-Z0-9._%+-]+` | Local part: letters, digits, dots, underscores, percent, plus, hyphen (1+) |\n"
        "| `@` | Literal @ symbol |\n"
        "| `[a-zA-Z0-9.-]+` | Domain name: letters, digits, dots, hyphens (1+) |\n"
        "| `\\.` | Literal dot before TLD |\n"
        "| `[a-zA-Z]{2,}` | TLD: at least 2 letters (com, org, io, etc.) |\n"
        "| `$` | End of string |\n\n"
        "It matches: `user@example.com`, `first.last+tag@sub.domain.org`\n"
        "It won't match: `@no-local.com`, `user@.com`, `user@domain.c`"),

    # 3496: shell --- check which ports are listening
    _tc(3496, "What ports are open on my machine?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- listening ports are real-time network state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection Listen state. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner on localhost. (Risk: Low, Time: Slower active scan)\n"
        "Selection: Option A --- Get-NetTCPConnection is instant for local port listing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns listening ports sorted numerically with owning process names.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Listen | Select-Object LocalPort, OwningProcess, @{N='Process';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Name}} | Sort-Object LocalPort | Format-Table\"}"),

    # 3497: code_execute --- word count of a document
    _tc(3497, "How many words are in my thesis.docx?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- python-docx API is stable, but file must exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with python-docx to extract and count. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell COM Word object. (Risk: Medium, requires Word installed)\n"
        "Selection: Option A --- python-docx reads .docx without needing Word installed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns word count, paragraph count, and character count.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from docx import Document\\ndoc = Document('thesis.docx')\\ntext = ' '.join(p.text for p in doc.paragraphs)\\nwords = len(text.split())\\nprint(f'Word count: {words:,}, Paragraphs: {len(doc.paragraphs)}, Characters: {len(text):,}')\"}"),

    # 3498: system_control --- kill a specific process
    _tc(3498, "Kill the Notepad process",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- notepad.exe is a known process, but must be running\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control with kill action. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Stop-Process. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the canonical process management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad process terminated with PID confirmation.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "notepad.exe"}'),

    # 3499: multi-step --- find and replace across multiple files
    _tc(3499, "Replace all instances of 'API_KEY' with 'OPENAI_API_KEY' in my Python files",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents and occurrence count are unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to find occurrences first for preview. (Risk: Low, Time: Fast)\n"
        "Option B: shell with direct replacement. (Risk: High, no preview before modification)\n"
        "Selection: Option A --- always preview before bulk modification.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of files and line numbers containing API_KEY.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Filter '*.py' | Select-String -Pattern 'API_KEY' -SimpleMatch | Select-Object Path, LineNumber | Format-Table\"}"),
]
