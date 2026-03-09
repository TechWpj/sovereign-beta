"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 08).

Nums 3140-3159 (20 examples).
Focus: advanced multi-step, mixed tool chains, natural conversational requests.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3140: multi-step — get time, then set a reminder file
    _mt(3140, "Create a reminder for 3pm today to call the dentist",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current date and time are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock to get current date, then file_write the reminder. (Risk: Low, Time: Fast)\n"
        "Option B: file_write with assumed date. (Risk: Medium, date could be wrong)\n"
        "Selection: Option A --- must confirm today's date before writing the reminder.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: clock returns current date and time string.\n\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 2026-03-06 10:42:15 (Friday)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- date confirmed, file_write is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write reminder to Documents. (Risk: Low, Time: Instant)\n"
        "Option B: shell echo to file. (Risk: Low, but file_write is cleaner)\n"
        "Selection: Option A --- file_write is the dedicated file creation tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Reminder file created at Documents/reminders.txt with 3pm entry.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\reminders.txt", "content": "REMINDER: 2026-03-06 15:00\\nCall the dentist to schedule appointment\\nCreated: 2026-03-06 10:42\\n"}<|im_end|>'),

    # 3141: shell — check CPU temperature
    _tc(3141, "What's my CPU temperature?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- CPU temperature is live hardware telemetry\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell WMI MSAcpi_ThermalZoneTemperature query. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query. (Risk: Low, may lack thermal data)\n"
        "Selection: Option A --- WMI thermal zone gives direct Celsius reading.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current CPU temperature in Celsius.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/wmi -ErrorAction SilentlyContinue | Select-Object @{N=\'TempC\';E={($_.CurrentTemperature - 2732) / 10}}"}'),

    # 3142: web_search — travel info
    _tc(3142, "What's the cheapest time to fly from LAX to Tokyo?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- flight pricing is highly dynamic\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for cheapest flight months. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, prices change constantly)\n"
        "Selection: Option A --- flight pricing requires up-to-date web data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns articles identifying off-peak travel months for LAX-Tokyo.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "cheapest months to fly LAX to Tokyo round trip", "max_results": 5}'),

    # 3143: code_execute — password strength checker
    _tc(3143, "Check how strong this password is: 'MyP@ss2025!'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- password strength criteria are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with regex checks for length, upper, lower, digits, symbols. (Risk: Low, Time: Instant)\n"
        "Option B: Answer with manual analysis. (Risk: Medium, error-prone)\n"
        "Selection: Option A --- code_execute gives precise, repeatable scoring.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints password score breakdown, likely 5-6/6 (strong).\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\npw = \\\"MyP@ss2025!\\\"\\nscore = 0\\nif len(pw) >= 8: score += 1\\nif len(pw) >= 12: score += 1\\nif re.search(r\\\"[A-Z]\\\", pw): score += 1\\nif re.search(r\\\"[a-z]\\\", pw): score += 1\\nif re.search(r\\\"[0-9]\\\", pw): score += 1\\nif re.search(r\\\"[!@#$%^&*]\\\", pw): score += 1\\nlevels = [\\\"Very Weak\\\", \\\"Weak\\\", \\\"Fair\\\", \\\"Moderate\\\", \\\"Strong\\\", \\\"Very Strong\\\", \\\"Excellent\\\"]\\nprint(f\\\"Password: {pw}\\\")\\nprint(f\\\"Score: {score}/6 — {levels[score]}\\\")\\nprint(f\\\"Length: {len(pw)} chars\\\")"}'),

    # 3144: system_control — open Task Manager
    _tc(3144, "Open Task Manager",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Task Manager is a standard Windows utility\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch taskmgr. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process taskmgr. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Task Manager opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "taskmgr"}'),

    # 3145: multi-step — read file, extract info, write summary
    _mt(3145, "Read my requirements.txt and tell me how many packages I have, then save a count to packages_count.txt",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read requirements.txt, count lines, then file_write summary. (Risk: Low, Time: Fast)\n"
        "Option B: shell wc -l. (Risk: Low, but file_read gives exact package names)\n"
        "Selection: Option A --- file_read lets me count and name each package.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns contents of requirements.txt with package names and versions.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "requirements.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: numpy>=1.26\npandas>=2.2\nrequests>=2.31\nfastapi>=0.109\nuvicorn>=0.27\npydantic>=2.6\nhttpx>=0.27\npsutil>=5.9\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- 8 packages counted, file_write is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with package count and list. (Risk: Low, Time: Instant)\n"
        "Option B: ANSWER only. (Risk: Low, but user requested file save)\n"
        "Selection: Option A --- user explicitly asked to save count to file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: packages_count.txt created with 8 packages listed.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "packages_count.txt", "content": "Total packages in requirements.txt: 8\\n\\nPackages:\\n1. numpy\\n2. pandas\\n3. requests\\n4. fastapi\\n5. uvicorn\\n6. pydantic\\n7. httpx\\n8. psutil\\n"}<|im_end|>'),

    # 3146: browser_interact — scroll down
    _tc(3146, "Scroll down on the current webpage",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- browser scroll is a standard interaction\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact scroll body down. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact scroll via mouse wheel. (Risk: Low, needs focus check)\n"
        "Selection: Option A --- browser_interact handles scroll natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Page scrolls down by one viewport height.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "scroll", "selector": "body", "text": "down"}'),

    # 3147: shell — grep for a pattern in files
    _tc(3147, "Search for the word 'TODO' in all Python files in my project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Select-String recursively for TODO in .py files. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.walk. (Risk: Low, but shell is simpler)\n"
        "Selection: Option A --- PowerShell Select-String with filter is efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of .py files containing TODO with line numbers.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.py | Select-String -Pattern \'TODO\' | Select-Object Filename, LineNumber, Line -First 20"}'),

    # 3148: ANSWER — explain Docker concept
    _tc(3148, "What's the difference between a Docker image and a container?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Docker image vs container is foundational DevOps knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for explanation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- Docker concepts are stable and well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: A **Docker image** is a read-only template — a snapshot of an application and its dependencies, built from a Dockerfile. A **container** is a running instance of an image — it has its own filesystem, networking, and process space. You can run multiple containers from the same image. Think of an image as a class and a container as an object instance."),

    # 3149: code_execute — JSON formatting
    _tc(3149, "Pretty-print this JSON: {\"name\":\"Trey\",\"role\":\"developer\",\"skills\":[\"python\",\"rust\",\"ml\"]}",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- json.dumps with indent is core Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute json.dumps with indent=2. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer with manual formatting. (Risk: Medium, may misformat)\n"
        "Selection: Option A --- code_execute guarantees correct JSON formatting.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints indented JSON with name, role, and skills fields.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\ndata = {\\\"name\\\": \\\"Trey\\\", \\\"role\\\": \\\"developer\\\", \\\"skills\\\": [\\\"python\\\", \\\"rust\\\", \\\"ml\\\"]}\\nprint(json.dumps(data, indent=2))"}'),

    # 3150: system_map — display info
    _tc(3150, "How many monitors do I have connected?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- display configuration is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map displays query. (Risk: Low, Time: Fast)\n"
        "Option B: shell WMI Win32_DesktopMonitor. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map is the dedicated hardware info tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns display count and monitor details.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "displays"}'),

    # 3151: web_search — programming tutorial
    _tc(3151, "Find a Rust tutorial for beginners",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know some resources but web has current links\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current beginner tutorials. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, links may be outdated)\n"
        "Selection: Option A --- web_search gives current, verified tutorial URLs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results with Rust beginner tutorial links.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust programming language beginner tutorial 2025", "max_results": 5}'),

    # 3152: shell — running services
    _tc(3152, "Show me all running Windows services",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running services are live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-Service with Running filter. (Risk: Low, Time: Fast)\n"
        "Option B: system_map services. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Service gives Name and DisplayName in clean table.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns alphabetical list of all running Windows services.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service | Where-Object Status -eq Running | Select-Object Name, DisplayName | Sort-Object DisplayName | Format-Table -AutoSize"}'),

    # 3153: file_write — create a Python test file
    _tc(3153, "Create a pytest test file for a function called 'add_numbers'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- pytest conventions are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with pytest test functions. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute to generate and print. (Risk: Low, but file_write creates the file directly)\n"
        "Selection: Option A --- file_write creates the test file in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: test_math.py created with 4 test cases for add_numbers.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "test_math.py", "content": "import pytest\\n\\n\\ndef add_numbers(a, b):\\n    return a + b\\n\\n\\ndef test_add_positive():\\n    assert add_numbers(2, 3) == 5\\n\\n\\ndef test_add_negative():\\n    assert add_numbers(-1, -1) == -2\\n\\n\\ndef test_add_zero():\\n    assert add_numbers(0, 5) == 5\\n\\n\\ndef test_add_floats():\\n    assert add_numbers(1.5, 2.5) == 4.0\\n"}'),

    # 3154: calculator — conversion
    _tc(3154, "Convert 100 Celsius to Fahrenheit",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- Celsius to Fahrenheit formula is a fixed identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with (100 * 9/5) + 32. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Low, but calculator confirms)\n"
        "Selection: Option A --- calculator gives exact result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 212.0 (boiling point of water).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(100 * 9/5) + 32"}'),

    # 3155: multi-step — check IP, then port scan
    _mt(3155, "Scan the common ports on my router at 192.168.1.1",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- common router ports are known but state is runtime\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner with common service ports. (Risk: Low, Time: Fast)\n"
        "Option B: shell nmap. (Risk: Medium, nmap may not be installed)\n"
        "Selection: Option A --- port_scanner is the dedicated scanning tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns open/closed status for ports 22, 53, 80, 443, 8080, 8443 on router.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.1", "ports": "22,53,80,443,8080,8443"}<|im_end|>'),

    # 3156: shell — test internet connectivity
    _tc(3156, "Am I connected to the internet?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network connectivity is live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Test-NetConnection to Google DNS on 443. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a known URL. (Risk: Low, slower)\n"
        "Selection: Option A --- Test-NetConnection is lightweight and returns boolean.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns True if internet is reachable, False otherwise.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 8.8.8.8 -Port 443 -InformationLevel Quiet"}'),

    # 3157: container_control — build a Docker image
    _tc(3157, "Build the Docker image from my Dockerfile",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- docker build syntax is known but success depends on Dockerfile\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control build. (Risk: Low, Time: Variable)\n"
        "Option B: shell docker build. (Risk: Low, Time: Variable)\n"
        "Selection: Option A --- container_control is the dedicated Docker tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Docker image built and tagged as my-app:latest.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "build", "target": "docker", "command": "docker build -t my-app ."}'),

    # 3158: software_control — uninstall a program
    _tc(3158, "Uninstall Skype from my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- winget uninstall is standard but package ID may vary\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: software_control uninstall Microsoft.Skype. (Risk: Low, Time: Fast)\n"
        "Option B: shell winget uninstall. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- software_control handles winget operations.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Skype uninstalled successfully via winget.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "uninstall", "package": "Microsoft.Skype"}'),

    # 3159: ANSWER — explain a security concept
    _tc(3159, "What is a SQL injection attack?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- SQL injection is a foundational security concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for explanation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- SQL injection is stable, well-documented knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **SQL injection** occurs when an attacker inserts malicious SQL code into input fields that get concatenated into database queries. For example, entering `' OR 1=1 --` in a login form can bypass authentication. Prevention: use **parameterized queries** (prepared statements), input validation, and ORMs. Never concatenate user input directly into SQL strings."),
]
