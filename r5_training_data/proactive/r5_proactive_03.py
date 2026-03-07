"""Round 5 — Proactive Background SFT Examples (Batch 03).

Nums 7040-7059 (20 examples).
Focus: developer workflow assistance, preemptive alerts, resource optimization.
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

    # 7040: preemptive — check if dev server is still running
    _tc(7040, "[IDLE] User has been inactive for 30 minutes. User started a dev server 4 hours ago.",
        "THOUGHT: G:check if dev server still healthy | server running 4h, verify it's alive | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "8000"}'),

    # 7041: monitor — check for Windows Defender real-time protection
    _tc(7041, "[IDLE] User has been inactive for 15 minutes. User recently installed new software.",
        "THOUGHT: G:verify Defender real-time protection active | new software install, ensure protection is still on | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AntivirusEnabled, IoavProtectionEnabled, NISEnabled"}'),

    # 7042: disk fragmentation check (HDD)
    _tc(7042, "[IDLE] User has been inactive for 45 minutes. System has an HDD data drive.",
        "THOUGHT: G:check HDD fragmentation | HDD data drive may need optimization | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Optimize-Volume -DriveLetter D -Analyze -Verbose 2>$null"}'),

    # 7043: check for leaked ports exposed to WAN
    _mt(7043, "[IDLE] User has been inactive for 20 minutes. User runs development servers.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check if dev ports exposed to WAN | developer runs servers, ensure not exposed | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalAddress -eq \'0.0.0.0\' -or $_.LocalAddress -eq \'::\'  } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object LocalPort | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: LocalPort  Process\n---------  -------\n     3000  node\n     5000  python\n     8000  python\n     8080  java<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:4 services listening on all interfaces | H:3000,5000,8000,8080 bound to 0.0.0.0 | potential security risk\n"
        "ANSWER: [PROACTIVE ALERT] 4 development servers are listening on **all interfaces** (0.0.0.0):\n- Port 3000 (node), 5000 (python), 8000 (python), 8080 (java)\n\nThese are accessible from your local network. If your router has port forwarding or UPnP enabled, they could be accessible from the internet. Consider binding to `127.0.0.1` instead of `0.0.0.0` for local-only development.<|im_end|>"),

    # 7044: check for Python __pycache__ bloat
    _tc(7044, "[IDLE] User has been inactive for 20 minutes. Project directory is getting large.",
        "THOUGHT: G:check __pycache__ size | project may have accumulated cache | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Directory -Filter __pycache__ | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File | Measure-Object -Property Length -Sum).Sum; [PSCustomObject]@{Path=$_.FullName; SizeMB=[math]::Round($size/1MB,2)} } | Measure-Object SizeMB -Sum | Select-Object @{N=\'TotalCacheMB\';E={$_.Sum}}, Count"}'),

    # 7045: verify no orphaned Docker volumes
    _tc(7045, "[IDLE] User has been inactive for 30 minutes. Docker has been actively used.",
        "THOUGHT: G:check orphaned Docker volumes | Docker in use, check for wasted space | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker volume ls -qf dangling=true | Measure-Object | Select-Object @{N=\'OrphanedVolumes\';E={$_.Count}} 2>$null"}'),

    # 7046: preemptive — detect potential memory leak
    _mt(7046, "[IDLE] User has been inactive for 60 minutes. A Python process has been running for 12 hours.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check long-running Python process | 12h runtime, potential memory leak | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python | Where-Object { ((Get-Date) - $_.StartTime).TotalHours -gt 10 } | Select-Object Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'RunHours\';E={[math]::Round(((Get-Date)-$_.StartTime).TotalHours,1)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Id    MemMB  CPU_Min  RunHours\n--    -----  -------  --------\n8742  2450.3  145.2    12.4<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python using 2.4GB after 12h | H:PID 8742, high memory, may be leaking\n"
        "ANSWER: [PROACTIVE ALERT] Long-running Python process (PID 8742):\n- Memory: **2.4 GB** after 12.4 hours\n- CPU: 145 minutes total\n\nThis may indicate a memory leak. If this is a server or training script, it's worth investigating. I can check its command line to identify the script when you return.<|im_end|>"),

    # 7047: check browser extension count
    _tc(7047, "[IDLE] User has been inactive for 15 minutes. Chrome is using significant memory.",
        "THOUGHT: G:Chrome memory analysis | Chrome is heavy, check extension impact | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process chrome -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum | Select-Object @{N=\'TotalChromeMB\';E={[math]::Round($_.Sum/1MB,1)}}, Count"}'),

    # 7048: verify backup schedule
    _tc(7048, "[IDLE] User has been inactive for 30 minutes. System backup is configured.",
        "THOUGHT: G:verify backup schedule | ensure backups are running on schedule | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.TaskName -like \'*backup*\' -or $_.TaskName -like \'*Backup*\' } | Select-Object TaskName, State, @{N=\'LastRun\';E={$_.LastRunTime}}, @{N=\'NextRun\';E={$_.NextRunTime}} | Format-Table -AutoSize"}'),

    # 7049: monitor for new network connections
    _tc(7049, "[IDLE] User has been inactive for 40 minutes. User expressed concern about security earlier.",
        "THOUGHT: G:check for new network connections | user has security concerns | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 7050: check for Windows event log errors
    _tc(7050, "[IDLE] User has been inactive for 20 minutes. System has been unstable lately.",
        "THOUGHT: G:check recent error events | system instability, look for patterns | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\'; Level=1,2; StartTime=(Get-Date).AddHours(-24)} -MaxEvents 15 -ErrorAction SilentlyContinue | Select-Object TimeCreated, ProviderName, @{N=\'Msg\';E={$_.Message.Substring(0, [Math]::Min(100, $_.Message.Length))}} | Format-Table -AutoSize"}'),

    # 7051: proactive — clean npm cache
    _tc(7051, "[IDLE] User has been inactive for 25 minutes. User does frequent npm installs.",
        "THOUGHT: G:check npm cache size | frequent npm usage, cache may be large | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm cache ls 2>$null | Measure-Object | Select-Object @{N=\'CacheEntries\';E={$_.Count}}; $cachePath = npm config get cache 2>$null; if ($cachePath) { $size = (Get-ChildItem $cachePath -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; echo \\"Cache size: $([math]::Round($size/1MB,1)) MB\\" }"}'),

    # 7052: check for auto-start programs slowing boot
    _mt(7052, "[IDLE] User mentioned slow boot times. System booted 1 hour ago.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze startup impact | user complained about slow boot | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                Command                              Location\n----                -------                              --------\nDiscord             C:\\Users\\treyd\\AppData\\..\\Discord.exe  HKCU:Run\nSpotify             C:\\Users\\treyd\\AppData\\..\\Spotify.exe  HKCU:Run\nOneDrive            C:\\Program Files\\..\\OneDrive.exe      HKCU:Run\nSteam               C:\\Program Files..\\Steam.exe          HKCU:Run\nEpic Games          C:\\Program Files..\\EpicGames.exe      HKCU:Run\nRGB Fusion          C:\\Program Files..\\RGBFusion.exe       HKLM:Run\nRealtek Audio       C:\\Program Files..\\RtAudio.exe         HKLM:Run<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:7 startup programs | H:Discord, Spotify, Steam, Epic are non-essential at boot\n"
        "ANSWER: [PROACTIVE REPORT] 7 programs launch at startup. Non-essential items that slow boot:\n- **Discord** — can be opened manually\n- **Spotify** — can be opened manually  \n- **Steam** — can be opened manually\n- **Epic Games** — can be opened manually\n\nDisabling these 4 from startup could significantly reduce boot time. Essential items (OneDrive, Realtek Audio) should remain. Want me to disable the non-essential startup entries?<|im_end|>"),

    # 7053: check Git LFS status
    _tc(7053, "[IDLE] User has been inactive for 15 minutes. Project uses Git LFS for large files.",
        "THOUGHT: G:check Git LFS status | ensure LFS is tracking correctly | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git lfs status 2>$null; if ($LASTEXITCODE -ne 0) { echo \'Git LFS not installed or not configured\' }"}'),

    # 7054: monitor SSD write amplification
    _tc(7054, "[IDLE] User has been inactive for 30 minutes. User has NVMe SSD.",
        "THOUGHT: G:check SSD health metrics | proactive drive health monitoring | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-StorageReliabilityCounter -PhysicalDisk (Get-PhysicalDisk) -ErrorAction SilentlyContinue | Select-Object DeviceId, ReadErrorsTotal, WriteErrorsTotal, Wear, Temperature, PowerOnHours"}'),

    # 7055: verify antivirus exclusions for dev tools
    _tc(7055, "[IDLE] User has been inactive for 20 minutes. Compilation was slow today.",
        "THOUGHT: G:check AV exclusions for dev tools | slow compilation may be AV scanning build output | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath 2>$null"}'),

    # 7056: detect large log file growth
    _mt(7056, "[IDLE] User has been inactive for 25 minutes. Dev server has been running for 48 hours.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check log file sizes | 48h server uptime, logs may have grown large | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -File -Include *.log -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 100MB } | Select-Object @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,1)}}, FullName | Sort-Object SizeMB -Descending | Select-Object -First 5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: SizeMB  FullName\n------  --------\n1250.0  C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\server.log\n340.0   C:\\Users\\treyd\\AppData\\Local\\npm-cache\\debug.log<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:server.log is 1.25GB | H:very large log files found\n"
        "ANSWER: [PROACTIVE ALERT] Large log files detected:\n- `sovereign/server.log` — **1.25 GB** (48 hours of server output)\n- `npm-cache/debug.log` — 340 MB\n\nTotal: ~1.6 GB of log files. The server log should be rotated. Want me to truncate the server log or set up log rotation?<|im_end|>"),

    # 7057: verify SSH key permissions
    _tc(7057, "[IDLE] User has been inactive for 15 minutes. User recently set up SSH keys.",
        "THOUGHT: G:verify SSH key permissions | new SSH setup, check permissions are correct | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh -File -ErrorAction SilentlyContinue | Select-Object Name, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime"}'),

    # 7058: check for pending system restart
    _tc(7058, "[IDLE] User has been inactive for 30 minutes. Windows Update ran recently.",
        "THOUGHT: G:check if restart pending | updates may require restart | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$pending = (Test-Path \'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Auto Update\\RebootRequired\') -or (Test-Path \'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Component Based Servicing\\RebootPending\'); if ($pending) { echo \'RESTART REQUIRED: System has pending updates that require a restart.\' } else { echo \'No pending restart.\' }"}'),

    # 7059: monitor GPU temperature during idle
    _tc(7059, "[IDLE] User has been inactive for 40 minutes. GPU was under heavy load for ML training earlier.",
        "THOUGHT: G:check GPU temp after heavy load | post-training cooldown check | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showtemp --showpower --showuse --showmemuse"}'),
]
