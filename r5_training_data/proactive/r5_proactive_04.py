"""Round 5 --- Proactive Background SFT Examples (Batch 04).

Nums 7060-7079 (20 examples).
Focus: disk health, network security, environment maintenance, update checks.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7060: check for pending Windows updates
    _tc(7060, "[IDLE] User has been inactive for 30 minutes. Last Windows update check was 2 weeks ago.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- update history is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query recent hotfixes via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Use Windows Update COM API. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-HotFix is quick for recent install history.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent hotfix IDs with install dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5 HotFixID, InstalledOn, Description | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7061: monitor for unusual outbound connections
    _mt(7061, "[IDLE] User has been inactive for 45 minutes. New software was installed today.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- new software may create unexpected connections.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check established outbound connections grouped by process. (Risk: Low, Time: Fast)\n"
        "Option B: Use network_monitor. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- grouping by process reveals per-app connection counts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return processes with outbound connection counts and destinations.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Established | Where-Object { $_.RemoteAddress -notmatch '^(127|10|172\\\\.(1[6-9]|2[0-9]|3[01])|192\\\\.168)' } | Select-Object @{N='Process';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}, RemoteAddress, RemotePort | Group-Object Process | Sort-Object Count -Descending | Format-Table -AutoSize\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Name          Count  Destinations\n----          -----  ------------\nchrome        12     142.250.80.46, 172.217.14.99\nsvchost       4      13.107.42.14, 204.79.197.200\nsteam         3      23.52.163.71\nunknown_app   8      185.234.72.15, 91.203.145.22<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found unknown_app with 8 connections to unfamiliar Eastern European IPs. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Suspicious network activity detected:\n\n- **unknown_app** has **8 active connections** to unfamiliar external IPs (185.234.72.15, 91.203.145.22)\n- Chrome and Steam connections look normal\n\nThis process was not seen before today's software install. I recommend investigating:\n1. Check what `unknown_app` actually is\n2. Review where it was downloaded from\n3. Consider blocking it in Windows Firewall until verified\n\nWant me to identify the full path and digital signature of this process?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7062: check disk SMART data
    _tc(7062, "[IDLE] User has been inactive for 60 minutes. System has been running for 3+ years.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- disk health is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query physical disk health via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Use CrystalDiskInfo. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-PhysicalDisk gives health and status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return disk device IDs with media type, health, and size.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object DeviceId, MediaType, BusType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7063: verify firewall is active
    _tc(7063, "[IDLE] User has been inactive for 20 minutes. System is connected to public WiFi.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- public WiFi requires firewall verification.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check all firewall profile statuses. (Risk: Low, Time: Fast)\n"
        "Option B: Use netsh advfirewall. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell gives all profiles with default actions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return firewall profiles with enabled status and default actions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction, DefaultOutboundAction | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7064: check for expired SSL certificates on local dev servers
    _tc(7064, "[IDLE] User has been inactive for 25 minutes. User runs local HTTPS dev servers.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- certificate expiry is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query cert store for certs expiring within 30 days. (Risk: Low, Time: Fast)\n"
        "Option B: Connect to local HTTPS ports. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- cert store query catches all local certs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return certificates nearing expiry with subjects and days remaining.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\CurrentUser\\\\My | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) } | Select-Object Subject, NotAfter, @{N=\'DaysLeft\';E={[math]::Round(($_.NotAfter - (Get-Date)).TotalDays,0)}} | Sort-Object NotAfter | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7065: check Python environment health
    _mt(7065, "[IDLE] User has been inactive for 20 minutes. User works on multiple Python projects.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- dependency state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip check for dependency conflicts. (Risk: Low, Time: Fast)\n"
        "Option B: Run pip list --outdated. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- pip check finds broken dependency requirements.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return Python version and any dependency conflicts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version; pip check 2>&1 | Select-Object -First 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.11.9\ntorch 2.4.0 has requirement numpy>=1.22, but you have numpy 1.21.6.\nllama-cpp-python 0.2.88 has requirement numpy>=1.24, but you have numpy 1.21.6.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found numpy version conflict affecting torch and llama-cpp-python. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Python dependency conflict detected:\n\n- **numpy 1.21.6** installed, but:\n  - `torch 2.4.0` requires numpy >= 1.22\n  - `llama-cpp-python 0.2.88` requires numpy >= 1.24\n\nThis could cause runtime errors or subtle numerical bugs. Recommended fix:\n```\npip install numpy>=1.24\n```\n\nWant me to upgrade numpy when you return?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7066: check for open RDP port
    _tc(7066, "[IDLE] User has been inactive for 30 minutes. User mentioned remote access concerns.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- RDP port state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan port 3389 with port_scanner. (Risk: Low, Time: Fast)\n"
        "Option B: Check RDP service status. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- port_scanner confirms if port is actually listening.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return open/closed status for RDP port 3389.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "3389"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7067: check for world-writable directories
    _tc(7067, "[IDLE] User has been inactive for 35 minutes. User runs a web server from home.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- file permissions are semi-static.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check project directories for Everyone write access. (Risk: Low, Time: Moderate)\n"
        "Option B: Use icacls on key directories. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- ACL check reveals overly permissive directories.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return directories with Everyone write access, or nothing if secure.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Directory | ForEach-Object { $acl = Get-Acl $_.FullName; $everyone = $acl.Access | Where-Object { $_.IdentityReference -like \'*Everyone*\' -and $_.FileSystemRights -match \'Write\' }; if ($everyone) { echo \\\"WARNING: $($_.FullName) writable by Everyone\\\" } }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7068: monitor swap/pagefile usage
    _mt(7068, "[IDLE] User has been inactive for 40 minutes. System has 32GB RAM. Heavy workload earlier.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- pagefile usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Win32_PageFileUsage for allocation and usage. (Risk: Low, Time: Fast)\n"
        "Option B: Check commit charge via Get-CimInstance. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- gives allocated, used, and peak pagefile stats.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return pagefile name, allocated size, used, and peak usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_PageFileUsage | Select-Object Name, @{N=\'AllocatedMB\';E={$_.AllocatedBaseSize}}, @{N=\'UsedMB\';E={$_.CurrentUsage}}, @{N=\'PeakMB\';E={$_.PeakUsage}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                    AllocatedMB  UsedMB  PeakMB\n----                    -----------  ------  ------\nC:\\pagefile.sys         8192         6840    7950<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Pagefile 6.8GB used of 8GB, peak 7.95GB (97%). Heavy memory pressure. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Your pagefile is heavily utilized:\n- **6.8 GB used** out of 8 GB allocated\n- Peak usage hit **7.95 GB** (97% of capacity)\n\nWith 32 GB RAM and the pagefile nearly maxed, your system was under significant memory pressure during the earlier workload. Consider:\n1. Closing memory-heavy apps you're not using\n2. Increasing pagefile size (System > Advanced > Performance Settings > Virtual Memory)\n3. Checking which processes consumed the most memory<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7069: check for stale Docker images
    _tc(7069, "[IDLE] User has been inactive for 25 minutes. Docker is running with many old images.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Docker image state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List dangling images and system disk usage. (Risk: Low, Time: Fast)\n"
        "Option B: Run docker system prune --dry-run. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- listing dangling images shows reclaimable space.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return dangling images and docker system disk usage summary.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker images --filter \'dangling=true\' --format \'{{.Repository}}:{{.Tag}} {{.Size}} {{.CreatedSince}}\' 2>$null; echo \'---\'; docker system df 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7070: verify Git remote URLs are using SSH not HTTP
    _tc(7070, "[IDLE] User has been inactive for 15 minutes. User recently set up SSH keys.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- git remote URLs are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check git remote -v for URL format. (Risk: Low, Time: Fast)\n"
        "Option B: Check .git/config directly. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- git remote -v shows fetch and push URLs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return remote URLs showing either SSH (git@) or HTTPS format.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git remote -v"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7071: check for large temp directories
    _mt(7071, "[IDLE] User has been inactive for 30 minutes. Disk space has been decreasing.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- temp directory sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Measure temp directories sizes. (Risk: Low, Time: Moderate)\n"
        "Option B: Check disk usage with Get-PSDrive. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- measuring temp dirs directly shows cleanup potential.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return temp directory paths with total sizes in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$dirs = @($env:TEMP, \'C:\\\\Windows\\\\Temp\', \'C:\\\\Users\\\\treyd\\\\AppData\\\\Local\\\\Temp\'); foreach ($d in $dirs) { $size = (Get-ChildItem $d -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; echo \\\"$d : $([math]::Round($size/1MB,1)) MB\\\" }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\AppData\\Local\\Temp : 4250.3 MB\nC:\\Windows\\Temp : 890.1 MB\nC:\\Users\\treyd\\AppData\\Local\\Temp : 4250.3 MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. User temp 4.25GB plus system temp 890MB totals 5.1GB reclaimable. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Temp directories are consuming **5.1 GB**:\n- User temp: **4.25 GB**\n- System temp: **890 MB**\n\nThese are safe to clean. Want me to clear the temp directories when you return? (This won't affect running applications.)<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7072: check for outdated Node.js version
    _tc(7072, "[IDLE] User has been inactive for 20 minutes. User works on Node.js projects.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- installed versions are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check node and npm versions plus outdated globals. (Risk: Low, Time: Fast)\n"
        "Option B: Query winget for Node updates. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- version check plus npm outdated gives full picture.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return installed node/npm versions and any outdated global packages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "node --version; npm --version; echo \'---\'; npm outdated -g --depth=0 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7073: monitor power plan settings
    _tc(7073, "[IDLE] User has been inactive for 15 minutes. User complained about laptop battery life.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- power plan is semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query active power scheme and CPU throttle settings. (Risk: Low, Time: Fast)\n"
        "Option B: Check battery report. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- power scheme reveals if High Performance is wasting battery.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return active power scheme name and CPU throttle max settings.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powercfg /getactivescheme; echo \'---\'; powercfg /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 2>$null | Select-String -Pattern \'Current.*Setting\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7074: check for Python processes with high CPU
    _mt(7074, "[IDLE] User has been inactive for 50 minutes. Fans are running loud.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process CPU usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List top CPU processes to find the loud fan cause. (Risk: Low, Time: Fast)\n"
        "Option B: Check GPU utilization. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- sorting by CPU time reveals the culprit.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return top 10 processes sorted by CPU time in minutes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id    CPU_Min  MemMB\n-----------  --    -------  -----\npython       9102  892.3    3200.1\nchrome       4521  45.2     1205.3\nCode         7233  12.1     850.0\ndwm          1024  8.5      120.4<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Python PID 9102 consumed 892 minutes CPU and 3.2GB RAM --- the fan cause. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Found the cause of loud fans:\n\n**Python (PID 9102)** has consumed:\n- **892 minutes of CPU time** (nearly 15 hours)\n- **3.2 GB of RAM**\n\nThis is far above normal. It appears to be a runaway process --- possibly a training script or infinite loop. All other processes have normal CPU usage.\n\nWant me to identify the script and terminate it?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7075: verify VS Code extensions are up to date
    _tc(7075, "[IDLE] User has been inactive for 20 minutes. User is a heavy VS Code user.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- extension state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Count installed VS Code extensions. (Risk: Low, Time: Fast)\n"
        "Option B: Check VS Code for update notifications. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- listing extensions with versions gives a count.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return count of installed VS Code extensions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "code --list-extensions --show-versions 2>$null | Measure-Object | Select-Object @{N=\'InstalledExtensions\';E={$_.Count}}"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7076: check for expired or soon-to-expire passwords
    _tc(7076, "[IDLE] User has been inactive for 30 minutes. Domain-joined workstation.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- password expiry is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query net user for password expiry info. (Risk: Low, Time: Fast)\n"
        "Option B: Check AD account directly. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- net user /domain gives password dates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return password set date, expiry date, and changeable date.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "net user $env:USERNAME /domain 2>$null | Select-String -Pattern \'Password expires|Password last set|Password changeable\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7077: audit scheduled tasks for suspicious entries
    _mt(7077, "[IDLE] User has been inactive for 35 minutes. Malware sometimes hides in scheduled tasks.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- scheduled tasks are semi-static but can be planted by malware.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List non-Microsoft scheduled tasks with their executables. (Risk: Low, Time: Fast)\n"
        "Option B: Check all task actions. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- filtering non-Microsoft tasks reveals third-party entries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return task names, paths, and executable actions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.State -eq \'Ready\' -and $_.TaskPath -notmatch \'\\\\\\\\Microsoft\\\\\\\\\' } | Select-Object TaskName, TaskPath, @{N=\'Action\';E={($_.Actions | Select-Object -First 1).Execute}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TaskName          TaskPath      Action\n--------          --------      ------\nGoogleUpdate      \\Google\\      C:\\Program Files\\Google\\Update\\GoogleUpdate.exe\nDockerDesktop     \\Docker\\      C:\\Program Files\\Docker\\Docker Desktop.exe\nSysCheck          \\Custom\\      C:\\Users\\treyd\\AppData\\Local\\Temp\\syscheck.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found SysCheck running from Temp directory --- classic malware pattern. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Suspicious scheduled task found:\n\n- **SysCheck** --- runs `C:\\Users\\treyd\\AppData\\Local\\Temp\\syscheck.exe`\n  - Legitimate software does **not** run from the Temp directory\n  - This is a common malware persistence technique\n\nGoogle Update and Docker Desktop tasks are normal.\n\nI recommend:\n1. Do **not** run syscheck.exe\n2. Upload it to VirusTotal for scanning\n3. Disable this scheduled task immediately\n\nWant me to disable the task and check the file's digital signature?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7078: check for duplicate large files
    _tc(7078, "[IDLE] User has been inactive for 40 minutes. Downloads folder is very large.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- file contents are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Group files by size to find potential duplicates. (Risk: Low, Time: Moderate)\n"
        "Option B: Hash files for exact duplicate detection. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- grouping by size is fast and catches obvious duplicates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return groups of files with identical sizes over 10MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File | Group-Object Length | Where-Object { $_.Count -gt 1 -and $_.Name -gt 10MB } | ForEach-Object { echo \\\"Potential duplicates ($([math]::Round([long]$_.Name/1MB,1)) MB each):\\\"; $_.Group | Select-Object Name | ForEach-Object { echo \\\"  $($_.Name)\\\" } } | Select-Object -First 20"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7079: check Wi-Fi signal quality
    _tc(7079, "[IDLE] User has been inactive for 15 minutes. User complained about slow internet.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- WiFi signal data is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use netsh wlan show interfaces for signal details. (Risk: Low, Time: Fast)\n"
        "Option B: Use network_monitor. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- netsh gives SSID, signal, channel, and band.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return WiFi SSID, signal strength, channel, and band.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netsh wlan show interfaces | Select-String -Pattern \'SSID|Signal|Channel|Radio|Receive|Transmit|Band\'"}',
        sys_prompt=_SYS_PROACTIVE),
]
