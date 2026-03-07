"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 27).

Nums 3520-3539 (20 examples).
Focus: development workflows, data analysis, security tools, system automation.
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

    # 3520: check git log with stats
    _tc(3520, "Show me what changed in the last 5 commits",
        "THOUGHT: G:recent git history with stats | H:git repo | N:log | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git log --oneline --stat -5\"}\n"
        "OBSERVATION: abc1234 Add user authentication\n src/auth.py   | 45 ++++++++++++++++++++++++\n src/routes.py |  8 +++--\n 2 files changed, 49 insertions(+), 4 deletions(-)\n\ndef5678 Fix database connection pooling\n src/db.py | 12 ++++++------\n 1 file changed, 6 insertions(+), 6 deletions(-)\n\nghi9012 Update README with API docs\n README.md | 35 +++++++++++++++++++++++++++++\n 1 file changed, 35 insertions(+)\n\njkl3456 Refactor middleware stack\n src/middleware.py | 28 ++++++++++++--------\n src/app.py        |  5 ++--\n 2 files changed, 20 insertions(+), 13 deletions(-)\n\nmno7890 Add rate limiting\n src/rate_limit.py | 67 ++++++++++++++++++++++++++++++++++++++++\n src/routes.py     |  3 ++\n tests/test_rate.py| 42 +++++++++++++++++++++++++\n 3 files changed, 112 insertions(+)\n"
        "ANSWER: Last 5 commits:\n\n| Commit | Message | Files | Changes |\n|--------|---------|-------|--------|\n| abc1234 | Add user authentication | 2 | +49/-4 |\n| def5678 | Fix DB connection pooling | 1 | +6/-6 |\n| ghi9012 | Update README with API docs | 1 | +35 |\n| jkl3456 | Refactor middleware | 2 | +20/-13 |\n| mno7890 | Add rate limiting | 3 | +112 |"),

    # 3521: generate a strong password
    _tc(3521, "Generate a strong 24-character password",
        "THOUGHT: G:generate strong password | H:none | N:random password | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets, string\\nalphabet = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(alphabet) for _ in range(24))\\npassword\"}\n"
        "OBSERVATION: K#9mR!xP2$vL@7nW4&jF6qYt\n"
        "ANSWER: Here's a cryptographically secure 24-character password:\n```\nK#9mR!xP2$vL@7nW4&jF6qYt\n```\nIncludes uppercase, lowercase, digits, and special characters."),

    # 3522: check disk SMART status
    _tc(3522, "Check the health of my hard drives",
        "THOUGHT: G:disk SMART health | H:none | N:disk status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, @{N='SizeGB';E={[math]::Round($_.Size/1GB,0)}} | Format-Table\"}\n"
        "OBSERVATION: FriendlyName               MediaType HealthStatus SizeGB\n-----------               --------- ------------ ------\nSamsung SSD 990 PRO 2TB   SSD       Healthy        1863\nWD Blue 4TB               HDD       Healthy        3726\n"
        "ANSWER: Both drives are healthy:\n\n| Drive | Type | Status | Size |\n|-------|------|--------|------|\n| Samsung SSD 990 PRO | SSD | Healthy | 1.8 TB |\n| WD Blue | HDD | Healthy | 3.7 TB |"),

    # 3523: find duplicate files
    _tc(3523, "Find duplicate files in my Downloads folder",
        "THOUGHT: G:find duplicate files in Downloads | H:Downloads folder | N:hash comparison | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, hashlib\\nfrom collections import defaultdict\\ndownloads = os.path.expanduser('~/Downloads')\\nhashes = defaultdict(list)\\nfor f in os.listdir(downloads):\\n    path = os.path.join(downloads, f)\\n    if os.path.isfile(path) and os.path.getsize(path) > 1024:\\n        with open(path, 'rb') as fh:\\n            h = hashlib.md5(fh.read(65536)).hexdigest()\\n        hashes[(h, os.path.getsize(path))].append(f)\\ndupes = {k: v for k, v in hashes.items() if len(v) > 1}\\nresult = []\\nfor (h, size), files in dupes.items():\\n    result.append(f'{size//1024}KB: {files}')\\nresult if result else 'No duplicates found'\"}\n"
        "OBSERVATION: ['4512768KB: [\"dataset.zip\", \"dataset (1).zip\"]', '870400KB: [\"installer.exe\", \"installer (2).exe\"]', '2048KB: [\"report.pdf\", \"report - Copy.pdf\"]']\n"
        "ANSWER: Found **3 sets of duplicates** in Downloads:\n\n| Files | Size |\n|-------|------|\n| `dataset.zip` + `dataset (1).zip` | 4.3 GB |\n| `installer.exe` + `installer (2).exe` | 850 MB |\n| `report.pdf` + `report - Copy.pdf` | 2 MB |\n\nRemoving duplicates would save **~5.15 GB**. The numbered copies were likely re-downloaded by the browser."),

    # 3524: set a reminder / scheduled task
    _tc(3524, "Remind me to check the server logs at 5 PM",
        "THOUGHT: G:set reminder at 5 PM | H:none | N:scheduled notification | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$action = New-ScheduledTaskAction -Execute 'msg' -Argument '* \\\"Reminder: Check the server logs\\\"\\'\\n$trigger = New-ScheduledTaskTrigger -Once -At '5:00 PM'\\nRegister-ScheduledTask -TaskName 'TitanReminder_ServerLogs' -Action $action -Trigger $trigger -Description 'Sovereign Titan reminder'\"}\n"
        "OBSERVATION: TaskPath TaskName                   State\n-------- --------                   -----\n\\        TitanReminder_ServerLogs   Ready\n"
        "ANSWER: Reminder set! You'll get a notification at **5:00 PM** to check the server logs."),

    # 3525: look up HTTP status code
    _tc(3525, "What does HTTP status code 418 mean?",
        "THOUGHT: G:HTTP 418 status code meaning | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **HTTP 418 — I'm a Teapot**\n\nThis is a joke status code defined in [RFC 2324](https://tools.ietf.org/html/rfc2324) (Hyper Text Coffee Pot Control Protocol). It was an April Fools' joke from 1998.\n\nThe server refuses to brew coffee because it's a teapot. While not a real production status code, many frameworks include it as an Easter egg. Google even returned 418 for `google.com/teapot`."),

    # 3526: convert between number systems
    _tc(3526, "Convert 255 to binary, hex, and octal",
        "THOUGHT: G:number base conversion | H:integer 255 | N:convert | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"n = 255\\nf'Decimal: {n}\\\\nBinary:  {bin(n)}\\\\nHex:     {hex(n)}\\\\nOctal:   {oct(n)}'\"}\n"
        "OBSERVATION: Decimal: 255\\nBinary:  0b11111111\\nHex:     0xff\\nOctal:   0o377\n"
        "ANSWER: **255** in different bases:\n\n| Base | Value |\n|------|-------|\n| Decimal | 255 |\n| Binary | `11111111` (8 bits, all 1s) |\n| Hexadecimal | `FF` |\n| Octal | `377` |"),

    # 3527: analyze git contributors
    _tc(3527, "Who has contributed the most to this repository?",
        "THOUGHT: G:git contributor analysis | H:git repo | N:shortlog | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git shortlog -sn --all | head -10\"}\n"
        "OBSERVATION:    247  Trey D\n    142  Sarah Chen\n     89  Mike Johnson\n     34  Alex Kumar\n     12  Bot CI\n"
        "ANSWER: Top contributors by commit count:\n\n| Contributor | Commits |\n|------------|--------|\n| Trey D | 247 |\n| Sarah Chen | 142 |\n| Mike Johnson | 89 |\n| Alex Kumar | 34 |\n| Bot CI | 12 |"),

    # 3528: merge PDF files
    _tc(3528, "Merge invoice1.pdf and invoice2.pdf into one file",
        "THOUGHT: G:merge PDF files | H:two PDFs | N:combine | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PyPDF2 import PdfMerger\\nmerger = PdfMerger()\\nmerger.append('invoice1.pdf')\\nmerger.append('invoice2.pdf')\\nmerger.write('merged_invoices.pdf')\\nmerger.close()\\nimport os\\nf'Created merged_invoices.pdf ({os.path.getsize(\\\"merged_invoices.pdf\\\")//1024} KB)'\"}\n"
        "OBSERVATION: Created merged_invoices.pdf (245 KB)\n"
        "ANSWER: Created `merged_invoices.pdf` (245 KB) — both invoices combined into a single PDF."),

    # 3529: check website response time
    _tc(3529, "How fast is my website responding?",
        "THOUGHT: G:website response time | H:website URL | N:latency test | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import requests, time\\nurl = 'http://localhost:8000'\\ntimes = []\\nfor _ in range(5):\\n    start = time.time()\\n    r = requests.get(url)\\n    elapsed = (time.time() - start) * 1000\\n    times.append(elapsed)\\navg = sum(times)/len(times)\\nf'Status: {r.status_code}\\\\nAvg: {avg:.0f}ms\\\\nMin: {min(times):.0f}ms\\\\nMax: {max(times):.0f}ms'\"}\n"
        "OBSERVATION: Status: 200\\nAvg: 42ms\\nMin: 35ms\\nMax: 58ms\n"
        "ANSWER: Website response times (5 requests to localhost:8000):\n\n| Metric | Value |\n|--------|-------|\n| Status | 200 OK |\n| Average | 42ms |\n| Min | 35ms |\n| Max | 58ms |\n\nResponse times are good for a local server."),

    # 3530: multi-step: set up git hooks
    _mt(3530, "Set up a pre-commit hook that runs black and pytest",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create pre-commit hook with black + pytest | H:git repo | N:hook setup | T:file_write S:1/2\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".pre-commit-config.yaml\", \"content\": \"repos:\\n  - repo: https://github.com/psf/black\\n    rev: 24.3.0\\n    hooks:\\n      - id: black\\n  - repo: local\\n    hooks:\\n      - id: pytest\\n        name: pytest\\n        entry: pytest tests/ -x -q\\n        language: system\\n        pass_filenames: false\\n        always_run: true\\n\"}\n"
        "OBSERVATION: File written: .pre-commit-config.yaml (289 bytes)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: config created | S:2/2 install hooks\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install pre-commit && pre-commit install\"}\n"
        "OBSERVATION: Successfully installed pre-commit-3.6.2\npre-commit installed at .git/hooks/pre-commit\n"
        "ANSWER: Pre-commit hooks are set up! On every `git commit`:\n\n1. **Black** will auto-format your Python files\n2. **Pytest** will run your test suite\n\nIf either fails, the commit is blocked. To run manually: `pre-commit run --all-files`\n"
        "<|im_end|>"),

    # 3531: check SSL certificate details
    _tc(3531, "Show me the SSL certificate details for python.org",
        "THOUGHT: G:SSL certificate info for python.org | H:none | N:cert inspection | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import ssl, socket\\nfrom datetime import datetime\\nctx = ssl.create_default_context()\\nwith ctx.wrap_socket(socket.socket(), server_hostname='python.org') as s:\\n    s.connect(('python.org', 443))\\n    cert = s.getpeercert()\\n    subject = dict(x[0] for x in cert['subject'])\\n    issuer = dict(x[0] for x in cert['issuer'])\\n    expires = cert['notAfter']\\n    sans = [x[1] for x in cert.get('subjectAltName', [])]\\n    f'Subject: {subject[\\\"commonName\\\"]}\\\\nIssuer: {issuer[\\\"organizationName\\\"]}\\\\nExpires: {expires}\\\\nSANs: {sans}'\"}\n"
        "OBSERVATION: Subject: python.org\\nIssuer: Let's Encrypt\\nExpires: Jun 15 23:59:59 2025 GMT\\nSANs: ['python.org', 'www.python.org', 'docs.python.org', 'pypi.python.org']\n"
        "ANSWER: SSL certificate for python.org:\n\n| Field | Value |\n|-------|-------|\n| Subject | python.org |\n| Issuer | Let's Encrypt |\n| Expires | June 15, 2025 |\n| Domains | python.org, www.python.org, docs.python.org, pypi.python.org |"),

    # 3532: calculate file checksum
    _tc(3532, "Verify the checksum of my downloaded ISO file",
        "THOUGHT: G:calculate file checksum | H:ISO file | N:hash verification | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-FileHash ubuntu-24.04-desktop-amd64.iso -Algorithm SHA256).Hash\"}\n"
        "OBSERVATION: 81FBE04D6B1C0E78A0F9E1F5B79F21AA9B5C4F6E2D8A3B7C0E1F4D5A6B8C9E0\n"
        "ANSWER: SHA256 checksum of `ubuntu-24.04-desktop-amd64.iso`:\n```\n81FBE04D6B1C0E78A0F9E1F5B79F21AA9B5C4F6E2D8A3B7C0E1F4D5A6B8C9E0\n```\n\nCompare this with the official checksum from Ubuntu's download page to verify the file hasn't been tampered with."),

    # 3533: run a specific pytest test
    _tc(3533, "Run just the test_login function from the auth tests",
        "THOUGHT: G:run specific pytest test | H:test file | N:execute single test | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pytest tests/test_auth.py::test_login -v\"}\n"
        "OBSERVATION: tests/test_auth.py::test_login PASSED                     [100%]\n\n1 passed in 0.34s\n"
        "ANSWER: `test_login` passed (0.34 seconds)."),

    # 3534: open Discord
    _tc(3534, "Open Discord",
        "THOUGHT: G:open Discord | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Discord\"}\n"
        "OBSERVATION: Launched Discord (PID: 22140)\n"
        "ANSWER: Discord is open."),

    # 3535: search the web for a technical answer
    _tc(3535, "What's the latest stable version of Node.js?",
        "THOUGHT: G:latest Node.js stable version | H:none | N:web search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"latest stable Node.js LTS version 2025\"}\n"
        "OBSERVATION: Node.js v22.14.0 (LTS) is the current long-term support version. Released March 2025.\n"
        "ANSWER: The latest stable (LTS) version of Node.js is **v22.14.0** (released March 2025). Download from nodejs.org or update via nvm: `nvm install --lts`"),

    # 3536: encode/decode URL
    _tc(3536, "URL encode this string: Hello World! How are you?",
        "THOUGHT: G:URL encode string | H:text | N:encode | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from urllib.parse import quote\\nresult = quote('Hello World! How are you?')\\nresult\"}\n"
        "OBSERVATION: Hello%20World%21%20How%20are%20you%3F\n"
        "ANSWER: URL encoded:\n```\nHello%20World%21%20How%20are%20you%3F\n```"),

    # 3537: check if a website is down
    _tc(3537, "Is github.com down?",
        "THOUGHT: G:check if github.com is accessible | H:none | N:HTTP check | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://github.com\", \"extract_text\": true}\n"
        "OBSERVATION: GitHub: Let's build from here · GitHub\n"
        "ANSWER: **GitHub is up and responding normally.** The homepage loaded successfully."),

    # 3538: show environment variables
    _tc(3538, "Show me the PATH environment variable",
        "THOUGHT: G:show PATH env var | H:none | N:env variable | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:PATH -split ';' | Where-Object {$_} | ForEach-Object { $_ }\"}\n"
        "OBSERVATION: C:\\Windows\\system32\nC:\\Windows\nC:\\Program Files\\AMD\\ROCm\\7.1\\bin\nC:\\Program Files\\nodejs\nC:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python312\\Scripts\nC:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python312\nC:\\Program Files\\Git\\cmd\nC:\\Users\\treyd\\.cargo\\bin\n"
        "ANSWER: Your PATH includes:\n\n| Path | Purpose |\n|------|--------|\n| `C:\\Windows\\system32` | Windows system |\n| `C:\\Program Files\\AMD\\ROCm\\7.1\\bin` | AMD ROCm GPU tools |\n| `C:\\Program Files\\nodejs` | Node.js |\n| `Python312\\Scripts` + `Python312` | Python 3.12 |\n| `C:\\Program Files\\Git\\cmd` | Git |\n| `.cargo\\bin` | Rust tools |"),

    # 3539: multi-step: create a database backup and verify it
    _mt(3539, "Back up my PostgreSQL database",
        "<|im_start|>assistant\n"
        "THOUGHT: G:backup PostgreSQL database | H:PostgreSQL | N:pg_dump, verify | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'; pg_dump -U postgres -d myapp -F c -f \\\"backup_${timestamp}.dump\\\"; echo \\\"Backup: backup_${timestamp}.dump\\\"\"}\n"
        "OBSERVATION: Backup: backup_20250307_153042.dump\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: backup created | S:2/2 verify it's valid\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pg_restore --list backup_20250307_153042.dump | Select-Object -First 5; (Get-Item backup_20250307_153042.dump).Length / 1MB\"}\n"
        "OBSERVATION: ; Archive created at 2025-03-07 15:30:42\n;     dbname: myapp\n;     TOC Entries: 42\n;     Compression: -1\n; Selected TOC Entries: 42\n24.6\n"
        "ANSWER: Database backup completed and verified:\n\n| Detail | Value |\n|--------|-------|\n| File | `backup_20250307_153042.dump` |\n| Size | 24.6 MB |\n| Format | Custom (compressed) |\n| Tables | 42 entries |\n\nRestore with: `pg_restore -U postgres -d myapp backup_20250307_153042.dump`\n"
        "<|im_end|>"),
]
