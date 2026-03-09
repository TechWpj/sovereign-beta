"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 17).

Nums 3320-3339 (20 examples).
Focus: sysadmin tasks, media handling, workspace setup, productivity.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3320: shell --- check if a Windows feature is enabled
    _tc(3320, "Is Hyper-V enabled on my system?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Windows feature state is system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-WindowsOptionalFeature. (Risk: Low, Time: Fast)\n"
        "Option B: shell checking registry keys. (Risk: Low, but less reliable)\n"
        "Selection: Option A --- PowerShell cmdlet is the official way to check features.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Hyper-V feature name and Enabled/Disabled state.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V | Select-Object FeatureName, State"}'),

    # 3321: code_execute --- word frequency counter
    _tc(3321, "Count word frequencies in the text: 'the cat sat on the mat the cat'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Counter is a core Python stdlib pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with collections.Counter. (Risk: Zero, Time: Fast)\n"
        "Option B: code_execute with manual dict counting. (Risk: Low, but unnecessary)\n"
        "Selection: Option A --- Counter.most_common() is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 'the: 3, cat: 2, sat: 1, on: 1, mat: 1'.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from collections import Counter\\ntext = \\"the cat sat on the mat the cat\\"\\nfreqs = Counter(text.split())\\nfor word, count in freqs.most_common():\\n    print(f\\"{word}: {count}\\")"}'),

    # 3322: system_control --- open Star Citizen
    _tc(3322, "Launch Star Citizen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Star Citizen launches via RSI Launcher\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch RSI Launcher. (Risk: Low, Time: Fast)\n"
        "Option B: shell searching for RSI Launcher executable. (Risk: Medium, path varies)\n"
        "Selection: Option A --- system_control resolves app names via AppDiscovery.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: RSI Launcher opens, which then launches Star Citizen.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "RSI Launcher"}'),

    # 3323: shell --- list all network shares
    _tc(3323, "Show me all network shares on this computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network shares are system-specific configuration\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-SmbShare. (Risk: Low, Time: Fast)\n"
        "Option B: shell with net share. (Risk: Low, Time: Fast, but less structured)\n"
        "Selection: Option A --- PowerShell cmdlet gives clean table output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of SMB shares with name, path, and description.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-SmbShare | Select-Object Name, Path, Description | Format-Table -AutoSize"}'),

    # 3324: file_write --- create a Python logging config
    _tc(3324, "Create a logging configuration file for Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Python logging.conf format is stable and well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with INI-style logging config. (Risk: Low, Time: Fast)\n"
        "Option B: file_write with YAML logging config. (Risk: Low, but needs pyyaml)\n"
        "Selection: Option A --- INI format works with stdlib logging.config.fileConfig.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File logging.conf created with root logger, console handler, and file handler.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "logging.conf", "content": "[loggers]\\nkeys=root\\n\\n[handlers]\\nkeys=console,file\\n\\n[formatters]\\nkeys=standard\\n\\n[logger_root]\\nlevel=INFO\\nhandlers=console,file\\n\\n[handler_console]\\nclass=StreamHandler\\nlevel=INFO\\nformatter=standard\\nargs=(sys.stdout,)\\n\\n[handler_file]\\nclass=FileHandler\\nlevel=DEBUG\\nformatter=standard\\nargs=(\'app.log\', \'a\')\\n\\n[formatter_standard]\\nformat=%(asctime)s [%(levelname)s] %(name)s: %(message)s\\ndatefmt=%Y-%m-%d %H:%M:%S\\n"}'),

    # 3325: multi-step --- check disk usage and clean
    _tc(3325, "My disk is getting full. What can I clean up?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to check temp, downloads, and recycle bin sizes. (Risk: Low, Time: Fast)\n"
        "Option B: shell with TreeSize or WinDirStat. (Risk: Medium, external tools may not exist)\n"
        "Selection: Option A --- built-in PowerShell queries need no external tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns sizes of temp folder, downloads, and recycle bin item count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$temp = (Get-ChildItem $env:TEMP -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1MB; $downloads = (Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1MB; $recycle = (New-Object -ComObject Shell.Application).NameSpace(0x0a).Items() | Measure-Object | Select-Object -ExpandProperty Count; echo \\"Temp: $([math]::Round($temp,1)) MB\\"; echo \\"Downloads: $([math]::Round($downloads,1)) MB\\"; echo \\"Recycle Bin: $recycle items\\""}'),

    # 3326: ANSWER --- explain WebAssembly
    _tc(3326, "What is WebAssembly?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- WebAssembly is a stable W3C standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for latest WASM developments. (Risk: Unnecessary for concept explanation)\n"
        "Selection: Option A --- WASM fundamentals are well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **WebAssembly (WASM)** is a binary instruction format that runs in web browsers at near-native speed. It's a compilation target --- you write code in C, C++, Rust, or Go, compile it to WASM, and it runs in the browser alongside JavaScript.\n\nUse cases: browser-based games (Unreal Engine), image/video editing (Figma, Photoshop), scientific simulations, and running existing C/C++ codebases in the browser. It doesn't replace JavaScript --- they work together. JavaScript handles DOM manipulation and UI, while WASM handles compute-intensive operations 10-100x faster than JS."),

    # 3327: shell --- check user account details
    _tc(3327, "Show me my Windows user account details",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user account details are system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-LocalUser. (Risk: Low, Time: Fast)\n"
        "Option B: shell with whoami /all. (Risk: Low, Time: Fast, but verbose)\n"
        "Selection: Option A --- Get-LocalUser gives clean structured output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns username, enabled status, last logon, and password last set.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-LocalUser $env:USERNAME | Select-Object Name, Enabled, LastLogon, PasswordLastSet, AccountExpires | Format-List"}'),

    # 3328: code_execute --- Fibonacci with memoization
    _tc(3328, "Calculate the 50th Fibonacci number",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- Fibonacci is a deterministic mathematical sequence\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with lru_cache memoized recursion. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator with closed-form Binet's formula. (Risk: Low, but loses precision at n=50)\n"
        "Selection: Option A --- memoized recursion gives exact integer result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns F(50) = 12,586,269,025.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from functools import lru_cache\\n\\n@lru_cache(maxsize=None)\\ndef fib(n):\\n    if n <= 1: return n\\n    return fib(n-1) + fib(n-2)\\n\\nresult = fib(50)\\nprint(f\\"F(50) = {result:,}\\")"}'),

    # 3329: browser_interact --- extract page title
    _tc(3329, "What page is open in my browser right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- browser state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact with get_title. (Risk: Low, Time: Fast)\n"
        "Option B: window_control list to find browser title. (Risk: Low, but less detail)\n"
        "Selection: Option A --- browser_interact directly queries the page.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the title of the currently active browser tab.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "get_title"}'),

    # 3330: shell --- Windows features list
    _tc(3330, "What optional Windows features are installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed features are system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-WindowsOptionalFeature filtered to Enabled. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with DISM /Online /Get-Features. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- PowerShell cmdlet gives structured, sortable output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns alphabetized list of enabled Windows features.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WindowsOptionalFeature -Online | Where-Object State -eq Enabled | Select-Object FeatureName | Sort-Object FeatureName | Format-Table -AutoSize"}'),

    # 3331: calculator --- mortgage payment
    _tc(3331, "What's the monthly payment on a $350,000 mortgage at 6.5% for 30 years?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- mortgage formula M=P[r(1+r)^n]/[(1+r)^n-1] is fixed math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with the amortization formula. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with numpy_financial. (Risk: Low, external dependency)\n"
        "Selection: Option A --- single arithmetic expression.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately $2,212 per month.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "350000 * (0.065/12 * (1 + 0.065/12)**360) / ((1 + 0.065/12)**360 - 1)"}'),

    # 3332: file_read --- check .gitignore
    _tc(3332, "What's in my .gitignore?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file exists at known path, but contents are user-specific\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read the .gitignore. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Content. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns gitignore patterns for Python, IDE, models, and env files.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.gitignore"}'),

    # 3333: multi-step --- find and open a file
    _tc(3333, "Find and open the README.md in my project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- README likely exists but need to confirm path\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to search for README.md, then system_control to open. (Risk: Low, Time: Moderate)\n"
        "Option B: system_control to open a guessed path. (Risk: Medium, path might be wrong)\n"
        "Selection: Option A --- search first to confirm the exact location.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: README.md found at the project root.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Filter README.md -Recurse -File | Select-Object -First 1 FullName"}'),

    # 3334: dns_intel --- check domain records
    _tc(3334, "Show me the A records for cloudflare.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- DNS records can change, need live query\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel with A record lookup. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Resolve-DnsName. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the dedicated DNS tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Cloudflare's anycast IPs (104.16.x.x range).\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "cloudflare.com", "record_type": "A"}'),

    # 3335: code_execute --- URL parser
    _tc(3335, "Parse this URL into its components: https://api.example.com:8443/v2/users?page=3&limit=20#section",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- urlparse is a stable stdlib function\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib.parse.urlparse. (Risk: Zero, Time: Fast)\n"
        "Option B: Answer by manually decomposing. (Risk: Low, but code is more precise)\n"
        "Selection: Option A --- urlparse handles all edge cases correctly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns scheme=https, host=api.example.com, port=8443, path=/v2/users, query params, fragment=section.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from urllib.parse import urlparse, parse_qs\\nurl = \\"https://api.example.com:8443/v2/users?page=3&limit=20#section\\"\\np = urlparse(url)\\nprint(f\\"Scheme: {p.scheme}\\")\\nprint(f\\"Host: {p.hostname}\\")\\nprint(f\\"Port: {p.port}\\")\\nprint(f\\"Path: {p.path}\\")\\nprint(f\\"Query: {parse_qs(p.query)}\\")\\nprint(f\\"Fragment: {p.fragment}\\")"}'),

    # 3336: window_control --- snap window to left half
    _tc(3336, "Move VS Code to the left half of my screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window_control snap actions are well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control snap_left for VS Code. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact with Win+Left hotkey. (Risk: Low, but requires VS Code to be focused)\n"
        "Selection: Option A --- window_control targets by name, no focus needed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code window snaps to the left half of the display.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "snap_left", "window_name": "Visual Studio Code"}'),

    # 3337: shell --- show running Docker compose services
    _tc(3337, "Show me the status of my Docker Compose services",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Docker service state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with docker compose ps. (Risk: Low, Time: Fast)\n"
        "Option B: container_control list. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- docker compose ps shows service-level status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of compose services with names, status, and ports.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker compose ps 2>$null || echo \'No docker-compose.yml found in current directory\'"}'),

    # 3338: ANSWER --- explain what JWT is
    _tc(3338, "What is a JWT token?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- JWT is a well-defined RFC 7519 standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for JWT spec updates. (Risk: Unnecessary for stable standard)\n"
        "Selection: Option A --- JWT structure and usage are well-established.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: A **JWT** (JSON Web Token) is a compact, self-contained token for transmitting claims between parties. It has three base64-encoded parts separated by dots: `header.payload.signature`.\n\n- **Header**: Algorithm and token type (`{\"alg\": \"HS256\", \"typ\": \"JWT\"}`)\n- **Payload**: Claims --- user ID, roles, expiration (`{\"sub\": \"user123\", \"exp\": 1709763600}`)\n- **Signature**: HMAC or RSA signature that verifies the token hasn't been tampered with\n\nThe server creates the JWT on login and the client sends it with every request (`Authorization: Bearer <token>`). The server verifies the signature without hitting a database --- JWTs are **stateless**. Downside: you can't revoke a JWT before it expires (unlike session tokens). Solution: use short expiration times (15 min) with refresh tokens."),

    # 3339: multi-step --- git log and diff for specific file
    _tc(3339, "Show me the recent changes to react.py",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git history is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git log for recent commits on react.py. (Risk: Low, Time: Fast)\n"
        "Option B: file_read the file and infer changes. (Risk: High, can't see history)\n"
        "Selection: Option A --- git log shows commit history with messages.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 3-5 recent commit hashes and messages touching react.py.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -5 -- sovereign_titan/agents/react.py"}'),
]
