"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 14).

Nums 3260-3279 (20 examples).
Focus: developer workflows, system admin, creative requests, everyday tasks.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3260: shell --- create a zip archive
    _tc(3260, "Zip up my project folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Compress-Archive syntax is well-known PowerShell\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compress-Archive to zip the sovereign folder. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with Python zipfile module. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- PowerShell native cmdlet is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Archive created at sovereign.zip on Desktop.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Compress-Archive -Path C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -DestinationPath C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign.zip -Force"}'),

    # 3261: code_execute --- generate a random password
    _tc(3261, "Generate a strong random password for me",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- secrets module and password generation are core Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with secrets.choice for cryptographic randomness. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell random generation. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python secrets module is cryptographically secure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a 20-character password with mixed character types.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import secrets\\nimport string\\nchars = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(chars) for _ in range(20))\\nprint(f'Generated password: {password}')\\nprint(f'Length: {len(password)} characters')\"}"),

    # 3262: web_search --- product comparison
    _tc(3262, "Compare the RTX 5090 vs RX 9070 XT",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- these are recent GPUs, benchmarks change with driver updates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current benchmark comparisons. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, data may be outdated)\n"
        "Selection: Option A --- GPU benchmarks require current data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search returns 3-5 review articles with benchmark comparisons.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "RTX 5090 vs RX 9070 XT benchmark comparison review 2026", "max_results": 5}'),

    # 3263: file_write --- create a Python script
    _tc(3263, "Create a simple HTTP server script in Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- http.server is stable stdlib, pattern is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a script using http.server stdlib. (Risk: Low, Time: Fast)\n"
        "Option B: file_write using Flask or FastAPI. (Risk: Medium, external dependency)\n"
        "Selection: Option A --- stdlib has zero dependencies and is production-ready for simple serving.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File simple_server.py created successfully on disk.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "simple_server.py", "content": "from http.server import HTTPServer, SimpleHTTPRequestHandler\\nimport sys\\n\\ndef run(port=8000):\\n    server = HTTPServer((\\"0.0.0.0\\", port), SimpleHTTPRequestHandler)\\n    print(f\\"Serving on http://localhost:{port}\\")\\n    try:\\n        server.serve_forever()\\n    except KeyboardInterrupt:\\n        print(\\"\\\\nServer stopped.\\")\\n        server.server_close()\\n\\nif __name__ == \\"__main__\\":\\n    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000\\n    run(port)\\n"}'),

    # 3264: system_control --- open File Explorer
    _tc(3264, "Open File Explorer to my Documents folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- launching explorer with a path is standard Windows\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch explorer with Documents path. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Start-Process explorer. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File Explorer opens showing the Documents folder.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer C:\\\\Users\\\\treyd\\\\Documents"}'),

    # 3265: multi-step --- check git diff then create PR description
    _tc(3265, "What changes have I made? Summarize them for a PR",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git state is runtime data, must query\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git diff --stat to see changed files and line counts. (Risk: Low, Time: Fast)\n"
        "Option B: shell git log to see commit messages. (Risk: Low, but less detail on uncommitted changes)\n"
        "Selection: Option A --- diff --stat gives the most useful PR summary data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of changed files with insertion/deletion counts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git diff --stat && echo --- && git diff --name-only"}'),

    # 3266: calculator --- percentage calculation
    _tc(3266, "What percentage is 347 out of 1250?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- basic arithmetic, deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with (347/1250)*100. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with Python. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator is purpose-built for arithmetic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns 27.76.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(347 / 1250) * 100"}'),

    # 3267: shell --- rename multiple files
    _tc(3267, "Rename all .jpeg files in my Downloads to .jpg",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- file operations affect user data, need correct path\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem and Rename-Item pipeline. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with Python os.rename. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- PowerShell pipeline is idiomatic for batch renames.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All .jpeg files in Downloads renamed to .jpg extension.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -Filter *.jpeg | Rename-Item -NewName { $_.Name -replace \'\\.jpeg$\', \'.jpg\' }"}'),

    # 3268: ANSWER --- explain the difference between processes and threads
    _tc(3268, "What's the difference between a process and a thread?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- core CS concept, stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for latest OS textbook definitions. (Risk: Unnecessary overhead)\n"
        "Selection: Option A --- this is foundational CS, no tool needed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: A **process** is an independent program with its own memory space, file handles, and resources. Processes are isolated from each other --- one crashing doesn't affect others.\n\nA **thread** is a lightweight unit of execution within a process. Threads share the process's memory and resources, making communication between them fast but also risky (race conditions). A web browser typically runs as one process with many threads --- one for the UI, others for network requests and rendering.\n\n**Key difference**: Processes are isolated and heavyweight; threads are shared-memory and lightweight. Use processes for isolation and safety, threads for performance within a single application."),

    # 3269: shell --- check which process is listening on a port
    _tc(3269, "What's running on port 8080?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- port bindings are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection filtered to port 8080. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner targeting localhost:8080. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- direct PowerShell query is fastest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns process name and PID bound to port 8080, or empty if nothing is listening.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName, Path"}'),

    # 3270: audio_control --- play/pause
    _tc(3270, "Pause the music",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- audio_control play_pause is a known action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control play_pause. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact with media hotkey. (Risk: Medium, depends on focused app)\n"
        "Selection: Option A --- dedicated audio tool is most reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Media playback toggles to paused state.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "play_pause"}'),

    # 3271: code_execute --- hex to RGB conversion
    _tc(3271, "Convert the hex color #3B82F6 to RGB",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- hex-to-RGB conversion is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute parsing hex string to int values. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator with manual int conversion. (Risk: Low, but awkward)\n"
        "Selection: Option A --- Python int(hex, 16) is clean and readable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns RGB(59, 130, 246).\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "hex_color = \\"#3B82F6\\"\\nr = int(hex_color[1:3], 16)\\ng = int(hex_color[3:5], 16)\\nb = int(hex_color[5:7], 16)\\nprint(f\\"{hex_color} = RGB({r}, {g}, {b})\\")"}'),

    # 3272: browser_interact --- take screenshot of page
    _tc(3272, "Take a screenshot of the current webpage",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- browser_interact screenshot action is documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact with screenshot action. (Risk: Low, Time: Fast)\n"
        "Option B: screen_capture for full screen then crop. (Risk: Medium, captures more than needed)\n"
        "Selection: Option A --- browser_interact captures just the page content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Screenshot of current browser page saved and returned.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "screenshot"}'),

    # 3273: file_read --- read environment config
    _tc(3273, "Show me my SSH config",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file exists at standard path, but contents are user-specific\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read the SSH config at standard location. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns SSH config file contents with Host entries and options.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\.ssh\\\\config"}'),

    # 3274: multi-step --- search for exchange rate
    _tc(3274, "Find the current exchange rate from USD to EUR",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- exchange rates are real-time financial data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current USD to EUR rate. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a currency API endpoint. (Risk: Medium, needs specific URL)\n"
        "Selection: Option A --- web_search aggregates multiple sources.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Search returns the current USD/EUR exchange rate around 0.91-0.93.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "USD to EUR exchange rate today", "max_results": 3}'),

    # 3275: system_map --- GPU information
    _tc(3275, "What GPU do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know the user has an RX 7900 XT from context, but should verify\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map with gpu query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-CimInstance Win32_VideoController. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map is the dedicated hardware query tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns AMD Radeon RX 7900 XT with 20GB VRAM.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "gpu"}'),

    # 3276: shell --- list scheduled tasks
    _tc(3276, "Show me all my scheduled tasks",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- scheduled tasks are runtime system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ScheduledTask filtered to Ready state. (Risk: Low, Time: Fast)\n"
        "Option B: shell with schtasks /query. (Risk: Low, Time: Fast, but less structured output)\n"
        "Selection: Option A --- PowerShell cmdlet gives structured table output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of scheduled tasks with name, path, and state columns.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.State -eq \'Ready\' } | Select-Object TaskName, TaskPath, State | Sort-Object TaskName | Format-Table -AutoSize"}'),

    # 3277: file_write --- create an HTML file
    _tc(3277, "Create a simple HTML page with a 'Hello World' heading",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- basic HTML boilerplate is stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with semantic HTML5 boilerplate. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute to generate HTML dynamically. (Risk: Unnecessary complexity)\n"
        "Selection: Option A --- direct file_write is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File index.html created with valid HTML5 structure.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "index.html", "content": "<!DOCTYPE html>\\n<html lang=\\"en\\">\\n<head>\\n    <meta charset=\\"UTF-8\\">\\n    <meta name=\\"viewport\\" content=\\"width=device-width, initial-scale=1.0\\">\\n    <title>Hello World</title>\\n    <style>\\n        body { font-family: sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: #1a1a2e; color: #eaeaea; }\\n    </style>\\n</head>\\n<body>\\n    <h1>Hello World</h1>\\n</body>\\n</html>\\n"}'),

    # 3278: shell --- extract a zip file
    _tc(3278, "Extract the archive project.zip to my Desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Expand-Archive syntax is standard PowerShell\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Expand-Archive. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with Python zipfile. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- native PowerShell cmdlet is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Archive extracted to Desktop/project directory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Expand-Archive -Path project.zip -DestinationPath C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\project -Force"}'),

    # 3279: multi-step --- pip freeze then save
    _tc(3279, "Save my current pip packages to a requirements file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell pip freeze to capture current packages. (Risk: Low, Time: Fast)\n"
        "Option B: shell pip list and manually format. (Risk: Low, but extra work)\n"
        "Selection: Option A --- pip freeze outputs in requirements.txt format directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of installed packages with pinned versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip freeze"}'),
]
