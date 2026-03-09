"""Round 5 — Proactive Background SFT Examples (Batch 05).

Nums 7080-7099 (20 examples).
Focus: security hardening, performance tuning, developer productivity, automated reports.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7080: check for weak SSH keys
    _mt(7080, "[IDLE] User has been inactive for 25 minutes. User has SSH keys configured.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- SSH key types and sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List SSH public key types via PowerShell. (Risk: Low, Time: Fast)\n"
        "Option B: Parse key files with ssh-keygen. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- reading pub key headers reveals type directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return SSH key filenames with their key types (ssh-rsa, ssh-ed25519, etc.).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh\\\\*.pub -ErrorAction SilentlyContinue | ForEach-Object { $content = Get-Content $_.FullName; $type = ($content -split \' \')[0]; echo \\\"$($_.Name): $type\\\" }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: id_rsa.pub: ssh-rsa\nid_ed25519.pub: ssh-ed25519<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found RSA and Ed25519 keys as expected. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] SSH key audit:\n- `id_ed25519` \u2014 **Ed25519** (modern, recommended)\n- `id_rsa` \u2014 **RSA** (check key size \u2014 if less than 4096 bits, consider regenerating)\n\nEd25519 keys are preferred for new connections. If you're still using the RSA key for any services, consider migrating to Ed25519.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7081: check if Windows Defender definitions are current
    _tc(7081, "[IDLE] User has been inactive for 30 minutes. Security monitoring routine.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- AV definition freshness is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Defender status via Get-MpComputerStatus. (Risk: Low, Time: Fast)\n"
        "Option B: Check Windows Update for definition updates. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- gives definition age, scan ages, and update timestamps.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return last definition update time, days since update, and scan ages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object AntivirusSignatureLastUpdated, @{N=\'DaysSinceUpdate\';E={[math]::Round(((Get-Date) - $_.AntivirusSignatureLastUpdated).TotalDays, 1)}}, QuickScanAge, FullScanAge"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7082: check for services running as SYSTEM that shouldn't be
    _tc(7082, "[IDLE] User has been inactive for 40 minutes. Security audit of running services.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- service run-as accounts are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Filter non-Microsoft services running as LocalSystem. (Risk: Low, Time: Fast)\n"
        "Option B: Audit all service accounts. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- non-Microsoft services running as SYSTEM are the highest risk.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return non-Microsoft services running as LocalSystem with their paths.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WmiObject Win32_Service | Where-Object { $_.StartName -eq \'LocalSystem\' -and $_.State -eq \'Running\' -and $_.PathName -notmatch \'Windows|Microsoft|svchost\' } | Select-Object Name, DisplayName, @{N=\'Path\';E={$_.PathName.Substring(0, [Math]::Min(80, $_.PathName.Length))}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7083: proactive — check for failed login attempts
    _mt(7083, "[IDLE] User has been inactive for 30 minutes. System is internet-facing.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- failed login events are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Security event log for Event ID 4625. (Risk: Low, Time: Fast)\n"
        "Option B: Use network_monitor for connection attempts. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Event 4625 captures failed logins with source IPs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return failed login attempts with timestamps, accounts, and source IPs.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Security\'; ID=4625; StartTime=(Get-Date).AddHours(-24)} -MaxEvents 20 -ErrorAction SilentlyContinue | Select-Object TimeCreated, @{N=\'Account\';E={$_.Properties[5].Value}}, @{N=\'Source\';E={$_.Properties[19].Value}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TimeCreated          Account      Source\n-----------          -------      ------\n3/6/2024 3:14 AM     admin        185.234.72.15\n3/6/2024 3:14 AM     admin        185.234.72.15\n3/6/2024 3:15 AM     root         185.234.72.15\n3/6/2024 3:15 AM     administrator 185.234.72.15\n3/6/2024 3:16 AM     treyd        185.234.72.15<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 5 failed logins from same IP trying common usernames. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] **Brute force login attempt detected!**\n\n5 failed login attempts from **185.234.72.15** in the last 24 hours, trying usernames:\n- admin, root, administrator, **treyd** (your actual username)\n\nThis is an active brute force attack. Recommendations:\n1. **Block this IP** in Windows Firewall immediately\n2. Ensure your password is strong (12+ characters)\n3. Disable RDP if not needed, or change the port\n4. Enable account lockout policy\n\nWant me to block 185.234.72.15 in the firewall?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7084: check GPU memory usage
    _tc(7084, "[IDLE] User has been inactive for 20 minutes. GPU was used for ML training earlier.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- GPU VRAM usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query rocm-smi for VRAM stats. (Risk: Low, Time: Fast)\n"
        "Option B: Check via HIP runtime API. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- rocm-smi gives VRAM usage and utilization directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return VRAM total, used, and GPU utilization percentage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showmeminfo vram --showuse"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7085: check for orphaned Python virtual environments
    _tc(7085, "[IDLE] User has been inactive for 35 minutes. User creates many project venvs.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- venv locations and sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Recursively find pyvenv.cfg files and measure sizes. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only known project directories. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- recursive scan catches forgotten venvs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return venv paths with their sizes in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -Directory -Filter \'pyvenv.cfg\' -Depth 4 -ErrorAction SilentlyContinue | ForEach-Object { $venv = $_.DirectoryName; $size = (Get-ChildItem $venv -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; [PSCustomObject]@{Path=$venv; SizeMB=[math]::Round($size/1MB,1)} } | Sort-Object SizeMB -Descending | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7086: validate .gitignore is comprehensive
    _mt(7086, "[IDLE] User has been inactive for 20 minutes. User recently initialized a new project.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- .gitignore content is semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read .gitignore and check for common missing entries. (Risk: Low, Time: Fast)\n"
        "Option B: Use git status to find untracked files. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- reading .gitignore directly reveals missing patterns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return .gitignore contents for review.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.gitignore"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: __pycache__/\n*.pyc\n*.pyo\n.env\nvenv/\n*.egg-info/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. .gitignore is minimal, missing model files and build artifacts. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Your `.gitignore` is functional but missing common entries:\n\nMissing:\n- `.env.local`, `.env.*.local` (environment overrides)\n- `*.gguf`, `*.bin` (model files \u2014 could accidentally commit 14GB)\n- `.vscode/` (editor settings)\n- `dist/`, `build/` (build artifacts)\n- `*.log` (log files)\n- `.idea/` (JetBrains)\n- `node_modules/` (if any JS)\n\nThe biggest risk is accidentally committing **model files** or **API keys**. Want me to update the .gitignore with comprehensive Python/ML entries?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7087: check for DNS leaks
    _tc(7087, "[IDLE] User has been inactive for 25 minutes. User uses a VPN.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- DNS server config is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query DNS client server addresses per interface. (Risk: Low, Time: Fast)\n"
        "Option B: Test DNS resolution through VPN tunnel. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- shows which DNS servers each interface uses.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return interface names with their configured DNS servers.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object { $_.ServerAddresses.Count -gt 0 } | Select-Object InterfaceAlias, ServerAddresses | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7088: check for outdated pip packages with known vulnerabilities
    _tc(7088, "[IDLE] User has been inactive for 30 minutes. Python project with many dependencies.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- pip package versions are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip audit for known CVEs. (Risk: Low, Time: Fast)\n"
        "Option B: Run pip list --outdated. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- pip audit checks CVE databases directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return vulnerability count or fall back to outdated package list.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip audit 2>$null; if ($LASTEXITCODE -ne 0) { echo \'pip-audit not installed, using pip list --outdated instead\'; pip list --outdated --format=columns | Select-Object -First 15 }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7089: monitor network latency to important services
    _mt(7089, "[IDLE] User has been inactive for 15 minutes. User reported network issues earlier.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- network latency is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Ping key services and check average latency. (Risk: Low, Time: Moderate)\n"
        "Option B: Use network_monitor tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- pinging specific targets gives per-service latency.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return average latency in ms for Google DNS, Cloudflare, and GitHub.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \'Google DNS:\'; ping 8.8.8.8 -n 3 | Select-String \'Average\'; echo \'Cloudflare:\'; ping 1.1.1.1 -n 3 | Select-String \'Average\'; echo \'GitHub:\'; ping github.com -n 3 | Select-String \'Average\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Google DNS:\n    Average = 12ms\nCloudflare:\n    Average = 8ms\nGitHub:\n    Average = 45ms<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. All latencies within normal range (8-45ms). S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Network latency check \u2014 all healthy:\n- Cloudflare (1.1.1.1): **8ms**\n- Google DNS (8.8.8.8): **12ms**\n- GitHub: **45ms**\n\nThese are all within normal ranges. If you're still experiencing issues, it might be bandwidth-related rather than latency.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7090: check Windows Defender scan history
    _tc(7090, "[IDLE] User has been inactive for 40 minutes. Routine security check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- scan history is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query scan ages and timestamps via MpComputerStatus. (Risk: Low, Time: Fast)\n"
        "Option B: Check Defender event logs. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- gives quick and full scan ages in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return quick scan age, full scan age, and last scan timestamps.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object @{N=\'QuickScanAge_Days\';E={$_.QuickScanAge}}, @{N=\'FullScanAge_Days\';E={$_.FullScanAge}}, @{N=\'LastQuickScan\';E={$_.QuickScanEndTime}}, @{N=\'LastFullScan\';E={$_.FullScanEndTime}}"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7091: check for stale git branches
    _mt(7091, "[IDLE] User has been inactive for 20 minutes. Active git user with many branches.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- branch state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List branches sorted by last commit date. (Risk: Low, Time: Fast)\n"
        "Option B: Check which branches are merged into master. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- sorting by date reveals stale branches immediately.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return branch names with relative commit dates and subjects.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git for-each-ref --sort=committerdate refs/heads/ --format=\'%(refname:short) | %(committerdate:relative) | %(subject)\' | Select-Object -First 15"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: feature/old-ui | 3 months ago | WIP: old UI redesign\nfix/memory-leak | 2 months ago | fix memory leak in tool runner\nfeature/dag-v1 | 6 weeks ago | initial DAG executor\nmaster | 2 hours ago | feat: add proactive monitoring<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 3 potentially stale branches, oldest is 3 months. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Git branch cleanup candidates:\n\n| Branch | Last Commit | Age |\n|--------|-------------|-----|\n| `feature/old-ui` | 3 months ago | Likely stale |\n| `fix/memory-leak` | 2 months ago | May be merged |\n| `feature/dag-v1` | 6 weeks ago | Check if superseded |\n\n`master` is current (2 hours ago). Want me to check which of these branches have been merged into master?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7092: check if screen saver/lock is configured
    _tc(7092, "[IDLE] User has been inactive for 30 minutes. Security awareness check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- screen lock settings are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check registry for screen saver settings. (Risk: Low, Time: Fast)\n"
        "Option B: Check Group Policy for lock settings. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- registry check gives active, secure, and timeout values.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return screen saver active, secure, and timeout values.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ItemProperty \'HKCU:\\\\Control Panel\\\\Desktop\' -ErrorAction SilentlyContinue | Select-Object ScreenSaveActive, ScreenSaverIsSecure, ScreenSaveTimeOut"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7093: monitor for certificates about to expire
    _tc(7093, "[IDLE] User has been inactive for 25 minutes. User manages web services.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- certificate expiry dates are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query local machine cert store for certs expiring within 30 days. (Risk: Low, Time: Fast)\n"
        "Option B: Connect to HTTPS endpoints to check certs. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- cert store query catches all local certs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return certificates expiring within 30 days with subjects and days remaining.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\LocalMachine\\\\My -ErrorAction SilentlyContinue | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) -and $_.NotAfter -gt (Get-Date) } | Select-Object Subject, @{N=\'ExpiresIn\';E={[math]::Round(($_.NotAfter - (Get-Date)).TotalDays,0)}}, NotAfter | Sort-Object NotAfter | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7094: check if any processes are using excessive handles
    _tc(7094, "[IDLE] User has been inactive for 35 minutes. System has been running for days.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process handle counts are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Sort processes by handle count descending. (Risk: Low, Time: Fast)\n"
        "Option B: Check for handle count growth over time. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- top 10 by handle count reveals potential leaks.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return top 10 processes with handle counts and memory usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object HandleCount -Descending | Select-Object -First 10 ProcessName, Id, HandleCount, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7095: check for Windows error reporting dumps
    _mt(7095, "[IDLE] User has been inactive for 30 minutes. Disk space concern.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- crash dump sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Measure WER and Minidump directory sizes. (Risk: Low, Time: Fast)\n"
        "Option B: Use Disk Cleanup analysis. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- direct measurement gives exact sizes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return WER report size and minidump size in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$wer = (Get-ChildItem \'C:\\\\ProgramData\\\\Microsoft\\\\Windows\\\\WER\' -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; $minidump = (Get-ChildItem \'C:\\\\Windows\\\\Minidump\' -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; echo \\\"WER Reports: $([math]::Round($wer/1MB,1)) MB\\\"; echo \\\"Minidumps: $([math]::Round($minidump/1MB,1)) MB\\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: WER Reports: 450.2 MB\nMinidumps: 85.3 MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 535MB in crash dumps, safe to clean. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] Crash dump files consuming **535 MB**:\n- Windows Error Reports: 450 MB\n- Minidumps: 85 MB\n\nThese are from past crashes and are safe to delete unless you're actively debugging a crash. Want me to clean them up?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7096: check environment variables for sensitive data
    _tc(7096, "[IDLE] User has been inactive for 20 minutes. Developer security audit.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- environment variable contents are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Filter env vars matching sensitive patterns and preview values. (Risk: Low, Time: Fast)\n"
        "Option B: Scan .env files for secrets. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- checking system env vars for leaked keys.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return env var names matching KEY/SECRET/TOKEN/PASSWORD with masked previews.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Env: | Where-Object { $_.Name -match \'KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL\' -and $_.Name -notmatch \'PATH\' } | Select-Object Name, @{N=\'ValuePreview\';E={if ($_.Value.Length -gt 8) { $_.Value.Substring(0,4) + \'****\' } else { \'****\' }}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7097: monitor system event log for hardware warnings
    _tc(7097, "[IDLE] User has been inactive for 45 minutes. Check for hardware issues.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- hardware event log entries are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query system log for disk/WHEA hardware warnings. (Risk: Low, Time: Fast)\n"
        "Option B: Check SMART data directly. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- event log captures hardware warnings from multiple sources.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return hardware-related warnings from last 7 days.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\'; ProviderName=\'disk\',\'ntfs\',\'volsnap\',\'Whea-Logger\'; Level=2,3; StartTime=(Get-Date).AddDays(-7)} -MaxEvents 10 -ErrorAction SilentlyContinue | Select-Object TimeCreated, ProviderName, @{N=\'Msg\';E={$_.Message.Substring(0, [Math]::Min(100, $_.Message.Length))}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7098: check for zombie Node.js processes
    _tc(7098, "[IDLE] User has been inactive for 30 minutes. User runs Node.js dev servers.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List node processes with runtime and command lines. (Risk: Low, Time: Fast)\n"
        "Option B: Check listening ports for node processes. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- shows memory, runtime, and command line for orphan detection.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return node processes with PID, memory, runtime hours, and command lines.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process node -ErrorAction SilentlyContinue | Select-Object Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,1)}}, @{N=\'RunHours\';E={[math]::Round(((Get-Date)-$_.StartTime).TotalHours,1)}}, @{N=\'CmdLine\';E={(Get-CimInstance Win32_Process -Filter \\\"ProcessId=$($_.Id)\\\").CommandLine.Substring(0, [Math]::Min(80, (Get-CimInstance Win32_Process -Filter \\\"ProcessId=$($_.Id)\\\").CommandLine.Length))}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7099: generate daily system summary report
    _mt(7099, "[IDLE] User has been inactive for 60 minutes. End of workday routine.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- system metrics are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Collect uptime, CPU, RAM, disk, and error counts in one shell call. (Risk: Low, Time: Fast)\n"
        "Option B: Use system_map for hardware info. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- single PowerShell call gathers all summary metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return uptime, CPU%, RAM usage, disk free space, and error count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$uptime = (Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime; $cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $mem = Get-CimInstance Win32_OperatingSystem; $memUsed = [math]::Round(($mem.TotalVisibleMemorySize - $mem.FreePhysicalMemory)/1MB, 1); $memTotal = [math]::Round($mem.TotalVisibleMemorySize/1MB, 1); $disk = Get-PSDrive C; $errors = (Get-WinEvent -FilterHashtable @{LogName=\'System\'; Level=1,2; StartTime=(Get-Date).AddHours(-8)} -ErrorAction SilentlyContinue).Count; echo \\"Uptime: $($uptime.Days)d $($uptime.Hours)h\\"; echo \\"CPU: $cpu%\\"; echo \\"RAM: $memUsed/$memTotal GB\\"; echo \\"Disk C: Free $([math]::Round($disk.Free/1GB,1)) GB\\"; echo \\"System errors (last 8h): $errors\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Uptime: 2d 14h\nCPU: 8%\nRAM: 18.2/31.2 GB\nDisk C: Free 517.8 GB\nSystem errors (last 8h): 3<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. All metrics collected, system healthy with 3 minor errors. S:2/2\n\n"
        "ANSWER: [DAILY SYSTEM SUMMARY]\n\n| Metric | Value | Status |\n|--------|-------|--------|\n| Uptime | 2 days 14 hours | Stable |\n| CPU | 8% | Idle |\n| RAM | 18.2 / 31.2 GB (58%) | Normal |\n| Disk C: | 517.8 GB free | Healthy |\n| System Errors | 3 (last 8h) | Minor |\n\nOverall: System is healthy and stable. The 3 system errors are minor \u2014 likely routine driver or service warnings. No action needed.\n\nGood night! System will continue monitoring overnight.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),
]
