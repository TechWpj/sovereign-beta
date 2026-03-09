"""Round 5 --- Error Recovery (Unhappy Path) SFT Examples (Batch 02).

More failed OBSERVATION scenarios: network errors, encoding issues, resource conflicts,
unexpected output formats. Model must diagnose via [ERROR DELTA] and adapt.

Nums 4020-4039 (20 examples).
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4020: JSON parse error in code --- fix malformed JSON
    _mt(4020, "Parse this JSON file: data.json",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- JSON file may have formatting issues.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read file first, then parse. (Risk: low, Time: moderate)\n"
        "Option B: Parse directly with code_execute. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- read first to inspect contents.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON file contents.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "data.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"users": [{"name": "Alice", "age": 30,}, {"name": "Bob" "age": 25}]}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. JSON is malformed --- trailing comma after 30 and missing comma between Bob fields.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix the JSON manually and parse with code_execute. (Risk: low)\n"
        "Option B: Use a lenient JSON parser. (Risk: low)\n"
        "Selection: Option A --- fix the known issues and parse.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Corrected JSON parses and prints user data.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\n# Fix the malformed JSON: remove trailing comma, add missing comma\\nraw = \'{\\\"users\\\": [{\\\"name\\\": \\\"Alice\\\", \\\"age\\\": 30}, {\\\"name\\\": \\\"Bob\\\", \\\"age\\\": 25}]}\'\\ndata = json.loads(raw)\\nfor u in data[\\\"users\\\"]:\\n    print(f\\\"{u[\\\'name\\\']}: {u[\\\'age\\\']} years old\\\")"}'),

    # 4021: winget install fails --- package ID mismatch
    _mt(4021, "Install 7-Zip",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- 7-Zip is a common package.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Install with display name via software_control. (Risk: medium, Time: fast)\n"
        "Option B: Search for exact package ID first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try direct name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 7-Zip installs successfully.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "7-Zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No package found matching '7-Zip'. Multiple matches: 7zip.7zip, 7zip.7zip.Alpha<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. winget requires the exact package ID, not the display name.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use exact ID 7zip.7zip. (Risk: none)\n"
        "Option B: Use Alpha version. (Risk: medium)\n"
        "Selection: Option A --- stable release.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 7zip.7zip installs successfully.\n\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "7zip.7zip"}<|im_end|>'),

    # 4022: screen_interact --- coordinates out of bounds
    _mt(4022, "Click at the bottom-right corner of my secondary monitor",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- secondary monitor layout is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Estimate coordinates based on 4K resolution. (Risk: high, Time: fast)\n"
        "Option B: Query display configuration first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt with 4K assumption.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Click registers at bottom-right of secondary monitor.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 3840, "y": 2160}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Coordinates (3840, 2160) are outside the virtual screen bounds (0,0)-(3840,1080).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Screen height is 1080, not 2160. Monitors are side-by-side, not stacked.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Adjust Y to 1060 (near bottom of 1080 height). (Risk: low)\n"
        "Option B: Query exact display bounds. (Risk: low)\n"
        "Selection: Option A --- use corrected coordinates within bounds.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Click at (3820, 1060) lands on secondary monitor bottom-right.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "click", "x": 3820, "y": 1060}<|im_end|>'),

    # 4023: shell --- access denied running admin command
    _mt(4023, "Clear the DNS cache",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- DNS flush may require elevation.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run ipconfig /flushdns. (Risk: medium, Time: fast)\n"
        "Option B: Use PowerShell Clear-DnsClientCache. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- classic approach.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DNS cache flushed successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ipconfig /flushdns"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: The requested operation requires elevation (Run as administrator).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. ipconfig /flushdns requires administrator privileges.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch elevated PowerShell to run Clear-DnsClientCache. (Risk: low)\n"
        "Option B: Use Start-Process with -Verb RunAs. (Risk: low)\n"
        "Selection: Option A --- Start-Process with elevation.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: DNS cache cleared via elevated process.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Process powershell -ArgumentList \\"Clear-DnsClientCache\\" -Verb RunAs -Wait"}<|im_end|>'),

    # 4024: web_search --- rate limited
    _mt(4024, "Search for the latest GPU benchmarks",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- need current data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Web search for benchmarks. (Risk: low, Time: fast)\n"
        "Option B: Fetch known benchmark sites directly. (Risk: low, Time: fast)\n"
        "Selection: Option A --- web search is broadest.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent GPU benchmark comparison articles.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest GPU benchmarks 2025 comparison", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Rate limit exceeded. Please wait before making another request.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Search API rate limited.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check memory for cached benchmark data. (Risk: low)\n"
        "Option B: Wait and retry search. (Risk: low)\n"
        "Selection: Option A --- memory_search may have recent results.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Memory search may return previously cached benchmark info.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "GPU benchmark comparison performance"}<|im_end|>'),

    # 4025: container_control --- container doesn't exist
    _mt(4025, "Start the mysql container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- container may not exist.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Start the named container. (Risk: medium, Time: fast)\n"
        "Option B: List containers first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt start directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: mysql container starts.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "start", "target": "mysql"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No such container: mysql<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No container named mysql exists --- need to create it.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Create and run a new mysql container. (Risk: low)\n"
        "Option B: Ask user for configuration. (Risk: low)\n"
        "Selection: Option A --- create with sensible defaults.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: mysql container created and running on port 3306.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name mysql -e MYSQL_ROOT_PASSWORD=root -p 3306:3306 mysql:8"}<|im_end|>'),

    # 4026: file_read --- binary file, can't display
    _mt(4026, "Show me what's in screenshot.png",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- PNG is binary, file_read may not display it.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read file with file_read. (Risk: medium, Time: fast)\n"
        "Option B: Use verify_screen to analyze the image. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt file_read first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: file_read fails on binary content.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "screenshot.png"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Cannot display binary file contents. File is a PNG image (2.4 MB).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. PNG is binary --- file_read can only handle text.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use verify_screen to analyze the image via VLM. (Risk: low)\n"
        "Option B: Open the image with a viewer. (Risk: low)\n"
        "Selection: Option A --- verify_screen provides text description.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VLM describes the image contents.\n\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"question": "Describe the contents of the image at screenshot.png in detail."}<|im_end|>'),

    # 4027: shell --- PowerShell cmdlet returns error for missing module
    _mt(4027, "Check my Exchange mailbox status",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- Exchange cmdlets are rarely available locally.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run Get-Mailbox cmdlet. (Risk: high, Time: fast)\n"
        "Option B: Open Outlook or webmail instead. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the cmdlet.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Get-Mailbox may fail if Exchange module is not installed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Mailbox -Identity treyd"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Get-Mailbox : The term \'Get-Mailbox\' is not recognized. The Exchange module is not installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Exchange PowerShell module is not installed --- this is a local PC, not an Exchange server.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The Exchange PowerShell module isn't installed on this machine --- that cmdlet is only available on Exchange servers or systems with the Exchange Management Tools. If you need to check your email, I can open Outlook or navigate to your webmail in the browser instead.<|im_end|>"),

    # 4028: code_execute --- recursion depth exceeded
    _mt(4028, "Calculate factorial of 5000",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- factorial is well-defined.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Recursive function. (Risk: high, Time: fast)\n"
        "Option B: Use math.factorial. (Risk: low, Time: fast)\n"
        "Selection: Option A --- classic approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "Python default recursion limit is 1000. 5000 will exceed it.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RecursionError for depth > 1000.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def factorial(n):\\n    if n <= 1: return 1\\n    return n * factorial(n-1)\\nprint(factorial(5000))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: RecursionError: maximum recursion depth exceeded in comparison<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Python recursion limit is 1000, far below 5000.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use math.factorial (C implementation, no recursion limit). (Risk: none)\n"
        "Option B: Increase recursion limit with sys.setrecursionlimit. (Risk: medium)\n"
        "Selection: Option A --- math.factorial handles arbitrary sizes.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns factorial with digit count.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nresult = math.factorial(5000)\\nprint(f\\\"Factorial of 5000 has {len(str(result))} digits\\\")\\nprint(f\\\"First 50 digits: {str(result)[:50]}...\\\")"}'),

    # 4029: web_fetch --- connection timeout
    _mt(4029, "Fetch the content from https://slow-api.example.com/data",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- unknown API endpoint.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fetch with web_fetch. (Risk: medium, Time: depends on server)\n"
        "Option B: Use shell curl with extended timeout. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try standard fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: API returns data or timeout.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://slow-api.example.com/data", "extract_text": true}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Connection timed out after 10 seconds.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Default 10s timeout too short for this slow API.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use curl with 30s timeout. (Risk: low)\n"
        "Option B: Retry web_fetch with timeout param. (Risk: low)\n"
        "Selection: Option A --- shell curl gives more control over timeout.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: curl with 30s timeout returns API response.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sS --max-time 30 https://slow-api.example.com/data", "timeout": 60}<|im_end|>'),

    # 4030: memory_search --- no results found
    _mt(4030, "What did we discuss about quantum computing?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- no session data on this topic.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search stored memories. (Risk: low, Time: fast)\n"
        "Option B: Search with broader terms. (Risk: low, Time: fast)\n"
        "Selection: Option A --- exact topic search first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Memory returns previous quantum computing discussions.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "quantum computing discussion"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No matching memories found for query: quantum computing discussion<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No stored memories about quantum computing.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I don't have any stored memories about quantum computing --- it seems we haven't discussed that topic before. Would you like me to research it now? I can search the web for the latest developments in quantum computing.<|im_end|>"),

    # 4031: shell --- python script fails with traceback
    _mt(4031, "Run my data processing script: python process_data.py",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- script success depends on dependencies and input files.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the script directly. (Risk: medium, Time: fast)\n"
        "Option B: Read the script first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- user requested execution.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Script runs and processes data.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python process_data.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Traceback (most recent call last):\n  File \"process_data.py\", line 12, in <module>\n    df = pd.read_csv(\"input.csv\")\nFileNotFoundError: [Errno 2] No such file or directory: 'input.csv'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Script expects input.csv at line 12 but the file does not exist.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search for CSV files to find the correct input. (Risk: low)\n"
        "Option B: Ask user for the input file. (Risk: low)\n"
        "Selection: Option A --- check what CSV files exist.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Shows available CSV files in the directory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem *.csv | Select-Object Name, Length, LastWriteTime"}<|im_end|>'),

    # 4032: browser_interact --- no browser session
    _mt(4032, "Click the search button in Chrome",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- browser session state unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Click the submit button directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if browser is active first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt the click.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Button clicked in active browser.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button[type=submit]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No active browser session. Launch a browser first.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No browser session is active.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Chrome first. (Risk: low)\n"
        "Option B: Ask user which browser. (Risk: low)\n"
        "Selection: Option A --- user mentioned Chrome.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "chrome"}<|im_end|>'),

    # 4033: system_control --- process already running
    _mt(4033, "Open Discord",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord launch is straightforward.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Discord. (Risk: low, Time: fast)\n"
        "Option B: Check if already running. (Risk: low, Time: fast)\n"
        "Selection: Option A --- direct launch.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord window opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "discord"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Discord is already running (PID 14523). Window brought to foreground.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Discord was already running and brought to foreground.\n\n"
        "ANSWER: Discord is already running and I've brought it to the foreground for you.<|im_end|>"),

    # 4034: clipboard --- empty clipboard
    _mt(4034, "Paste what's on my clipboard",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- clipboard state is ephemeral.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read clipboard with paste action. (Risk: low, Time: fast)\n"
        "Option B: No alternative needed. (Risk: n/a)\n"
        "Selection: Option A --- direct clipboard read.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns clipboard text content.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clipboard is empty.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Clipboard has no content.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Your clipboard is currently empty --- there's nothing copied to paste. Would you like me to copy something for you?<|im_end|>"),

    # 4035: code_execute --- ZeroDivisionError
    _mt(4035, "What's the average score if total is 0 and count is 0?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- 0/0 is mathematically undefined.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run code to compute 0/0. (Risk: high, Time: fast)\n"
        "Option B: Explain directly without computing. (Risk: none, Time: fast)\n"
        "Selection: Option A --- demonstrate the error.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ZeroDivisionError.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "total = 0\\ncount = 0\\navg = total / count\\nprint(f\\\"Average: {avg}\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ZeroDivisionError: division by zero<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Division by zero as expected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The average is **undefined** when the count is 0 --- you can't divide by zero. If there are no scores, there's no meaningful average to compute. In code, you'd typically handle this with a check: `avg = total / count if count > 0 else 0`.<|im_end|>"),

    # 4036: shell --- disk full when writing
    _mt(4036, "Download this large file to my hard drive",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- disk space is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Download directly. (Risk: medium, Time: slow)\n"
        "Option B: Check disk space first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt download.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File downloads to Downloads folder.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri https://example.com/large-dataset.zip -OutFile C:\\\\Users\\\\treyd\\\\Downloads\\\\large-dataset.zip"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: There is not enough space on the disk. Required: 15.2 GB, Available: 3.1 GB on C:\\\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. C: drive only has 3.1 GB free, need 15.2 GB.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check other drives with more space. (Risk: low)\n"
        "Option B: Free space on C: drive. (Risk: medium)\n"
        "Selection: Option A --- find a drive with enough space.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Lists drives with more than 16GB free.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Where-Object {$_.Free -gt 16GB} | Select-Object Name, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}"}<|im_end|>'),

    # 4037: encrypted_traffic --- host not reachable
    _mt(4037, "Analyze TLS traffic to internal.corp.local",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- .local domain suggests internal network.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Analyze TLS traffic directly. (Risk: medium, Time: moderate)\n"
        "Option B: Verify connectivity first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt analysis.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: TLS analysis shows cipher suites and certificate info.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"target": "internal.corp.local", "action": "analyze"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: DNS resolution failed for internal.corp.local. Host not found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. DNS cannot resolve .local domain --- likely requires VPN or internal DNS.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if VPN adapter is active. (Risk: low)\n"
        "Option B: Try resolving via hosts file. (Risk: low)\n"
        "Selection: Option A --- VPN is most likely required for .local domains.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Shows VPN adapter status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object {$_.InterfaceDescription -like \'*VPN*\' -or $_.InterfaceDescription -like \'*Tunnel*\'} | Select-Object Name, Status"}<|im_end|>'),

    # 4038: window_control --- window not found
    _mt(4038, "Maximize the Slack window",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Slack may not be running.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Maximize directly. (Risk: medium, Time: fast)\n"
        "Option B: Check if Slack is running first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt maximize.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Slack window maximized.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "maximize", "window_name": "Slack"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No window found with name 'Slack'. Available windows: Chrome, VS Code, Windows Terminal, File Explorer<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Slack is not running --- not among the open windows.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Launch Slack first. (Risk: low)\n"
        "Option B: Inform user Slack is not open. (Risk: none)\n"
        "Selection: Option A --- launch it since user wants to use it.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Slack launches and window appears.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "slack"}<|im_end|>'),

    # 4039: shell --- git push rejected, need to pull first
    _mt(4039, "Push my changes to GitHub",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- remote state is unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Push directly. (Risk: medium, Time: fast)\n"
        "Option B: Pull first to ensure up-to-date. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- attempt push.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Push succeeds to origin master.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git push origin master"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ! [rejected]        master -> master (non-fast-forward)\nerror: failed to push some refs\nhint: Updates were rejected because the tip of your current branch is behind its remote counterpart.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Remote has commits not in the local branch. Need to pull before pushing.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Pull with rebase then push. (Risk: low)\n"
        "Option B: Pull with merge then push. (Risk: low)\n"
        "Selection: Option A --- rebase keeps history clean.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Rebase succeeds, then push will work.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git pull --rebase origin master"}<|im_end|>'),
]
