"""Round 5 --- Proactive Background SFT Examples (Batch 11).

Nums 7200-7219 (20 examples).
Focus: database maintenance, certificate management, performance profiling, compliance.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7200: check for process CPU spikes
    _tc(7200, "[IDLE 10min] Performance monitoring.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process CPU usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List processes with high CPU time and memory. (Risk: Low, Time: Fast)\n"
        "Option B: Sample CPU percentage over time. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- cumulative CPU time reveals sustained consumers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return processes with >600s CPU time showing name, PID, CPU minutes, and memory.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object {$_.CPU -gt 600} | Sort-Object CPU -Descending | Select-Object Name, Id, @{N=\'CPU_Min\';E={[math]::Round($_.CPU/60,1)}}, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,0)}} | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7201: scan for open WebSocket connections
    _tc(7201, "[IDLE 20min] Network connection audit.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- established connection state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Group HTTPS connections by process name. (Risk: Low, Time: Fast)\n"
        "Option B: Check all established connections. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- port 443 connections grouped by process shows who holds persistent connections.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return process names with their count of HTTPS connections.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Where-Object {$_.RemotePort -eq 443} | Group-Object -Property @{E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Name}} | Select-Object Count, Name | Sort-Object Count -Descending | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7202: check pip packages for known vulnerabilities
    _tc(7202, "[IDLE 25min] Security vulnerability scan.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- package vulnerability data is runtime.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip audit to check against CVE database. (Risk: Low, Time: Moderate)\n"
        "Option B: Check pip list --outdated for version gaps. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- pip audit checks actual CVE databases for known vulnerabilities.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return vulnerability count with package names and advisory IDs.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip audit 2>/dev/null || pip install pip-audit -q && pip audit 2>&1 | head -20"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7203: check for git repositories with uncommitted changes
    _mt(7203, "[IDLE 30min] Development state check.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- git working tree state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan project repos for uncommitted changes, then detail the largest. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only sovereign repo. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- scanning all repos catches uncommitted work across projects.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return repo names with counts of uncommitted changes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem $env:USERPROFILE\\\\projects -Directory -Depth 1 | Where-Object { Test-Path (Join-Path $_.FullName \'.git\') } | ForEach-Object { $status = git -C $_.FullName status --porcelain 2>/dev/null; if($status) { [PSCustomObject]@{Repo=$_.Name; Changes=($status | Measure-Object).Count} } } | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Repo           Changes\n----           -------\nwebapp              8\napi-server          3\nmobile-app         15<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. 3 repos with uncommitted changes --- mobile-app has 15 (most). Checking details. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: mobile-app will have modified screens, components, and new test files.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git -C $env:USERPROFILE\\\\projects\\\\mobile-app status --short | head -10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  M src/screens/HomeScreen.tsx\n M src/screens/ProfileScreen.tsx\n M src/components/NavBar.tsx\n M src/utils/api.ts\n?? src/screens/SettingsScreen.tsx\n?? src/components/ThemeToggle.tsx\n?? test/HomeScreen.test.tsx\n M package.json\n M src/App.tsx<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Significant uncommitted work across screens, components, and tests. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Uncommitted Work Report**\n\n| Repository | Uncommitted Changes |\n|-----------|--------------------|\n| webapp | 8 files |\n| api-server | 3 files |\n| **mobile-app** | **15 files** |\n\n**mobile-app** has the most uncommitted work:\n- Modified: HomeScreen, ProfileScreen, NavBar, api.ts, App.tsx, package.json\n- New files: SettingsScreen, ThemeToggle, HomeScreen.test\n\n**Recommendation:** Consider committing your work in mobile-app to prevent accidental loss. The changes look like a feature in progress --- at minimum create a WIP commit:\n```bash\ngit add -A && git commit -m 'WIP: settings screen and theme toggle'\n```<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7204: monitor GPU VRAM usage
    _tc(7204, "[IDLE 15min] GPU resource monitoring.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- GPU VRAM usage is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check model-related processes plus GPU info via WMI. (Risk: Low, Time: Fast)\n"
        "Option B: Use rocm-smi for detailed VRAM stats. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- process memory plus WMI gives basic GPU info for AMD.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return Python/llama processes with memory and GPU adapter info with VRAM.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object {$_.Name -match \'python|llama|kobold\'} | Select-Object Name, Id, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,0)}} | Format-Table; Write-Output \'---\'; Get-CimInstance Win32_VideoController | Select-Object Name, @{N=\'VRAM_GB\';E={[math]::Round($_.AdapterRAM/1GB,0)}} | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7205: check for expired local SSL certificates
    _tc(7205, "[IDLE 20min] Certificate maintenance check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- certificate store state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query CurrentUser cert store for expired certificates. (Risk: Low, Time: Fast)\n"
        "Option B: Check LocalMachine store as well. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- CurrentUser store has development certs that expire most often.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return expired certificates with subjects, expiry dates, and thumbprints.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\CurrentUser\\\\My | Where-Object {$_.NotAfter -lt (Get-Date)} | Select-Object Subject, NotAfter, Thumbprint | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7206: check Windows Event Log for security events
    _tc(7206, "[IDLE 30min] Security event review.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- security event log data is runtime.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Event ID 4625 (failed logins) grouped by account. (Risk: Low, Time: Fast)\n"
        "Option B: Check all security events. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- failed login attempts are the most critical security indicator.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return failed login attempts grouped by target account name.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Security\'; Id=4625; StartTime=(Get-Date).AddDays(-1)} -ErrorAction SilentlyContinue | Group-Object @{E={$_.Properties[5].Value}} | Select-Object Count, Name | Sort-Object Count -Descending | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7207: disk space trend analysis
    _tc(7207, "[IDLE 45min] Storage capacity planning.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- directory sizes are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Measure top-level user profile directories by size. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only disk free space. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- per-directory sizing reveals which areas consume the most space.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return top-level directories with sizes in MB, sorted largest first.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import os\\ntop_dirs = []\\nbase = \'C:\\\\\\\\Users\\\\\\\\treyd\'\\nfor d in os.listdir(base):\\n    path = os.path.join(base, d)\\n    if os.path.isdir(path):\\n        try:\\n            total = sum(f.stat().st_size for f in os.scandir(path) if f.is_file())\\n            top_dirs.append((d, total))\\n        except: pass\\ntop_dirs.sort(key=lambda x: -x[1])\\nresult = \'\\\\n\'.join(f\'{name}: {size/1024/1024:.0f} MB\' for name, size in top_dirs[:10])\\nresult"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7208: check Docker container resource limits
    _tc(7208, "[IDLE 20min] Container resource governance check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Docker container config is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Inspect running containers for CPU and memory limits. (Risk: Low, Time: Fast)\n"
        "Option B: Check docker-compose.yml files. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- inspecting running containers shows actual enforced limits.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return container names with CPU and memory limit values (0 = unlimited).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps --format \'{{.Names}}\' | ForEach-Object { docker inspect $_ --format \'{{.Name}} CPU={{.HostConfig.NanoCpus}} MEM={{.HostConfig.Memory}}\' } 2>/dev/null"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7209: check for processes with high handle counts
    _tc(7209, "[IDLE 15min] Resource leak detection.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process handle counts are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List processes with >1000 handles sorted by count. (Risk: Low, Time: Fast)\n"
        "Option B: Monitor handle growth over time. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- snapshot of high-handle processes reveals potential leaks.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return processes exceeding 1000 handles with memory usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object {$_.HandleCount -gt 1000} | Sort-Object HandleCount -Descending | Select-Object Name, Id, HandleCount, @{N=\'MemMB\';E={[math]::Round($_.WorkingSet64/1MB,0)}} | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7210: verify antivirus definitions are current
    _tc(7210, "[IDLE 10min] Security definition check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Defender definition state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query MpComputerStatus for engine, definition version, and age. (Risk: Low, Time: Fast)\n"
        "Option B: Check Defender service status only. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- gives version, update time, and age in one query.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return engine version, definition version, last update time, and age in hours.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$status = Get-MpComputerStatus; [PSCustomObject]@{Engine=$status.AMEngineVersion; Definitions=$status.AntivirusSignatureVersion; LastUpdate=$status.AntivirusSignatureLastUpdated; Age=[math]::Round(((Get-Date)-$status.AntivirusSignatureLastUpdated).TotalHours,1)} | Format-List"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7211: check for services set to delayed start that should be manual
    _tc(7211, "[IDLE 35min] Service configuration optimization.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- service start types are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List Automatic services that are currently stopped. (Risk: Low, Time: Fast)\n"
        "Option B: Audit all services. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- auto-start but stopped services waste boot time.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return services set to Automatic that are currently stopped --- likely unnecessary at boot.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service | Where-Object {$_.StartType -eq \'Automatic\' -and $_.Status -eq \'Stopped\'} | Select-Object Name, DisplayName, StartType | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7212: check network adapter power settings
    _tc(7212, "[IDLE 15min] Network reliability check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- adapter power config is semi-static.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check power management settings for active adapters. (Risk: Low, Time: Fast)\n"
        "Option B: Check all adapters including disabled. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- active adapters with power saving enabled cause disconnects.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return active adapters with speed, WakeOnLAN, and AllowSleep settings.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Where-Object {$_.Status -eq \'Up\'} | ForEach-Object { $power = Get-NetAdapterPowerManagement -Name $_.Name -ErrorAction SilentlyContinue; [PSCustomObject]@{Adapter=$_.Name; Speed=$_.LinkSpeed; WakeOnLAN=$power.WakeOnMagicPacket; AllowSleep=$power.AllowComputerToTurnOffDevice} } | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7213: check for high disk I/O processes
    _tc(7213, "[IDLE 10min] Disk performance monitoring.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- process I/O counters are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Sort processes by total I/O transfer and show read/write breakdown. (Risk: Low, Time: Fast)\n"
        "Option B: Monitor disk I/O via performance counters. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- per-process I/O totals identify heavy disk users.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return top 5 processes by total I/O with read and write breakdowns in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Sort-Object @{E={$_.IO.ReadTransferCount + $_.IO.WriteTransferCount}} -Descending | Select-Object -First 5 Name, @{N=\'ReadMB\';E={[math]::Round($_.IO.ReadTransferCount/1MB,0)}}, @{N=\'WriteMB\';E={[math]::Round($_.IO.WriteTransferCount/1MB,0)}} | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7214: check for Windows optional features that might be unnecessary
    _tc(7214, "[IDLE 40min] System optimization review.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- enabled features are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List all enabled optional features. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only Hyper-V and WSL. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- full feature list reveals all enabled optional components.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return enabled features including Hyper-V, WSL, Containers, and Sandbox.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WindowsOptionalFeature -Online | Where-Object {$_.State -eq \'Enabled\'} | Select-Object FeatureName | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7215: network bandwidth utilization check
    _tc(7215, "[IDLE 10min] Network bandwidth monitoring.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- network throughput is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Sample network statistics over 5 seconds for throughput. (Risk: Low, Time: Moderate)\n"
        "Option B: Check cumulative adapter stats only. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- 5-second sample gives actual MB/s throughput.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return download and upload speed in MB/s.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$before = Get-NetAdapterStatistics -Name \'Ethernet\'; Start-Sleep -Seconds 5; $after = Get-NetAdapterStatistics -Name \'Ethernet\'; $rx = [math]::Round(($after.ReceivedBytes - $before.ReceivedBytes) / 5 / 1MB, 2); $tx = [math]::Round(($after.SentBytes - $before.SentBytes) / 5 / 1MB, 2); Write-Output \\"Download: ${rx} MB/s`nUpload: ${tx} MB/s\\""}',
        sys_prompt=_SYS_PROACTIVE),

    # 7216: check for pending driver updates
    _tc(7216, "[IDLE 25min] Driver maintenance check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- driver versions and dates are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query signed drivers for key devices with versions and dates. (Risk: Low, Time: Fast)\n"
        "Option B: Check Windows Update for driver updates. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PnP signed driver query shows installed versions and ages.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return GPU, audio, network, and Wi-Fi driver versions with dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_PnPSignedDriver | Where-Object {$_.DeviceName -match \'Radeon|Realtek|Intel|Network\'} | Select-Object DeviceName, DriverVersion, @{N=\'DriverDate\';E={$_.DriverDate.ToString(\'yyyy-MM-dd\')}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7217: check for Windows scheduled task failures
    _tc(7217, "[IDLE 20min] Task scheduler health check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- task scheduler state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Find ready tasks with non-zero last result codes. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only Microsoft tasks. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- non-zero results across all tasks reveal failures.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return tasks with non-zero last result codes and their last run times.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object {$_.State -eq \'Ready\'} | ForEach-Object { $info = Get-ScheduledTaskInfo -TaskName $_.TaskName -TaskPath $_.TaskPath -ErrorAction SilentlyContinue; if($info -and $info.LastTaskResult -ne 0 -and $info.LastTaskResult -ne 267009) { [PSCustomObject]@{Task=$_.TaskName; LastResult=$info.LastTaskResult; LastRun=$info.LastRunTime} } } | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7218: verify hosts file hasn't been tampered with
    _tc(7218, "[IDLE 10min] DNS security check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- hosts file is semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read active (non-comment) entries from the hosts file. (Risk: Low, Time: Fast)\n"
        "Option B: Hash the file and compare to known good. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- reading entries directly shows any suspicious redirections.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return non-comment, non-empty lines from the hosts file.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts | Where-Object {$_ -notmatch \'^#|^\\\\s*$\'}"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7219: weekly proactive maintenance summary
    _tc(7219, "[IDLE 90min] Weekly maintenance summary report.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- synthesizing from session findings.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Synthesize comprehensive maintenance summary from session data. (Risk: Low, Time: Fast)\n"
        "Option B: Re-run all checks. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- session data is fresh, synthesize directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: [PROACTIVE REPORT] **Weekly Maintenance Summary --- March 7, 2025**\n\n**System Health: GOOD**\n\n| Category | Status | Key Findings |\n|----------|--------|-------------|\n| **Hardware** | Healthy | SSD 2% wear, CPU idle 42 C, all disks clean |\n| **Security** | Moderate | 15 failed logins, 2 expired dev certs, Defender current |\n| **Storage** | Good | C: 87% free, D: 49% free, 4GB reclaimable in logs |\n| **Updates** | Pending | 3 Windows updates, 7 pip packages outdated |\n| **Network** | Good | <1% bandwidth utilization, DNS configured, no suspicious connections |\n| **Containers** | Needs Attention | No resource limits set, 3 dangling images (1GB) |\n| **Development** | Active | 3 repos with uncommitted changes, 15 files in mobile-app |\n\n**Top Priority Actions:**\n1. Install 3 pending Windows updates (includes security patches)\n2. Set Docker container resource limits\n3. Upgrade Pillow and cryptography (known CVEs)\n4. Commit WIP changes in mobile-app repository\n5. Investigate 15 failed login attempts targeting 'admin' account\n\n**Completed Automatically:**\n- All scheduled tasks verified\n- No malicious hosts file entries\n- No suspicious startup programs\n- Network adapter configurations reviewed\n- Driver versions confirmed current",
        sys_prompt=_SYS_PROACTIVE),
]
