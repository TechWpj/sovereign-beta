"""Round 5 — Error Recovery SFT Examples (Batch 03).

Nums 4040-4059 (20 examples).
Focus: timeout recovery, authentication failures, missing dependencies, corrupt data.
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

    # 4040: web_search returns no results → broaden query
    _mt(4040, "Find info about the XR-7900 graphics card benchmarks",
        "<|im_start|>assistant\n"
        "THOUGHT: G:XR-7900 benchmarks | OK | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "XR-7900 graphics card benchmarks", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found for 'XR-7900 graphics card benchmarks'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry broader query | H:no results, likely wrong name | XX:web_search(no results) | T:web_search S:2/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "RX 7900 XT AMD GPU benchmark review 2025", "max_results": 5}<|im_end|>'),

    # 4041: file_read permission denied → inform user
    _mt(4041, "Read the file C:\\Windows\\System32\\config\\SAM",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read SAM file | OK | T:file_read S:1/1\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\config\\\\SAM"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Access denied. The file 'C:\\Windows\\System32\\config\\SAM' requires SYSTEM-level privileges.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:inform user | H:SAM is protected system file | XX:file_read(access denied)\n"
        "ANSWER: The SAM (Security Account Manager) file is locked by Windows and cannot be read even with administrator privileges — it requires SYSTEM-level access. This file contains hashed user passwords and is protected by the OS kernel. If you need to manage user accounts, use `net user` or the Computer Management console instead.<|im_end|>"),

    # 4042: shell command returns non-zero exit → diagnose
    _mt(4042, "Run npm start in my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:npm start | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm start"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: npm ERR! missing script: start\nnpm ERR! A complete log of this run can be found in: C:\\Users\\treyd\\AppData\\Local\\npm-cache\\_logs\\2026-03-06.log<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:check package.json for scripts | H:missing start script | XX:shell(missing script) | T:file_read S:2/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\projects\\\\webapp\\\\package.json"}<|im_end|>'),

    # 4043: code_execute import error → install package first
    _mt(4043, "Use pandas to analyze my sales data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze sales data with pandas | OK | T:code_execute S:1/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ModuleNotFoundError: No module named 'pandas'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:install pandas | H:pandas not installed | XX:code_execute(ModuleNotFoundError) | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install pandas"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed pandas-2.2.1 numpy-1.26.4 python-dateutil-2.9.0 pytz-2024.1 six-1.16.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry pandas analysis | H:pandas installed | T:code_execute S:3/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"sales.csv\\")\\nprint(df.describe())"}<|im_end|>'),

    # 4044: web_fetch SSL certificate error → inform user
    _mt(4044, "Fetch data from https://internal.corp.local/api/data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch internal API data | OK | T:web_fetch S:1/1\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://internal.corp.local/api/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: SSL: CERTIFICATE_VERIFY_FAILED — self-signed certificate in chain<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:inform about SSL error | H:self-signed cert on internal server | XX:web_fetch(SSL error)\n"
        "ANSWER: The internal server at `internal.corp.local` uses a self-signed SSL certificate that my HTTP client doesn't trust. This is common for internal corporate APIs. Options: (1) Add the corporate CA certificate to the system trust store, (2) contact your IT department for the CA bundle, or (3) if this is a development server, use `curl -k` to bypass verification temporarily (not recommended for production).<|im_end|>"),

    # 4045: container_control docker not found → suggest installation
    _mt(4045, "Start a Redis container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start Redis container | OK | T:container_control S:1/1\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name redis -p 6379:6379 redis:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: 'docker' is not recognized as an internal or external command.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Docker not installed | XX:container_control(command not found) | suggest install\n"
        "ANSWER: Docker is not installed on this system. To install it: (1) Download Docker Desktop from docker.com, or (2) I can install it via winget with `winget install Docker.DockerDesktop`. After installation, Docker Desktop needs to be running before you can use container commands. Want me to install it?<|im_end|>"),

    # 4046: calculator division by zero → explain
    _mt(4046, "What's 100 divided by the number of errors, which is 0?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:100 / 0 | OK | T:calculator S:1/1\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "100 / 0"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ZeroDivisionError: division by zero<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:explain division by zero | XX:calculator(ZeroDivisionError)\n"
        "ANSWER: Division by zero is mathematically undefined — you can't divide 100 into zero groups. Since you have zero errors, there's no meaningful \"per error\" metric. You could report it as \"100 operations with 0 errors\" or use a success rate of 100% instead.<|im_end|>"),

    # 4047: shell git push rejected → pull first
    _mt(4047, "Push my changes to the remote",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git push | OK | T:shell S:1/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git push origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: ! [rejected]        main -> main (non-fast-forward)\nerror: failed to push some refs to 'origin'\nhint: Updates were rejected because the tip of your current branch is behind its remote counterpart.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pull remote changes first | H:push rejected, behind remote | XX:shell(push rejected) | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git pull --rebase origin main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully rebased and updated refs/heads/main.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry push | H:rebase successful | T:shell S:3/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git push origin main"}<|im_end|>'),

    # 4048: file_write path doesn't exist → create directory first
    _mt(4048, "Save this note to ~/Documents/notes/2026/march/daily.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write daily note | OK | T:file_write S:1/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\notes\\\\2026\\\\march\\\\daily.txt", "content": "Daily notes for March 6, 2026\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\treyd\\Documents\\notes\\2026\\march\\daily.txt' — parent directory does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:create parent dirs then retry | H:path doesn't exist | XX:file_write(dir missing) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Path C:\\\\Users\\\\treyd\\\\Documents\\\\notes\\\\2026\\\\march -Force; Set-Content -Path C:\\\\Users\\\\treyd\\\\Documents\\\\notes\\\\2026\\\\march\\\\daily.txt -Value \'Daily notes for March 6, 2026\'"}<|im_end|>'),

    # 4049: screen_interact click on wrong coordinates → verify and retry
    _mt(4049, "Click the Start button",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click Start button | OK | T:screen_interact S:1/3\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 24, "y": 1060}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clicked at (24, 1060).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:verify Start menu opened | H:clicked, need verification | T:verify_screen S:2/3\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is the Windows Start menu visible?"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No, the Start menu is not visible. The click may have missed the button. The taskbar is at the bottom of the screen but the Start icon appears to be at approximately (28, 1050).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry click at corrected coords | H:missed, try (28,1050) | XX:screen_interact(wrong coords) | T:screen_interact S:3/3\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 28, "y": 1050}<|im_end|>'),

    # 4050: academic_search returns no results → try alternate terms
    _mt(4050, "Find papers about neural network pruning for edge devices",
        "<|im_start|>assistant\n"
        "THOUGHT: G:NN pruning edge devices papers | OK | T:academic_search S:1/2\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "neural network pruning edge deployment", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found. The search returned empty results.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry with alternate terms | H:no results, try model compression | XX:academic_search(no results) | T:academic_search S:2/2\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "model compression pruning quantization mobile inference", "max_results": 5}<|im_end|>'),

    # 4051: browser_interact page not loaded → navigate first
    _mt(4051, "Click the login button on the website",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click login button | OK | T:browser_interact S:1/2\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button.login, a.login, #login-btn"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No browser session active. Please navigate to a page first.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no browser session | XX:browser_interact(no session) | need URL from user\n"
        "ANSWER: There's no browser session active. Which website do you want me to open? Give me the URL and I'll navigate there, then click the login button for you.<|im_end|>"),

    # 4052: shell command timeout → suggest background execution
    _mt(4052, "Run the full test suite",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run all tests | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Command timed out after 120 seconds. The test suite appears to take longer than the default timeout allows.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry with longer timeout | H:120s too short for full suite | XX:shell(timeout) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pytest tests/ -x -q --timeout=600", "timeout": 600}<|im_end|>'),

    # 4053: code_execute FileNotFoundError → check for correct path
    _mt(4053, "Read and summarize the data in report.csv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read report.csv | OK | T:code_execute S:1/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\\"report.csv\\") as f:\\n    reader = csv.DictReader(f)\\n    rows = list(reader)\\n    print(f\\"Columns: {reader.fieldnames}\\")\\n    print(f\\"Rows: {len(rows)}\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: FileNotFoundError: [Errno 2] No such file or directory: 'report.csv'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:find report.csv | H:not in current dir | XX:code_execute(FileNotFoundError) | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -Filter report.csv -File -ErrorAction SilentlyContinue | Select-Object FullName"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FullName\n--------\nC:\\Users\\treyd\\Documents\\report.csv<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:read correct path | H:found at Documents/report.csv | T:code_execute S:3/3\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nwith open(\\"C:/Users/treyd/Documents/report.csv\\") as f:\\n    reader = csv.DictReader(f)\\n    rows = list(reader)\\n    print(f\\"Columns: {reader.fieldnames}\\")\\n    print(f\\"Rows: {len(rows)}\\")\\n    for row in rows[:3]:\\n        print(row)"}<|im_end|>'),

    # 4054: dns_intel timeout → retry with different server
    _mt(4054, "Look up the DNS records for slowdomain.example",
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS lookup slowdomain.example | OK | T:dns_intel S:1/2\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "slowdomain.example", "record_type": "A"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: DNS query timed out after 10 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry with explicit resolver | H:default DNS timed out | XX:dns_intel(timeout) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName slowdomain.example -DnsOnly -Server 8.8.8.8 -ErrorAction SilentlyContinue"}<|im_end|>'),

    # 4055: window_control no matching window → list windows
    _mt(4055, "Maximize the Chrome window",
        "<|im_start|>assistant\n"
        "THOUGHT: G:maximize Chrome | OK | T:window_control S:1/2\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Chrome"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No window found matching 'Chrome'. The application may not be running.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Chrome not open, launch it | XX:window_control(not found) | T:system_control S:2/2\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "chrome"}<|im_end|>'),

    # 4056: shell PowerShell cmdlet not found → use alternative
    _mt(4056, "Check my battery level",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check battery | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Battery"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: The term 'Get-Battery' is not recognized as the name of a cmdlet, function, script file, or operable program.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use WMI for battery | H:no Get-Battery cmdlet | XX:shell(cmdlet not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_Battery | Select-Object @{N=\'Charge\';E={$_.EstimatedChargeRemaining}}, @{N=\'Status\';E={$_.BatteryStatus}}, @{N=\'Runtime_Min\';E={$_.EstimatedRunTime}}"}<|im_end|>'),

    # 4057: network_monitor no interfaces → inform user
    _mt(4057, "Monitor my network traffic",
        "<|im_start|>assistant\n"
        "THOUGHT: G:monitor network traffic | OK | T:network_monitor S:1/1\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "capture", "duration": 30}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No network interfaces available for capture. Ensure Npcap or WinPcap is installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no capture driver | XX:network_monitor(no Npcap) | suggest alternatives\n"
        "ANSWER: Network packet capture requires Npcap (or WinPcap) to be installed. You can download Npcap from https://npcap.com. In the meantime, I can show you active connections and bandwidth usage using built-in Windows tools — would you like me to do that instead?<|im_end|>"),

    # 4058: software_control package not found → search for correct ID
    _mt(4058, "Install Slack",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install Slack | OK | T:software_control S:1/2\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Slack"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No package found matching 'Slack'. Multiple packages may match — use the exact package identifier.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:search for exact Slack package ID | XX:software_control(not found) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "winget search Slack --source winget"}<|im_end|>'),

    # 4059: file_read encoding error → try different encoding
    _mt(4059, "Read the file legacy_data.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read legacy_data.txt | OK | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "legacy_data.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 42: invalid start byte<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:retry with latin-1 encoding | H:file not UTF-8 | XX:file_read(encoding error) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\\"legacy_data.txt\\", encoding=\\"latin-1\\") as f:\\n    content = f.read()\\nprint(content[:2000])"}<|im_end|>'),
]
