"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 11).

Nums 3200-3219 (20 examples).
Focus: security tools, academic search, memory operations, multi-step workflows.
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

    # 3200: memory_search — recall previous conversation
    _tc(3200, "What did we talk about yesterday regarding the API redesign?",
        "THOUGHT: G:recall API redesign conversation | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "API redesign discussion", "time_range": "yesterday"}'),

    # 3201: academic_search — research paper lookup
    _tc(3201, "Find recent papers on transformer attention mechanisms",
        "THOUGHT: G:transformer attention papers | OK | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "transformer attention mechanism improvements 2025", "max_results": 5}'),

    # 3202: ids_scan — run intrusion detection
    _tc(3202, "Run a quick intrusion detection scan",
        "THOUGHT: G:IDS scan | OK | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"scan_type": "quick"}'),

    # 3203: encrypted_traffic — analyze TLS connections
    _tc(3203, "Check for any suspicious encrypted traffic on my network",
        "THOUGHT: G:analyze encrypted traffic | OK | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze", "interface": "default"}'),

    # 3204: external_ai — ask Claude for code review
    _tc(3204, "Ask Claude to review this function: def add(a, b): return a + b",
        "THOUGHT: G:Claude code review | OK | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review this Python function for correctness, edge cases, and best practices:\\n\\ndef add(a, b):\\n    return a + b"}'),

    # 3205: shell — check system uptime
    _tc(3205, "How long has my computer been running?",
        "THOUGHT: G:system uptime | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3206: multi-step — search memories then web
    _mt(3206, "Remind me what I learned about Rust lifetimes, and if I haven't studied it, look it up",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recall Rust lifetimes | N:check memory first | T:memory_search S:1/2\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Rust lifetimes"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No relevant memories found for 'Rust lifetimes'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:search web for Rust lifetimes | H:no memory found | T:web_search S:2/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust lifetimes explained simply", "max_results": 5}<|im_end|>'),

    # 3207: code_execute — data analysis
    _tc(3207, "Calculate the mean and standard deviation of these numbers: 12, 15, 18, 22, 25, 30, 35",
        "THOUGHT: G:mean and std of numbers | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import statistics\\ndata = [12, 15, 18, 22, 25, 30, 35]\\nmean = statistics.mean(data)\\nstdev = statistics.stdev(data)\\nprint(f\\"Mean: {mean:.2f}\\")\\nprint(f\\"Std Dev: {stdev:.2f}\\")\\nprint(f\\"Min: {min(data)}, Max: {max(data)}\\")\\nprint(f\\"Count: {len(data)}\\")" }'),

    # 3208: port_scanner — scan specific ports
    _tc(3208, "Scan localhost for common web server ports",
        "THOUGHT: G:scan localhost web ports | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "80,443,3000,5000,8000,8080,8443"}'),

    # 3209: file_write — create a batch script
    _tc(3209, "Create a batch script to restart my development servers",
        "THOUGHT: G:write server restart batch | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "restart_servers.bat", "content": "@echo off\\necho Stopping existing servers...\\ntaskkill /F /IM node.exe 2>nul\\ntaskkill /F /IM python.exe 2>nul\\necho Waiting for cleanup...\\ntimeout /t 2 /nobreak >nul\\necho Starting backend...\\nstart \\"Backend\\" cmd /k \\"cd C:\\\\Users\\\\treyd\\\\projects\\\\backend && python -m uvicorn main:app --port 8000\\"\\necho Starting frontend...\\nstart \\"Frontend\\" cmd /k \\"cd C:\\\\Users\\\\treyd\\\\projects\\\\frontend && npm run dev\\"\\necho All servers started.\\n"}'),

    # 3210: system_map — CPU information
    _tc(3210, "What CPU do I have?",
        "THOUGHT: G:CPU info | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "cpu"}'),

    # 3211: browser_interact — click a button
    _tc(3211, "Click the 'Submit' button on the webpage",
        "THOUGHT: G:click Submit button | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "selector": "button[type=submit], button:has-text(Submit), input[type=submit]"}'),

    # 3212: shell — network adapter info
    _tc(3212, "Show me my network adapters and their IP addresses",
        "THOUGHT: G:network adapter IPs | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -ne \'127.0.0.1\' } | Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table -AutoSize"}'),

    # 3213: ANSWER — explain CORS
    _tc(3213, "What is CORS and why does it cause errors?",
        "THOUGHT: G:explain CORS | conceptual, no tool needed\n"
        "ANSWER: **CORS** (Cross-Origin Resource Sharing) is a browser security mechanism that blocks web pages from making requests to a different domain than the one serving the page. If your frontend at `localhost:3000` calls an API at `localhost:8000`, the browser blocks it unless the API sends back `Access-Control-Allow-Origin` headers. Fix it by configuring your backend to include the correct CORS headers — in FastAPI, use `CORSMiddleware`; in Express, use the `cors` package."),

    # 3214: multi-step — 3-step: search → fetch → save
    _mt(3214, "Find the Python PEP 8 style guide, download it, and save a summary",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find PEP 8 | N:URL | T:web_search S:1/3\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PEP 8 Python style guide official", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. PEP 8 – Style Guide for Python Code | peps.python.org - https://peps.python.org/pep-0008/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch PEP 8 content | H:url=peps.python.org/pep-0008/ | T:web_fetch S:2/3\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://peps.python.org/pep-0008/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: PEP 8 – Style Guide for Python Code. Use 4 spaces per indentation level. Limit lines to 79 characters. Use blank lines to separate functions and classes. Imports should be on separate lines. Use spaces around operators. Use docstrings for all public modules, functions, classes, and methods.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:save PEP 8 summary | H:key points extracted | T:file_write S:3/3\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "pep8_summary.txt", "content": "PEP 8 — Python Style Guide Summary\\n===================================\\n\\n1. Indentation: 4 spaces (no tabs)\\n2. Line length: 79 characters max\\n3. Blank lines: 2 between top-level definitions, 1 between methods\\n4. Imports: one per line, grouped (stdlib, third-party, local)\\n5. Whitespace: spaces around operators, after commas\\n6. Docstrings: required for all public modules, functions, classes\\n7. Naming: snake_case for functions/variables, PascalCase for classes\\n8. Comments: complete sentences, update when code changes\\n\\nSource: https://peps.python.org/pep-0008/\\n"}<|im_end|>'),

    # 3215: user_credentials — store an API key
    _tc(3215, "Save my OpenAI API key: sk-abc123def456",
        "THOUGHT: G:store OpenAI API key | OK | T:user_credentials\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "store", "service": "openai", "key": "api_key", "value": "sk-abc123def456"}'),

    # 3216: shell — disk health check
    _tc(3216, "Check the health of my hard drives",
        "THOUGHT: G:disk health SMART status | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}} | Format-Table -AutoSize"}'),

    # 3217: software_control — install a package
    _tc(3217, "Install Visual Studio Code",
        "THOUGHT: G:install VS Code via winget | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "Microsoft.VisualStudioCode"}'),

    # 3218: code_execute — regex extraction
    _tc(3218, "Extract all email addresses from this text: Contact us at support@example.com or sales@company.org for more info",
        "THOUGHT: G:extract emails from text | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\ntext = \\"Contact us at support@example.com or sales@company.org for more info\\"\\nemails = re.findall(r\\"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}\\", text)\\nfor e in emails:\\n    print(e)"}'),

    # 3219: clock — current time
    _tc(3219, "What time is it?",
        "THOUGHT: G:current time | OK | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),
]
