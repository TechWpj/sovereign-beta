"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 06).

Nums 3100-3119 (20 examples).
Focus: 3-step chains, browser automation, system administration, power user workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3100: multi-step 3-chain — search, fetch, summarize via code
    _mt(3100, "Find the Wikipedia page about quantum computing and extract the key dates from it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I know quantum computing history but need precise wiki dates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for wiki URL, web_fetch content, code_execute to extract dates. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch Wikipedia directly. (Risk: Medium, need exact URL)\n"
        "Selection: Option A --- search first to get the exact URL.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search returns the Wikipedia quantum computing URL.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "quantum computing Wikipedia", "max_results": 2}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Quantum computing - Wikipedia - https://en.wikipedia.org/wiki/Quantum_computing<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- need to fetch the actual page to get precise historical dates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the Wikipedia page. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss recent milestones)\n"
        "Selection: Option A --- web_fetch the confirmed URL for accurate dates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns full text of the quantum computing Wikipedia article.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/wiki/Quantum_computing", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Quantum computing is a type of computation... In 1980 Paul Benioff... 1994 Peter Shor... 1996 Lov Grover... 2019 Google claimed quantum supremacy... 2023 IBM unveiled 1000+ qubit processor...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- dates extracted from the fetched text, formatting is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to format the key dates. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly with the dates. (Risk: Low, but code gives cleaner output)\n"
        "Selection: Option A --- code_execute provides clean formatted output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints formatted timeline of 5 key quantum computing milestones.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "dates = [\\n    (1980, \\\"Paul Benioff proposed first quantum mechanical model of a computer\\\"),\\n    (1994, \\\"Peter Shor developed Shor\'s algorithm for factoring\\\"),\\n    (1996, \\\"Lov Grover invented Grover\'s search algorithm\\\"),\\n    (2019, \\\"Google claimed quantum supremacy with Sycamore\\\"),\\n    (2023, \\\"IBM unveiled 1000+ qubit Condor processor\\\"),\\n]\\nfor year, event in dates:\\n    print(f\\\"{year}: {event}\\\")"}'),

    # 3101: shell — check firewall rules
    _tc(3101, "Show me the current Windows Firewall rules",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- firewall rules are runtime system config\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-NetFirewallRule. (Risk: Low, Time: Fast)\n"
        "Option B: shell netsh advfirewall. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell cmdlet gives structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of enabled firewall rules with name, direction, and action.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule -Enabled True | Select-Object DisplayName, Direction, Action -First 20 | Format-Table -AutoSize"}'),

    # 3102: system_control — launch Spotify
    _tc(3102, "Play some music, open Spotify",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Spotify is a known application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch spotify. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process spotify. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify application opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "spotify"}'),

    # 3103: code_execute — text analysis
    _tc(3103, "Count the word frequency in this text: 'the quick brown fox jumps over the lazy dog the fox'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Counter-based word frequency is core Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with collections.Counter. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer by manual count. (Risk: Low, but code is verifiable)\n"
        "Selection: Option A --- Counter gives exact, sorted frequency counts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints word frequencies, 'the' with count 3 at the top.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from collections import Counter\\ntext = \\\"the quick brown fox jumps over the lazy dog the fox\\\"\\nfreq = Counter(text.lower().split())\\nfor word, count in freq.most_common():\\n    print(f\\\"{word}: {count}\\\")"}'),

    # 3104: file_write — create an HTML page
    _tc(3104, "Create a simple HTML page with a heading and a paragraph",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- basic HTML5 boilerplate is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a complete HTML5 document. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute to generate HTML. (Risk: Low, unnecessary indirection)\n"
        "Selection: Option A --- file_write directly creates the file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: index.html created with valid HTML5 structure.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "index.html", "content": "<!DOCTYPE html>\\n<html lang=\\\"en\\\">\\n<head>\\n    <meta charset=\\\"UTF-8\\\">\\n    <meta name=\\\"viewport\\\" content=\\\"width=device-width, initial-scale=1.0\\\">\\n    <title>My Page</title>\\n</head>\\n<body>\\n    <h1>Welcome</h1>\\n    <p>This page was created by Sovereign Titan.</p>\\n</body>\\n</html>"}'),

    # 3105: multi-step — screenshot then interact
    _mt(3105, "Find the close button on the popup and click it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- popup location and close button position are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: verify_screen to locate close button, then screen_interact click. (Risk: Low, Time: Fast)\n"
        "Option B: ui_inspect to find button element. (Risk: Low, but popup may not have named controls)\n"
        "Selection: Option A --- verify_screen with VLM can locate the X button visually.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: verify_screen identifies the popup and provides close button coordinates.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Is there a popup or dialog visible? Where is the close button or X button located? Give pixel coordinates."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Yes, there is a popup dialog in the center of the screen. The X close button is at approximately (820, 230).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- VLM provided coordinates (820, 230), clicking is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact click at (820, 230). (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact hotkey Alt+F4. (Risk: Medium, may close wrong window)\n"
        "Selection: Option A --- click at confirmed coordinates is most precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Popup close button clicked, dialog dismissed.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 820, "y": 230}<|im_end|>'),

    # 3106: shell — pip install a package
    _tc(3106, "Install the requests library for Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- pip install requests is a standard command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell pip install requests. (Risk: Low, Time: Seconds)\n"
        "Option B: software_control. (Risk: Low, but pip is more direct for Python packages)\n"
        "Selection: Option A --- pip is the standard Python package installer.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Requests library installed or already-satisfied message.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install requests"}'),

    # 3107: calculator — trigonometry
    _tc(3107, "What's the sine of 45 degrees?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- sin(45) = sqrt(2)/2 is a fundamental trig identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator sin(radians(45)). (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with math.sin. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator handles trig functions directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately 0.7071 (sqrt(2)/2).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "sin(radians(45))"}'),

    # 3108: web_search — event lookup
    _tc(3108, "When is the next solar eclipse?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I may know upcoming eclipses but dates require verification\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for next solar eclipse date. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, dates may be inaccurate)\n"
        "Selection: Option A --- web_search gives verified date and location.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 3 results with the next solar eclipse date, type, and visibility.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "next solar eclipse date 2025 2026", "max_results": 3}'),

    # 3109: container_control — stop a container
    _tc(3109, "Stop the redis Docker container",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- redis container may or may not be running\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control stop redis. (Risk: Low, Time: Seconds)\n"
        "Option B: shell docker stop redis. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- container_control provides structured error handling.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Redis container stopped or error if not running.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "stop", "target": "redis"}'),

    # 3110: multi-step — check processes, find heavy one, answer
    _mt(3110, "My computer is slow. Find the process using the most CPU and kill it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process CPU usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-Process sorted by CPU to identify the hog. (Risk: Low, Time: Fast)\n"
        "Option B: system_map processes. (Risk: Low, less detailed CPU info)\n"
        "Selection: Option A --- Get-Process with CPU sort gives precise identification.\n\n"
        "[INTEGRITY CHECK]\n"
        "Killing the top CPU process blindly is risky. Should check if it's a critical process first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 5 processes sorted by CPU time with PID and memory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 Id, ProcessName, CPU, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,0)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:   Id ProcessName         CPU  MemMB\n  -- -----------         ---  -----\n8432 chrome          2847.5  1240\n5120 msedgewebview   1203.2   890\n3344 python           542.1   350\n1024 explorer          98.7   120\n 756 svchost           45.2    80<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome is the top CPU hog but may contain important tabs\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Kill Chrome immediately. (Risk: High, user may lose unsaved work)\n"
        "Option B: Report findings and ask user before killing. (Risk: Low, safe)\n"
        "Selection: Option B --- killing a browser with active tabs requires user confirmation.\n\n"
        "[INTEGRITY CHECK]\n"
        "Chrome often accumulates CPU over long sessions. Killing it may lose unsaved form data or tabs.\n\n"
        "ANSWER: The biggest CPU consumer is **Chrome** (PID 8432) using 2847.5 seconds of CPU time and 1.2 GB of memory. Second is Edge WebView at 1203s. Would you like me to kill Chrome, or would you prefer to close some tabs manually?<|im_end|>"),

    # 3111: shell — network adapter info
    _tc(3111, "Show me my network adapter details",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network adapter state is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-NetAdapter for active adapters. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query. (Risk: Low, less detailed)\n"
        "Selection: Option A --- Get-NetAdapter gives name, speed, and MAC for each adapter.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns active network adapters with name, description, link speed, and MAC.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object Status -eq Up | Select-Object Name, InterfaceDescription, LinkSpeed, MacAddress"}'),

    # 3112: file_delete — remove a directory
    _tc(3112, "Delete the old_backups folder from my Desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- path is user-specified, folder may or may not exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete with recursive. (Risk: Low, Time: Seconds)\n"
        "Option B: shell Remove-Item -Recurse. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- file_delete handles recursive directory removal.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: old_backups directory deleted or error if not found.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\old_backups", "recursive": true}'),

    # 3113: academic_search — find medical papers
    _tc(3113, "Find recent research papers on mRNA vaccine technology",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know mRNA concepts but recent papers need live search\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on PubMed for mRNA vaccines. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for papers. (Risk: Low, less focused)\n"
        "Selection: Option A --- PubMed is the dedicated biomedical research database.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent PubMed papers on mRNA vaccine technology advances.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "mRNA vaccine technology advances 2024", "source": "pubmed"}'),

    # 3114: web_fetch — API call
    _tc(3114, "Fetch the JSON from https://api.github.com/users/torvalds",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I know Torvalds' profile exists but API data is runtime\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the GitHub API endpoint. (Risk: Low, Time: Fast)\n"
        "Option B: shell curl. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- web_fetch is the dedicated URL fetching tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with Torvalds' GitHub profile: login, repos, followers.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.github.com/users/torvalds", "extract_text": true}'),

    # 3115: code_execute — matrix multiplication
    _tc(3115, "Multiply these two matrices: [[1,2],[3,4]] and [[5,6],[7,8]]",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- 2x2 matrix multiplication is core linear algebra\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with nested list comprehension. (Risk: Zero, Time: Instant)\n"
        "Option B: calculator. (Risk: High, cannot handle matrices)\n"
        "Selection: Option A --- code_execute handles matrix operations natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints [[19, 22], [43, 50]].\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "a = [[1,2],[3,4]]\\nb = [[5,6],[7,8]]\\nresult = [[sum(a[i][k]*b[k][j] for k in range(2)) for j in range(2)] for i in range(2)]\\nfor row in result:\\n    print(row)"}'),

    # 3116: window_control — close a window
    _tc(3116, "Close the Calculator app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window_control close is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control close Calculator. (Risk: Low, Time: Instant)\n"
        "Option B: system_control kill calc. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- window_control sends a graceful close.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator window closed.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "close", "window_name": "Calculator"}'),

    # 3117: shell — check disk health
    _tc(3117, "Check the health of my hard drives",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk health is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-PhysicalDisk for health status. (Risk: Low, Time: Fast)\n"
        "Option B: shell wmic diskdrive. (Risk: Low, deprecated in newer Windows)\n"
        "Selection: Option A --- Get-PhysicalDisk is the modern PowerShell approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns disk names, media types, health status, and sizes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,0)}}"}'),

    # 3118: system_map — process list
    _tc(3118, "What processes are running on my system?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running processes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map query_type=processes. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-Process. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map provides structured process listing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of running processes with names, PIDs, and resource usage.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "processes"}'),

    # 3119: calculator — area of a circle
    _tc(3119, "What's the area of a circle with radius 7.5?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- A = pi*r^2 is a fundamental geometric identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator pi * 7.5^2. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with math.pi. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator handles arithmetic directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately 176.71.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "3.14159265 * 7.5 ** 2"}'),
]
