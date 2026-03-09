"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 27).

Nums 3520-3539 (20 examples).
Focus: development workflows, data analysis, security tools, system automation.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3520: check git log with stats
    _tc(3520, "Show me what changed in the last 5 commits",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git history is project-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git log --oneline --stat -5. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with subprocess git log. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- direct git command is the most natural approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 commit summaries with file change stats.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git log --oneline --stat -5\"}"),

    # 3521: generate a strong password
    _tc(3521, "Generate a strong 24-character password",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- secrets module usage is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with secrets.choice for cryptographic randomness. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell random generation. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- Python secrets module is cryptographically secure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a 24-character string with mixed case, digits, and special characters.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nalphabet = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(alphabet) for _ in range(24))\\npassword\"}"),

    # 3522: check disk SMART status
    _tc(3522, "Check the health of my hard drives",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk health is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PhysicalDisk for health status. (Risk: Low, Time: Fast)\n"
        "Option B: system_map storage query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-PhysicalDisk includes SMART health status directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns drive names, types (SSD/HDD), health status, and sizes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, @{N='SizeGB';E={[math]::Round($_.Size/1GB,0)}} | Format-Table\"}"),

    # 3523: find duplicate files
    _tc(3523, "Find duplicate files in my Downloads folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with hashlib to hash and find duplicates. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with Get-FileHash pipeline. (Risk: Low, Time: Slower for many files)\n"
        "Selection: Option A --- Python gives more control over hash comparison logic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of duplicate file groups with sizes.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, hashlib\\nfrom collections import defaultdict\\ndownloads = os.path.expanduser('~/Downloads')\\nhashes = defaultdict(list)\\nfor f in os.listdir(downloads):\\n    path = os.path.join(downloads, f)\\n    if os.path.isfile(path) and os.path.getsize(path) > 1024:\\n        with open(path, 'rb') as fh:\\n            h = hashlib.md5(fh.read(65536)).hexdigest()\\n        hashes[(h, os.path.getsize(path))].append(f)\\ndupes = {k: v for k, v in hashes.items() if len(v) > 1}\\nresult = []\\nfor (h, size), files in dupes.items():\\n    result.append(f'{size//1024}KB: {files}')\\nresult if result else 'No duplicates found'\"}"),

    # 3524: set a reminder / scheduled task
    _tc(3524, "Remind me to check the server logs at 5 PM",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- scheduled task creation is standard PowerShell\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Register-ScheduledTask for a one-time reminder. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with schtasks CLI. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- PowerShell cmdlet provides clean task registration.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates a scheduled task that triggers a message at 5 PM.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$action = New-ScheduledTaskAction -Execute 'msg' -Argument '* \\\"Reminder: Check the server logs\\\"\\'\\n$trigger = New-ScheduledTaskTrigger -Once -At '5:00 PM'\\nRegister-ScheduledTask -TaskName 'TitanReminder_ServerLogs' -Action $action -Trigger $trigger -Description 'Sovereign Titan reminder'\"}"),

    # 3525: look up HTTP status code
    _tc(3525, "What does HTTP status code 418 mean?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- HTTP 418 is a well-known RFC joke, stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct ANSWER from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for HTTP 418. (Risk: Low but unnecessary)\n"
        "Selection: Option A --- this is stable, well-documented RFC knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **HTTP 418 --- I'm a Teapot**\n\nThis is a joke status code defined in [RFC 2324](https://tools.ietf.org/html/rfc2324) (Hyper Text Coffee Pot Control Protocol). It was an April Fools' joke from 1998.\n\nThe server refuses to brew coffee because it's a teapot. While not a real production status code, many frameworks include it as an Easter egg. Google even returned 418 for `google.com/teapot`."),

    # 3526: convert between number systems
    _tc(3526, "Convert 255 to binary, hex, and octal",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- number base conversion is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Python bin/hex/oct builtins. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator. (Risk: Low but doesn't do base conversion)\n"
        "Selection: Option A --- Python builtins handle all three conversions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 0b11111111, 0xff, 0o377.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"n = 255\\nf'Decimal: {n}\\\\nBinary:  {bin(n)}\\\\nHex:     {hex(n)}\\\\nOctal:   {oct(n)}'\"}"),

    # 3527: analyze git contributors
    _tc(3527, "Who has contributed the most to this repository?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git contributor data is project-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git shortlog -sn --all. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with subprocess git log parsing. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- git shortlog is purpose-built for contributor stats.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns sorted list of contributors with commit counts.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git shortlog -sn --all | head -10\"}"),

    # 3528: merge PDF files
    _tc(3528, "Merge invoice1.pdf and invoice2.pdf into one file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- PyPDF2 merger API is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PyPDF2 PdfMerger. (Risk: Low, Time: Fast)\n"
        "Option B: shell with a PDF CLI tool. (Risk: Medium, tool may not be installed)\n"
        "Selection: Option A --- PyPDF2 is reliable for PDF merging.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates merged_invoices.pdf combining both input files.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PyPDF2 import PdfMerger\\nmerger = PdfMerger()\\nmerger.append('invoice1.pdf')\\nmerger.append('invoice2.pdf')\\nmerger.write('merged_invoices.pdf')\\nmerger.close()\\nimport os\\nf'Created merged_invoices.pdf ({os.path.getsize(\\\"merged_invoices.pdf\\\")//1024} KB)'\"}"),

    # 3529: check website response time
    _tc(3529, "How fast is my website responding?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- response time is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with requests to measure latency over 5 requests. (Risk: Low, Time: Moderate)\n"
        "Option B: web_fetch and time it. (Risk: Low but single sample)\n"
        "Selection: Option A --- multiple requests give avg/min/max for reliable measurement.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns HTTP status, average latency, min and max times.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import requests, time\\nurl = 'http://localhost:8000'\\ntimes = []\\nfor _ in range(5):\\n    start = time.time()\\n    r = requests.get(url)\\n    elapsed = (time.time() - start) * 1000\\n    times.append(elapsed)\\navg = sum(times)/len(times)\\nf'Status: {r.status_code}\\\\nAvg: {avg:.0f}ms\\\\nMin: {min(times):.0f}ms\\\\nMax: {max(times):.0f}ms'\"}"),

    # 3530: multi-step: set up git hooks
    _tc(3530, "Set up a pre-commit hook that runs black and pytest",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- pre-commit config format is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write the .pre-commit-config.yaml then shell to install. (Risk: Low, Time: Fast)\n"
        "Option B: shell to write file and install in one command. (Risk: Medium, quoting issues)\n"
        "Selection: Option A --- file_write gives clean YAML output, then install separately.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates .pre-commit-config.yaml with black and pytest hooks.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".pre-commit-config.yaml\", \"content\": \"repos:\\n  - repo: https://github.com/psf/black\\n    rev: 24.3.0\\n    hooks:\\n      - id: black\\n  - repo: local\\n    hooks:\\n      - id: pytest\\n        name: pytest\\n        entry: pytest tests/ -x -q\\n        language: system\\n        pass_filenames: false\\n        always_run: true\\n\"}"),

    # 3531: check SSL certificate details
    _tc(3531, "Show me the SSL certificate details for python.org",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- SSL cert details change frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with ssl + socket for cert inspection. (Risk: Low, Time: Fast)\n"
        "Option B: encrypted_traffic analyze action. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- gives full programmatic access to cert fields.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns subject, issuer, expiry, and SANs for python.org.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import ssl, socket\\nfrom datetime import datetime\\nctx = ssl.create_default_context()\\nwith ctx.wrap_socket(socket.socket(), server_hostname='python.org') as s:\\n    s.connect(('python.org', 443))\\n    cert = s.getpeercert()\\n    subject = dict(x[0] for x in cert['subject'])\\n    issuer = dict(x[0] for x in cert['issuer'])\\n    expires = cert['notAfter']\\n    sans = [x[1] for x in cert.get('subjectAltName', [])]\\n    f'Subject: {subject[\\\"commonName\\\"]}\\\\nIssuer: {issuer[\\\"organizationName\\\"]}\\\\nExpires: {expires}\\\\nSANs: {sans}'\"}"),

    # 3532: calculate file checksum
    _tc(3532, "Verify the checksum of my downloaded ISO file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file hash is runtime data specific to the file\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-FileHash SHA256. (Risk: Low, Time: Moderate for large file)\n"
        "Option B: code_execute with hashlib. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- PowerShell Get-FileHash is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns SHA256 hash string for the ISO file.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-FileHash ubuntu-24.04-desktop-amd64.iso -Algorithm SHA256).Hash\"}"),

    # 3533: run a specific pytest test
    _tc(3533, "Run just the test_login function from the auth tests",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- test results are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pytest specific test selector. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with subprocess pytest. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- pytest :: selector syntax is the standard way.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PASSED or FAILED for test_login with execution time.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/test_auth.py::test_login -v\"}"),

    # 3534: open Discord
    _tc(3534, "Open Discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a known application, launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord launches and returns a PID.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Discord\"}"),

    # 3535: search the web for a technical answer
    _tc(3535, "What's the latest stable version of Node.js?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- software versions change frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for latest Node.js LTS. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch nodejs.org directly. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- web_search gives concise version info.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current LTS version number and release date.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"latest stable Node.js LTS version 2025\"}"),

    # 3536: encode/decode URL
    _tc(3536, "URL encode this string: Hello World! How are you?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- URL encoding rules are deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib.parse.quote. (Risk: Zero, Time: Fast)\n"
        "Option B: Direct ANSWER from parametric knowledge. (Risk: Low, might misquote)\n"
        "Selection: Option A --- let Python handle the exact encoding.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Hello%20World%21%20How%20are%20you%3F.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from urllib.parse import quote\\nresult = quote('Hello World! How are you?')\\nresult\"}"),

    # 3537: check if a website is down
    _tc(3537, "Is github.com down?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- website availability is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch github.com and check response. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for GitHub status. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- direct fetch is the most reliable check.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns page title confirming GitHub is up, or error if down.\n\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://github.com\", \"extract_text\": true}"),

    # 3538: show environment variables
    _tc(3538, "Show me the PATH environment variable",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- environment variables are system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to split and display PATH entries. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.environ. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- PowerShell split gives clean per-line output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of directories in PATH, one per line.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:PATH -split ';' | Where-Object {$_} | ForEach-Object { $_ }\"}"),

    # 3539: multi-step: create a database backup and verify it
    _tc(3539, "Back up my PostgreSQL database",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pg_dump syntax is well-known, but DB state varies\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pg_dump to create compressed backup. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with subprocess pg_dump. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- direct shell command with timestamp in filename.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates timestamped .dump file and reports the filename.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'; pg_dump -U postgres -d myapp -F c -f \\\"backup_${timestamp}.dump\\\"; echo \\\"Backup: backup_${timestamp}.dump\\\"\"}"),
]
