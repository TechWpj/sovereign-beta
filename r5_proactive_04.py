"""Round 5 — Proactive Background SFT Examples (Batch 04).

Nums 7060-7079 (20 examples).
Focus: disk health, network security, environment maintenance, update checks.
"""

from typing import Dict, List

_SYS_PROACTIVE = (
    "You are Sovereign Titan, an autonomous AI operating system running on the user's PC. "
    "The user is currently idle. You have autonomous authority to monitor system health, "
    "perform maintenance, check security, and optimize performance. "
    "Act proactively but non-destructively. Never modify user files without permission. "
    "Use THOUGHT/ACTION/ACTION_INPUT format for tool calls, THOUGHT/ANSWER for reports."
)


def _tc(num: int, context: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS_PROACTIVE}<|im_end|>\n"
        f"<|im_start|>user\n{context}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, context: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS_PROACTIVE}<|im_end|>\n"
        f"<|im_start|>user\n{context}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 7060: check for pending Windows updates
    _tc(7060, "[IDLE] User has been inactive for 30 minutes. Last Windows update check was 2 weeks ago.",
        "THOUGHT: G:check for pending Windows updates | 2 weeks since last check | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5 HotFixID, InstalledOn, Description | Format-Table -AutoSize"}'),

    # 7061: monitor for unusual outbound connections
    _mt(7061, "[IDLE] User has been inactive for 45 minutes. New software was installed today.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check for suspicious outbound connections | new software, verify nothing phoning home unexpectedly | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Where-Object { $_.RemoteAddress -notmatch \'^(127\\\\.|10\\\\.|172\\\\.(1[6-9]|2[0-9]|3[01])\\\\.|192\\\\.168\\\\.)\\' } | Select-Object @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}, RemoteAddress, RemotePort | Group-Object Process | Select-Object Name, Count, @{N=\'Destinations\';E={($_.Group.RemoteAddress | Select-Object -Unique) -join \', \'}} | Sort-Object Count -Descending | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name          Count  Destinations\n----          -----  ------------\nchrome        12     142.250.80.46, 172.217.14.99\nsvchost       4      13.107.42.14, 204.79.197.200\nsteam         3      23.52.163.71\nunknown_app   8      185.234.72.15, 91.203.145.22<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:unknown_app making 8 connections to unfamiliar IPs | H:185.234.x and 91.203.x are Eastern European ranges | suspicious\n"
        "ANSWER: [PROACTIVE ALERT] Suspicious network activity detected:\n\n- **unknown_app** has **8 active connections** to unfamiliar external IPs (185.234.72.15, 91.203.145.22)\n- Chrome and Steam connections look normal\n\nThis process was not seen before today's software install. I recommend investigating:\n1. Check what `unknown_app` actually is\n2. Review where it was downloaded from\n3. Consider blocking it in Windows Firewall until verified\n\nWant me to identify the full path and digital signature of this process?<|im_end|>"),

    # 7062: check disk SMART data
    _tc(7062, "[IDLE] User has been inactive for 60 minutes. System has been running for 3+ years.",
        "THOUGHT: G:check disk SMART health | aging system, proactive drive monitoring | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object DeviceId, MediaType, BusType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}} | Format-Table -AutoSize"}'),

    # 7063: verify firewall is active
    _tc(7063, "[IDLE] User has been inactive for 20 minutes. System is connected to public WiFi.",
        "THOUGHT: G:verify Windows Firewall active on public network | public WiFi = higher risk | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction, DefaultOutboundAction | Format-Table -AutoSize"}'),

    # 7064: check for expired SSL certificates on local dev servers
    _tc(7064, "[IDLE] User has been inactive for 25 minutes. User runs local HTTPS dev servers.",
        "THOUGHT: G:check local SSL cert expiry | dev certs can expire silently | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\CurrentUser\\\\My | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) } | Select-Object Subject, NotAfter, @{N=\'DaysLeft\';E={[math]::Round(($_.NotAfter - (Get-Date)).TotalDays,0)}} | Sort-Object NotAfter | Format-Table -AutoSize"}'),

    # 7065: check Python environment health
    _mt(7065, "[IDLE] User has been inactive for 20 minutes. User works on multiple Python projects.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check Python env health | multiple projects, verify no conflicts | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version; pip check 2>&1 | Select-Object -First 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.11.9\ntorch 2.4.0 has requirement numpy>=1.22, but you have numpy 1.21.6.\nllama-cpp-python 0.2.88 has requirement numpy>=1.24, but you have numpy 1.21.6.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:numpy version conflict | H:torch and llama-cpp-python need newer numpy | report\n"
        "ANSWER: [PROACTIVE ALERT] Python dependency conflict detected:\n\n- **numpy 1.21.6** installed, but:\n  - `torch 2.4.0` requires numpy >= 1.22\n  - `llama-cpp-python 0.2.88` requires numpy >= 1.24\n\nThis could cause runtime errors or subtle numerical bugs. Recommended fix:\n```\npip install numpy>=1.24\n```\n\nWant me to upgrade numpy when you return?<|im_end|>"),

    # 7066: check for open RDP port
    _tc(7066, "[IDLE] User has been inactive for 30 minutes. User mentioned remote access concerns.",
        "THOUGHT: G:check if RDP port 3389 is exposed | security concern, verify RDP status | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "3389"}'),

    # 7067: check for world-writable directories
    _tc(7067, "[IDLE] User has been inactive for 35 minutes. User runs a web server from home.",
        "THOUGHT: G:check for overly permissive directories | web server from home = security audit | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Directory | ForEach-Object { $acl = Get-Acl $_.FullName; $everyone = $acl.Access | Where-Object { $_.IdentityReference -like \'*Everyone*\' -and $_.FileSystemRights -match \'Write\' }; if ($everyone) { echo \\\"WARNING: $($_.FullName) writable by Everyone\\\" } }"}'),

    # 7068: monitor swap/pagefile usage
    _mt(7068, "[IDLE] User has been inactive for 40 minutes. System has 32GB RAM. Heavy workload earlier.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check swap usage after heavy load | potential memory pressure | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_PageFileUsage | Select-Object Name, @{N=\'AllocatedMB\';E={$_.AllocatedBaseSize}}, @{N=\'UsedMB\';E={$_.CurrentUsage}}, @{N=\'PeakMB\';E={$_.PeakUsage}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                    AllocatedMB  UsedMB  PeakMB\n----                    -----------  ------  ------\nC:\\pagefile.sys         8192         6840    7950<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pagefile 6.8GB used of 8GB | H:peak was 7.95GB, nearly maxed out | system was under memory pressure\n"
        "ANSWER: [PROACTIVE ALERT] Your pagefile is heavily utilized:\n- **6.8 GB used** out of 8 GB allocated\n- Peak usage hit **7.95 GB** (97% of capacity)\n\nWith 32 GB RAM and the pagefile nearly maxed, your system was under significant memory pressure during the earlier workload. Consider:\n1. Closing memory-heavy apps you're not using\n2. Increasing pagefile size (System > Advanced > Performance Settings > Virtual Memory)\n3. Checking which processes consumed the most memory<|im_end|>"),

    # 7069: check for stale Docker images
    _tc(7069, "[IDLE] User has been inactive for 25 minutes. Docker is running with many old images.",
        "THOUGHT: G:find dangling Docker images | reclaim disk space | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker images --filter \'dangling=true\' --format \'{{.Repository}}:{{.Tag}} {{.Size}} {{.CreatedSince}}\' 2>$null; echo \'---\'; docker system df 2>$null"}'),

    # 7070: verify Git remote URLs are using SSH not HTTP
    _tc(7070, "[IDLE] User has been inactive for 15 minutes. User recently set up SSH keys.",
        "THOUGHT: G:check Git remotes are using SSH | SSH keys set up, repos should use SSH URLs | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git remote -v"}'),

    # 7071: check for large temp directories
    _mt(7071, "[IDLE] User has been inactive for 30 minutes. Disk space has been decreasing.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:audit temp directory sizes | disk space shrinking | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$dirs = @($env:TEMP, \'C:\\\\Windows\\\\Temp\', \'C:\\\\Users\\\\treyd\\\\AppData\\\\Local\\\\Temp\'); foreach ($d in $dirs) { $size = (Get-ChildItem $d -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; echo \\\"$d : $([math]::Round($size/1MB,1)) MB\\\" }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\AppData\\Local\\Temp : 4250.3 MB\nC:\\Windows\\Temp : 890.1 MB\nC:\\Users\\treyd\\AppData\\Local\\Temp : 4250.3 MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:4.25GB in user temp + 890MB in system temp | H:5.1GB total reclaimable\n"
        "ANSWER: [PROACTIVE REPORT] Temp directories are consuming **5.1 GB**:\n- User temp: **4.25 GB**\n- System temp: **890 MB**\n\nThese are safe to clean. Want me to clear the temp directories when you return? (This won't affect running applications.)<|im_end|>"),

    # 7072: check for outdated Node.js version
    _tc(7072, "[IDLE] User has been inactive for 20 minutes. User works on Node.js projects.",
        "THOUGHT: G:check Node.js version currency | outdated Node can have security issues | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "node --version; npm --version; echo \'---\'; npm outdated -g --depth=0 2>$null"}'),

    # 7073: monitor power plan settings
    _tc(7073, "[IDLE] User has been inactive for 15 minutes. User complained about laptop battery life.",
        "THOUGHT: G:check power plan | battery life concern, verify power settings | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powercfg /getactivescheme; echo \'---\'; powercfg /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 2>$null | Select-String -Pattern \'Current.*Setting\'"}'),

    # 7074: check for Python processes with high CPU
    _mt(7074, "[IDLE] User has been inactive for 50 minutes. Fans are running loud.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:identify high CPU processes | fans loud = something consuming CPU | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id    CPU_Min  MemMB\n-----------  --    -------  -----\npython       9102  892.3    3200.1\nchrome       4521  45.2     1205.3\nCode         7233  12.1     850.0\ndwm          1024  8.5      120.4<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:python PID 9102 has consumed 892 minutes of CPU and 3.2GB RAM | H:this is the cause of loud fans\n"
        "ANSWER: [PROACTIVE ALERT] Found the cause of loud fans:\n\n**Python (PID 9102)** has consumed:\n- **892 minutes of CPU time** (nearly 15 hours)\n- **3.2 GB of RAM**\n\nThis is far above normal. It appears to be a runaway process — possibly a training script or infinite loop. All other processes have normal CPU usage.\n\nWant me to identify the script and terminate it?<|im_end|>"),

    # 7075: verify VS Code extensions are up to date
    _tc(7075, "[IDLE] User has been inactive for 20 minutes. User is a heavy VS Code user.",
        "THOUGHT: G:check VS Code extension updates | proactive dev environment maintenance | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "code --list-extensions --show-versions 2>$null | Measure-Object | Select-Object @{N=\'InstalledExtensions\';E={$_.Count}}"}'),

    # 7076: check for expired or soon-to-expire passwords
    _tc(7076, "[IDLE] User has been inactive for 30 minutes. Domain-joined workstation.",
        "THOUGHT: G:check password expiry | domain account, prevent lockout | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "net user $env:USERNAME /domain 2>$null | Select-String -Pattern \'Password expires|Password last set|Password changeable\'"}'),

    # 7077: audit scheduled tasks for suspicious entries
    _mt(7077, "[IDLE] User has been inactive for 35 minutes. Malware sometimes hides in scheduled tasks.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:audit scheduled tasks | check for suspicious auto-run entries | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.State -eq \'Ready\' -and $_.TaskPath -notmatch \'\\\\\\\\Microsoft\\\\\\\\\' } | Select-Object TaskName, TaskPath, @{N=\'Action\';E={($_.Actions | Select-Object -First 1).Execute}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TaskName          TaskPath      Action\n--------          --------      ------\nGoogleUpdate      \\Google\\      C:\\Program Files\\Google\\Update\\GoogleUpdate.exe\nDockerDesktop     \\Docker\\      C:\\Program Files\\Docker\\Docker Desktop.exe\nSysCheck          \\Custom\\      C:\\Users\\treyd\\AppData\\Local\\Temp\\syscheck.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:syscheck.exe in Temp folder is suspicious | H:legitimate apps don't run from Temp | Google and Docker are fine\n"
        "ANSWER: [PROACTIVE ALERT] Suspicious scheduled task found:\n\n- **SysCheck** — runs `C:\\Users\\treyd\\AppData\\Local\\Temp\\syscheck.exe`\n  - Legitimate software does **not** run from the Temp directory\n  - This is a common malware persistence technique\n\nGoogle Update and Docker Desktop tasks are normal.\n\nI recommend:\n1. Do **not** run syscheck.exe\n2. Upload it to VirusTotal for scanning\n3. Disable this scheduled task immediately\n\nWant me to disable the task and check the file's digital signature?<|im_end|>"),

    # 7078: check for duplicate large files
    _tc(7078, "[IDLE] User has been inactive for 40 minutes. Downloads folder is very large.",
        "THOUGHT: G:find duplicate files in Downloads | reclaim wasted space | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File | Group-Object Length | Where-Object { $_.Count -gt 1 -and $_.Name -gt 10MB } | ForEach-Object { echo \\\"Potential duplicates ($([math]::Round([long]$_.Name/1MB,1)) MB each):\\\"; $_.Group | Select-Object Name | ForEach-Object { echo \\\"  $($_.Name)\\\" } } | Select-Object -First 20"}'),

    # 7079: check Wi-Fi signal quality
    _tc(7079, "[IDLE] User has been inactive for 15 minutes. User complained about slow internet.",
        "THOUGHT: G:check Wi-Fi signal quality | slow internet complaint, check signal strength | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netsh wlan show interfaces | Select-String -Pattern \'SSID|Signal|Channel|Radio|Receive|Transmit|Band\'"}'),
]
