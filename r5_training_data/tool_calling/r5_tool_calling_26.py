"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 26).

Nums 3500-3519 (20 examples).
Focus: text processing, system diagnostics, web interactions, file management.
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

    # 3500: count lines of code in project
    _tc(3500, "How many lines of code are in my Python project?",
        "THOUGHT: G:count lines of Python code | H:project directory | N:line count | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Filter '*.py' -Exclude '__pycache__' | Where-Object {$_.FullName -notmatch 'venv|node_modules|\\\\.git'} | ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } | Measure-Object -Sum | Select-Object Sum, Count\"}\n"
        "OBSERVATION: Sum   Count\n---   -----\n14523    87\n"
        "ANSWER: Your Python project has **14,523 lines of code** across **87 files** (excluding venv, node_modules, and __pycache__)."),

    # 3501: get current time in multiple timezones
    _tc(3501, "What time is it in Tokyo, London, and New York?",
        "THOUGHT: G:time in multiple timezones | H:none | N:timezone conversion | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from datetime import datetime\\nimport zoneinfo\\nzones = {'Tokyo': 'Asia/Tokyo', 'London': 'Europe/London', 'New York': 'America/New_York'}\\nresults = []\\nfor city, tz in zones.items():\\n    t = datetime.now(zoneinfo.ZoneInfo(tz))\\n    results.append(f'{city}: {t.strftime(\\\"%I:%M %p %Z\\\")}')\\n'\\\\n'.join(results)\"}\n"
        "OBSERVATION: Tokyo: 10:32 AM JST\\nLondon: 01:32 AM GMT\\nNew York: 08:32 PM EST\n"
        "ANSWER: Current times:\n- **Tokyo**: 10:32 AM JST\n- **London**: 1:32 AM GMT\n- **New York**: 8:32 PM EST"),

    # 3502: rename files in batch
    _tc(3502, "Rename all the JPG files in my photos folder to include today's date",
        "THOUGHT: G:batch rename JPGs with date | H:photos folder | N:rename | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$date = Get-Date -Format 'yyyy-MM-dd'; Get-ChildItem ~/Photos -Filter '*.jpg' | ForEach-Object { $newName = \\\"${date}_$($_.Name)\\\"; Rename-Item $_.FullName -NewName $newName }; (Get-ChildItem ~/Photos -Filter '*.jpg' | Measure-Object).Count\"}\n"
        "OBSERVATION: 24\n"
        "ANSWER: Renamed **24 JPG files** in your Photos folder. Each file now has today's date prefixed (e.g., `2025-03-07_photo.jpg`)."),

    # 3503: check SSL certificate of a website
    _tc(3503, "Is the SSL certificate for github.com valid?",
        "THOUGHT: G:check SSL cert validity for github.com | H:none | N:SSL check | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import ssl, socket\\nfrom datetime import datetime\\nctx = ssl.create_default_context()\\nwith ctx.wrap_socket(socket.socket(), server_hostname='github.com') as s:\\n    s.connect(('github.com', 443))\\n    cert = s.getpeercert()\\n    issuer = dict(x[0] for x in cert['issuer'])\\n    expires = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')\\n    days_left = (expires - datetime.utcnow()).days\\n    f\\\"Issuer: {issuer['organizationName']}\\\\nExpires: {cert['notAfter']}\\\\nDays remaining: {days_left}\\\"\"}\n"
        "OBSERVATION: Issuer: DigiCert Inc\\nExpires: Mar 15 23:59:59 2026 GMT\\nDays remaining: 373\n"
        "ANSWER: GitHub's SSL certificate is **valid**:\n- **Issuer**: DigiCert Inc\n- **Expires**: March 15, 2026\n- **Days remaining**: 373"),

    # 3504: generate a cron expression
    _tc(3504, "Set up a cron job to run my backup script every day at 2 AM",
        "THOUGHT: G:cron job for daily 2AM backup | H:backup script | N:cron expression | T:none (ANSWER directly)\n"
        "ANSWER: Add this cron entry (`crontab -e`):\n\n```\n0 2 * * * /path/to/backup.sh >> /var/log/backup.log 2>&1\n```\n\nBreakdown: `0 2 * * *` = minute 0, hour 2, every day, every month, every day of week.\n\nOn Windows, use Task Scheduler instead:\n```powershell\n$action = New-ScheduledTaskAction -Execute 'python' -Argument 'C:\\scripts\\backup.py'\n$trigger = New-ScheduledTaskTrigger -Daily -At 2am\nRegister-ScheduledTask -TaskName 'DailyBackup' -Action $action -Trigger $trigger\n```"),

    # 3505: diff two files
    _tc(3505, "What's different between config.old.json and config.json?",
        "THOUGHT: G:diff two config files | H:two JSON files | N:compare | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compare-Object (Get-Content config.old.json) (Get-Content config.json)\"}\n"
        "OBSERVATION: InputObject                     SideIndicator\n-----------                     -------------\n  \\\"port\\\": 8080,                  =>\n  \\\"debug\\\": true,                 =>\n  \\\"port\\\": 3000,                  <=\n  \\\"debug\\\": false,                <=\n"
        "ANSWER: Differences between `config.old.json` and `config.json`:\n\n| Setting | Old Value | New Value |\n|---------|-----------|----------|\n| port | 3000 | 8080 |\n| debug | false | true |"),

    # 3506: extract text from a PDF
    _tc(3506, "Extract the text from my resume.pdf",
        "THOUGHT: G:extract PDF text | H:resume.pdf | N:PDF parsing | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import PyPDF2\\nwith open('resume.pdf', 'rb') as f:\\n    reader = PyPDF2.PdfReader(f)\\n    text = '\\\\n'.join(page.extract_text() for page in reader.pages)\\n    f'Pages: {len(reader.pages)}\\\\n\\\\n{text[:500]}'\"}\n"
        "OBSERVATION: Pages: 2\\n\\nJohn Smith\\nSenior Software Engineer\\njohn.smith@email.com | (555) 123-4567\\n\\nExperience\\n\\nTech Corp — Senior Engineer (2021-Present)\\n• Led team of 5 engineers building microservices platform\\n• Reduced API latency by 40% through caching optimization\\n• Implemented CI/CD pipeline reducing deploy time from 2h to 15min\\n"
        "ANSWER: Extracted text from `resume.pdf` (2 pages). Here's the beginning:\n\n> **John Smith** — Senior Software Engineer\n> \n> **Tech Corp** — Senior Engineer (2021-Present)\n> - Led team of 5 engineers building microservices platform\n> - Reduced API latency by 40% through caching optimization\n> - Implemented CI/CD pipeline reducing deploy time from 2h to 15min\n\nWant me to read the full content?"),

    # 3507: check battery status (laptop)
    _tc(3507, "What's my battery level?",
        "THOUGHT: G:battery level | H:none | N:battery status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_Battery | Select-Object EstimatedChargeRemaining, BatteryStatus).EstimatedChargeRemaining\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: no output — likely a desktop without battery\n"
        "ANSWER: Your system doesn't have a battery — it appears to be a **desktop PC** (not a laptop). It's running on AC power directly."),

    # 3508: create a simple HTTP server
    _tc(3508, "Start a quick web server to share files from this directory",
        "THOUGHT: G:start HTTP file server | H:current directory | N:HTTP server | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Process python -ArgumentList '-m', 'http.server', '9000' -WindowStyle Hidden\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: server started on port 9000\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -notmatch 'Loopback'} | Select-Object -First 1).IPAddress\"}\n"
        "OBSERVATION: 192.168.1.42\n"
        "ANSWER: HTTP file server is running at:\n- **Local**: http://localhost:9000\n- **Network**: http://192.168.1.42:9000\n\nOther devices on your network can access it via the network URL. Stop it with `Stop-Process -Name python` when done."),

    # 3509: calculate date difference
    _tc(3509, "How many days until Christmas?",
        "THOUGHT: G:days until Christmas | H:none | N:date calculation | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from datetime import datetime\\ntoday = datetime(2025, 3, 7)\\nchristmas = datetime(2025, 12, 25)\\ndays = (christmas - today).days\\ndays\"}\n"
        "OBSERVATION: 293\n"
        "ANSWER: **293 days** until Christmas 2025 (December 25th)."),

    # 3510: multi-step: check disk health and clean temp files
    _mt(3510, "Clean up some disk space on my computer",
        "<|im_start|>assistant\n"
        "THOUGHT: G:free up disk space | H:Windows system | N:find reclaimable space, clean | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$temp = (Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1GB; $wtemp = (Get-ChildItem 'C:\\\\Windows\\\\Temp' -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1GB; $recycle = (New-Object -ComObject Shell.Application).NameSpace(0xa).Items() | Measure-Object | Select-Object -ExpandProperty Count; Write-Output \\\"User Temp: $([math]::Round($temp,2)) GB`nWindows Temp: $([math]::Round($wtemp,2)) GB`nRecycle Bin: $recycle items\\\"\"}\n"
        "OBSERVATION: User Temp: 3.42 GB\nWindows Temp: 1.18 GB\nRecycle Bin: 47 items\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: 4.6GB reclaimable in temp dirs | S:2/3 clean user temp\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Remove-Item $env:TEMP\\\\* -Recurse -Force -ErrorAction SilentlyContinue; $remaining = (Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1MB; Write-Output \\\"Remaining: $([math]::Round($remaining,0)) MB\\\"\"}\n"
        "OBSERVATION: Remaining: 85 MB\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: cleaned ~3.3GB from user temp | S:3/3 summarize\n"
        "ANSWER: Cleaned up disk space:\n\n| Action | Space Freed |\n|--------|-------------|\n| User temp files cleared | ~3.3 GB |\n| Windows temp (requires admin) | 1.18 GB available |\n| Recycle Bin | 47 items (empty manually) |\n\n**Total freed: ~3.3 GB**. To free more:\n- Empty Recycle Bin: right-click → Empty\n- Run Disk Cleanup as admin for Windows temp and update caches\n- Check `Downloads` folder for old files\n"
        "<|im_end|>"),

    # 3511: generate QR code
    _tc(3511, "Generate a QR code for my website https://example.com",
        "THOUGHT: G:generate QR code | H:URL | N:QR code creation | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import qrcode\\nimg = qrcode.make('https://example.com')\\nimg.save('website_qr.png')\\nimport os\\nf'QR code saved: website_qr.png ({os.path.getsize(\\\"website_qr.png\\\")//1024} KB)'\"}\n"
        "OBSERVATION: QR code saved: website_qr.png (2 KB)\n"
        "ANSWER: Created `website_qr.png` — a QR code that links to https://example.com. Scan it with any phone camera to open the link."),

    # 3512: check git blame for a line
    _tc(3512, "Who last modified line 42 of app.py?",
        "THOUGHT: G:git blame line 42 of app.py | H:git repo | N:blame | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git blame -L 42,42 app.py --date=short\"}\n"
        "OBSERVATION: a3f2b8c9 (Sarah Chen 2025-02-15  42)     return jsonify({\"status\": \"ok\"})\n"
        "ANSWER: Line 42 of `app.py` was last modified by **Sarah Chen** on February 15, 2025 (commit `a3f2b8c9`). The line contains: `return jsonify({\"status\": \"ok\"})`."),

    # 3513: convert markdown to HTML
    _tc(3513, "Convert my README.md to HTML",
        "THOUGHT: G:convert Markdown to HTML | H:README.md | N:conversion | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import markdown\\nwith open('README.md', 'r') as f:\\n    md_text = f.read()\\nhtml = markdown.markdown(md_text, extensions=['tables', 'fenced_code'])\\nwith open('README.html', 'w') as f:\\n    f.write(f'<!DOCTYPE html><html><head><meta charset=\\\"utf-8\\\"></head><body>{html}</body></html>')\\nf'Converted {len(md_text)} chars of Markdown to HTML ({len(html)} chars)'\"}\n"
        "OBSERVATION: Converted 2840 chars of Markdown to HTML (4120 chars)\n"
        "ANSWER: Converted `README.md` to `README.html` (2,840 → 4,120 characters). Open `README.html` in your browser to view the formatted output."),

    # 3514: search for a specific error in log files
    _tc(3514, "Find all errors in my application logs from today",
        "THOUGHT: G:search errors in today's logs | H:log files | N:grep | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Path logs/ -Filter '*.log' | Where-Object {$_.LastWriteTime -gt (Get-Date).Date} | ForEach-Object { Select-String -Path $_.FullName -Pattern 'ERROR|CRITICAL' } | Select-Object -First 10 Filename, LineNumber, Line | Format-Table -AutoSize\"}\n"
        "OBSERVATION: Filename    LineNumber Line\n--------    ---------- ----\napp.log            142 2025-03-07 08:15:33 ERROR Database connection pool exhausted\napp.log            891 2025-03-07 11:42:18 ERROR Timeout connecting to Redis\napp.log           1204 2025-03-07 14:05:22 CRITICAL Unhandled exception in worker thread\nworker.log          45 2025-03-07 09:30:11 ERROR Failed to process job #4521\n"
        "ANSWER: Found **4 errors** in today's logs:\n\n| Time | File | Error |\n|------|------|-------|\n| 8:15 AM | app.log | Database connection pool exhausted |\n| 11:42 AM | app.log | Timeout connecting to Redis |\n| 2:05 PM | app.log | **CRITICAL** — Unhandled exception in worker thread |\n| 9:30 AM | worker.log | Failed to process job #4521 |\n\nThe CRITICAL unhandled exception at 2:05 PM needs immediate attention."),

    # 3515: format JSON file
    _tc(3515, "Pretty-print my config.json file",
        "THOUGHT: G:format JSON file | H:config.json | N:pretty print | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nwith open('config.json') as f:\\n    data = json.load(f)\\nwith open('config.json', 'w') as f:\\n    json.dump(data, f, indent=2)\\nf'Formatted config.json ({len(data)} top-level keys)'\"}\n"
        "OBSERVATION: Formatted config.json (8 top-level keys)\n"
        "ANSWER: Formatted `config.json` with 2-space indentation. It has 8 top-level keys."),

    # 3516: monitor a running process
    _tc(3516, "Monitor the memory usage of my Python process",
        "THOUGHT: G:monitor Python process memory | H:running process | N:resource monitoring | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process python | Select-Object Id, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB,0)}}, @{N='CPU_Sec';E={[math]::Round($_.CPU,1)}}, StartTime | Format-Table\"}\n"
        "OBSERVATION: Id  MemMB CPU_Sec StartTime\n--  ----- ------- ---------\n18320  890   2103.7 3/7/2025 8:15:00 AM\n21456   45     12.3 3/7/2025 2:30:00 PM\n"
        "ANSWER: Running Python processes:\n\n| PID | Memory | CPU Time | Started |\n|-----|--------|----------|--------|\n| 18320 | **890 MB** | 2,104 sec | 8:15 AM |\n| 21456 | 45 MB | 12 sec | 2:30 PM |\n\nProcess 18320 is using 890MB of memory with significant CPU time — this is likely your main application. Process 21456 is a lightweight script."),

    # 3517: create a git tag
    _tc(3517, "Tag the current commit as version 2.1.0",
        "THOUGHT: G:create git tag v2.1.0 | H:git repo | N:tag | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git tag -a v2.1.0 -m 'Release version 2.1.0'\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: tag created\n"
        "ANSWER: Tagged the current commit as `v2.1.0`. To push the tag to remote: `git push origin v2.1.0`."),

    # 3518: check network interfaces
    _tc(3518, "Show me my network interfaces and IP addresses",
        "THOUGHT: G:list network interfaces with IPs | H:none | N:network info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -notmatch 'Loopback'} | Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table\"}\n"
        "OBSERVATION: InterfaceAlias        IPAddress        PrefixLength\n--------------        ---------        ------------\nWi-Fi                 192.168.1.42              24\nEthernet              10.0.0.5                  24\nvEthernet (WSL)       172.24.0.1                20\n"
        "ANSWER: Your network interfaces:\n\n| Interface | IP Address | Subnet |\n|-----------|-----------|--------|\n| Wi-Fi | 192.168.1.42 | /24 |\n| Ethernet | 10.0.0.5 | /24 |\n| WSL Virtual | 172.24.0.1 | /20 |"),

    # 3519: multi-step: analyze and visualize CSV data
    _mt(3519, "Analyze the sales data in sales.csv and create a summary chart",
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze sales CSV + create chart | H:sales.csv | N:read data, analyze, plot | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\ndf = pd.read_csv('sales.csv')\\nprint(f'Rows: {len(df)}, Columns: {list(df.columns)}')\\nprint(f'\\\\nDate range: {df[\\\"date\\\"].min()} to {df[\\\"date\\\"].max()}')\\nprint(f'Total revenue: ${df[\\\"revenue\\\"].sum():,.2f}')\\nprint(f'\\\\nRevenue by category:')\\nprint(df.groupby('category')['revenue'].sum().sort_values(ascending=False))\"}\n"
        "OBSERVATION: Rows: 1200, Columns: ['date', 'product', 'category', 'units', 'revenue']\n\nDate range: 2024-01-01 to 2024-12-31\nTotal revenue: $2,847,320.00\n\nRevenue by category:\ncategory\nElectronics    1245000.0\nClothing        890320.0\nHome            412000.0\nBooks           300000.0\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: have summary — now create chart | S:2/2\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\nimport matplotlib.pyplot as plt\\ndf = pd.read_csv('sales.csv')\\ndf['date'] = pd.to_datetime(df['date'])\\nmonthly = df.groupby(df['date'].dt.to_period('M'))['revenue'].sum()\\nfig, ax = plt.subplots(figsize=(12, 6))\\nmonthly.plot(kind='bar', ax=ax, color='#3A7BD5')\\nax.set_title('Monthly Revenue 2024')\\nax.set_ylabel('Revenue ($)')\\nax.set_xlabel('Month')\\nplt.xticks(rotation=45)\\nplt.tight_layout()\\nplt.savefig('sales_chart.png', dpi=150)\\n'Chart saved as sales_chart.png'\"}\n"
        "OBSERVATION: Chart saved as sales_chart.png\n"
        "ANSWER: **Sales Analysis Summary (2024)**\n\n| Metric | Value |\n|--------|-------|\n| Total Records | 1,200 |\n| Total Revenue | $2,847,320 |\n| Top Category | Electronics ($1.245M) |\n\n**Revenue by Category:**\n1. Electronics — $1,245,000\n2. Clothing — $890,320\n3. Home — $412,000\n4. Books — $300,000\n\nMonthly revenue chart saved as `sales_chart.png`.\n"
        "<|im_end|>"),
]
