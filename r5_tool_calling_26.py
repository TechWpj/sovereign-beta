"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 26).

Nums 3500-3519 (20 examples).
Focus: text processing, system diagnostics, web interactions, file management.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3500: count lines of code in project
    _tc(3500, "How many lines of code are in my Python project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- line count is runtime data specific to user's project\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell Get-ChildItem + Measure-Object to count .py lines. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.walk and line counting. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- PowerShell pipeline handles recursive file scanning efficiently.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Sum and Count showing total lines and number of .py files.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Recurse -Filter '*.py' -Exclude '__pycache__' | Where-Object {$_.FullName -notmatch 'venv|node_modules|\\\\.git'} | ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } | Measure-Object -Sum | Select-Object Sum, Count\"}"),

    # 3501: get current time in multiple timezones
    _tc(3501, "What time is it in Tokyo, London, and New York?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with zoneinfo for all three cities. (Risk: Low, Time: Fast)\n"
        "Option B: clock tool (only returns local time). (Risk: Low but insufficient for multiple zones)\n"
        "Selection: Option A --- code_execute with zoneinfo handles multiple timezones in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns formatted times for Tokyo (JST), London (GMT), and New York (EST).\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from datetime import datetime\\nimport zoneinfo\\nzones = {'Tokyo': 'Asia/Tokyo', 'London': 'Europe/London', 'New York': 'America/New_York'}\\nresults = []\\nfor city, tz in zones.items():\\n    t = datetime.now(zoneinfo.ZoneInfo(tz))\\n    results.append(f'{city}: {t.strftime(\\\"%I:%M %p %Z\\\")}')\\n'\\\\n'.join(results)\"}"),

    # 3502: rename files in batch
    _tc(3502, "Rename all the JPG files in my photos folder to include today's date",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- file rename logic is straightforward, but file count is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell Get-ChildItem + Rename-Item. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.rename. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- PowerShell pipeline is natural for batch file ops on Windows.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns count of renamed JPG files with date prefix.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$date = Get-Date -Format 'yyyy-MM-dd'; Get-ChildItem ~/Photos -Filter '*.jpg' | ForEach-Object { $newName = \\\"${date}_$($_.Name)\\\"; Rename-Item $_.FullName -NewName $newName }; (Get-ChildItem ~/Photos -Filter '*.jpg' | Measure-Object).Count\"}"),

    # 3503: check SSL certificate of a website
    _tc(3503, "Is the SSL certificate for github.com valid?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- SSL cert details change over time, must verify live\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with ssl + socket to inspect cert. (Risk: Low, Time: Fast)\n"
        "Option B: encrypted_traffic tool with analyze action. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct socket connection gives precise cert fields.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns issuer, expiry date, and days remaining for github.com cert.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import ssl, socket\\nfrom datetime import datetime\\nctx = ssl.create_default_context()\\nwith ctx.wrap_socket(socket.socket(), server_hostname='github.com') as s:\\n    s.connect(('github.com', 443))\\n    cert = s.getpeercert()\\n    issuer = dict(x[0] for x in cert['issuer'])\\n    expires = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')\\n    days_left = (expires - datetime.utcnow()).days\\n    f\\\"Issuer: {issuer['organizationName']}\\\\nExpires: {cert['notAfter']}\\\\nDays remaining: {days_left}\\\"\"}"),

    # 3504: generate a cron expression
    _tc(3504, "Set up a cron job to run my backup script every day at 2 AM",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- cron syntax is stable, well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct ANSWER with cron expression and Windows equivalent. (Risk: Low, Time: Instant)\n"
        "Option B: shell to register a scheduled task. (Risk: Medium, needs script path)\n"
        "Selection: Option A --- provide both Linux cron and Windows Task Scheduler syntax.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Add this cron entry (`crontab -e`):\n\n```\n0 2 * * * /path/to/backup.sh >> /var/log/backup.log 2>&1\n```\n\nBreakdown: `0 2 * * *` = minute 0, hour 2, every day, every month, every day of week.\n\nOn Windows, use Task Scheduler instead:\n```powershell\n$action = New-ScheduledTaskAction -Execute 'python' -Argument 'C:\\scripts\\backup.py'\n$trigger = New-ScheduledTaskTrigger -Daily -At 2am\nRegister-ScheduledTask -TaskName 'DailyBackup' -Action $action -Trigger $trigger\n```"),

    # 3505: diff two files
    _tc(3505, "What's different between config.old.json and config.json?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compare-Object to diff the two files. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with json.load and dict comparison. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- Compare-Object gives a clear side-by-side diff.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns lines that differ with SideIndicator showing which file they belong to.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compare-Object (Get-Content config.old.json) (Get-Content config.json)\"}"),

    # 3506: extract text from a PDF
    _tc(3506, "Extract the text from my resume.pdf",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PyPDF2 to extract text. (Risk: Low, Time: Fast)\n"
        "Option B: shell with pdftotext CLI. (Risk: Medium, tool may not be installed)\n"
        "Selection: Option A --- PyPDF2 is a reliable Python library for PDF text extraction.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns page count and extracted text content from the resume.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import PyPDF2\\nwith open('resume.pdf', 'rb') as f:\\n    reader = PyPDF2.PdfReader(f)\\n    text = '\\\\n'.join(page.extract_text() for page in reader.pages)\\n    f'Pages: {len(reader.pages)}\\\\n\\\\n{text[:500]}'\"}"),

    # 3507: check battery status (laptop)
    _tc(3507, "What's my battery level?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- battery status is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Win32_Battery WMI query. (Risk: Low, Time: Fast)\n"
        "Option B: system_map hardware query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- WMI battery class gives direct charge percentage.\n\n"
        "[INTEGRITY CHECK]\n"
        "This may be a desktop without a battery --- the query might return empty.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either returns battery percentage or empty output if desktop PC.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_Battery | Select-Object EstimatedChargeRemaining, BatteryStatus).EstimatedChargeRemaining\"}"),

    # 3508: create a simple HTTP server
    _tc(3508, "Start a quick web server to share files from this directory",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Python http.server is a standard module\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to start Python http.server in background. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute to spawn a server subprocess. (Risk: Medium, may block)\n"
        "Selection: Option A --- Start-Process runs it detached so we can get the IP next.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Server starts on port 9000, then second command returns local IP.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Process python -ArgumentList '-m', 'http.server', '9000' -WindowStyle Hidden\"}"),

    # 3509: calculate date difference
    _tc(3509, "How many days until Christmas?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I know Christmas is Dec 25 but need current date for delta\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with datetime to compute day difference. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with hardcoded dates. (Risk: Medium, needs exact current date)\n"
        "Selection: Option A --- Python datetime handles the date arithmetic correctly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns integer number of days remaining until December 25.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from datetime import datetime\\ntoday = datetime(2025, 3, 7)\\nchristmas = datetime(2025, 12, 25)\\ndays = (christmas - today).days\\ndays\"}"),

    # 3510: multi-step: check disk health and clean temp files
    _tc(3510, "Clean up some disk space on my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- disk usage varies, must check before cleaning\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to check temp folder sizes then clean. (Risk: Low, Time: Moderate)\n"
        "Option B: system_control with cleanup utility. (Risk: Medium, less control)\n"
        "Selection: Option A --- PowerShell gives precise control over what gets deleted.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns sizes of user temp, Windows temp, and Recycle Bin item count.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$temp = (Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1GB; $wtemp = (Get-ChildItem 'C:\\\\Windows\\\\Temp' -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum/1GB; $recycle = (New-Object -ComObject Shell.Application).NameSpace(0xa).Items() | Measure-Object | Select-Object -ExpandProperty Count; Write-Output \\\"User Temp: $([math]::Round($temp,2)) GB`nWindows Temp: $([math]::Round($wtemp,2)) GB`nRecycle Bin: $recycle items\\\"\"}"),

    # 3511: generate QR code
    _tc(3511, "Generate a QR code for my website https://example.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- qrcode library usage is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with qrcode library to generate image. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a QR code generator API. (Risk: Medium, external dependency)\n"
        "Selection: Option A --- local generation is faster and works offline.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates website_qr.png file with QR code encoding the URL.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import qrcode\\nimg = qrcode.make('https://example.com')\\nimg.save('website_qr.png')\\nimport os\\nf'QR code saved: website_qr.png ({os.path.getsize(\\\"website_qr.png\\\")//1024} KB)'\"}"),

    # 3512: check git blame for a line
    _tc(3512, "Who last modified line 42 of app.py?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git blame output is project-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git blame -L for specific line. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with subprocess git blame. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- git blame is a direct shell command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns commit hash, author name, date, and line content for line 42.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git blame -L 42,42 app.py --date=short\"}"),

    # 3513: convert markdown to HTML
    _tc(3513, "Convert my README.md to HTML",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- markdown library usage is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with markdown library. (Risk: Low, Time: Fast)\n"
        "Option B: shell with pandoc CLI. (Risk: Medium, pandoc may not be installed)\n"
        "Selection: Option A --- Python markdown library is reliable and likely available.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Converts markdown to HTML file and reports character counts.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import markdown\\nwith open('README.md', 'r') as f:\\n    md_text = f.read()\\nhtml = markdown.markdown(md_text, extensions=['tables', 'fenced_code'])\\nwith open('README.html', 'w') as f:\\n    f.write(f'<!DOCTYPE html><html><head><meta charset=\\\"utf-8\\\"></head><body>{html}</body></html>')\\nf'Converted {len(md_text)} chars of Markdown to HTML ({len(html)} chars)'\"}"),

    # 3514: search for a specific error in log files
    _tc(3514, "Find all errors in my application logs from today",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem and Select-String to filter errors. (Risk: Low, Time: Fast)\n"
        "Option B: file_read on each log then code_execute to filter. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- PowerShell pipeline handles filtering across multiple files.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns matching ERROR/CRITICAL lines with filenames and line numbers.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem -Path logs/ -Filter '*.log' | Where-Object {$_.LastWriteTime -gt (Get-Date).Date} | ForEach-Object { Select-String -Path $_.FullName -Pattern 'ERROR|CRITICAL' } | Select-Object -First 10 Filename, LineNumber, Line | Format-Table -AutoSize\"}"),

    # 3515: format JSON file
    _tc(3515, "Pretty-print my config.json file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- JSON formatting is straightforward Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json.load + json.dump indent=2. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell ConvertFrom-Json. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- Python json module gives exact control over formatting.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Rewrites config.json with 2-space indentation and reports key count.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nwith open('config.json') as f:\\n    data = json.load(f)\\nwith open('config.json', 'w') as f:\\n    json.dump(data, f, indent=2)\\nf'Formatted config.json ({len(data)} top-level keys)'\"}"),

    # 3516: monitor a running process
    _tc(3516, "Monitor the memory usage of my Python process",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process memory is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process for Python process stats. (Risk: Low, Time: Fast)\n"
        "Option B: system_map processes query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Process gives precise working set and CPU time per PID.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PID, memory in MB, CPU seconds, and start time for python processes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process python | Select-Object Id, @{N='MemMB';E={[math]::Round($_.WorkingSet64/1MB,0)}}, @{N='CPU_Sec';E={[math]::Round($_.CPU,1)}}, StartTime | Format-Table\"}"),

    # 3517: create a git tag
    _tc(3517, "Tag the current commit as version 2.1.0",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- git tag syntax is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git tag -a for annotated tag. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with subprocess git tag. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- direct git command is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates annotated tag v2.1.0 on current HEAD with no output.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git tag -a v2.1.0 -m 'Release version 2.1.0'\"}"),

    # 3518: check network interfaces
    _tc(3518, "Show me my network interfaces and IP addresses",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network config is runtime system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetIPAddress for IPv4 interfaces. (Risk: Low, Time: Fast)\n"
        "Option B: network_monitor connections. (Risk: Low but less specific)\n"
        "Selection: Option A --- Get-NetIPAddress gives exact interface-to-IP mapping.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of interface names, IP addresses, and prefix lengths.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -notmatch 'Loopback'} | Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table\"}"),

    # 3519: multi-step: analyze and visualize CSV data
    _tc(3519, "Analyze the sales data in sales.csv and create a summary chart",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- CSV contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with pandas to read, analyze, and chart in steps. (Risk: Low, Time: Moderate)\n"
        "Option B: file_read then code_execute separately. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- pandas handles CSV read + analysis + matplotlib charting.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns row count, column names, date range, total revenue, and per-category breakdown.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\ndf = pd.read_csv('sales.csv')\\nprint(f'Rows: {len(df)}, Columns: {list(df.columns)}')\\nprint(f'\\\\nDate range: {df[\\\"date\\\"].min()} to {df[\\\"date\\\"].max()}')\\nprint(f'Total revenue: ${df[\\\"revenue\\\"].sum():,.2f}')\\nprint(f'\\\\nRevenue by category:')\\nprint(df.groupby('category')['revenue'].sum().sort_values(ascending=False))\"}"),
]
