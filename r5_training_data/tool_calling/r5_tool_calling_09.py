"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 09).

Nums 3160-3179 (20 examples).
Focus: clipboard operations, audio, window management, system queries, mixed workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3160: clipboard — copy text
    _tc(3160, "Copy this to my clipboard: ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAAB",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- clipboard copy is a well-defined operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy with the SSH key text. (Risk: Low, Time: Instant)\n"
        "Option B: shell Set-Clipboard. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- clipboard tool is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSH key string copied to clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAAB"}'),

    # 3161: audio_control — set volume to 50%
    _tc(3161, "Set my volume to 50 percent",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- volume control is a standard system operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control set_volume 50. (Risk: Low, Time: Instant)\n"
        "Option B: shell nircmd. (Risk: Medium, nircmd may not be installed)\n"
        "Selection: Option A --- audio_control is the dedicated audio tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System volume set to 50%.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "value": 50}'),

    # 3162: window_control — minimize all windows
    _tc(3162, "Minimize all my windows",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- minimize all is a standard window operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control minimize_all. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact Win+D hotkey. (Risk: Low, toggles show desktop)\n"
        "Selection: Option A --- window_control has explicit minimize_all action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All windows minimized to taskbar.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "minimize_all"}'),

    # 3163: system_map — list USB devices
    _tc(3163, "What USB devices are connected to my computer?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- connected USB devices are live hardware state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map usb_devices query. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-PnpDevice with USB class. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map is the dedicated hardware info tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of connected USB devices with names and types.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "usb_devices"}'),

    # 3164: shell — check disk usage
    _tc(3164, "How much free space is on my C drive?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk space is live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-PSDrive C with Used/Free/Total. (Risk: Low, Time: Fast)\n"
        "Option B: system_map storage. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-PSDrive gives precise GB values.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns used, free, and total GB for C: drive.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive C | Select-Object @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,2)}}, @{N=\'TotalGB\';E={[math]::Round(($_.Used+$_.Free)/1GB,2)}}"}'),

    # 3165: web_search — recipe lookup
    _tc(3165, "Find me a good chicken tikka masala recipe",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- recipes are better sourced from the web\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for top-rated recipe. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss best recipes)\n"
        "Selection: Option A --- web_search gives rated, community-reviewed recipes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results with chicken tikka masala recipe links.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best chicken tikka masala recipe from scratch", "max_results": 5}'),

    # 3166: file_write — create a .gitignore
    _tc(3166, "Create a .gitignore for a Python project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Python .gitignore patterns are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write comprehensive Python .gitignore. (Risk: Low, Time: Instant)\n"
        "Option B: web_fetch GitHub's gitignore template. (Risk: Low, unnecessary for standard patterns)\n"
        "Selection: Option A --- standard Python .gitignore patterns are well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: .gitignore created with pycache, venv, dist, IDE, testing, and OS entries.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": ".gitignore", "content": "# Python\\n__pycache__/\\n*.py[cod]\\n*$py.class\\n*.so\\n\\n# Virtual environments\\nvenv/\\nenv/\\n.env\\n\\n# Distribution\\ndist/\\nbuild/\\n*.egg-info/\\n\\n# IDE\\n.vscode/\\n.idea/\\n*.swp\\n\\n# Testing\\n.pytest_cache/\\nhtmlcov/\\n.coverage\\n\\n# OS\\n.DS_Store\\nThumbs.db\\n"}'),

    # 3167: code_execute — list comprehension demo
    _tc(3167, "Generate the first 20 prime numbers using Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- prime generation is a well-known algorithm\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with trial division sieve. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer from memory. (Risk: Medium, may misremember later primes)\n"
        "Selection: Option A --- code_execute guarantees correct enumeration.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints list of first 20 primes from 2 to 71.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def is_prime(n):\\n    if n < 2: return False\\n    for i in range(2, int(n**0.5)+1):\\n        if n % i == 0: return False\\n    return True\\n\\nprimes = []\\nn = 2\\nwhile len(primes) < 20:\\n    if is_prime(n):\\n        primes.append(n)\\n    n += 1\\nprint(primes)"}'),

    # 3168: multi-step — copy file content to clipboard
    _mt(3168, "Copy the contents of my config.yaml to clipboard",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read config.yaml then clipboard copy. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-Content | Set-Clipboard. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- two-step gives me visibility into file contents.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns YAML config content with server and logging sections.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: server:\n  host: 0.0.0.0\n  port: 8000\nlogging:\n  level: INFO\n<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- file contents retrieved, clipboard copy is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy with file contents. (Risk: Low, Time: Instant)\n"
        "Option B: ANSWER only. (Risk: Low, but user wants it on clipboard)\n"
        "Selection: Option A --- user explicitly asked to copy to clipboard.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: YAML content copied to clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "server:\\n  host: 0.0.0.0\\n  port: 8000\\nlogging:\\n  level: INFO"}<|im_end|>'),

    # 3169: system_control — open Notepad
    _tc(3169, "Open Notepad",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Notepad is a standard Windows application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch notepad. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process notepad. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "notepad"}'),

    # 3170: shell — list environment variables
    _tc(3170, "Show me my PATH environment variable",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- PATH contents are runtime environment data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell split PATH on semicolons. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute os.environ. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell PATH split is concise and readable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns each PATH directory on its own line.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH -split \';\' | ForEach-Object { $_ }"}'),

    # 3171: calculator — compound interest
    _tc(3171, "If I invest $10,000 at 7% annual interest compounded monthly for 10 years, how much will I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- compound interest formula is a fixed mathematical identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with A = P*(1+r/n)^(nt). (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator handles the formula directly. P=10000, r=0.07, n=12, t=10.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately $20,096.61.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12) ** (12 * 10)"}'),

    # 3172: web_fetch — check API status
    _tc(3172, "Check if the GitHub API is up",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- API status is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch GitHub status API endpoint. (Risk: Low, Time: Fast)\n"
        "Option B: shell curl. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- web_fetch is the dedicated URL fetching tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with status indicator (good/minor/major).\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.githubstatus.com/api/v2/status.json"}'),

    # 3173: audio_control — mute
    _tc(3173, "Mute my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- mute is a standard audio operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control mute. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact volume mute hotkey. (Risk: Low, requires key sim)\n"
        "Selection: Option A --- audio_control has a dedicated mute action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System audio muted.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "mute"}'),

    # 3174: shell — find large files
    _tc(3174, "Find files larger than 1GB on my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes are runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-ChildItem recursive with size filter > 1GB. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute os.walk. (Risk: Low, slower)\n"
        "Selection: Option A --- PowerShell file enumeration with size filter is efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of files > 1GB with names and sizes sorted descending.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Select-Object FullName, @{N=\'SizeGB\';E={[math]::Round($_.Length/1GB,2)}} | Sort-Object SizeGB -Descending"}'),

    # 3175: multi-step — search web then save result
    _mt(3175, "Look up the current Bitcoin price and save it to a file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- cryptocurrency prices change every second\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current BTC price, then file_write. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a price API. (Risk: Low, but search gives human-readable result)\n"
        "Selection: Option A --- web_search returns current market price with context.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current Bitcoin price in USD.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Bitcoin current price USD", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Bitcoin (BTC) is currently trading at $87,432.15 USD as of March 6, 2026.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- price retrieved, file_write is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with price and date. (Risk: Low, Time: Instant)\n"
        "Option B: ANSWER only. (Risk: Low, but user requested file save)\n"
        "Selection: Option A --- user explicitly asked to save to a file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: bitcoin_price.txt created with date and price.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "bitcoin_price.txt", "content": "Bitcoin Price Check\\nDate: 2026-03-06\\nPrice: $87,432.15 USD\\n"}<|im_end|>'),

    # 3176: window_control — focus a specific window
    _tc(3176, "Bring the Firefox window to the front",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- window focus is well-defined but depends on Firefox running\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control focus Firefox. (Risk: Low, Time: Fast)\n"
        "Option B: shell AppActivate. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- window_control is the dedicated window management tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Firefox window brought to foreground.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "focus", "window_name": "Firefox"}'),

    # 3177: ANSWER — explain recursion
    _tc(3177, "Explain recursion to me like I'm five",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- recursion is a fundamental CS concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge with simple analogy. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for explanation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- recursion is stable knowledge, analogy is the key.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Imagine you have a big box of toys to clean up. You pick up one toy and put it away. Then you look at the remaining pile and say \"clean up this smaller pile.\" You keep doing that — pick up one toy, then tell yourself to clean up what's left — until there are no toys left. That's recursion: solving a big problem by solving a tiny piece and then repeating the same process on what remains, until there's nothing left to do."),

    # 3178: shell — check Python version
    _tc(3178, "What version of Python do I have installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed Python version is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell python --version. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute sys.version. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- python --version is the standard check.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Python version string, e.g., Python 3.12.x.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}'),

    # 3179: multi-step — screenshot then describe
    _mt(3179, "Take a screenshot and tell me what's on my screen",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen contents are live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture full, then describe from observation. (Risk: Low, Time: Fast)\n"
        "Option B: verify_screen with question. (Risk: Low, but user wants description not verification)\n"
        "Selection: Option A --- screen_capture returns description of visible windows.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns screenshot path and description of visible applications.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Screenshot saved to C:\\Users\\treyd\\screenshots\\screen_20260306_104500.png\nVisible: Firefox browser with GitHub repository page, VS Code editor in background with Python file open, Windows taskbar at bottom showing 10:45 AM<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- screenshot captured, description available in observation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ANSWER with screen description from observation. (Risk: Low, Time: Instant)\n"
        "Option B: verify_screen for more detail. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- observation already contains the screen description.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Your screen shows Firefox open to a GitHub repository page in the foreground, with VS Code behind it showing a Python file. The Windows taskbar at the bottom shows the time as 10:45 AM.<|im_end|>"),
]
