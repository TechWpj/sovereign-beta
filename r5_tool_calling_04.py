"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 04).

Nums 3060-3079 (20 examples).
Diverse real-world scenarios: system admin, development, security, creative.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3060: shell — check Windows Defender status
    _tc(3060, "Is Windows Defender running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Defender status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-MpComputerStatus. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query. (Risk: Low, less detailed)\n"
        "Selection: Option A --- Get-MpComputerStatus gives precise Defender metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns AntivirusEnabled, RealTimeProtectionEnabled, and signature date.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object AntivirusEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated"}'),

    # 3061: file_delete — clean temp directory
    _tc(3061, "Delete all the files in my temp folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- temp folder path is standard Windows location\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete with recursive on AppData/Local/Temp. (Risk: Low, Time: Seconds)\n"
        "Option B: shell Remove-Item. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- file_delete handles recursive deletion cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "Some temp files may be locked by running processes. Deletion will skip those.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Most temp files deleted; locked files skipped with warnings.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\AppData\\\\Local\\\\Temp", "recursive": true}'),

    # 3062: web_search — find documentation
    _tc(3062, "Find the official PyTorch documentation for DataLoader",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I know the PyTorch docs URL pattern but should provide a direct link\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for official PyTorch DataLoader docs. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch pytorch.org directly. (Risk: Medium, may not land on DataLoader page)\n"
        "Selection: Option A --- search gives the direct link to the correct docs page.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 3 results including the official pytorch.org DataLoader reference.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PyTorch DataLoader official documentation", "max_results": 3}'),

    # 3063: shell — check RAM usage
    _tc(3063, "How much RAM am I using right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- RAM usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with CIM instance to get RAM stats. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=memory. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- CIM instance gives precise total/used/free in GB.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns TotalGB, UsedGB, and FreeGB for system memory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; [PSCustomObject]@{TotalGB=[math]::Round($os.TotalVisibleMemorySize/1MB,1); UsedGB=[math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB,1); FreeGB=[math]::Round($os.FreePhysicalMemory/1MB,1)}"}'),

    # 3064: system_control — open file manager at path
    _tc(3064, "Open Explorer to my Documents folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Explorer launch with path is standard Windows operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch explorer with Documents path. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process explorer. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Explorer window opens showing Documents folder contents.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "explorer", "args": "C:\\\\Users\\\\treyd\\\\Documents"}'),

    # 3065: code_execute — date calculation
    _tc(3065, "How many days until Christmas?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- date math logic is known but today's date requires runtime\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with datetime module. (Risk: Zero, Time: Instant)\n"
        "Option B: clock then calculator. (Risk: Low, two steps)\n"
        "Selection: Option A --- code_execute handles date math in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints the number of days remaining until December 25.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date.today()\\nchristmas = date(today.year, 12, 25)\\nif christmas < today:\\n    christmas = date(today.year + 1, 12, 25)\\nprint(f\\\"{(christmas - today).days} days until Christmas\\\")"}'),

    # 3066: multi-step — check IP then do DNS lookup
    _mt(3066, "What's my public IP and what's the reverse DNS for it?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- public IP is runtime network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell curl ipify.org to get IP, then dns_intel reverse lookup. (Risk: Low, Time: Fast)\n"
        "Option B: network_monitor. (Risk: Low, may not show public IP)\n"
        "Selection: Option A --- ipify API reliably returns the public IP.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the user's public IPv4 address.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Invoke-WebRequest -Uri https://api.ipify.org -UseBasicParsing).Content"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 73.189.42.115<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- reverse DNS for this IP requires a live lookup\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel reverse lookup on 73.189.42.115. (Risk: Low, Time: Fast)\n"
        "Option B: shell Resolve-DnsName -Type PTR. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel provides structured reverse DNS output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PTR record hostname for 73.189.42.115.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "73.189.42.115", "check_type": "reverse"}<|im_end|>'),

    # 3067: clipboard — paste from clipboard
    _tc(3067, "What's currently on my clipboard?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- clipboard contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard paste action to read contents. (Risk: Low, Time: Instant)\n"
        "Option B: shell Get-Clipboard. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- clipboard tool is the dedicated interface.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns whatever text is currently on the system clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}'),

    # 3068: document_create — create an Excel spreadsheet
    _tc(3068, "Create an Excel spreadsheet for tracking monthly expenses",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document_create API for Excel is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create with CSV-style content for Excel. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with openpyxl. (Risk: Medium, library may not be installed)\n"
        "Selection: Option A --- document_create handles format conversion natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Monthly_Expenses.xlsx created with headers and sample data rows.\n\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"action": "create", "path": "Monthly_Expenses.xlsx", "title": "Monthly Expense Tracker", "content": "Month,Category,Amount,Description\\nJanuary,Rent,1500,Apartment rent\\nJanuary,Utilities,150,Electric and water\\nJanuary,Groceries,400,Food and household"}'),

    # 3069: shell — check GPU utilization
    _tc(3069, "What's my GPU utilization right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GPU utilization is runtime hardware data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell rocm-smi for AMD GPU stats. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query_type=gpu. (Risk: Low, less detailed utilization)\n"
        "Selection: Option A --- rocm-smi gives live utilization, memory, and temperature.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GPU utilization %, VRAM usage, and temperature for the RX 7900 XT.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showuse --showmemuse --showtemp"}'),

    # 3070: web_search — stock price
    _tc(3070, "What's the current price of NVIDIA stock?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- stock prices are real-time financial data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for NVDA stock price. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a finance API. (Risk: Medium, needs specific API key)\n"
        "Selection: Option A --- web_search provides current price from finance sites.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 3 results with NVDA current stock price and market data.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "NVIDIA NVDA stock price today", "max_results": 3}'),

    # 3071: multi-step — search web, then copy result to clipboard
    _mt(3071, "Find the IP address of cloudflare's DNS and copy it to my clipboard",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Cloudflare DNS is 1.1.1.1, well-known, but user wants verification\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search to confirm Cloudflare DNS IPs, then clipboard. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, but user wants clipboard copy)\n"
        "Selection: Option A --- search confirms the IPs, then copy to clipboard.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search confirms Cloudflare DNS is 1.1.1.1 and 1.0.0.1.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Cloudflare DNS IP address", "max_results": 2}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Cloudflare's public DNS resolver uses 1.1.1.1 and 1.0.0.1...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- confirmed IPs from search results\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy the confirmed IPs. (Risk: Low, Time: Instant)\n"
        "Option B: file_write to save instead. (Risk: Low, but user asked for clipboard)\n"
        "Selection: Option A --- user specifically asked to copy to clipboard.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Cloudflare DNS IPs placed on system clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "1.1.1.1, 1.0.0.1"}<|im_end|>'),

    # 3072: system_map — CPU info
    _tc(3072, "What CPU do I have and how many cores?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I may know from prior sessions but must verify current hardware\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map query_type=cpu. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-CimInstance Win32_Processor. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map provides structured CPU information.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU model, core count, thread count, and clock speed.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "cpu"}'),

    # 3073: container_control — run command in WSL
    _tc(3073, "Run 'uname -a' in WSL",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- WSL may or may not be installed\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: container_control exec in WSL. (Risk: Low, Time: Fast)\n"
        "Option B: shell wsl uname -a. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- container_control manages WSL interactions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Linux kernel version and architecture from WSL.\n\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "exec", "target": "wsl", "command": "uname -a"}'),

    # 3074: file_write — create a batch script
    _tc(3074, "Create a batch file that backs up my Documents to a backup folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- robocopy backup scripts are standard Windows patterns\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a batch script using robocopy. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with shutil. (Risk: Medium, less natural for Windows backups)\n"
        "Selection: Option A --- robocopy is the standard Windows backup tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: backup_docs.bat created with robocopy-based backup script.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "backup_docs.bat", "content": "@echo off\\nset SRC=C:\\\\Users\\\\treyd\\\\Documents\\nset DST=C:\\\\Users\\\\treyd\\\\Backups\\\\Documents_%date:~-4,4%%date:~-7,2%%date:~-10,2%\\necho Creating backup at %DST%...\\nrobocopy \\"%SRC%\\" \\"%DST%\\" /E /XO /NJH /NJS\\necho Backup complete.\\npause"}'),

    # 3075: shell — list scheduled tasks
    _tc(3075, "Show me all my scheduled tasks",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- scheduled tasks are runtime system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-ScheduledTask. (Risk: Low, Time: Fast)\n"
        "Option B: shell schtasks /Query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-ScheduledTask provides structured PowerShell output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns table of active scheduled tasks with name, state, and path.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object {$_.State -ne \'Disabled\'} | Select-Object TaskName, State, TaskPath | Format-Table -AutoSize"}'),

    # 3076: network_monitor — bandwidth usage
    _tc(3076, "Check my current bandwidth usage",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- bandwidth is live network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor bandwidth action. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-NetAdapterStatistics. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor provides structured bandwidth metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current upload/download bandwidth usage in Mbps.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "bandwidth"}'),

    # 3077: calculator — percentage calculation
    _tc(3077, "What percentage is 347 out of 1200?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- percentage calculation is basic arithmetic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator (347/1200)*100. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Low, but calculator is more precise)\n"
        "Selection: Option A --- calculator ensures exact decimal result.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 28.92.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(347 / 1200) * 100"}'),

    # 3078: multi-step — inspect UI then interact
    _mt(3078, "Find the Save button in Notepad and click it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- UI element positions are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ui_inspect Notepad to find controls, then interact. (Risk: Low, Time: Fast)\n"
        "Option B: screen_interact with Ctrl+S shortcut. (Risk: Low, faster)\n"
        "Selection: Option A --- user asked to find the button, inspect first.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ui_inspect returns Notepad's UI tree with menu bar and edit area.\n\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Notepad"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Window: Notepad - Untitled\nMenuBar: File, Edit, Format, View, Help\nEdit area: TextBox at (10, 50, 800, 600)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Ctrl+S is the universal save shortcut, more reliable than menu clicks\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact Ctrl+S shortcut. (Risk: Low, Time: Instant)\n"
        "Option B: Click File menu then Save. (Risk: Medium, multi-step)\n"
        "Selection: Option A --- Ctrl+S is faster and more reliable than menu navigation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Ctrl+S triggers save dialog or saves the file.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "hotkey", "key": "ctrl+s"}<|im_end|>'),

    # 3079: shell — check environment variables
    _tc(3079, "What's my PATH environment variable?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- PATH is runtime environment data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell split and display PATH entries. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute os.environ['PATH']. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell split gives one entry per line.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PATH entries, one per line.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH -split \';\' | ForEach-Object { $_ }"}'),
]
