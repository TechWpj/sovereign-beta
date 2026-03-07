"""Round 5 — Proactive Background SFT Examples (Batch 02).

Nums 7020-7039 (20 examples).
Focus: performance optimization, security hardening, developer assistance, predictive maintenance.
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

    # 7020: check for Windows Defender definition updates
    _tc(7020, "[IDLE] User has been inactive for 30 minutes. Defender definitions last updated 3 days ago.",
        "THOUGHT: G:check Defender definitions | 3 days old, should check for updates | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object AntivirusSignatureLastUpdated, AntivirusSignatureVersion, RealTimeProtectionEnabled"}'),

    # 7021: verify no sensitive files in public repos
    _tc(7021, "[IDLE] User recently committed to a git repository. Checking for secrets.",
        "THOUGHT: G:scan for secrets in recent commits | user just committed, check for leaked keys | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff HEAD~1 --name-only | ForEach-Object { $content = Get-Content $_ -Raw -ErrorAction SilentlyContinue; if ($content -match \'(api[_-]?key|secret|password|token)\\s*[=:]\\s*[\\x27\\x22]\\S+\') { echo \\"WARNING: Potential secret in $_\\" } }"}'),

    # 7022: optimize power settings during idle
    _tc(7022, "[IDLE] User has been inactive for 60 minutes. System is plugged in. GPU is idle.",
        "THOUGHT: G:GPU idle for 60 min, check power state | user away, GPU should be in low-power | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showpower --showuse --showtemp"}'),

    # 7023: check for crashed background processes
    _mt(7023, "[IDLE] User has been inactive for 20 minutes. User was running a Python ML training script.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check if ML training is still running | user was training, verify process alive | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python -ErrorAction SilentlyContinue | Select-Object Id, ProcessName, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, StartTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No matching processes found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python process gone | H:training may have finished or crashed | check log file\n"
        "ANSWER: [PROACTIVE ALERT] Your Python process is no longer running. The ML training script may have completed or crashed. Check the training output log for results or error messages. I'll look for the most recent log file when you return.<|im_end|>"),

    # 7024: DNS leak check
    _tc(7024, "[IDLE] User has a VPN configured. Performing routine DNS leak test.",
        "THOUGHT: G:DNS leak test | VPN user, verify DNS queries go through VPN | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName whoami.akamai.net -Server 8.8.8.8 | Select-Object Name, IPAddress"}'),

    # 7025: check for stale Docker containers
    _mt(7025, "[IDLE] User has been inactive for 30 minutes. Docker Desktop is running.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check stale Docker containers | Docker running, check for forgotten containers | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \\"{{.Names}}\\t{{.Status}}\\t{{.Ports}}\\t{{.Size}}\\" 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: postgres_dev\tUp 3 days\t0.0.0.0:5432->5432/tcp\t63.2MB\nredis_cache\tUp 3 days\t0.0.0.0:6379->6379/tcp\t1.12MB\ntest_nginx\tUp 6 days\t0.0.0.0:8080->80/tcp\t142MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:assess containers | H:3 containers running, test_nginx up 6 days | may be stale\n"
        "ANSWER: [PROACTIVE REPORT] 3 Docker containers running:\n- `postgres_dev` — Up 3 days (likely in-use for development)\n- `redis_cache` — Up 3 days (likely paired with postgres)\n- `test_nginx` — Up **6 days** — this might be a forgotten test container\n\nWant me to stop `test_nginx` to free up port 8080 and resources?<|im_end|>"),

    # 7026: verify git remotes are reachable
    _tc(7026, "[IDLE] User has been inactive for 15 minutes. User uses GitHub for version control.",
        "THOUGHT: G:verify GitHub connectivity | routine check, ensure remote is accessible | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git remote -v && git ls-remote --exit-code origin HEAD 2>&1 | Select-Object -First 2"}'),

    # 7027: scan for new Windows startup entries
    _tc(7027, "[IDLE] User has been inactive for 25 minutes. New software was installed this week.",
        "THOUGHT: G:check startup programs | new software may have added startup entries | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Sort-Object Name | Format-Table -AutoSize"}'),

    # 7028: monitor for file system changes in project
    _tc(7028, "[IDLE] User has been inactive for 10 minutes. Build process was running.",
        "THOUGHT: G:check build output | build was running, check for new artifacts | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\dist -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, Length, LastWriteTime"}'),

    # 7029: check for login anomalies
    _tc(7029, "[IDLE] User has been inactive for 45 minutes. It is 3:00 AM on a weekday.",
        "THOUGHT: G:check login events at unusual hour | 3 AM is suspicious timing | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Security\'; Id=4624; StartTime=(Get-Date).AddHours(-4)} -MaxEvents 10 -ErrorAction SilentlyContinue | Select-Object TimeCreated, @{N=\'LogonType\';E={$_.Properties[8].Value}}, @{N=\'User\';E={$_.Properties[5].Value}} | Format-Table -AutoSize"}'),

    # 7030: preemptive pip security audit
    _tc(7030, "[IDLE] User has been inactive for 20 minutes. Project uses pip packages.",
        "THOUGHT: G:pip security audit | check for known vulnerabilities in dependencies | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip audit 2>$null; if ($LASTEXITCODE -ne 0) { echo \'pip-audit not installed. Run: pip install pip-audit\' }"}'),

    # 7031: check for pending git changes across repos
    _mt(7031, "[IDLE] User has been inactive for 30 minutes. User has multiple project directories.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:scan repos for uncommitted changes | user might have unsaved work | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $path = $_.FullName; if (Test-Path \\"$path\\\\.git\\") { $status = git -C $path status --short; if ($status) { echo \\"$($_.Name): $($status.Count) uncommitted changes\\" } } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign: 12 uncommitted changes\nwebapp: 3 uncommitted changes<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:report uncommitted work | H:2 repos with unsaved changes\n"
        "ANSWER: [PROACTIVE REPORT] Found uncommitted changes in your repositories:\n- **sovereign**: 12 files with changes\n- **webapp**: 3 files with changes\n\nConsider committing or stashing these changes to avoid losing work. I can help commit them when you return.<|im_end|>"),

    # 7032: network interface health check
    _tc(7032, "[IDLE] User has been inactive for 15 minutes. WiFi connection dropped briefly earlier.",
        "THOUGHT: G:WiFi health check | earlier drop, verify connection stability | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter -Name \'Wi-Fi\' | Select-Object Status, LinkSpeed, MediaConnectionState; netsh wlan show interfaces | Select-String \'Signal|Radio|State|SSID\'"}'),

    # 7033: clean pip cache
    _tc(7033, "[IDLE] User has been inactive for 40 minutes. Disk space check found pip cache is large.",
        "THOUGHT: G:check pip cache size | maintenance opportunity while idle | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip cache info 2>$null"}'),

    # 7034: check for certificate expiry in local development
    _tc(7034, "[IDLE] User has been inactive for 20 minutes. User has local HTTPS development servers.",
        "THOUGHT: G:check dev SSL certs | local HTTPS certs might be expired | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\CurrentUser\\\\My | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) } | Select-Object Subject, NotAfter, @{N=\'DaysLeft\';E={($_.NotAfter - (Get-Date)).Days}} | Format-Table -AutoSize"}'),

    # 7035: monitor SMART disk health
    _mt(7035, "[IDLE] User has been inactive for 30 minutes. System has been running continuously for 7 days.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:SMART disk check | 7 days uptime, check disk health proactively | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}}, @{N=\'Wear\';E={$_.Wear}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FriendlyName          MediaType  HealthStatus  OperationalStatus  SizeGB  Wear\n------------          ---------  ------------  -----------------  ------  ----\nSamsung SSD 990 Pro  SSD        Healthy       OK                 931.5   2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:disk healthy | H:Samsung 990 Pro, Healthy, 2% wear\n"
        "ANSWER: [PROACTIVE REPORT] Disk health check:\n- **Samsung SSD 990 Pro** (931.5 GB) — Health: Healthy, Wear: 2%\n- All operational. SSD wear is minimal — drive has plenty of life remaining.<|im_end|>"),

    # 7036: check for Windows Error Reports
    _tc(7036, "[IDLE] User has been inactive for 15 minutes. System crashed yesterday.",
        "THOUGHT: G:check crash reports | system crashed yesterday, investigate | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Application\'; Level=1,2; StartTime=(Get-Date).AddDays(-2)} -MaxEvents 10 -ErrorAction SilentlyContinue | Select-Object TimeCreated, ProviderName, Message | Format-List"}'),

    # 7037: verify Windows Time synchronization
    _tc(7037, "[IDLE] User has been inactive for 20 minutes. System clock may drift during long uptimes.",
        "THOUGHT: G:check time sync | long uptime, verify clock accuracy | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "w32tm /query /status 2>$null | Select-String \'Source|Last|Stratum\'"}'),

    # 7038: proactive GPU VRAM cleanup check
    _tc(7038, "[IDLE] User has been inactive for 30 minutes. User runs ML models on GPU.",
        "THOUGHT: G:check GPU VRAM usage | user runs ML, check for leaked VRAM | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showmemuse --showpids"}'),

    # 7039: check for outdated npm packages in project
    _tc(7039, "[IDLE] User has been inactive for 20 minutes. User has a Node.js project.",
        "THOUGHT: G:check outdated npm packages | proactive dependency check | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp 2>$null && npm outdated --json 2>$null | ConvertFrom-Json | ForEach-Object { $_.PSObject.Properties | Select-Object Name, @{N=\'Current\';E={$_.Value.current}}, @{N=\'Wanted\';E={$_.Value.wanted}}, @{N=\'Latest\';E={$_.Value.latest}} }"}'),
]
