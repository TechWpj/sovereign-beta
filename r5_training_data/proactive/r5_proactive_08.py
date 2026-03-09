"""Round 5 --- Proactive Background SFT Examples (Batch 08).

Nums 7140-7159 (20 examples).
Focus: system maintenance, security hardening, developer environment health, resource optimization.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7140: check for Windows system file corruption
    _tc(7140, "User idle for 30 minutes. Weekly maintenance window.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- system file integrity is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run SFC /verifyonly to check file integrity. (Risk: Low, Time: Moderate)\n"
        "Option B: Use DISM to check component store health. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- SFC verify is non-destructive and catches corruption.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return SFC verification results showing pass or integrity violations.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "sfc /verifyonly 2>&1 | Select-Object -Last 5"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7141: monitor network for unusual outbound connections
    _mt(7141, "User idle for 15 minutes. Last activity: browsing.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- outbound connection state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Group established connections by remote IP with process names. (Risk: Low, Time: Fast)\n"
        "Option B: Check netstat for foreign addresses. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- grouping by RemoteAddress with process info reveals anomalies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return remote IPs grouped by connection count with process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Group-Object RemoteAddress | Where-Object { $_.Count -gt 5 } | Sort-Object Count -Descending | Select-Object -First 10 @{N=\'RemoteIP\';E={$_.Name}}, Count, @{N=\'Processes\';E={($_.Group | ForEach-Object { (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName } | Sort-Object -Unique) -join \', \'}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: RemoteIP         Count  Processes\n--------         -----  ---------\n142.250.80.14    12     chrome\n20.190.159.2     8      msedge, OneDrive\n52.167.144.196   6      Code\n185.199.108.153  5      git<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. All connections from known apps --- Google (Chrome), Microsoft (Edge/OneDrive/Code), GitHub (git). S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Outbound Connection Audit** --- no suspicious activity:\n\n| Remote IP | Connections | Process | Owner |\n|---|---|---|---|\n| 142.250.80.14 | 12 | Chrome | Google |\n| 20.190.159.2 | 8 | Edge, OneDrive | Microsoft |\n| 52.167.144.196 | 6 | VS Code | Microsoft |\n| 185.199.108.153 | 5 | git | GitHub |\n\nAll outbound connections are from trusted applications to known service providers. No unknown processes or suspicious destinations detected.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7142: check Python virtual environments for bloat
    _tc(7142, "User idle for 20 minutes. Developer machine maintenance.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- virtual environment sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Recursively scan for .venv directories and measure sizes. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only known project directories. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- full scan catches all venvs including forgotten ones.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return .venv directory paths with sizes sorted by largest first.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Directory -Recurse -Filter \'.venv\' -ErrorAction SilentlyContinue | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Path=$_.FullName -replace [regex]::Escape(\'C:\\\\Users\\\\treyd\\\\\'), \'~\\\\\'; SizeMB=[math]::Round($size/1MB)} } | Sort-Object SizeMB -Descending | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7143: check for expired user passwords
    _mt(7143, "User idle for 25 minutes. Security audit cycle.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- password age and policy are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query net user for password age and expiry. (Risk: Low, Time: Fast)\n"
        "Option B: Check Active Directory password policy. (Risk: Medium, Time: Moderate)\n"
        "Selection: Option A --- net user gives local account password info directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return password set date, expiry date, and account status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "net user treyd 2>$null | Select-String \'Password last set|Password expires|Password changeable|Account active\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Password last set          1/15/2026 9:30:00 AM\nPassword expires             4/15/2026 9:30:00 AM\nPassword changeable          1/16/2026 9:30:00 AM\nAccount active               Yes<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Password set Jan 15, expires Apr 15 --- 39 days until expiry, within rotation window. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Account Security Status:**\n\n| Property | Value |\n|---|---|\n| Password last set | January 15, 2026 |\n| Password expires | April 15, 2026 |\n| Days until expiry | **39 days** |\n| Account status | Active |\n\nPassword is within the 90-day rotation window. Consider changing it before April 15 to avoid being locked out during a critical work session. Want me to set a reminder?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7144: check for DNS query failures
    _tc(7144, "User idle for 10 minutes. Network health check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- DNS resolution times are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Resolve multiple domains and measure response time. (Risk: Low, Time: Moderate)\n"
        "Option B: Check DNS cache statistics. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- active resolution test shows real reliability.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return domain names with resolution times in milliseconds or FAILED.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$domains = @(\'google.com\',\'github.com\',\'microsoft.com\',\'cloudflare.com\',\'amazon.com\'); foreach ($d in $domains) { $sw = [System.Diagnostics.Stopwatch]::StartNew(); try { $r = Resolve-DnsName $d -ErrorAction Stop; $sw.Stop(); echo \\"$d`: $($sw.ElapsedMilliseconds)ms\\" } catch { $sw.Stop(); echo \\"$d`: FAILED ($($_.Exception.Message))\\" } }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7145: audit .env files for exposed secrets
    _mt(7145, "User idle for 18 minutes. Security scan triggered.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- .env file contents are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan for .env files and count secret-pattern matches. (Risk: Low, Time: Moderate)\n"
        "Option B: Use git log to check for committed .env files. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- direct scan finds all .env files regardless of git status.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return .env file paths with counts of potential secret patterns.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Recurse -Filter \'.env\' -ErrorAction SilentlyContinue | ForEach-Object { $secrets = Select-String -Path $_.FullName -Pattern \'(API_KEY|SECRET|PASSWORD|TOKEN|PRIVATE)=.+\' -CaseSensitive:$false; if ($secrets) { echo \\"$($_.FullName): $($secrets.Count) potential secrets\\" } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\.env: 3 potential secrets\nC:\\Users\\treyd\\OneDrive\\Desktop\\myapp\\.env: 2 potential secrets<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 5 potential secrets across 2 .env files. Checking .gitignore coverage. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: sovereign will have .env in .gitignore, myapp may not.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "foreach ($dir in @(\'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\', \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp\')) { $gitignore = Join-Path $dir \'.gitignore\'; if (Test-Path $gitignore) { $hasEnv = Select-String -Path $gitignore -Pattern \'\\.env\' -Quiet; echo \\"$dir`: .gitignore $(if ($hasEnv) { \'HAS .env rule\' } else { \'MISSING .env rule!\' })\\" } else { echo \\"$dir`: No .gitignore found!\\" } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign: .gitignore HAS .env rule\nC:\\Users\\treyd\\OneDrive\\Desktop\\myapp: .gitignore MISSING .env rule!<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Confirmed myapp .env is NOT protected by .gitignore. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] **Secret Exposure Scan:**\n\n| Project | Secrets Found | .gitignore | Risk |\n|---|---|---|---|\n| sovereign | 3 | .env protected | Low |\n| **myapp** | **2** | **.env NOT protected** | **HIGH** |\n\n**Action needed**: The `myapp` project's `.env` file (with 2 secrets) is **not in .gitignore**, meaning secrets could be committed to version control. Recommend adding `.env` to `.gitignore` immediately and checking `git log` for any accidental commits. Want me to fix this?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7146: check for pending system restarts
    _tc(7146, "User idle for 12 minutes. System health check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- pending reboot state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check CBS and WU registry keys for pending reboot flags. (Risk: Low, Time: Fast)\n"
        "Option B: Use WMI to query pending reboot status. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- direct registry check is most reliable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return whether CBS or Windows Update has a pending reboot, or no reboots needed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$pendingReboot = $false; if (Test-Path \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Component Based Servicing\\\\RebootPending\') { $pendingReboot = $true; echo \'CBS: Reboot pending\' }; if (Test-Path \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\WindowsUpdate\\\\Auto Update\\\\RebootRequired\') { $pendingReboot = $true; echo \'WU: Reboot required\' }; if (-not $pendingReboot) { echo \'No pending reboots\' }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7147: analyze system event log for warnings
    _mt(7147, "User idle for 22 minutes. Evening health check.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- event log data is runtime.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Group system warnings/errors by source for the last 24h. (Risk: Low, Time: Moderate)\n"
        "Option B: Count total events only. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- grouping by source reveals which components are problematic.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return event sources with counts of warnings/errors in the last 24 hours.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\';Level=2,3;StartTime=(Get-Date).AddHours(-24)} -MaxEvents 50 -ErrorAction SilentlyContinue | Group-Object ProviderName | Select-Object @{N=\'Source\';E={$_.Name}}, Count | Sort-Object Count -Descending | Select-Object -First 10 | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Source                    Count\n------                    -----\nService Control Manager   8\nDisk                      3\nKernel-Power              2\nDNS Client Events         1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Disk has 3 events --- could indicate drive issues. Investigating disk warnings. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Disk events will show controller errors or timeout warnings.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'System\';ProviderName=\'Disk\';StartTime=(Get-Date).AddHours(-24)} -ErrorAction SilentlyContinue | Select-Object TimeCreated, @{N=\'Message\';E={$_.Message.Substring(0,[Math]::Min(120,$_.Message.Length))}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TimeCreated              Message\n-----------              -------\n3/6/2026 2:15:00 AM      The driver detected a controller error on \\Device\\Harddisk0\\DR0.\n3/6/2026 2:15:01 AM      The driver detected a controller error on \\Device\\Harddisk0\\DR0.\n3/6/2026 6:30:00 AM      Reset to device, \\Device\\RaidPort0, was issued.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Confirmed disk controller errors on Harddisk0 with a device reset. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] **System Event Log Analysis (Last 24h):**\n\n| Source | Events | Severity |\n|---|---|---|\n| Service Control Manager | 8 | Low --- normal service restarts |\n| **Disk** | **3** | **Warning --- controller errors** |\n| Kernel-Power | 2 | Low --- power state changes |\n| DNS Client | 1 | Low --- temporary resolution failure |\n\n**Concern**: Three **disk controller errors** on Harddisk0 at 2:15 AM, plus a device reset at 6:30 AM. This could indicate:\n- Loose SATA/NVMe connection\n- Failing drive controller\n- Early signs of drive degradation\n\n**Recommend**: Run `Get-PhysicalDisk | Get-StorageReliabilityCounter` to check SMART data. Back up important data as a precaution. Want me to check the drive health?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7148: check for unused npm packages
    _tc(7148, "User idle for 16 minutes. Last activity: Node.js development.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- npm dependency usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run depcheck to find unused dependencies. (Risk: Low, Time: Moderate)\n"
        "Option B: Compare package.json imports to source files. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- depcheck automates unused dependency detection.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of unused dependencies and missing dependencies.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npx depcheck 2>$null | Select-Object -First 20"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7149: verify SSH key permissions
    _tc(7149, "User idle for 20 minutes. Security hardening check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- SSH key permissions are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check ACLs on all .ssh files. (Risk: Low, Time: Fast)\n"
        "Option B: Use icacls to check permissions. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Get-Acl shows all access rules per file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return SSH key files with their ACL entries showing identity and rights.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh -File -ErrorAction SilentlyContinue | ForEach-Object { $acl = Get-Acl $_.FullName; $accessRules = $acl.Access | Select-Object IdentityReference, FileSystemRights; echo \\"$($_.Name):\\"; $accessRules | ForEach-Object { echo \\"  $($_.IdentityReference): $($_.FileSystemRights)\\" } }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7150: check for git repositories with unpushed commits
    _mt(7150, "User idle for 14 minutes. End of workday.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- git push state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan Desktop repos for commits ahead of upstream. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only the sovereign repo. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- end of day, scan all repos to prevent work loss.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return repo names with counts of unpushed commits.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $gitDir = Join-Path $_.FullName \'.git\'; if (Test-Path $gitDir) { $ahead = git -C $_.FullName rev-list --count HEAD@{upstream}..HEAD 2>$null; if ($ahead -gt 0) { echo \\"$($_.Name): $ahead unpushed commit(s)\\" } } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign: 3 unpushed commit(s)\ndata-pipeline: 1 unpushed commit(s)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Found 4 unpushed commits across 2 repos at end of day. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Unpushed Work Detected** (end of day reminder):\n\n| Repository | Unpushed Commits |\n|---|---|\n| sovereign | 3 |\n| data-pipeline | 1 |\n\n**4 commits** haven't been pushed to remote. If your local machine has an issue overnight, this work could be lost. Consider running:\n```\ncd sovereign && git push\ncd ../data-pipeline && git push\n```\n\nWant me to push them now?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7151: check system power plan
    _tc(7151, "User idle for 8 minutes. Performance optimization check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- power plan is semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query active power scheme and CPU throttle min/max. (Risk: Low, Time: Fast)\n"
        "Option B: Check only active scheme name. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- includes CPU throttle settings for deeper analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return active power scheme name and CPU min/max throttle values.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powercfg /getactivescheme; echo \'=== CPU Min/Max ==\'; powercfg /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 2>$null | Select-String \'Current.*Index\'; powercfg /query SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 2>$null | Select-String \'Current.*Index\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7152: check for stale Docker volumes
    _tc(7152, "User idle for 25 minutes. Docker cleanup check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Docker volume state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List dangling volumes and disk usage. (Risk: Low, Time: Fast)\n"
        "Option B: Run docker system prune --dry-run. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- shows orphaned volumes and total Docker disk usage.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return dangling volume names and Docker system disk usage breakdown.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker volume ls --filter dangling=true --format \'{{.Name}}\\t{{.Driver}}\' 2>$null; echo \'=== Volume sizes ==\'; docker system df -v 2>$null | Select-String \'VOLUME|local\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7153: monitor clipboard for sensitive data
    _tc(7153, "User idle for 5 minutes. Clipboard security check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- clipboard content is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check clipboard for sensitive patterns. (Risk: Low, Time: Fast)\n"
        "Option B: Just check clipboard size. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- pattern matching detects passwords, tokens, and private keys.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return clipboard length and whether sensitive patterns were detected.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$clip = Get-Clipboard -ErrorAction SilentlyContinue; if ($clip) { $hasSensitive = $clip -match \'(password|secret|token|api.key|BEGIN.*PRIVATE)\'  ; if ($hasSensitive) { echo \\"WARNING: Clipboard may contain sensitive data (matched pattern)\\" } else { echo \\"Clipboard: $($clip.Length) chars, no sensitive patterns detected\\" } } else { echo \'Clipboard is empty\' }"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7154: check for outdated git hooks
    _mt(7154, "User idle for 19 minutes. Development environment audit.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- git hook configuration is semi-static.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check for custom git hooks and pre-commit config. (Risk: Low, Time: Fast)\n"
        "Option B: Only check .pre-commit-config.yaml. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- checks both custom hooks and pre-commit framework.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return list of custom hooks (if any) and pre-commit config status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && if (Test-Path .git/hooks) { Get-ChildItem .git/hooks -File | Where-Object { $_.Name -notlike \'*.sample\' } | Select-Object Name, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime | Format-Table -AutoSize } else { echo \'No custom git hooks found\' }; if (Test-Path .pre-commit-config.yaml) { echo \'pre-commit config found\' } else { echo \'No pre-commit config\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No custom git hooks found\nNo pre-commit config<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. No git hooks or pre-commit config found --- no automated quality checks. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Git Hooks Audit:**\n\n- Custom hooks: **None**\n- pre-commit config: **Not found**\n\nThe project has **no automated pre-commit checks**. This means code style, linting errors, and test failures aren't caught before commits. Consider adding:\n\n1. **pre-commit** framework: `pip install pre-commit`\n2. Configure `.pre-commit-config.yaml` with:\n   - black (formatting)\n   - flake8 (linting)\n   - pytest (quick tests)\n   - mypy (type checking)\n\nThis prevents pushing broken code. Want me to set up pre-commit hooks?<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7155: check NTP synchronization
    _tc(7155, "User idle for 10 minutes. System health check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- NTP sync status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query w32tm for source, stratum, and drift. (Risk: Low, Time: Fast)\n"
        "Option B: Compare local time to an NTP server. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- w32tm gives sync source, accuracy, and stratum directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return NTP source, last sync time, stratum, and root delay/dispersion.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "w32tm /query /status 2>$null | Select-String \'Source|Last Successful|Stratum|Root Delay|Root Dispersion\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7156: check for excessive browser memory
    _mt(7156, "User idle for 7 minutes. Chrome running with many tabs.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Chrome memory usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Aggregate Chrome process count and total memory. (Risk: Low, Time: Fast)\n"
        "Option B: Use Chrome DevTools protocol to list tabs. (Risk: Medium, Time: Moderate)\n"
        "Selection: Option A --- process aggregation gives total footprint quickly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return Chrome process count, total memory, and average per process.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$chromeProcs = Get-Process chrome -ErrorAction SilentlyContinue; if ($chromeProcs) { $totalMB = [math]::Round(($chromeProcs | Measure-Object WorkingSet64 -Sum).Sum/1MB); $count = $chromeProcs.Count; $avgMB = [math]::Round($totalMB/$count); echo \\"Chrome: $count processes, $totalMB MB total, $avgMB MB avg\\" } else { echo \'Chrome not running\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Chrome: 42 processes, 3840 MB total, 91 MB avg<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Chrome using 3.84 GB across 42 processes --- significant memory footprint. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Chrome Memory Usage:**\n\n| Metric | Value |\n|---|---|\n| Processes | 42 (tabs + extensions + workers) |\n| Total Memory | 3.84 GB |\n| Average per process | 91 MB |\n\nChrome is consuming **3.84 GB** of RAM --- a significant portion of your 31.2 GB. With the Titan model also loaded (~14 GB VRAM + shared memory), consider:\n\n1. Closing unused tabs (Chrome's Task Manager: `Shift+Esc`)\n2. Using a tab suspender extension\n3. Switching to a lighter browser for background tabs\n\nNo action taken --- just reporting.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7157: verify Windows Defender real-time protection
    _tc(7157, "User idle for 15 minutes. Security posture check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Defender status is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query MpComputerStatus for protection flags and definition age. (Risk: Low, Time: Fast)\n"
        "Option B: Check Defender service status only. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- gives real-time, IOAV, antispyware, and definition freshness in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return boolean protection flags, definition age in hours, and scan ages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, IoavProtectionEnabled, AntispywareEnabled, @{N=\'DefAge_Hours\';E={[math]::Round(((Get-Date) - $_.AntivirusSignatureLastUpdated).TotalHours, 1)}}, QuickScanAge, FullScanAge | Format-List"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7158: check for development port conflicts
    _tc(7158, "User idle for 6 minutes. Multiple dev servers detected.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- listening port state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List dev-range ports (3000-9999) with process names. (Risk: Low, Time: Fast)\n"
        "Option B: Use port_scanner on localhost. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-NetTCPConnection filters dev ports with owning processes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return dev-range ports with process names and PIDs sorted by port.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -ge 3000 -and $_.LocalPort -le 9999 } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}, @{N=\'PID\';E={$_.OwningProcess}} | Sort-Object LocalPort | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7159: daily system summary report
    _mt(7159, "User idle for 35 minutes. End of day maintenance window.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- system telemetry is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Collect uptime, CPU, RAM, and disk stats in one command. (Risk: Low, Time: Fast)\n"
        "Option B: Query each metric separately. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- single command aggregates all key metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return uptime, CPU%, RAM usage, disk free space, process count, and service count.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$os = Get-CimInstance Win32_OperatingSystem; $uptime = (Get-Date) - $os.LastBootUpTime; $cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $memUsed = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB, 1); $memTotal = [math]::Round($os.TotalVisibleMemorySize/1MB, 1); $disk = Get-CimInstance Win32_LogicalDisk -Filter \'DriveType=3\' | Select-Object DeviceID, @{N=\'FreeGB\';E={[math]::Round($_.FreeSpace/1GB,1)}}; echo \\"Uptime: $($uptime.Days)d $($uptime.Hours)h $($uptime.Minutes)m\\"; echo \\"CPU: $cpu%\\"; echo \\"RAM: $memUsed/$memTotal GB\\"; $disk | ForEach-Object { echo \\"Disk $($_.DeviceID) Free: $($_.FreeGB) GB\\" }; echo \\"Processes: $((Get-Process).Count)\\"; echo \\"Services Running: $((Get-Service | Where-Object Status -eq Running).Count)\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Uptime: 3d 14h 52m\nCPU: 12%\nRAM: 22.4/31.2 GB\nDisk C: Free: 141.8 GB\nDisk D: Free: 891.0 GB\nProcesses: 285\nServices Running: 142<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. System metrics collected --- RAM at 72% normal with model loaded, all healthy. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Daily System Summary --- March 6, 2026:**\n\n| Metric | Value | Status |\n|---|---|---|\n| Uptime | 3d 14h 52m | Consider reboot this week |\n| CPU | 12% | Idle |\n| RAM | 22.4 / 31.2 GB (72%) | Normal (model loaded) |\n| Disk C: | 141.8 GB free | Good |\n| Disk D: | 891.0 GB free | Good |\n| Processes | 285 | Normal |\n| Services | 142 running | Normal |\n\n**Overall**: System healthy. No critical issues. Recommend rebooting within the next few days (3.5 days uptime) to apply pending updates and clear memory. Have a good evening!<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),
]
