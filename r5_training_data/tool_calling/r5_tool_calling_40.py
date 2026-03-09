"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 40).

Nums 3780-3799 (20 examples).
Focus: system administration, Windows-specific tasks, PowerShell workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3780: check Windows activation
    _tc(3780, "Is my Windows activated?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- license status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-CimInstance SoftwareLicensingProduct. (Risk: Low, Time: Fast)\n"
        "Option B: shell with slmgr /xpr. (Risk: Low, opens popup window)\n"
        "Selection: Option A --- CIM query returns structured data without popups.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns LicenseStatus integer (1 = Licensed).\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance SoftwareLicensingProduct | Where-Object PartialProductKey).LicenseStatus\"}"),

    # 3781: check Windows version
    _tc(3781, "What version of Windows am I running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- OS version is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with environment + registry query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with winver. (Risk: Low, opens GUI dialog)\n"
        "Selection: Option A --- scripted query returns machine-readable version + display version.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Windows NT version string and display version like 24H2.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"[System.Environment]::OSVersion.VersionString; (Get-ItemProperty 'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion').DisplayVersion\"}"),

    # 3782: check startup programs
    _tc(3782, "What programs start when I boot up?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- startup items are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Win32_StartupCommand CIM query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with reg query Run keys. (Risk: Low, misses non-registry startups)\n"
        "Selection: Option A --- CIM query covers registry, startup folder, and all startup sources.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of startup program names, commands, and locations.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Format-Table -AutoSize\"}"),

    # 3783: manage Windows services
    _tc(3783, "Show me all running services",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- service states are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Service filtered to Running. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sc queryex type=service. (Risk: Low, verbose output)\n"
        "Selection: Option A --- PowerShell Get-Service gives clean tabular output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns first 10 running services with name and display name.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service | Where-Object Status -eq Running | Select-Object -First 10 Name, DisplayName | Format-Table\"}"),

    # 3784: check event logs for errors
    _tc(3784, "Show me recent system errors from the event log",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- event logs are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-EventLog for System Error entries. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-WinEvent with XML filter. (Risk: Low, more complex)\n"
        "Selection: Option A --- Get-EventLog is simpler for basic error retrieval.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent error entries with timestamp, source, and message.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-EventLog -LogName System -EntryType Error -Newest 5 | Select-Object TimeGenerated, Source, Message | Format-List\"}"),

    # 3785: check disk health
    _tc(3785, "Check if my SSD is healthy",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk health status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PhysicalDisk for health status. (Risk: Low, Time: Fast)\n"
        "Option B: shell with wmic diskdrive. (Risk: Low, deprecated)\n"
        "Selection: Option A --- PowerShell Get-PhysicalDisk gives modern structured health info.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns disk model, media type, health status, and size.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N='SizeGB';E={[math]::Round($_.Size/1GB)}} | Format-Table\"}"),

    # 3786: manage environment variables
    _tc(3786, "Add ROCm to my PATH environment variable",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- ROCm may or may not already be in PATH\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to check if ROCm is already in PATH, then add if missing. (Risk: Low, Time: Fast)\n"
        "Option B: shell to blindly append. (Risk: Medium, may create duplicate entries)\n"
        "Selection: Option A --- check-then-add avoids PATH pollution.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either adds ROCm to PATH or reports it is already present.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$rocm = 'C:\\\\Program Files\\\\AMD\\\\ROCm\\\\7.1\\\\bin'; $current = [Environment]::GetEnvironmentVariable('PATH', 'User'); if ($current -notlike \\\"*$rocm*\\\") { [Environment]::SetEnvironmentVariable('PATH', \\\"$current;$rocm\\\", 'User'); 'Added ROCm to PATH' } else { 'ROCm already in PATH' }\"}"),

    # 3787: system restore point
    _tc(3787, "Create a system restore point before I install new drivers",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- restore point creation may fail if one exists within 24h\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Checkpoint-Computer. (Risk: Low, Time: Medium)\n"
        "Option B: shell with wmic /Namespace. (Risk: Low, deprecated)\n"
        "Selection: Option A --- Checkpoint-Computer is the modern PowerShell cmdlet.\n\n"
        "[INTEGRITY CHECK]\n"
        "Windows limits restore points to one per 24 hours. May get a warning.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either creates restore point or warns one already exists within 1440 minutes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Checkpoint-Computer -Description 'Pre-driver-update' -RestorePointType MODIFY_SETTINGS\"}"),

    # 3788: check Windows Update status
    _tc(3788, "Are there any Windows updates available?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- update availability is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with COM object Microsoft.Update.Session. (Risk: Low, Time: Medium)\n"
        "Option B: shell with Get-WindowsUpdate. (Risk: Medium, module may not be installed)\n"
        "Selection: Option A --- COM object is always available on Windows.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of available updates with KB numbers and titles.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$session = New-Object -ComObject Microsoft.Update.Session; $searcher = $session.CreateUpdateSearcher(); $result = $searcher.Search('IsInstalled=0'); $result.Updates | Select-Object -First 5 Title | Format-Table\"}"),

    # 3789: check scheduled tasks
    _tc(3789, "Show me the scheduled tasks I've created",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- scheduled tasks are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ScheduledTask filtered by author. (Risk: Low, Time: Fast)\n"
        "Option B: shell with schtasks /query. (Risk: Low, verbose output)\n"
        "Selection: Option A --- PowerShell gives structured output with next run time.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns user-created tasks with name, state, and next run time.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ScheduledTask | Where-Object { $_.TaskPath -eq '\\\\' -and $_.Author -like '*treyd*' } | Select-Object TaskName, State, @{N='NextRun';E={($_ | Get-ScheduledTaskInfo).NextRunTime}} | Format-Table\"}"),

    # 3790: manage Windows features
    _tc(3790, "Is WSL installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- WSL installation status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with wsl --status. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-WindowsOptionalFeature. (Risk: Low, slower)\n"
        "Selection: Option A --- wsl --status gives version, default distro, and update status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns WSL version, default distribution, and last update date.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"wsl --status 2>&1 | head -5\"}"),

    # 3791: check battery/power plan (desktop)
    _tc(3791, "What power plan am I using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- active power plan is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with powercfg /getactivescheme. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Get-CimInstance Win32_PowerPlan. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- powercfg is the canonical tool for power configuration.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns active power scheme name and GUID.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"powercfg /getactivescheme\"}"),

    # 3792: check system boot time
    _tc(3792, "When was my last reboot?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- boot time is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-CimInstance Win32_OperatingSystem LastBootUpTime. (Risk: Low, Time: Instant)\n"
        "Option B: shell with systeminfo | find Boot. (Risk: Low, slower)\n"
        "Selection: Option A --- CIM query returns precise datetime object.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last boot datetime.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_OperatingSystem).LastBootUpTime\"}"),

    # 3793: find large files
    _tc(3793, "Find the largest files on my C drive",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem sorted by size. (Risk: Low, Time: Medium)\n"
        "Option B: shell with dir /s /o-s. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell gives formatted table with GB sizes.\n\n"
        "[INTEGRITY CHECK]\n"
        "This scan may take time on large drives. Using -ErrorAction SilentlyContinue to skip protected dirs.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 largest files with size in GB and full path.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 10 @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}}, FullName | Format-Table\"}"),

    # 3794: manage hosts file
    _tc(3794, "Add a local DNS entry for myapp.local pointing to 127.0.0.1",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- hosts file format is stable and well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Add-Content to hosts file then verify. (Risk: Low, Time: Fast)\n"
        "Option B: file_write to replace entire hosts file. (Risk: High, could corrupt other entries)\n"
        "Selection: Option A --- append-only is safe and preserves existing entries.\n\n"
        "[INTEGRITY CHECK]\n"
        "Requires admin privileges. Add-Content with -Force should handle this.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Appends entry to hosts file and confirms with grep.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Add-Content -Path C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts -Value '127.0.0.1 myapp.local' -Force; Select-String 'myapp.local' C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts\"}"),

    # 3795: check SSL certificates on machine
    _tc(3795, "Show my installed SSL certificates",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- certificate store contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem Cert:\\CurrentUser\\My. (Risk: Low, Time: Fast)\n"
        "Option B: shell with certutil -store My. (Risk: Low, verbose)\n"
        "Selection: Option A --- PowerShell cert provider gives clean tabular output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns certificate thumbprints, subjects, and expiry dates.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem Cert:\\\\CurrentUser\\\\My | Select-Object Thumbprint, Subject, NotAfter | Format-Table\"}"),

    # 3796: multi-step: full system audit
    _mt(3796, "Give me a complete system overview",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- hardware specs and utilization are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map for hardware info, then shell for current utilization. (Risk: Low, Time: Fast)\n"
        "Option B: Single shell command for everything. (Risk: Medium, complex one-liner)\n"
        "Selection: Option A --- two focused queries are cleaner than one massive command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: system_map returns CPU, RAM, GPU, storage specs.\n\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"hardware\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: CPU: AMD Ryzen 9 7900X (12c/24t, 5.6 GHz boost)\nRAM: 32 GB DDR5-6000\nGPU: AMD RX 7900 XT (20 GB VRAM)\nStorage: Samsung 990 PRO 2TB + WD Blue 4TB\nOS: Windows 11 24H2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current utilization is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell for CPU load, free RAM, and uptime. (Risk: Low, Time: Fast)\n"
        "Option B: system_map for summary. (Risk: Low, may overlap with previous)\n"
        "Selection: Option A --- targeted PowerShell query gives precise current metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU percentage, free RAM in GB, and uptime string.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $mem = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1); $uptime = (Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime; \\\"CPU: ${cpu}%`nFree RAM: ${mem} GB`nUptime: $($uptime.Days)d $($uptime.Hours)h\\\"\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: CPU: 12%\nFree RAM: 14.2 GB\nUptime: 3d 7h<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **System Overview:**\n\n**Hardware:**\n| Component | Spec |\n|-----------|------|\n| CPU | Ryzen 9 7900X (12c/24t) |\n| RAM | 32 GB DDR5-6000 |\n| GPU | RX 7900 XT (20 GB) |\n| Storage | 2TB NVMe + 4TB HDD |\n| OS | Windows 11 24H2 |\n\n**Current Usage:**\n| Metric | Value |\n|--------|-------|\n| CPU | 12% |\n| Free RAM | 14.2 / 32 GB |\n| Uptime | 3 days, 7 hours |\n\nSystem is healthy with plenty of headroom.\n"
        "<|im_end|>"),

    # 3797: generate SSH key
    _tc(3797, "Generate a new SSH key for GitHub",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- ssh-keygen ed25519 is a stable, well-documented command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with ssh-keygen -t ed25519. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ssh-keygen -t rsa. (Risk: Low, but ed25519 is more modern)\n"
        "Selection: Option A --- ed25519 is smaller, faster, and recommended by GitHub.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Generates ed25519 key pair at ~/.ssh/id_ed25519_github.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ssh-keygen -t ed25519 -C 'trey@github' -f ~/.ssh/id_ed25519_github -N '\\\"\\\"'\"}"),

    # 3798: check listening services
    _tc(3798, "What services are listening on my machine?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- listening ports are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection Listen state. (Risk: Low, Time: Fast)\n"
        "Option B: shell with netstat -an. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell gives process name resolution per port.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns listening ports with owning process names.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Listen | Select-Object LocalPort, @{N='Process';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object LocalPort -Unique | Format-Table\"}"),

    # 3799: flush DNS cache
    _tc(3799, "Flush my DNS cache",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Clear-DnsClientCache is a stable Windows command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Clear-DnsClientCache then verify count. (Risk: Low, Time: Instant)\n"
        "Option B: shell with ipconfig /flushdns. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- PowerShell cmdlet + verification in one pipeline.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Clears DNS cache and shows 0 remaining entries.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Clear-DnsClientCache; Get-DnsClientCache | Measure-Object | Select-Object Count\"}"),
]
