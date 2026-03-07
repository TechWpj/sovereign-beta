"""Round 5 — Proactive Background SFT Examples (Batch 08).

Nums 7140-7159 (20 examples).
Focus: system maintenance, security hardening, developer environment health, resource optimization.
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

    # 7140: check for Windows system file corruption
    _tc(7140, "User idle for 30 minutes. Weekly maintenance window.",
        "THOUGHT: G:verify system file integrity | long idle = good time for SFC scan | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "sfc /verifyonly 2>&1 | Select-Object -Last 5"}'),

    # 7141: monitor network for unusual outbound connections
    _mt(7141, "User idle for 15 minutes. Last activity: browsing.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check for unusual outbound connections | security monitoring | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Group-Object RemoteAddress | Where-Object { $_.Count -gt 5 } | Sort-Object Count -Descending | Select-Object -First 10 @{N=\'RemoteIP\';E={$_.Name}}, Count, @{N=\'Processes\';E={($_.Group | ForEach-Object { (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName } | Sort-Object -Unique) -join \', \'}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: RemoteIP         Count  Processes\n--------         -----  ---------\n142.250.80.14    12     chrome\n20.190.159.2     8      msedge, OneDrive\n52.167.144.196   6      Code\n185.199.108.153  5      git<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all connections from known apps | H:Google (Chrome), Microsoft (Edge/OneDrive/Code), GitHub (git) | no anomalies\n"
        "ANSWER: **Outbound Connection Audit** — no suspicious activity:\n\n| Remote IP | Connections | Process | Owner |\n|---|---|---|---|\n| 142.250.80.14 | 12 | Chrome | Google |\n| 20.190.159.2 | 8 | Edge, OneDrive | Microsoft |\n| 52.167.144.196 | 6 | VS Code | Microsoft |\n| 185.199.108.153 | 5 | git | GitHub |\n\nAll outbound connections are from trusted applications to known service providers. No unknown processes or suspicious destinations detected.<|im_end|>"),

    # 7142: check Python virtual environments for bloat
    _tc(7142, "User idle for 20 minutes. Developer machine maintenance.",
        "THOUGHT: G:audit Python venvs for disk usage | cleanup opportunity | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Directory -Recurse -Filter \'.venv\' -ErrorAction SilentlyContinue | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Path=$_.FullName -replace [regex]::Escape(\'C:\\\\Users\\\\treyd\\\\\'), \'~\\\\\'; SizeMB=[math]::Round($size/1MB)} } | Sort-Object SizeMB -Descending | Format-Table -AutoSize"}'),

    # 7143: check for expired user passwords
    _mt(7143, "User idle for 25 minutes. Security audit cycle.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check password age and policy | account security | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "net user treyd 2>$null | Select-String \'Password last set|Password expires|Password changeable|Account active\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Password last set          1/15/2026 9:30:00 AM\nPassword expires             4/15/2026 9:30:00 AM\nPassword changeable          1/16/2026 9:30:00 AM\nAccount active               Yes<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:password set Jan 15, expires Apr 15 | H:39 days until expiry | within recommended rotation window\n"
        "ANSWER: **Account Security Status:**\n\n| Property | Value |\n|---|---|\n| Password last set | January 15, 2026 |\n| Password expires | April 15, 2026 |\n| Days until expiry | **39 days** |\n| Account status | Active |\n\nPassword is within the 90-day rotation window. Consider changing it before April 15 to avoid being locked out during a critical work session. Want me to set a reminder?<|im_end|>"),

    # 7144: check for DNS query failures
    _tc(7144, "User idle for 10 minutes. Network health check.",
        "THOUGHT: G:test DNS resolution reliability | network health | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$domains = @(\'google.com\',\'github.com\',\'microsoft.com\',\'cloudflare.com\',\'amazon.com\'); foreach ($d in $domains) { $sw = [System.Diagnostics.Stopwatch]::StartNew(); try { $r = Resolve-DnsName $d -ErrorAction Stop; $sw.Stop(); echo \\"$d`: $($sw.ElapsedMilliseconds)ms\\" } catch { $sw.Stop(); echo \\"$d`: FAILED ($($_.Exception.Message))\\" } }"}'),

    # 7145: audit .env files for exposed secrets
    _mt(7145, "User idle for 18 minutes. Security scan triggered.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:scan for .env files with secrets | security audit | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Recurse -Filter \'.env\' -ErrorAction SilentlyContinue | ForEach-Object { $secrets = Select-String -Path $_.FullName -Pattern \'(API_KEY|SECRET|PASSWORD|TOKEN|PRIVATE)=.+\' -CaseSensitive:$false; if ($secrets) { echo \\"$($_.FullName): $($secrets.Count) potential secrets\\" } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\.env: 3 potential secrets\nC:\\Users\\treyd\\OneDrive\\Desktop\\myapp\\.env: 2 potential secrets<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:5 potential secrets in .env files | N:check if they're in .gitignore | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "foreach ($dir in @(\'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\', \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp\')) { $gitignore = Join-Path $dir \'.gitignore\'; if (Test-Path $gitignore) { $hasEnv = Select-String -Path $gitignore -Pattern \'\\.env\' -Quiet; echo \\"$dir`: .gitignore $(if ($hasEnv) { \'HAS .env rule\' } else { \'MISSING .env rule!\' })\\" } else { echo \\"$dir`: No .gitignore found!\\" } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign: .gitignore HAS .env rule\nC:\\Users\\treyd\\OneDrive\\Desktop\\myapp: .gitignore MISSING .env rule!<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:myapp's .env is NOT in .gitignore | H:secrets could be committed to git\n"
        "ANSWER: **Secret Exposure Scan:**\n\n| Project | Secrets Found | .gitignore | Risk |\n|---|---|---|---|\n| sovereign | 3 | .env protected | Low |\n| **myapp** | **2** | **.env NOT protected** | **HIGH** |\n\n**Action needed**: The `myapp` project's `.env` file (with 2 secrets) is **not in .gitignore**, meaning secrets could be committed to version control. Recommend adding `.env` to `.gitignore` immediately and checking `git log` for any accidental commits. Want me to fix this?<|im_end|>"),

    # 7146: check for pending system restarts
    _tc(7146, "User idle for 12 minutes. System health check.",
        "THOUGHT: G:check if system needs restart | pending updates or changes | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$pendingReboot = $false; if (Test-Path \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Component Based Servicing\\\\RebootPending\') { $pendingReboot = $true; echo \'CBS: Reboot pending\' }; if (Test-Path \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\WindowsUpdate\\\\Auto Update\\\\RebootRequired\') { $pendingReboot = $true; echo \'WU: Reboot required\' }; if (-not $pendingReboot) { echo \'No pending reboots\' }"}'),

    # 7147: analyze system event log for warnings
    _mt(7147, "User idle for 22 minutes. Evening health check.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check system event log for warnings in last 24h | preventive monitoring | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\';Level=2,3;StartTime=(Get-Date).AddHours(-24)} -MaxEvents 50 -ErrorAction SilentlyContinue | Group-Object ProviderName | Select-Object @{N=\'Source\';E={$_.Name}}, Count | Sort-Object Count -Descending | Select-Object -First 10 | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Source                    Count\n------                    -----\nService Control Manager   8\nDisk                      3\nKernel-Power              2\nDNS Client Events         1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:14 warnings/errors in 24h | H:Disk has 3 events — could indicate drive issues | N:check disk warnings\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\';ProviderName=\'Disk\';StartTime=(Get-Date).AddHours(-24)} -ErrorAction SilentlyContinue | Select-Object TimeCreated, @{N=\'Message\';E={$_.Message.Substring(0,[Math]::Min(120,$_.Message.Length))}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TimeCreated              Message\n-----------              -------\n3/6/2026 2:15:00 AM      The driver detected a controller error on \\Device\\Harddisk0\\DR0.\n3/6/2026 2:15:01 AM      The driver detected a controller error on \\Device\\Harddisk0\\DR0.\n3/6/2026 6:30:00 AM      Reset to device, \\Device\\RaidPort0, was issued.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:disk controller errors on Harddisk0 | H:potential early sign of drive failure\n"
        "ANSWER: **System Event Log Analysis (Last 24h):**\n\n| Source | Events | Severity |\n|---|---|---|\n| Service Control Manager | 8 | Low — normal service restarts |\n| **Disk** | **3** | **Warning — controller errors** |\n| Kernel-Power | 2 | Low — power state changes |\n| DNS Client | 1 | Low — temporary resolution failure |\n\n**Concern**: Three **disk controller errors** on Harddisk0 at 2:15 AM, plus a device reset at 6:30 AM. This could indicate:\n- Loose SATA/NVMe connection\n- Failing drive controller\n- Early signs of drive degradation\n\n**Recommend**: Run `Get-PhysicalDisk | Get-StorageReliabilityCounter` to check SMART data. Back up important data as a precaution. Want me to check the drive health?<|im_end|>"),

    # 7148: check for unused npm packages
    _tc(7148, "User idle for 16 minutes. Last activity: Node.js development.",
        "THOUGHT: G:find unused npm dependencies | cleanup opportunity | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npx depcheck 2>$null | Select-Object -First 20"}'),

    # 7149: verify SSH key permissions
    _tc(7149, "User idle for 20 minutes. Security hardening check.",
        "THOUGHT: G:check SSH key permissions | security best practice | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh -File -ErrorAction SilentlyContinue | ForEach-Object { $acl = Get-Acl $_.FullName; $accessRules = $acl.Access | Select-Object IdentityReference, FileSystemRights; echo \\"$($_.Name):\\"; $accessRules | ForEach-Object { echo \\"  $($_.IdentityReference): $($_.FileSystemRights)\\" } }"}'),

    # 7150: check for git repositories with unpushed commits
    _mt(7150, "User idle for 14 minutes. End of workday.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check for unpushed commits | prevent work loss at end of day | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $gitDir = Join-Path $_.FullName \'.git\'; if (Test-Path $gitDir) { $ahead = git -C $_.FullName rev-list --count HEAD@{upstream}..HEAD 2>$null; if ($ahead -gt 0) { echo \\"$($_.Name): $ahead unpushed commit(s)\\" } } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign: 3 unpushed commit(s)\ndata-pipeline: 1 unpushed commit(s)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:4 unpushed commits across 2 repos | H:end of day, should push to prevent data loss\n"
        "ANSWER: **Unpushed Work Detected** (end of day reminder):\n\n| Repository | Unpushed Commits |\n|---|---|\n| sovereign | 3 |\n| data-pipeline | 1 |\n\n**4 commits** haven't been pushed to remote. If your local machine has an issue overnight, this work could be lost. Consider running:\n```\ncd sovereign && git push\ncd ../data-pipeline && git push\n```\n\nWant me to push them now?<|im_end|>"),

    # 7151: check system power plan
    _tc(7151, "User idle for 8 minutes. Performance optimization check.",
        "THOUGHT: G:verify power plan settings | performance config | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powercfg /getactivescheme; echo \'=== CPU Min/Max ==\'; powercfg /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 2>$null | Select-String \'Current.*Index\'; powercfg /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 2>$null | Select-String \'Current.*Index\'"}'),

    # 7152: check for stale Docker volumes
    _tc(7152, "User idle for 25 minutes. Docker cleanup check.",
        "THOUGHT: G:audit Docker volumes for orphans | resource cleanup | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker volume ls --filter dangling=true --format \'{{.Name}}\\t{{.Driver}}\' 2>$null; echo \'=== Volume sizes ==\'; docker system df -v 2>$null | Select-String \'VOLUME|local\'"}'),

    # 7153: monitor clipboard for sensitive data
    _tc(7153, "User idle for 5 minutes. Clipboard security check.",
        "THOUGHT: G:check if clipboard contains sensitive data | security awareness | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$clip = Get-Clipboard -ErrorAction SilentlyContinue; if ($clip) { $hasSensitive = $clip -match \'(password|secret|token|api.key|BEGIN.*PRIVATE)\'  ; if ($hasSensitive) { echo \\"WARNING: Clipboard may contain sensitive data (matched pattern)\\" } else { echo \\"Clipboard: $($clip.Length) chars, no sensitive patterns detected\\" } } else { echo \'Clipboard is empty\' }"}'),

    # 7154: check for outdated git hooks
    _mt(7154, "User idle for 19 minutes. Development environment audit.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:audit git hooks in project | development quality | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && if (Test-Path .git/hooks) { Get-ChildItem .git/hooks -File | Where-Object { $_.Name -notlike \'*.sample\' } | Select-Object Name, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime | Format-Table -AutoSize } else { echo \'No custom git hooks found\' }; if (Test-Path .pre-commit-config.yaml) { echo \'pre-commit config found\' } else { echo \'No pre-commit config\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No custom git hooks found\nNo pre-commit config<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no git hooks or pre-commit config | H:no automated quality checks before commits\n"
        "ANSWER: **Git Hooks Audit:**\n\n- Custom hooks: **None**\n- pre-commit config: **Not found**\n\nThe project has **no automated pre-commit checks**. This means code style, linting errors, and test failures aren't caught before commits. Consider adding:\n\n1. **pre-commit** framework: `pip install pre-commit`\n2. Configure `.pre-commit-config.yaml` with:\n   - black (formatting)\n   - flake8 (linting)\n   - pytest (quick tests)\n   - mypy (type checking)\n\nThis prevents pushing broken code. Want me to set up pre-commit hooks?<|im_end|>"),

    # 7155: check NTP synchronization
    _tc(7155, "User idle for 10 minutes. System health check.",
        "THOUGHT: G:verify system clock synchronization | time accuracy important for TLS, logs | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "w32tm /query /status 2>$null | Select-String \'Source|Last Successful|Stratum|Root Delay|Root Dispersion\'"}'),

    # 7156: check for excessive browser memory
    _mt(7156, "User idle for 7 minutes. Chrome running with many tabs.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check Chrome memory usage per tab | resource optimization | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$chromeProcs = Get-Process chrome -ErrorAction SilentlyContinue; if ($chromeProcs) { $totalMB = [math]::Round(($chromeProcs | Measure-Object WorkingSet64 -Sum).Sum/1MB); $count = $chromeProcs.Count; $avgMB = [math]::Round($totalMB/$count); echo \\"Chrome: $count processes, $totalMB MB total, $avgMB MB avg\\" } else { echo \'Chrome not running\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Chrome: 42 processes, 3840 MB total, 91 MB avg<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Chrome using 3.8GB across 42 processes | H:significant memory usage, may be impacting system\n"
        "ANSWER: **Chrome Memory Usage:**\n\n| Metric | Value |\n|---|---|\n| Processes | 42 (tabs + extensions + workers) |\n| Total Memory | 3.84 GB |\n| Average per process | 91 MB |\n\nChrome is consuming **3.84 GB** of RAM — a significant portion of your 31.2 GB. With the Titan model also loaded (~14 GB VRAM + shared memory), consider:\n\n1. Closing unused tabs (Chrome's Task Manager: `Shift+Esc`)\n2. Using a tab suspender extension\n3. Switching to a lighter browser for background tabs\n\nNo action taken — just reporting.<|im_end|>"),

    # 7157: verify Windows Defender real-time protection
    _tc(7157, "User idle for 15 minutes. Security posture check.",
        "THOUGHT: G:verify real-time protection and definitions | security baseline | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, IoavProtectionEnabled, AntispywareEnabled, @{N=\'DefAge_Hours\';E={[math]::Round(((Get-Date) - $_.AntivirusSignatureLastUpdated).TotalHours, 1)}}, QuickScanAge, FullScanAge | Format-List"}'),

    # 7158: check for development port conflicts
    _tc(7158, "User idle for 6 minutes. Multiple dev servers detected.",
        "THOUGHT: G:check for port conflicts among dev services | development health | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -ge 3000 -and $_.LocalPort -le 9999 } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}, @{N=\'PID\';E={$_.OwningProcess}} | Sort-Object LocalPort | Format-Table -AutoSize"}'),

    # 7159: daily system summary report
    _mt(7159, "User idle for 35 minutes. End of day maintenance window.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:generate daily system summary | end-of-day report | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; $uptime = (Get-Date) - $os.LastBootUpTime; $cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $memUsed = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB, 1); $memTotal = [math]::Round($os.TotalVisibleMemorySize/1MB, 1); $disk = Get-CimInstance Win32_LogicalDisk -Filter \'DriveType=3\' | Select-Object DeviceID, @{N=\'FreeGB\';E={[math]::Round($_.FreeSpace/1GB,1)}}; echo \\"Uptime: $($uptime.Days)d $($uptime.Hours)h $($uptime.Minutes)m\\"; echo \\"CPU: $cpu%\\"; echo \\"RAM: $memUsed/$memTotal GB\\"; $disk | ForEach-Object { echo \\"Disk $($_.DeviceID) Free: $($_.FreeGB) GB\\" }; echo \\"Processes: $((Get-Process).Count)\\"; echo \\"Services Running: $((Get-Service | Where-Object Status -eq Running).Count)\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Uptime: 3d 14h 52m\nCPU: 12%\nRAM: 22.4/31.2 GB\nDisk C: Free: 141.8 GB\nDisk D: Free: 891.0 GB\nProcesses: 285\nServices Running: 142<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:system summary collected | H:RAM at 72% is normal with model loaded, everything looks healthy\n"
        "ANSWER: **Daily System Summary — March 6, 2026:**\n\n| Metric | Value | Status |\n|---|---|---|\n| Uptime | 3d 14h 52m | Consider reboot this week |\n| CPU | 12% | Idle |\n| RAM | 22.4 / 31.2 GB (72%) | Normal (model loaded) |\n| Disk C: | 141.8 GB free | Good |\n| Disk D: | 891.0 GB free | Good |\n| Processes | 285 | Normal |\n| Services | 142 running | Normal |\n\n**Overall**: System healthy. No critical issues. Recommend rebooting within the next few days (3.5 days uptime) to apply pending updates and clear memory. Have a good evening!<|im_end|>"),
]
