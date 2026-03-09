"""Round 5 --- Proactive Background SFT Examples (Batch 02).

Nums 7020-7039 (20 examples).
Focus: performance optimization, security hardening, developer assistance, predictive maintenance.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7020: check for Windows Defender definition updates
    _tc(7020, "[IDLE] User has been inactive for 30 minutes. Defender definitions last updated 3 days ago.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- AV definition age is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Get-MpComputerStatus for definition info. (Risk: Low, Time: Fast)\n"
        "Option B: Check Windows Update for Defender updates. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- direct Defender status check is quickest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return Defender signature date, version, and real-time status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object AntivirusSignatureLastUpdated, AntivirusSignatureVersion, RealTimeProtectionEnabled"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7021: verify no sensitive files in public repos
    _tc(7021, "[IDLE] User recently committed to a git repository. Checking for secrets.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- recent commit contents are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan recent git diff for secret patterns. (Risk: Low, Time: Fast)\n"
        "Option B: Use git log with content search. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- diff against HEAD~1 catches the most recent commit.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return any files with patterns matching api_key, secret, password, or token.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff HEAD~1 --name-only | ForEach-Object { $content = Get-Content $_ -Raw -ErrorAction SilentlyContinue; if ($content -match \'(api[_-]?key|secret|password|token)\\s*[=:]\\s*[\\x27\\x22]\\S+\') { echo \\"WARNING: Potential secret in $_\\" } }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7022: optimize power settings during idle
    _tc(7022, "[IDLE] User has been inactive for 60 minutes. System is plugged in. GPU is idle.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- GPU power state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check GPU power and utilization with rocm-smi. (Risk: Low, Time: Fast)\n"
        "Option B: Query power plan settings. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- rocm-smi shows if GPU has entered low-power state.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return GPU power draw, temperature, and utilization.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showpower --showuse --showtemp"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7023: check for crashed background processes
    _mt(7023, "[IDLE] User has been inactive for 20 minutes. User was running a Python ML training script.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if Python processes are still running. (Risk: Low, Time: Fast)\n"
        "Option B: Check training log file for completion. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- process check immediately reveals if training is alive.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return Python process details if running, or empty if crashed/completed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process python -ErrorAction SilentlyContinue | Select-Object Id, ProcessName, @{N=\'CPU_Sec\';E={[math]::Round($_.CPU,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, StartTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No matching processes found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. No Python process found --- training may have finished or crashed. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] Your Python process is no longer running. The ML training script may have completed or crashed. Check the training output log for results or error messages. I'll look for the most recent log file when you return.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7024: DNS leak check
    _tc(7024, "[IDLE] User has a VPN configured. Performing routine DNS leak test.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- DNS resolution path is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Resolve a known domain through a specific DNS server. (Risk: Low, Time: Fast)\n"
        "Option B: Check DNS client server addresses. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- resolving through external DNS shows if VPN is routing queries.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return resolved IP address, revealing which DNS server handled the query.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName whoami.akamai.net -Server 8.8.8.8 | Select-Object Name, IPAddress"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7025: check for stale Docker containers
    _mt(7025, "[IDLE] User has been inactive for 30 minutes. Docker Desktop is running.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- container state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List running containers with uptime and ports. (Risk: Low, Time: Fast)\n"
        "Option B: Use container_control to check status. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- docker ps gives uptime which reveals stale containers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return container names, uptime, ports, and sizes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \\"{{.Names}}\\t{{.Status}}\\t{{.Ports}}\\t{{.Size}}\\" 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: postgres_dev\tUp 3 days\t0.0.0.0:5432->5432/tcp\t63.2MB\nredis_cache\tUp 3 days\t0.0.0.0:6379->6379/tcp\t1.12MB\ntest_nginx\tUp 6 days\t0.0.0.0:8080->80/tcp\t142MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 3 containers; test_nginx up 6 days is likely stale. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] 3 Docker containers running:\n- `postgres_dev` --- Up 3 days (likely in-use for development)\n- `redis_cache` --- Up 3 days (likely paired with postgres)\n- `test_nginx` --- Up **6 days** --- this might be a forgotten test container\n\nWant me to stop `test_nginx` to free up port 8080 and resources?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7026: verify git remotes are reachable
    _tc(7026, "[IDLE] User has been inactive for 15 minutes. User uses GitHub for version control.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- remote reachability is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run git remote -v and ls-remote to verify connectivity. (Risk: Low, Time: Moderate)\n"
        "Option B: Ping github.com. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- ls-remote actually tests git protocol connectivity.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return remote URLs and HEAD hash if reachable.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git remote -v && git ls-remote --exit-code origin HEAD 2>&1 | Select-Object -First 2"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7027: scan for new Windows startup entries
    _tc(7027, "[IDLE] User has been inactive for 25 minutes. New software was installed this week.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- new installs may have added startup entries.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Win32_StartupCommand for all startup entries. (Risk: Low, Time: Fast)\n"
        "Option B: Check registry Run keys directly. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- WMI aggregates all startup sources.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return startup program names, commands, and registry locations.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Sort-Object Name | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7028: monitor for file system changes in project
    _tc(7028, "[IDLE] User has been inactive for 10 minutes. Build process was running.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- build output is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check dist directory for new build artifacts. (Risk: Low, Time: Fast)\n"
        "Option B: Check build log for completion. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- listing recent files in dist shows if build completed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent files in dist directory, or nothing if build failed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\dist -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, Length, LastWriteTime"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7029: check for login anomalies
    _tc(7029, "[IDLE] User has been inactive for 45 minutes. It is 3:00 AM on a weekday.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- login events are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Security event log for recent logon events. (Risk: Low, Time: Moderate)\n"
        "Option B: Use ids_scan for intrusion detection. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- event log 4624 gives precise logon details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent logon events with timestamps, types, and accounts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Security\'; Id=4624; StartTime=(Get-Date).AddHours(-4)} -MaxEvents 10 -ErrorAction SilentlyContinue | Select-Object TimeCreated, @{N=\'LogonType\';E={$_.Properties[8].Value}}, @{N=\'User\';E={$_.Properties[5].Value}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7030: preemptive pip security audit
    _tc(7030, "[IDLE] User has been inactive for 20 minutes. Project uses pip packages.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- package vulnerability data is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip audit for CVE check. (Risk: Low, Time: Moderate)\n"
        "Option B: Run pip list --outdated. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- pip audit specifically targets known vulnerabilities.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return vulnerability list or fallback to pip-audit install message.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip audit 2>$null; if ($LASTEXITCODE -ne 0) { echo \'pip-audit not installed. Run: pip install pip-audit\' }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7031: check for pending git changes across repos
    _mt(7031, "[IDLE] User has been inactive for 30 minutes. User has multiple project directories.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- git status across repos is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan Desktop directories for git repos with uncommitted changes. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only the sovereign repo. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- scanning all repos catches unsaved work everywhere.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return repo names with counts of uncommitted changes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $path = $_.FullName; if (Test-Path \\"$path\\\\.git\\") { $status = git -C $path status --short; if ($status) { echo \\"$($_.Name): $($status.Count) uncommitted changes\\" } } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign: 12 uncommitted changes\nwebapp: 3 uncommitted changes<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 2 repos with unsaved changes as expected. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Found uncommitted changes in your repositories:\n- **sovereign**: 12 files with changes\n- **webapp**: 3 files with changes\n\nConsider committing or stashing these changes to avoid losing work. I can help commit them when you return.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7032: network interface health check
    _tc(7032, "[IDLE] User has been inactive for 15 minutes. WiFi connection dropped briefly earlier.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- WiFi status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check WiFi adapter status and signal with PowerShell and netsh. (Risk: Low, Time: Fast)\n"
        "Option B: Use network_monitor. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- netsh wlan gives signal strength and radio details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return WiFi adapter status, link speed, and signal quality.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter -Name \'Wi-Fi\' | Select-Object Status, LinkSpeed, MediaConnectionState; netsh wlan show interfaces | Select-String \'Signal|Radio|State|SSID\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7033: clean pip cache
    _tc(7033, "[IDLE] User has been inactive for 40 minutes. Disk space check found pip cache is large.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- pip cache size is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip cache info for size and location. (Risk: Low, Time: Fast)\n"
        "Option B: Manually check cache directory. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- pip cache info gives a summary.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return cache location, size, and package count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip cache info 2>$null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7034: check for certificate expiry in local development
    _tc(7034, "[IDLE] User has been inactive for 20 minutes. User has local HTTPS development servers.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- certificate state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query cert store for certs expiring within 30 days. (Risk: Low, Time: Fast)\n"
        "Option B: Check local HTTPS endpoints. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- cert store query catches all local certs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return certificates expiring within 30 days with subjects and dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\CurrentUser\\\\My | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) } | Select-Object Subject, NotAfter, @{N=\'DaysLeft\';E={($_.NotAfter - (Get-Date)).Days}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7035: monitor SMART disk health
    _mt(7035, "[IDLE] User has been inactive for 30 minutes. System has been running continuously for 7 days.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- disk health is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query physical disk health and wear via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Use CrystalDiskInfo or smartctl. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-PhysicalDisk gives health status and wear level.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return disk name, media type, health status, and wear percentage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,1)}}, @{N=\'Wear\';E={$_.Wear}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FriendlyName          MediaType  HealthStatus  OperationalStatus  SizeGB  Wear\n------------          ---------  ------------  -----------------  ------  ----\nSamsung SSD 990 Pro  SSD        Healthy       OK                 931.5   2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Samsung 990 Pro reports Healthy with 2% wear. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Disk health check:\n- **Samsung SSD 990 Pro** (931.5 GB) --- Health: Healthy, Wear: 2%\n- All operational. SSD wear is minimal --- drive has plenty of life remaining.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7036: check for Windows Error Reports
    _tc(7036, "[IDLE] User has been inactive for 15 minutes. System crashed yesterday.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- crash reports are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Application event log for critical and error events. (Risk: Low, Time: Fast)\n"
        "Option B: Check WER directory for crash dumps. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- event log has structured crash information.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recent error events with timestamps and provider names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Application\'; Level=1,2; StartTime=(Get-Date).AddDays(-2)} -MaxEvents 10 -ErrorAction SilentlyContinue | Select-Object TimeCreated, ProviderName, Message | Format-List"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7037: verify Windows Time synchronization
    _tc(7037, "[IDLE] User has been inactive for 20 minutes. System clock may drift during long uptimes.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- time sync status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query w32tm for time source and sync status. (Risk: Low, Time: Fast)\n"
        "Option B: Compare system clock to an NTP server. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- w32tm gives source, stratum, and last sync time.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return NTP source, last sync time, and stratum.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "w32tm /query /status 2>$null | Select-String \'Source|Last|Stratum\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7038: proactive GPU VRAM cleanup check
    _tc(7038, "[IDLE] User has been inactive for 30 minutes. User runs ML models on GPU.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- GPU VRAM usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use rocm-smi to check memory usage and PIDs. (Risk: Low, Time: Fast)\n"
        "Option B: Query WMI for GPU info. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- rocm-smi shows VRAM usage and which processes are using GPU.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return VRAM usage and process IDs consuming GPU memory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showmemuse --showpids"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7039: check for outdated npm packages in project
    _tc(7039, "[IDLE] User has been inactive for 20 minutes. User has a Node.js project.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- npm package versions are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm outdated in the project. (Risk: Low, Time: Moderate)\n"
        "Option B: Check package.json manually. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- npm outdated compares installed vs wanted vs latest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return outdated packages with current, wanted, and latest versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp 2>$null && npm outdated --json 2>$null | ConvertFrom-Json | ForEach-Object { $_.PSObject.Properties | Select-Object Name, @{N=\'Current\';E={$_.Value.current}}, @{N=\'Wanted\';E={$_.Value.wanted}}, @{N=\'Latest\';E={$_.Value.latest}} }"}',
        sys_prompt=_SYS_PROACTIVE),
]
