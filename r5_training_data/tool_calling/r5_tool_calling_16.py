"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 16).

Nums 3300-3319 (20 examples).
Focus: natural language variations, colloquial requests, multi-step research.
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

    # 3300: casual — open YouTube
    _tc(3300, "Pull up YouTube for me",
        "THOUGHT: G:open YouTube | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "https://www.youtube.com"}'),

    # 3301: shell — check wifi signal strength
    _tc(3301, "How's my WiFi signal?",
        "THOUGHT: G:WiFi signal strength | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netsh wlan show interfaces | Select-String \'SSID|Signal|Radio|Channel\'"}'),

    # 3302: code_execute — ROT13 encode
    _tc(3302, "ROT13 encode the message 'Meet me at noon'",
        "THOUGHT: G:ROT13 encode | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import codecs\\nresult = codecs.encode(\\"Meet me at noon\\", \\"rot_13\\")\\nprint(f\\"Encoded: {result}\\")"}'),

    # 3303: file_write — create a crontab-style scheduled task script
    _tc(3303, "Create a PowerShell script that cleans temp files daily",
        "THOUGHT: G:write temp cleanup script | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "clean_temp.ps1", "content": "# Daily temp file cleanup script\\n$TempPaths = @($env:TEMP, \\"C:\\\\Windows\\\\Temp\\")\\n$DaysOld = 7\\n$TotalFreed = 0\\n\\nforeach ($path in $TempPaths) {\\n    $files = Get-ChildItem -Path $path -Recurse -File -ErrorAction SilentlyContinue |\\n        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$DaysOld) }\\n    foreach ($file in $files) {\\n        $TotalFreed += $file.Length\\n        Remove-Item $file.FullName -Force -ErrorAction SilentlyContinue\\n    }\\n}\\n\\nWrite-Output \\"Cleaned $([math]::Round($TotalFreed/1MB, 2)) MB of temp files older than $DaysOld days.\\"\\n"}'),

    # 3304: multi-step — check weather then suggest clothing
    _mt(3304, "Should I wear a jacket today?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check weather for jacket advice | N:current weather | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "weather today current temperature", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Current weather: 48°F (9°C), partly cloudy, 15 mph wind. High: 55°F, Low: 38°F.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:advise on jacket | H:48°F, windy, high of 55°F\n"
        "ANSWER: Yes, wear a jacket. It's 48°F (9°C) with 15 mph wind, and the high will only reach 55°F. A medium-weight jacket will keep you comfortable. The wind will make it feel colder than the temperature suggests.<|im_end|>"),

    # 3305: shell — restart a Windows service
    _tc(3305, "Restart the Print Spooler service",
        "THOUGHT: G:restart Print Spooler | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service Spooler -Force; Get-Service Spooler | Select-Object Name, Status"}'),

    # 3306: calculator — tip split
    _tc(3306, "Split a $156.80 dinner bill between 4 people with 18% tip",
        "THOUGHT: G:split bill with tip | $156.80, 4 people, 18% tip | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(156.80 * 1.18) / 4"}'),

    # 3307: ANSWER — explain what an ORM is
    _tc(3307, "What's an ORM?",
        "THOUGHT: G:explain ORM | conceptual, no tool needed\n"
        "ANSWER: An **ORM** (Object-Relational Mapper) translates between your programming language's objects and database tables. Instead of writing raw SQL like `SELECT * FROM users WHERE id = 1`, you write `User.get(id=1)` in Python. The ORM generates the SQL for you.\n\nPopular ORMs: **SQLAlchemy** (Python), **Django ORM** (Python), **Prisma** (TypeScript), **Hibernate** (Java). Benefits: less boilerplate, database portability, type safety. Drawbacks: performance overhead, complex queries can be harder to express, and you still need to understand SQL for debugging and optimization."),

    # 3308: web_fetch — check SSL certificate details
    _tc(3308, "Check the SSL certificate for google.com",
        "THOUGHT: G:check SSL cert for google.com | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$tcp = New-Object Net.Sockets.TcpClient(\'google.com\', 443); $ssl = New-Object Net.Security.SslStream($tcp.GetStream()); $ssl.AuthenticateAsClient(\'google.com\'); $cert = $ssl.RemoteCertificate; echo \\"Subject: $($cert.Subject)\\"; echo \\"Issuer: $($cert.Issuer)\\"; echo \\"Valid: $($cert.GetEffectiveDateString()) to $($cert.GetExpirationDateString())\\"; $tcp.Close()"}'),

    # 3309: code_execute — markdown table generator
    _tc(3309, "Create a markdown table comparing Python, JavaScript, and Rust",
        "THOUGHT: G:generate comparison markdown table | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "headers = [\\"Feature\\", \\"Python\\", \\"JavaScript\\", \\"Rust\\"]\\nrows = [\\n    [\\"Typing\\", \\"Dynamic\\", \\"Dynamic\\", \\"Static\\"],\\n    [\\"Speed\\", \\"Moderate\\", \\"Moderate\\", \\"Very Fast\\"],\\n    [\\"Memory\\", \\"GC\\", \\"GC\\", \\"Ownership\\"],\\n    [\\"Use Case\\", \\"ML/Scripts\\", \\"Web/Full-stack\\", \\"Systems/Perf\\"],\\n    [\\"Learning\\", \\"Easy\\", \\"Easy\\", \\"Hard\\"],\\n]\\nprint(\\"| \\" + \\" | \\".join(headers) + \\" |\\")\\nprint(\\"| \\" + \\" | \\".join([\\"---\\"] * len(headers)) + \\" |\\")\\nfor row in rows:\\n    print(\\"| \\" + \\" | \\".join(row) + \\" |\\")"}'),

    # 3310: system_control — open VS Code with specific folder
    _tc(3310, "Open VS Code in my sovereign project folder",
        "THOUGHT: G:open VS Code in sovereign folder | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "code C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3311: shell — find Python process memory usage
    _tc(3311, "How much memory is Python using right now?",
        "THOUGHT: G:Python process memory | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python -ErrorAction SilentlyContinue | Select-Object Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, StartTime | Format-Table -AutoSize"}'),

    # 3312: multi-step — search for documentation then save key points
    _mt(3312, "Find the FastAPI dependency injection docs and save the key concepts",
        "<|im_start|>assistant\n"
        "THOUGHT: G:FastAPI dependency injection docs | N:URL and content | T:web_search S:1/3\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "FastAPI dependency injection documentation", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Dependencies - FastAPI — https://fastapi.tiangolo.com/tutorial/dependencies/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch the page | H:URL found | T:web_fetch S:2/3\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://fastapi.tiangolo.com/tutorial/dependencies/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Dependencies in FastAPI. Use Depends() to declare dependencies. Dependencies can be functions or classes. They support sub-dependencies. Dependencies are resolved in order and can be shared across routes. Use yield for cleanup logic.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:save key concepts | H:extracted dependency info | T:file_write S:3/3\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "fastapi_di_notes.md", "content": "# FastAPI Dependency Injection\\n\\n## Key Concepts\\n- Use `Depends()` to declare dependencies in route parameters\\n- Dependencies can be functions or callable classes\\n- Sub-dependencies are supported (dependencies can have their own dependencies)\\n- Dependencies are resolved in declaration order\\n- Shared dependencies across routes avoid code duplication\\n- Use `yield` in dependencies for setup/cleanup patterns (like DB sessions)\\n\\n## Source\\nhttps://fastapi.tiangolo.com/tutorial/dependencies/\\n"}<|im_end|>'),

    # 3313: clipboard — copy file path
    _tc(3313, "Copy the path to my sovereign project to clipboard",
        "THOUGHT: G:copy project path to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3314: shell — check Windows activation status
    _tc(3314, "Is my Windows activated?",
        "THOUGHT: G:check Windows activation | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance SoftwareLicensingProduct | Where-Object { $_.PartialProductKey -ne $null } | Select-Object Name, LicenseStatus, @{N=\'Status\';E={if ($_.LicenseStatus -eq 1) { \'Activated\' } else { \'Not Activated\' }}}"}'),

    # 3315: ANSWER — explain what a CDN is
    _tc(3315, "What is a CDN?",
        "THOUGHT: G:explain CDN | conceptual, no tool needed\n"
        "ANSWER: A **CDN** (Content Delivery Network) is a network of servers distributed globally that cache and serve your content from locations close to the user. When someone in Tokyo requests your website hosted in New York, the CDN serves it from a Tokyo edge server instead — reducing latency from ~200ms to ~20ms.\n\nCDNs handle: static assets (images, CSS, JS), video streaming, API acceleration, and DDoS protection. Popular providers: Cloudflare, AWS CloudFront, Fastly, Akamai. Most are configured by pointing your DNS to the CDN, which then proxies requests to your origin server."),

    # 3316: code_execute — IP address validation
    _tc(3316, "Validate if 192.168.1.256 is a valid IP address",
        "THOUGHT: G:validate IP address | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import ipaddress\\ntry:\\n    ip = ipaddress.ip_address(\\"192.168.1.256\\")\\n    print(f\\"{ip} is a valid IPv{ip.version} address\\")\\nexcept ValueError as e:\\n    print(f\\"Invalid: {e}\\")"}'),

    # 3317: system_map — RAM details
    _tc(3317, "How much RAM do I have and what speed is it?",
        "THOUGHT: G:RAM details | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "memory"}'),

    # 3318: shell — count lines of code in project
    _tc(3318, "How many total lines of code are in my sovereign project?",
        "THOUGHT: G:count LOC in sovereign | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\sovereign_titan -Recurse -Filter *.py -File | ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } | Measure-Object -Sum | Select-Object @{N=\'TotalPythonLines\';E={$_.Sum}}, Count"}'),

    # 3319: multi-step — read config, check value, report
    _mt(3319, "What port is my server configured to run on?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find server port | N:config file | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: server:\n  host: 0.0.0.0\n  port: 8000\n  workers: 4\nlogging:\n  level: INFO<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:report port | H:port=8000 from config.yaml\n"
        "ANSWER: Your server is configured to run on **port 8000** (host 0.0.0.0, 4 workers), based on `config.yaml`.<|im_end|>"),
]
