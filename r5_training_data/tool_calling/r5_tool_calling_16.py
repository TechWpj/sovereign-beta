"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 16).

Nums 3300-3319 (20 examples).
Focus: natural language variations, colloquial requests, multi-step research.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3300: casual --- open YouTube
    _tc(3300, "Pull up YouTube for me",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- YouTube URL is a known constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch the YouTube URL. (Risk: Low, Time: Fast)\n"
        "Option B: browser_interact navigate to YouTube. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- system_control opens the default browser directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Default browser opens to youtube.com.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "https://www.youtube.com"}'),

    # 3301: shell --- check wifi signal strength
    _tc(3301, "How's my WiFi signal?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- WiFi signal is real-time hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with netsh wlan show interfaces. (Risk: Low, Time: Fast)\n"
        "Option B: network_monitor for connection details. (Risk: Low, but less WiFi-specific)\n"
        "Selection: Option A --- netsh gives SSID, signal strength, channel, and radio type.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns SSID name, signal percentage, radio type, and channel.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netsh wlan show interfaces | Select-String \'SSID|Signal|Radio|Channel\'"}'),

    # 3302: code_execute --- ROT13 encode
    _tc(3302, "ROT13 encode the message 'Meet me at noon'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- ROT13 is a fixed substitution cipher\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute using codecs.encode with rot_13. (Risk: Zero, Time: Fast)\n"
        "Option B: code_execute with manual character shifting. (Risk: Low, but unnecessary)\n"
        "Selection: Option A --- Python codecs has a built-in ROT13 codec.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 'Zrrg zr ng abba'.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import codecs\\nresult = codecs.encode(\\"Meet me at noon\\", \\"rot_13\\")\\nprint(f\\"Encoded: {result}\\")"}'),

    # 3303: file_write --- create a crontab-style scheduled task script
    _tc(3303, "Create a PowerShell script that cleans temp files daily",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- PowerShell file cleanup patterns are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a PowerShell script with temp path enumeration. (Risk: Low, Time: Fast)\n"
        "Option B: shell to create the script inline. (Risk: Low, but harder to read)\n"
        "Selection: Option A --- file_write creates a clean, reusable script.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File clean_temp.ps1 created with cleanup logic for TEMP and Windows\\Temp.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "clean_temp.ps1", "content": "# Daily temp file cleanup script\\n$TempPaths = @($env:TEMP, \\"C:\\\\Windows\\\\Temp\\")\\n$DaysOld = 7\\n$TotalFreed = 0\\n\\nforeach ($path in $TempPaths) {\\n    $files = Get-ChildItem -Path $path -Recurse -File -ErrorAction SilentlyContinue |\\n        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$DaysOld) }\\n    foreach ($file in $files) {\\n        $TotalFreed += $file.Length\\n        Remove-Item $file.FullName -Force -ErrorAction SilentlyContinue\\n    }\\n}\\n\\nWrite-Output \\"Cleaned $([math]::Round($TotalFreed/1MB, 2)) MB of temp files older than $DaysOld days.\\"\\n"}'),

    # 3304: multi-step --- check weather then suggest clothing
    _tc(3304, "Should I wear a jacket today?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- weather is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current weather conditions. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a weather API endpoint. (Risk: Medium, needs specific URL)\n"
        "Selection: Option A --- general search returns temperature and conditions quickly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current temperature, wind speed, and forecast.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "weather today current temperature", "max_results": 3}'),

    # 3305: shell --- restart a Windows service
    _tc(3305, "Restart the Print Spooler service",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Restart-Service is standard PowerShell admin command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Restart-Service Spooler. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Stop-Service then Start-Service. (Risk: Low, but two steps)\n"
        "Selection: Option A --- single Restart-Service command is atomic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spooler service restarts, status shows Running.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service Spooler -Force; Get-Service Spooler | Select-Object Name, Status"}'),

    # 3306: calculator --- tip split
    _tc(3306, "Split a $156.80 dinner bill between 4 people with 18% tip",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- arithmetic calculation, deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with (156.80 * 1.18) / 4. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute for formatted output. (Risk: Low, but overkill)\n"
        "Selection: Option A --- single expression covers it.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 46.26 per person.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(156.80 * 1.18) / 4"}'),

    # 3307: ANSWER --- explain what an ORM is
    _tc(3307, "What's an ORM?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- ORM is a stable software engineering concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for latest ORM comparisons. (Risk: Unnecessary for concept explanation)\n"
        "Selection: Option A --- ORM definition is well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: An **ORM** (Object-Relational Mapper) translates between your programming language's objects and database tables. Instead of writing raw SQL like `SELECT * FROM users WHERE id = 1`, you write `User.get(id=1)` in Python. The ORM generates the SQL for you.\n\nPopular ORMs: **SQLAlchemy** (Python), **Django ORM** (Python), **Prisma** (TypeScript), **Hibernate** (Java). Benefits: less boilerplate, database portability, type safety. Drawbacks: performance overhead, complex queries can be harder to express, and you still need to understand SQL for debugging and optimization."),

    # 3308: shell --- check SSL certificate details
    _tc(3308, "Check the SSL certificate for google.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- SSL cert details change with rotation\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with .NET SslStream to inspect the certificate. (Risk: Low, Time: Fast)\n"
        "Option B: encrypted_traffic tool for TLS analysis. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct .NET gives subject, issuer, and expiry.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns certificate subject, issuer (Google Trust Services), and validity dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$tcp = New-Object Net.Sockets.TcpClient(\'google.com\', 443); $ssl = New-Object Net.Security.SslStream($tcp.GetStream()); $ssl.AuthenticateAsClient(\'google.com\'); $cert = $ssl.RemoteCertificate; echo \\"Subject: $($cert.Subject)\\"; echo \\"Issuer: $($cert.Issuer)\\"; echo \\"Valid: $($cert.GetEffectiveDateString()) to $($cert.GetExpirationDateString())\\"; $tcp.Close()"}'),

    # 3309: code_execute --- markdown table generator
    _tc(3309, "Create a markdown table comparing Python, JavaScript, and Rust",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- language comparison facts are stable core knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to generate a formatted markdown table. (Risk: Low, Time: Fast)\n"
        "Option B: Answer directly with a hand-written table. (Risk: Low, but code generates cleaner output)\n"
        "Selection: Option A --- code produces properly aligned markdown.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a 5-row markdown table comparing typing, speed, memory, use case, learning curve.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "headers = [\\"Feature\\", \\"Python\\", \\"JavaScript\\", \\"Rust\\"]\\nrows = [\\n    [\\"Typing\\", \\"Dynamic\\", \\"Dynamic\\", \\"Static\\"],\\n    [\\"Speed\\", \\"Moderate\\", \\"Moderate\\", \\"Very Fast\\"],\\n    [\\"Memory\\", \\"GC\\", \\"GC\\", \\"Ownership\\"],\\n    [\\"Use Case\\", \\"ML/Scripts\\", \\"Web/Full-stack\\", \\"Systems/Perf\\"],\\n    [\\"Learning\\", \\"Easy\\", \\"Easy\\", \\"Hard\\"],\\n]\\nprint(\\"| \\" + \\" | \\".join(headers) + \\" |\\")\\nprint(\\"| \\" + \\" | \\".join([\\"---\\"] * len(headers)) + \\" |\\")\\nfor row in rows:\\n    print(\\"| \\" + \\" | \\".join(row) + \\" |\\")"}'),

    # 3310: system_control --- open VS Code with specific folder
    _tc(3310, "Open VS Code in my sovereign project folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VS Code CLI launch with folder is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch 'code' with folder path. (Risk: Low, Time: Fast)\n"
        "Option B: shell with code command. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code opens with the sovereign folder as workspace.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "code C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3311: shell --- find Python process memory usage
    _tc(3311, "How much memory is Python using right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process memory is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process python showing working set. (Risk: Low, Time: Fast)\n"
        "Option B: system_map for process overview. (Risk: Low, but less targeted)\n"
        "Selection: Option A --- direct process query gives exact memory numbers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Python PID, memory in MB, CPU seconds, and start time.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python -ErrorAction SilentlyContinue | Select-Object Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, StartTime | Format-Table -AutoSize"}'),

    # 3312: multi-step --- search for documentation then save key points
    _tc(3312, "Find the FastAPI dependency injection docs and save the key concepts",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- FastAPI DI concepts are known, but URL may have changed\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for the official docs URL, then web_fetch to read. (Risk: Low, Time: Moderate)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, might miss recent API updates)\n"
        "Selection: Option A --- fetching official docs ensures accuracy.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search returns the FastAPI tutorial/dependencies/ page URL.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "FastAPI dependency injection documentation", "max_results": 3}'),

    # 3313: clipboard --- copy file path
    _tc(3313, "Copy the path to my sovereign project to clipboard",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- project path is known from context\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy with the project path. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Set-Clipboard. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- clipboard tool is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Path string copied to system clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3314: shell --- check Windows activation status
    _tc(3314, "Is my Windows activated?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- activation status is system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with SoftwareLicensingProduct query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with slmgr /xpr. (Risk: Low, but opens a popup)\n"
        "Selection: Option A --- PowerShell gives structured output without popups.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns license status showing Activated or Not Activated.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance SoftwareLicensingProduct | Where-Object { $_.PartialProductKey -ne $null } | Select-Object Name, LicenseStatus, @{N=\'Status\';E={if ($_.LicenseStatus -eq 1) { \'Activated\' } else { \'Not Activated\' }}}"}'),

    # 3315: ANSWER --- explain what a CDN is
    _tc(3315, "What is a CDN?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- CDN is a stable infrastructure concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for CDN providers list. (Risk: Unnecessary for concept explanation)\n"
        "Selection: Option A --- CDN definition is well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: A **CDN** (Content Delivery Network) is a network of servers distributed globally that cache and serve your content from locations close to the user. When someone in Tokyo requests your website hosted in New York, the CDN serves it from a Tokyo edge server instead --- reducing latency from ~200ms to ~20ms.\n\nCDNs handle: static assets (images, CSS, JS), video streaming, API acceleration, and DDoS protection. Popular providers: Cloudflare, AWS CloudFront, Fastly, Akamai. Most are configured by pointing your DNS to the CDN, which then proxies requests to your origin server."),

    # 3316: code_execute --- IP address validation
    _tc(3316, "Validate if 192.168.1.256 is a valid IP address",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- IP validation is deterministic (256 > 255, so invalid)\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with ipaddress module. (Risk: Zero, Time: Fast)\n"
        "Option B: Answer directly --- 256 exceeds octet range. (Risk: Low, but code proves it)\n"
        "Selection: Option A --- ipaddress module gives authoritative validation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 'Invalid' because 256 exceeds the 0-255 octet range.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import ipaddress\\ntry:\\n    ip = ipaddress.ip_address(\\"192.168.1.256\\")\\n    print(f\\"{ip} is a valid IPv{ip.version} address\\")\\nexcept ValueError as e:\\n    print(f\\"Invalid: {e}\\")"}'),

    # 3317: system_map --- RAM details
    _tc(3317, "How much RAM do I have and what speed is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- RAM specs are hardware-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map with memory query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-CimInstance Win32_PhysicalMemory. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map is the dedicated hardware query tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns ~32GB DDR5 with speed and stick configuration.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "memory"}'),

    # 3318: shell --- count lines of code in project
    _tc(3318, "How many total lines of code are in my sovereign project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- codebase size is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem and line counting pipeline. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute walking the directory tree. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- PowerShell pipeline is idiomatic for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total Python lines and file count for sovereign_titan/.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\sovereign_titan -Recurse -Filter *.py -File | ForEach-Object { (Get-Content $_.FullName | Measure-Object -Line).Lines } | Measure-Object -Sum | Select-Object @{N=\'TotalPythonLines\';E={$_.Sum}}, Count"}'),

    # 3319: multi-step --- read config, check value, report
    _tc(3319, "What port is my server configured to run on?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I know the default is 8000, but config may override\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read the config file to check the port setting. (Risk: Low, Time: Fast)\n"
        "Option B: Answer with default port 8000. (Risk: Medium, config may differ)\n"
        "Selection: Option A --- reading the actual config is authoritative.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: config.yaml contains a server.port field, likely 8000.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}'),
]
