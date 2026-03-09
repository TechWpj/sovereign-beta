"""Round 5 --- Proactive Background SFT Examples (Batch 03).

Nums 7040-7059 (20 examples).
Focus: developer workflow assistance, preemptive alerts, resource optimization.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7040: preemptive --- check if dev server is still running
    _tc(7040, "[IDLE] User has been inactive for 30 minutes. User started a dev server 4 hours ago.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- dev server status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan port 8000 with port_scanner. (Risk: Low, Time: Fast)\n"
        "Option B: Check for Python processes listening. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- port_scanner directly tests if server responds.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port 8000 will show as open if server is still running.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "8000"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7041: monitor --- check for Windows Defender real-time protection
    _tc(7041, "[IDLE] User has been inactive for 15 minutes. User recently installed new software.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- new software may have disabled protection.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Defender status via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Check Windows Security app state. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-MpComputerStatus gives all protection flags.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return protection status booleans for all Defender components.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AntivirusEnabled, IoavProtectionEnabled, NISEnabled"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7042: disk fragmentation check (HDD)
    _tc(7042, "[IDLE] User has been inactive for 45 minutes. System has an HDD data drive.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- fragmentation state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run Optimize-Volume analyze on HDD. (Risk: Low, Time: Moderate)\n"
        "Option B: Check defragmentation schedule. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- analyzing the volume gives current fragmentation level.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return fragmentation analysis results for drive D.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Optimize-Volume -DriveLetter D -Analyze -Verbose 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7043: check for leaked ports exposed to WAN
    _mt(7043, "[IDLE] User has been inactive for 20 minutes. User runs development servers.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- dev servers may bind to 0.0.0.0 by default.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List all TCP listeners bound to 0.0.0.0 or ::. (Risk: Low, Time: Fast)\n"
        "Option B: Use port_scanner on external IP. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- checking local listen addresses reveals exposed ports.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return ports listening on all interfaces with process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalAddress -eq \'0.0.0.0\' -or $_.LocalAddress -eq \'::\'  } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object LocalPort | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: LocalPort  Process\n---------  -------\n     3000  node\n     5000  python\n     8000  python\n     8080  java<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 4 services on 0.0.0.0 as suspected. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] 4 development servers are listening on **all interfaces** (0.0.0.0):\n- Port 3000 (node), 5000 (python), 8000 (python), 8080 (java)\n\nThese are accessible from your local network. If your router has port forwarding or UPnP enabled, they could be accessible from the internet. Consider binding to `127.0.0.1` instead of `0.0.0.0` for local-only development.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7044: check for Python __pycache__ bloat
    _tc(7044, "[IDLE] User has been inactive for 20 minutes. Project directory is getting large.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- cache size is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find and measure all __pycache__ directories. (Risk: Low, Time: Moderate)\n"
        "Option B: Check .pyc file count. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- aggregating __pycache__ size shows total impact.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return total __pycache__ size and directory count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Directory -Filter __pycache__ | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File | Measure-Object -Property Length -Sum).Sum; [PSCustomObject]@{Path=$_.FullName; SizeMB=[math]::Round($size/1MB,2)} } | Measure-Object SizeMB -Sum | Select-Object @{N=\'TotalCacheMB\';E={$_.Sum}}, Count"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7045: verify no orphaned Docker volumes
    _tc(7045, "[IDLE] User has been inactive for 30 minutes. Docker has been actively used.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Docker volume state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List dangling Docker volumes. (Risk: Low, Time: Fast)\n"
        "Option B: Run docker system df. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- filtering dangling volumes directly identifies orphans.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return count of orphaned Docker volumes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker volume ls -qf dangling=true | Measure-Object | Select-Object @{N=\'OrphanedVolumes\';E={$_.Count}} 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7046: preemptive --- detect potential memory leak
    _mt(7046, "[IDLE] User has been inactive for 60 minutes. A Python process has been running for 12 hours.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process memory is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find Python processes running over 10 hours and check memory. (Risk: Low, Time: Fast)\n"
        "Option B: Check all processes by memory. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- filtering by runtime targets the long-running process.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return Python process with high memory after 12 hours runtime.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python | Where-Object { ((Get-Date) - $_.StartTime).TotalHours -gt 10 } | Select-Object Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'RunHours\';E={[math]::Round(((Get-Date)-$_.StartTime).TotalHours,1)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Id    MemMB  CPU_Min  RunHours\n--    -----  -------  --------\n8742  2450.3  145.2    12.4<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. PID 8742 using 2.4GB after 12.4 hours. Potential memory leak. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Long-running Python process (PID 8742):\n- Memory: **2.4 GB** after 12.4 hours\n- CPU: 145 minutes total\n\nThis may indicate a memory leak. If this is a server or training script, it's worth investigating. I can check its command line to identify the script when you return.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7047: check browser extension count
    _tc(7047, "[IDLE] User has been inactive for 15 minutes. Chrome is using significant memory.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Chrome memory is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Aggregate Chrome process memory usage. (Risk: Low, Time: Fast)\n"
        "Option B: Count Chrome extension directories. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- total Chrome memory shows overall impact.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return total Chrome memory and process count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process chrome -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum | Select-Object @{N=\'TotalChromeMB\';E={[math]::Round($_.Sum/1MB,1)}}, Count"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7048: verify backup schedule
    _tc(7048, "[IDLE] User has been inactive for 30 minutes. System backup is configured.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- backup task status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query scheduled tasks matching backup. (Risk: Low, Time: Fast)\n"
        "Option B: Check backup directory for recent files. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- task scheduler shows last and next run times.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return backup task names with last and next run times.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.TaskName -like \'*backup*\' -or $_.TaskName -like \'*Backup*\' } | Select-Object TaskName, State, @{N=\'LastRun\';E={$_.LastRunTime}}, @{N=\'NextRun\';E={$_.NextRunTime}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7049: monitor for new network connections
    _tc(7049, "[IDLE] User has been inactive for 40 minutes. User expressed concern about security earlier.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- network connections are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use network_monitor to check active connections. (Risk: Low, Time: Fast)\n"
        "Option B: Use Get-NetTCPConnection. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- network_monitor provides a structured view.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return active connections with remote IPs and process info.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7050: check for Windows event log errors
    _tc(7050, "[IDLE] User has been inactive for 20 minutes. System has been unstable lately.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- event log data is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query System event log for errors in last 24h. (Risk: Low, Time: Fast)\n"
        "Option B: Check Application log instead. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- System log covers driver and OS-level issues.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent system errors with timestamps and provider names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\'; Level=1,2; StartTime=(Get-Date).AddHours(-24)} -MaxEvents 15 -ErrorAction SilentlyContinue | Select-Object TimeCreated, ProviderName, @{N=\'Msg\';E={$_.Message.Substring(0, [Math]::Min(100, $_.Message.Length))}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7051: proactive --- clean npm cache
    _tc(7051, "[IDLE] User has been inactive for 25 minutes. User does frequent npm installs.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- npm cache size is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check npm cache stats and size. (Risk: Low, Time: Fast)\n"
        "Option B: List npm cache directory. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- npm cache ls with size calculation gives overview.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return cache entry count and total size in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm cache ls 2>$null | Measure-Object | Select-Object @{N=\'CacheEntries\';E={$_.Count}}; $cachePath = npm config get cache 2>$null; if ($cachePath) { $size = (Get-ChildItem $cachePath -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; echo \\"Cache size: $([math]::Round($size/1MB,1)) MB\\" }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7052: check for auto-start programs slowing boot
    _mt(7052, "[IDLE] User mentioned slow boot times. System booted 1 hour ago.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- startup programs are semi-static but can change.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List all startup programs via WMI. (Risk: Low, Time: Fast)\n"
        "Option B: Check Task Manager startup impact. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- WMI gives full startup command list.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return startup program names, commands, and locations.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                Command                              Location\n----                -------                              --------\nDiscord             C:\\Users\\treyd\\AppData\\..\\Discord.exe  HKCU:Run\nSpotify             C:\\Users\\treyd\\AppData\\..\\Spotify.exe  HKCU:Run\nOneDrive            C:\\Program Files\\..\\OneDrive.exe      HKCU:Run\nSteam               C:\\Program Files..\\Steam.exe          HKCU:Run\nEpic Games          C:\\Program Files..\\EpicGames.exe      HKCU:Run\nRGB Fusion          C:\\Program Files..\\RGBFusion.exe       HKLM:Run\nRealtek Audio       C:\\Program Files..\\RtAudio.exe         HKLM:Run<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 7 startup programs. 4 are non-essential for boot. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] 7 programs launch at startup. Non-essential items that slow boot:\n- **Discord** --- can be opened manually\n- **Spotify** --- can be opened manually  \n- **Steam** --- can be opened manually\n- **Epic Games** --- can be opened manually\n\nDisabling these 4 from startup could significantly reduce boot time. Essential items (OneDrive, Realtek Audio) should remain. Want me to disable the non-essential startup entries?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7053: check Git LFS status
    _tc(7053, "[IDLE] User has been inactive for 15 minutes. Project uses Git LFS for large files.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Git LFS state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run git lfs status in the project. (Risk: Low, Time: Fast)\n"
        "Option B: Check .gitattributes for LFS patterns. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- git lfs status shows tracking and upload state.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return LFS tracking status or indicate LFS is not configured.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git lfs status 2>$null; if ($LASTEXITCODE -ne 0) { echo \'Git LFS not installed or not configured\' }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7054: monitor SSD write amplification
    _tc(7054, "[IDLE] User has been inactive for 30 minutes. User has NVMe SSD.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- SSD reliability data is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query storage reliability counters. (Risk: Low, Time: Fast)\n"
        "Option B: Use CrystalDiskInfo. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PowerShell gives SMART-equivalent data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return read/write error totals, wear, temperature, and power-on hours.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-StorageReliabilityCounter -PhysicalDisk (Get-PhysicalDisk) -ErrorAction SilentlyContinue | Select-Object DeviceId, ReadErrorsTotal, WriteErrorsTotal, Wear, Temperature, PowerOnHours"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7055: verify antivirus exclusions for dev tools
    _tc(7055, "[IDLE] User has been inactive for 20 minutes. Compilation was slow today.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- AV exclusions are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List Defender exclusion paths. (Risk: Low, Time: Fast)\n"
        "Option B: Check Defender performance stats. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- checking exclusions reveals if dev tools are being scanned.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of excluded paths, or empty if none configured.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7056: detect large log file growth
    _mt(7056, "[IDLE] User has been inactive for 25 minutes. Dev server has been running for 48 hours.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- log file sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find .log files larger than 100MB. (Risk: Low, Time: Moderate)\n"
        "Option B: Check specific server log. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- searching broadly catches all large logs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return large log files with sizes and paths.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -File -Include *.log -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 100MB } | Select-Object @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,1)}}, FullName | Sort-Object SizeMB -Descending | Select-Object -First 5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: SizeMB  FullName\n------  --------\n1250.0  C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\server.log\n340.0   C:\\Users\\treyd\\AppData\\Local\\npm-cache\\debug.log<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 2 large log files totaling 1.6GB. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Large log files detected:\n- `sovereign/server.log` --- **1.25 GB** (48 hours of server output)\n- `npm-cache/debug.log` --- 340 MB\n\nTotal: ~1.6 GB of log files. The server log should be rotated. Want me to truncate the server log or set up log rotation?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7057: verify SSH key permissions
    _tc(7057, "[IDLE] User has been inactive for 15 minutes. User recently set up SSH keys.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- SSH key files are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List SSH key files with sizes and dates. (Risk: Low, Time: Fast)\n"
        "Option B: Check SSH key permissions with ACLs. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- listing files confirms they exist and shows basic info.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return SSH key filenames with sizes and modification dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh -File -ErrorAction SilentlyContinue | Select-Object Name, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7058: check for pending system restart
    _tc(7058, "[IDLE] User has been inactive for 30 minutes. Windows Update ran recently.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- reboot-required flags are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check registry keys for pending reboot. (Risk: Low, Time: Fast)\n"
        "Option B: Check Windows Update service status. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- registry keys are the definitive source for reboot state.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return whether a restart is required or not.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$pending = (Test-Path \'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Auto Update\\RebootRequired\') -or (Test-Path \'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Component Based Servicing\\RebootPending\'); if ($pending) { echo \'RESTART REQUIRED: System has pending updates that require a restart.\' } else { echo \'No pending restart.\' }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7059: monitor GPU temperature during idle
    _tc(7059, "[IDLE] User has been inactive for 40 minutes. GPU was under heavy load for ML training earlier.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- GPU thermal state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check GPU temps and power with rocm-smi. (Risk: Low, Time: Fast)\n"
        "Option B: Query WMI for GPU info. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- rocm-smi gives temp, power, utilization, and VRAM.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return GPU temperature, power, utilization, and VRAM usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showtemp --showpower --showuse --showmemuse"}',
        sys_prompt=_SYS_PROACTIVE),
]
