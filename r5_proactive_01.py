"""Round 5 --- Proactive Background SFT Examples (Batch 01).

Nums 7000-7019 (20 examples).
Focus: autonomous system monitoring, maintenance, security checks, optimization.
The model initiates actions without being asked --- during idle periods.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7000: check disk space proactively
    _tc(7000, "[IDLE] User has been inactive for 15 minutes. Last activity: browsing web.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- disk usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run PowerShell Get-PSDrive to check disk space. (Risk: Low, Time: Fast)\n"
        "Option B: Use system_map to query disk info. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell gives detailed per-drive breakdown.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return drive letters with used and free space in GB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,2)}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7001: check for Windows updates
    _tc(7001, "[IDLE] User has been inactive for 20 minutes. System has not been updated in 14 days.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- update status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query installed hotfixes via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Use Windows Update COM API. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-HotFix is quick and sufficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent hotfix IDs with install dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5 HotFixID, Description, InstalledOn"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7002: monitor CPU temperature
    _tc(7002, "[IDLE] User has been inactive for 10 minutes. GPU has been under heavy load for the past hour.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- GPU temperature is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use rocm-smi to check GPU temps and utilization. (Risk: Low, Time: Fast)\n"
        "Option B: Query WMI for thermal data. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- rocm-smi gives precise AMD GPU readings.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return GPU temperature and utilization percentages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showtemp --showuse"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7003: scan for unusual network connections
    _mt(7003, "[IDLE] User has been inactive for 30 minutes. It is 2:00 AM.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- network connections are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use network_monitor to check active connections. (Risk: Low, Time: Fast)\n"
        "Option B: Use shell with Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor provides structured connection data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of active connections with remote IPs and ports.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 23 active connections. 3 connections to unknown IPs: 45.33.32.156:443, 104.26.10.234:443, 185.199.108.133:443<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Got connection list with 3 unknown IPs as expected at 2 AM. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PTR lookup will return hostnames for these IPs.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"target": "45.33.32.156", "record_type": "PTR"}<|im_end|>',
        sys_prompt=_SYS_PROACTIVE),

    # 7004: clean temp files
    _tc(7004, "[IDLE] User has been inactive for 25 minutes. Temp directory has not been cleaned in 30 days.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- temp file state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Measure old temp files with PowerShell. (Risk: Low, Time: Moderate)\n"
        "Option B: Use file_read to check temp contents. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- PowerShell can filter by age and aggregate size.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return count and total size of temp files older than 7 days.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem $env:TEMP -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) } | Measure-Object -Property Length -Sum | Select-Object @{N=\'OldTempFilesMB\';E={[math]::Round($_.Sum/1MB,2)}}, Count"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7005: check for failed services
    _tc(7005, "[IDLE] User has been inactive for 10 minutes. System booted 2 hours ago.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- service status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query services set to Automatic that are not Running. (Risk: Low, Time: Fast)\n"
        "Option B: Use system_map for service info. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct PowerShell query is precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of auto-start services that failed to start.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service | Where-Object { $_.StartType -eq \'Automatic\' -and $_.Status -ne \'Running\' } | Select-Object Name, DisplayName, Status | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7006: verify backup integrity
    _tc(7006, "[IDLE] User has been inactive for 45 minutes. Last backup was 3 days ago.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- backup state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if backup drive D: exists and list recent backups. (Risk: Low, Time: Fast)\n"
        "Option B: Use file_read on backup config. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct filesystem check is most reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent backup directories with timestamps, or report drive not found.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "if (Test-Path D:\\\\backup) { Get-ChildItem D:\\\\backup -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, LastWriteTime } else { Write-Output \'Backup drive D: not found\' }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7007: monitor RAM usage trends
    _mt(7007, "[IDLE] User has been inactive for 15 minutes. System has been running for 72 hours.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- memory usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List top processes by working set. (Risk: Low, Time: Fast)\n"
        "Option B: Use system_map for memory overview. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- process-level detail reveals potential memory leaks.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return top 10 processes by memory usage with CPU time.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id   MemMB  CPU_Sec\n-----------  --   -----  -------\nchrome      4521  3200.5  1542.3\ncode        8901  1100.2  890.1\npython      12340  850.0  2100.5\nDiscord     6789   620.3  320.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Got process memory breakdown. Chrome at 3.2GB is the top consumer. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] System memory usage after 72 hours uptime:\n- Chrome is the top consumer at 3.2 GB (expected with many tabs)\n- VS Code at 1.1 GB, Python process at 850 MB\n- No obvious memory leaks detected --- usage is consistent with running applications\n- Recommendation: Consider restarting Chrome if tabs are stale to reclaim ~1-2 GB<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7008: check SSL certificate expiry for user's websites
    _tc(7008, "[IDLE] User is a web developer. Has projects deployed at api.myapp.com.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- certificate expiry is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Connect via TLS and read cert expiry with PowerShell. (Risk: Low, Time: Moderate)\n"
        "Option B: Use encrypted_traffic tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct TLS connection gives exact cert details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return cert expiration date and days remaining.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$site = \'api.myapp.com\'; $tcp = New-Object Net.Sockets.TcpClient($site, 443); $ssl = New-Object Net.Security.SslStream($tcp.GetStream()); $ssl.AuthenticateAsClient($site); $cert = $ssl.RemoteCertificate; $expiry = [datetime]::Parse($cert.GetExpirationDateString()); Write-Output \\"$site cert expires: $expiry ($(($expiry - (Get-Date)).Days) days remaining)\\"; $tcp.Close()"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7009: IDS quick scan
    _tc(7009, "[IDLE] User has been inactive for 20 minutes. Last security scan was 7 days ago.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- security scan results are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run IDS quick scan. (Risk: Low, Time: Moderate)\n"
        "Option B: Run full Defender scan. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- quick scan is appropriate for idle-time proactive check.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return quick scan results with any detected anomalies.\n\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"scan_type": "quick"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7010: check for outdated Python packages
    _tc(7010, "[IDLE] User has been inactive for 15 minutes. User is a Python developer.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- package versions are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip list --outdated. (Risk: Low, Time: Moderate)\n"
        "Option B: Run pip audit. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- shows all outdated packages with versions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of outdated packages with current and latest versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --outdated --format=columns 2>$null | Select-Object -First 15"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7011: monitor network latency
    _tc(7011, "[IDLE] User reported slow internet earlier today.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- network latency is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Ping Google DNS multiple times for latency samples. (Risk: Low, Time: Moderate)\n"
        "Option B: Use network_monitor tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- multiple pings give latency distribution.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return round-trip times in milliseconds for 5 pings.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "1..5 | ForEach-Object { Test-NetConnection -ComputerName 8.8.8.8 -InformationLevel Detailed | Select-Object PingReplyDetails } | ForEach-Object { $_.PingReplyDetails.RoundtripTime }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7012: check if Docker containers are healthy
    _tc(7012, "[IDLE] User has been inactive for 20 minutes. User runs Docker containers for development.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- container status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run docker ps -a for container status. (Risk: Low, Time: Fast)\n"
        "Option B: Use container_control tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- docker ps gives full status with ports.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return container names, status, and port mappings.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps -a --format \\"table {{.Names}}\\t{{.Status}}\\t{{.Ports}}\\" 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7013: scan for large unnecessary files
    _mt(7013, "[IDLE] User has been inactive for 30 minutes. Disk C: has 15 GB free.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- file sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find files larger than 500MB in user directory. (Risk: Low, Time: Moderate)\n"
        "Option B: Use system_map for disk overview. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- finding large files directly reveals cleanup candidates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of large files with paths and sizes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 500MB } | Select-Object @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,1)}}, FullName | Sort-Object SizeMB -Descending | Select-Object -First 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: SizeMB  FullName\n------  --------\n4200.0  C:\\Users\\treyd\\Downloads\\ubuntu-24.04.iso\n2100.0  C:\\Users\\treyd\\Downloads\\windows_sdk.zip\n1800.0  C:\\Users\\treyd\\AppData\\Local\\Temp\\extract_001.tmp<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 3 large files totaling 8.1GB recoverable. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Disk C: is low on space (15 GB free). Found potential cleanup candidates:\n- `ubuntu-24.04.iso` in Downloads --- 4.2 GB (if installation is complete)\n- `windows_sdk.zip` in Downloads --- 2.1 GB (if already extracted)\n- Temp file `extract_001.tmp` --- 1.8 GB (safe to delete)\n\nTotal recoverable: ~8.1 GB. Want me to delete any of these?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7014: verify firewall rules
    _tc(7014, "[IDLE] User has been inactive for 25 minutes. New software was installed today.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- firewall rules are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query inbound firewall rules via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Use shell with netsh. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell gives structured rule data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return enabled inbound rules with public profile.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule -Direction Inbound -Enabled True | Where-Object { $_.Profile -like \'*Public*\' } | Select-Object DisplayName, Direction, Action, Profile | Sort-Object DisplayName | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7015: check git repo for uncommitted changes
    _tc(7015, "[IDLE] User has been inactive for 20 minutes. User was coding before going idle.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- git status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run git status in the sovereign project. (Risk: Low, Time: Fast)\n"
        "Option B: Scan all Desktop repos. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- check the active project first.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return short status of changed files and last commit.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status --short && echo --- && echo \'Last commit:\' && git log --oneline -1"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7016: encrypted traffic analysis
    _tc(7016, "[IDLE] User has been inactive for 40 minutes. It is 11:00 PM.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- traffic analysis is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use encrypted_traffic to analyze TLS connections. (Risk: Low, Time: Moderate)\n"
        "Option B: Manually check connections with netstat. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- encrypted_traffic tool provides TLS-specific analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return TLS connection analysis with cipher suites and destinations.\n\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze", "interface": "default"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7017: check scheduled tasks for suspicious entries
    _tc(7017, "[IDLE] User has been inactive for 15 minutes. System was recently cleaned of adware.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- scheduled tasks can persist after adware removal.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query non-Microsoft scheduled tasks. (Risk: Low, Time: Fast)\n"
        "Option B: Run full task audit with sc. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- filtering out Microsoft tasks reveals third-party entries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return non-Microsoft scheduled tasks with their paths and triggers.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.State -eq \'Ready\' -and $_.TaskPath -notlike \'\\\\Microsoft*\' } | Select-Object TaskName, TaskPath, @{N=\'NextRun\';E={$_.Triggers.StartBoundary}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7018: monitor for unusual process activity
    _mt(7018, "[IDLE] User has been inactive for 30 minutes. CPU usage spiked to 95% briefly.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process data is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List top CPU-consuming processes. (Risk: Low, Time: Fast)\n"
        "Option B: Use system_map for process overview. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- sorting by CPU reveals the spike source.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return top 10 processes sorted by CPU time.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 ProcessName, Id, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName     Id   CPU_Sec   MemMB\n-----------     --   -------   -----\nunknown_svc   15432  890.2     45.3\nchrome         4521  1542.3   3200.5\ncode           8901   890.1   1100.2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found unknown_svc PID 15432 with high CPU. Suspicious process. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return process path and command line for PID 15432.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process -Id 15432 | Select-Object ProcessName, Id, Path, StartTime, @{N=\'CommandLine\';E={(Get-CimInstance Win32_Process -Filter \\"ProcessId=15432\\").CommandLine}}"}<|im_end|>',
        sys_prompt=_SYS_PROACTIVE),

    # 7019: check for open ports that shouldn't be
    _tc(7019, "[IDLE] User has been inactive for 20 minutes. User recently installed a development server.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- open ports are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan common service ports with port_scanner. (Risk: Low, Time: Moderate)\n"
        "Option B: Use Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- port_scanner checks specific dangerous ports.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return open/closed status for common service ports on localhost.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "21,22,23,25,53,80,110,143,443,445,993,995,1433,3306,3389,5432,5900,6379,8080,8443,9200,27017"}',
        sys_prompt=_SYS_PROACTIVE),
]
