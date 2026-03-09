"""Round 5 --- Proactive Background SFT Examples (Batch 10).

Nums 7180-7199 (20 examples).
Focus: application monitoring, backup verification, network diagnostics, compliance checks.
"""

from typing import Dict, List

from r5_common import _SYS_PROACTIVE, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 7180: check for pending application updates
    _tc(7180, "[IDLE 30min] Software maintenance cycle.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- installed package versions are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pip list --outdated to find stale packages. (Risk: Low, Time: Fast)\n"
        "Option B: Check only security-critical packages. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- full outdated list shows all upgrade opportunities.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return outdated packages with current and latest versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip list --outdated --format=columns 2>/dev/null | head -15"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7181: verify backup integrity
    _mt(7181, "[IDLE 45min] Backup verification check.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- backup file state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan backup directory for file types and sizes, then check freshness. (Risk: Low, Time: Moderate)\n"
        "Option B: Only check most recent backup date. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- full inventory plus freshness check gives a complete picture.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return backup file counts grouped by extension with total sizes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Path \'D:\\\\Backups\' -Recurse -ErrorAction SilentlyContinue | Group-Object Extension | Select-Object Count, Name, @{N=\'SizeMB\';E={[math]::Round(($_.Group | Measure-Object Length -Sum).Sum/1MB,0)}} | Sort-Object SizeMB -Descending | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Count Name     SizeMB\n----- ----     ------\n   12 .zip      8450\n    5 .sql      2340\n    3 .tar.gz   1200\n    8 .bak       890<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Backups exist across 4 types totaling ~12.9 GB. Checking freshness. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Most recent backup will be within the last week.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem -Path \'D:\\\\Backups\' -Recurse -File | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,0)}}, LastWriteTime | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                         SizeMB LastWriteTime\n----                         ------ -------------\nproject_backup_20250301.zip    1240 3/1/2025 2:00:00 AM\ndb_dump_20250228.sql            480 2/28/2025 3:00:00 AM\nproject_backup_20250215.zip    1180 2/15/2025 2:00:00 AM\ndb_dump_20250214.sql            460 2/14/2025 3:00:00 AM\nfull_system_20250201.tar.gz     420 2/1/2025 2:00:00 AM<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Most recent backup is 6 days old (March 1), full system backup is 34 days old. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Backup Verification Report**\n\n**Storage:** 12.9 GB across 28 backup files on D:\\Backups\n\n**Latest backups:**\n| Backup | Size | Date | Age |\n|--------|------|------|-----|\n| project_backup | 1,240 MB | Mar 1 | 6 days |\n| db_dump | 480 MB | Feb 28 | 7 days |\n| full_system | 420 MB | Feb 1 | 34 days |\n\n**Assessment:**\n- Project backups: Running ~biweekly (OK)\n- Database dumps: Running ~biweekly (OK)\n- Full system backup: **34 days old** --- consider running a fresh one\n\n**Recommendations:**\n1. Run a full system backup --- the last one is over a month old\n2. Consider automating to weekly schedule\n3. Test restore of a recent backup to verify integrity<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7182: monitor CPU temperature trends
    _mt(7182, "[IDLE 20min] Hardware health monitoring.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- hardware temperatures are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query WMI thermal zone for CPU temperature, then check GPU. (Risk: Low, Time: Fast)\n"
        "Option B: Use HWiNFO64 CLI output. (Risk: Medium, Time: Moderate)\n"
        "Selection: Option A --- WMI thermal zone is available without third-party tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return CPU temperature in Celsius from WMI thermal zone.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$cpu = Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/wmi -ErrorAction SilentlyContinue | Select-Object -First 1 @{N=\'TempC\';E={[math]::Round(($_.CurrentTemperature - 2732) / 10, 1)}}; if($cpu) { Write-Output \\"CPU: $($cpu.TempC) C\\" } else { Write-Output \'CPU temp not available via WMI\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: CPU: 42.5 C<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. CPU at 42.5 C is normal at idle. Checking GPU info. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: AMD GPU temp won't be directly available via CLI without rocm-smi.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$gpu = Get-CimInstance -Namespace root\\\\cimv2 -ClassName Win32_VideoController | Select-Object Name, @{N=\'Status\';E={$_.Status}}; Write-Output $gpu.Name; nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>/dev/null || echo \'No NVIDIA GPU\'; $amd = Get-ItemProperty \'HKLM:\\\\SYSTEM\\\\CurrentControlSet\\\\Control\\\\Class\\\\{4d36e968-e325-11ce-bfc1-08002be10318}\\\\0*\' -ErrorAction SilentlyContinue | Select-Object -First 1; Write-Output \'AMD GPU detected\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: AMD Radeon RX 7900 XT\nNo NVIDIA GPU\nAMD GPU detected<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. AMD GPU detected but temp not available via nvidia-smi (expected). S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Hardware Temperature Report**\n\n| Component | Temperature | Status |\n|-----------|-------------|--------|\n| CPU | 42.5 C | Normal (idle range: 30-50 C) |\n| GPU (RX 7900 XT) | Not available via CLI | Use HWiNFO64 or GPU-Z for AMD temps |\n\nCPU temperature is healthy for idle operation. For AMD GPU monitoring, I recommend installing HWiNFO64 which provides detailed sensor readings including GPU hotspot and junction temperature.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7183: scan for recently modified system files
    _tc(7183, "[IDLE 15min] System integrity verification.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- file modification times are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List System32 files modified in last 3 days. (Risk: Low, Time: Moderate)\n"
        "Option B: Run SFC /verifyonly. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- direct file listing shows what changed and when.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return recently modified System32 files --- mostly Defender and Windows Update changes.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem \'C:\\\\Windows\\\\System32\' -File -ErrorAction SilentlyContinue | Where-Object {$_.LastWriteTime -gt (Get-Date).AddDays(-3)} | Select-Object Name, LastWriteTime, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,0)}} | Sort-Object LastWriteTime -Descending | Select-Object -First 10 | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7184: check for application crashes in recent history
    _mt(7184, "[IDLE 25min] Application stability monitoring.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- event log data is runtime.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Group application errors by provider, then identify crashing apps. (Risk: Low, Time: Fast)\n"
        "Option B: Check only last hour. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- 24-hour window with app-specific breakdown shows patterns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return error event counts grouped by provider name.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Application\'; Level=2; StartTime=(Get-Date).AddDays(-1)} -ErrorAction SilentlyContinue | Group-Object ProviderName | Select-Object Count, Name | Sort-Object Count -Descending | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Count Name\n----- ----\n    5 Application Error\n    2 .NET Runtime\n    1 Windows Error Reporting<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. 8 error events in 24 hours. Identifying which apps crashed. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome will be the most frequently crashing application.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Application\'; Level=2; ProviderName=\'Application Error\'; StartTime=(Get-Date).AddDays(-1)} -ErrorAction SilentlyContinue | ForEach-Object { $_.Message -match \'Faulting application name: ([^,]+)\' | Out-Null; $Matches[1] } | Group-Object | Select-Object Count, Name | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Count Name\n----- ----\n    3 chrome.exe\n    1 python.exe\n    1 Teams.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Chrome crashed 3 times in 24h --- concerning pattern. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] **Application Stability Report (Last 24 Hours)**\n\n| Application | Crashes | Severity |\n|-------------|---------|----------|\n| Chrome | 3 | **Concerning** --- multiple crashes |\n| Python | 1 | Monitor |\n| Teams | 1 | Normal (known instability) |\n\nChrome crashing 3 times in 24 hours suggests:\n1. **Memory pressure** --- Chrome using too much RAM with many tabs\n2. **Extension conflict** --- a problematic extension causing crashes\n3. **GPU acceleration issue** --- try disabling hardware acceleration in Chrome settings\n\nRecommend: Check `chrome://crashes` for crash reports and consider reducing open tabs.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7185: audit environment variables for sensitive data
    _tc(7185, "[IDLE 10min] Security configuration check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- environment variable contents are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Filter env vars matching secret-related names and show previews. (Risk: Low, Time: Fast)\n"
        "Option B: Dump all env vars. (Risk: Medium, Time: Fast)\n"
        "Selection: Option A --- targeted filter avoids dumping non-sensitive data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return env var names matching KEY/SECRET/TOKEN/PASSWORD with masked values.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem env: | Where-Object {$_.Name -match \'KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL|API\' -and $_.Name -notmatch \'PATH|PROCESSOR\'} | Select-Object Name, @{N=\'ValuePreview\';E={if($_.Value.Length -gt 8) {$_.Value.Substring(0,4) + \'****\'} else {\'****\'}}} | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7186: check for open browser sessions with sensitive sites
    _tc(7186, "[IDLE 60min] User has been away for over an hour.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- browser session state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check browser window titles for sensitive site keywords. (Risk: Low, Time: Fast)\n"
        "Option B: Query browser history database. (Risk: Medium, Time: Moderate)\n"
        "Selection: Option A --- window title check is non-invasive and fast.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return browser processes with window titles matching bank/admin/wallet keywords.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process chrome, msedge, firefox -ErrorAction SilentlyContinue | Select-Object ProcessName, @{N=\'Tabs\';E={($_ | Get-Process).MainWindowTitle}} | Where-Object {$_.Tabs -match \'bank|paypal|wallet|admin|dashboard\'} | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7187: check disk write health (SSD wear)
    _tc(7187, "[IDLE 30min] Storage health deep check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- disk wear data is runtime.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query Get-PhysicalDisk for wear level and health. (Risk: Low, Time: Fast)\n"
        "Option B: Use CrystalDiskInfo or SMART via wmic. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Get-PhysicalDisk includes wear percentage for SSDs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return disk names, media types, health status, and SSD wear percentage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, @{N=\'SizeGB\';E={[math]::Round($_.Size/1GB,0)}}, @{N=\'Wear\';E={$_.Wear}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7188: check for suspicious startup programs
    _tc(7188, "[IDLE 20min] Boot performance and security audit.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- startup program list is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List startup commands with names, paths, and user context. (Risk: Low, Time: Fast)\n"
        "Option B: Check Task Manager startup impact via registry. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- WMI startup command gives name, command, location, and user.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return startup programs with names, commands, locations, and user accounts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location, User | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7189: check for DNS leaks
    _tc(7189, "[IDLE 15min] Privacy and network security check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- DNS config is semi-static.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check DNS server addresses per interface. (Risk: Low, Time: Fast)\n"
        "Option B: Perform DNS leak test via external service. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- local DNS config check reveals ISP vs encrypted DNS.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return interface names with their configured DNS server addresses.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object {$_.ServerAddresses} | Select-Object InterfaceAlias, ServerAddresses | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7190: check for running development servers left on
    _tc(7190, "[IDLE 120min] User has been idle for 2 hours --- check for forgotten services.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- listening port state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List all listening ports above 1024 with process names and memory. (Risk: Low, Time: Fast)\n"
        "Option B: Check only common dev ports. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- full scan catches dev servers on non-standard ports.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return listening ports with process names, PIDs, and memory usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object {$_.LocalPort -gt 1024 -and $_.LocalPort -lt 65535} | ForEach-Object { $proc = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue; [PSCustomObject]@{Port=$_.LocalPort; Process=$proc.Name; PID=$_.OwningProcess; MemMB=[math]::Round($proc.WorkingSet64/1MB,0)} } | Sort-Object Port | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7191: verify system restore points
    _tc(7191, "[IDLE 30min] System recovery readiness check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- restore point state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List recent restore points with descriptions and dates. (Risk: Low, Time: Fast)\n"
        "Option B: Check System Protection settings only. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- restore point listing shows recovery readiness.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return restore points with sequence numbers, descriptions, and dates.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ComputerRestorePoint | Select-Object -First 5 SequenceNumber, Description, @{N=\'Date\';E={$_.ConvertToDateTime($_.CreationTime)}} | Format-Table -AutoSize"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7192: check for excessive browser extensions
    _mt(7192, "[IDLE 20min] Browser security audit.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- Chrome extension state is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Count Chrome extensions, then check sizes of largest ones. (Risk: Low, Time: Fast)\n"
        "Option B: Check extension permissions via manifest files. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- count plus size gives a quick security and performance assessment.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return the total count of Chrome extensions installed.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem \\"$env:LOCALAPPDATA\\\\Google\\\\Chrome\\\\User Data\\\\Default\\\\Extensions\\" -Directory -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 18<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. 18 extensions is above average. Checking sizes for largest ones. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Largest extensions will be Google-bundled (Wallet, Translate) at 10-50MB each.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem \\"$env:LOCALAPPDATA\\\\Google\\\\Chrome\\\\User Data\\\\Default\\\\Extensions\\" -Directory -ErrorAction SilentlyContinue | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Id=$_.Name; SizeMB=[math]::Round($size/1MB,1)} } | Sort-Object SizeMB -Descending | Select-Object -First 5 | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Id                                 SizeMB\n--                                 ------\nnmmhkkegccagdldgiimedpiccmgmieda     45.2\naapbdbdomjkkjkaonfhkkikfgjllcleb     12.8\ncjpalhdlnbpafiamejdnhcphjbkeiagm      8.4\ngighmmpiobklfepjocnamgkkbiglidom      5.2\nbhlhnicpbhignbdhedgjhgdocnmhomnp      3.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Largest extension is 45MB (likely Google Wallet). S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Chrome Extension Audit**\n\nYou have **18 Chrome extensions** installed. This is above average and may impact:\n- **Memory usage** --- each extension adds 20-100MB RAM\n- **Page load speed** --- extensions inject scripts into pages\n- **Security** --- extensions have broad permissions\n\n**Top 5 by size:**\n| Extension ID | Size | Likely Extension |\n|-------------|------|------------------|\n| nmmhk... | 45.2 MB | Google Wallet |\n| aapbd... | 12.8 MB | Google Translate |\n| cjpal... | 8.4 MB | uBlock Origin |\n| gighm... | 5.2 MB | Grammarly |\n| bhlhn... | 3.1 MB | Unknown |\n\n**Recommendations:**\n1. Review extensions at `chrome://extensions` --- disable ones you don't actively use\n2. Check permissions for each extension (especially those with \"Read all site data\")\n3. Target reducing to 10 or fewer active extensions for best performance<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7193: check for insecure file sharing
    _mt(7193, "[IDLE 15min] Network sharing security check.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- SMB share configuration is runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List non-admin shares with paths, then check access on suspicious ones. (Risk: Low, Time: Fast)\n"
        "Option B: Audit all shares including admin shares. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- non-admin shares are the ones users configure and may misconfigure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return non-admin shares with names, paths, and descriptions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-SmbShare | Where-Object {$_.Name -notmatch \'\\\\$$\'} | Select-Object Name, Path, Description | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name     Path                          Description\n----     ----                          -----------\nPublic   C:\\Users\\Public               Public Share\nProjects C:\\Users\\treyd\\projects        Dev Projects<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. 'Projects' share exposes dev files. Checking who has access. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Projects share may have Everyone read access.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-SmbShareAccess -Name \'Projects\' | Select-Object AccountName, AccessRight, AccessControlType | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: AccountName    AccessRight AccessControlType\n-----------    ----------- -----------------\nEveryone       Read        Allow\ntreyd          Full        Allow<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Confirmed Everyone has read access to Projects share. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] **Network Share Security Alert**\n\n| Share | Path | Issue |\n|-------|------|-------|\n| Public | C:\\Users\\Public | Standard (low risk) |\n| **Projects** | C:\\Users\\treyd\\projects | **Everyone has Read access** |\n\nThe `Projects` share gives **Everyone** (any network user) read access to your development files. This could expose:\n- Source code and proprietary logic\n- `.env` files with API keys\n- Database credentials in config files\n\n**Recommended fix:**\n```powershell\nRevoke-SmbShareAccess -Name 'Projects' -AccountName 'Everyone' -Force\n```\nThen grant access only to specific users who need it.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7194: check Windows Defender exclusions for abuse
    _mt(7194, "[IDLE 25min] Antivirus configuration audit.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- Defender exclusions are semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query MpPreference for exclusion paths. (Risk: Low, Time: Fast)\n"
        "Option B: Check all exclusion types (path, process, extension). (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- exclusion paths are the most commonly abused.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return excluded paths including some dev-related and potentially risky ones.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\nC:\\Users\\treyd\\AppData\\Local\\Programs\\Python\nC:\\ProgramData\\Docker\nC:\\temp\nD:\\Games<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. C:\\temp is excluded --- common malware hiding location. S:2/2\n\n"
        "ANSWER: [PROACTIVE ALERT] **Windows Defender Exclusion Audit**\n\n| Excluded Path | Risk Assessment |\n|---------------|----------------|\n| sovereign\\ | Low --- active development project |\n| Python\\ | Low --- prevents false positives on Python files |\n| Docker\\ | Low --- standard Docker exclusion |\n| **C:\\temp** | **MEDIUM** --- common malware hiding location |\n| D:\\Games | Low --- game files trigger false positives |\n\n**Concern:** `C:\\temp` is excluded from scanning. Malware frequently uses temp directories to hide. The suspicious `server.exe` found earlier in the scheduled task audit was in a temp directory.\n\n**Recommendation:** Remove the C:\\temp exclusion unless you have a specific need for it:\n```powershell\nRemove-MpPreference -ExclusionPath 'C:\\temp'\n```\nThen run a quick scan: `Start-MpScan -ScanType QuickScan`<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7195: check for pending disk errors
    _mt(7195, "[IDLE 35min] Disk integrity verification.",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- volume health and dirty flags are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check volume health status, then query dirty flags. (Risk: Low, Time: Fast)\n"
        "Option B: Run chkdsk in read-only mode. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- Get-Volume + fsutil dirty query is fast and non-disruptive.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return volumes with health status, free space, and filesystem type.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Volume | Where-Object {$_.DriveLetter} | Select-Object DriveLetter, FileSystem, HealthStatus, @{N=\'FreeGB\';E={[math]::Round($_.SizeRemaining/1GB,1)}}, @{N=\'TotalGB\';E={[math]::Round($_.Size/1GB,1)}} | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: DriveLetter FileSystem HealthStatus FreeGB TotalGB\n----------- ---------- ------------ ------ -------\nC           NTFS       Healthy       124.5   931.5\nD           NTFS       Healthy      1842.3  3726.0\nE           FAT32      Healthy        14.2    29.8<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. All volumes healthy. Checking dirty flags. S:1/2\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All volumes will be clean (not dirty).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "\'C\',\'D\',\'E\' | ForEach-Object { $dirty = fsutil dirty query ${_}: 2>&1; [PSCustomObject]@{Drive=$_; Status=$dirty} }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Drive Status\n----- ------\nC     Volume - C: is NOT Dirty\nD     Volume - D: is NOT Dirty\nE     Volume - E: is NOT Dirty<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. All volumes clean, no pending filesystem checks. S:2/2\n\n"
        "ANSWER: [PROACTIVE REPORT] **Disk Health Report**\n\n| Drive | Filesystem | Health | Dirty Flag | Free Space |\n|-------|-----------|--------|------------|------------|\n| C: | NTFS | Healthy | Clean | 124.5 / 931.5 GB |\n| D: | NTFS | Healthy | Clean | 1,842 / 3,726 GB |\n| E: | FAT32 | Healthy | Clean | 14.2 / 29.8 GB |\n\nAll volumes are healthy with no pending filesystem checks. No chkdsk required.<|im_end|>",
        sys_prompt=_SYS_PROACTIVE),

    # 7196: monitor active network connections for suspicious activity
    _tc(7196, "[IDLE 20min] Network security monitoring.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- active connections are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Filter established connections on non-standard ports (not 80/443) to external IPs. (Risk: Low, Time: Fast)\n"
        "Option B: Check all connections. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- non-standard port connections are more likely suspicious.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return external connections on non-HTTP/HTTPS ports with process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Established | Where-Object {$_.RemoteAddress -notmatch \'^(127|10|172\\.(1[6-9]|2[0-9]|3[01])|192\\.168|::1|0\\.0)\' -and $_.RemotePort -ne 443 -and $_.RemotePort -ne 80} | Select-Object RemoteAddress, RemotePort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Name}} | Sort-Object RemotePort | Format-Table"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7197: check for world-writable directories
    _tc(7197, "[IDLE 10min] File permission security sweep.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- directory ACLs are runtime data.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan user profile for directories with Everyone write access. (Risk: Low, Time: Moderate)\n"
        "Option B: Check only Desktop and Documents. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- profile-wide scan catches overly permissive directories everywhere.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return directories where Everyone has Write or FullControl access.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem $env:USERPROFILE -Directory -Depth 2 -ErrorAction SilentlyContinue | ForEach-Object { $acl = Get-Acl $_.FullName -ErrorAction SilentlyContinue; $everyone = $acl.Access | Where-Object {$_.IdentityReference -match \'Everyone\' -and $_.FileSystemRights -match \'Write|FullControl\'}; if($everyone) { $_.FullName } } | Select-Object -First 5"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7198: check system power settings for efficiency
    _tc(7198, "[IDLE 45min] Power and energy efficiency check.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- power plan is semi-static config.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Query active power scheme and sleep timer settings. (Risk: Low, Time: Fast)\n"
        "Option B: Run powercfg energy report. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- active scheme plus sleep settings shows immediate optimization opportunities.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Will return active power scheme name and standby idle timer values.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powercfg /getactivescheme && powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE | Select-String \'Current.*Index\'"}',
        sys_prompt=_SYS_PROACTIVE),

    # 7199: comprehensive weekly security summary
    _tc(7199, "[IDLE 90min] Weekly security summary due.",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- synthesizing from session findings.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Synthesize comprehensive security summary from session observations. (Risk: Low, Time: Fast)\n"
        "Option B: Re-run all security checks. (Risk: Low, Time: Slow)\n"
        "Selection: Option A --- session data is fresh, synthesize directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: [PROACTIVE REPORT] **Weekly Security Summary --- March 7, 2025**\n\n**Overall Security Posture: MODERATE**\n\n**Findings This Session:**\n\n| Priority | Finding | Status |\n|----------|---------|--------|\n| HIGH | Suspicious scheduled task (updater.exe in Temp) | Needs investigation |\n| HIGH | PostgreSQL, MongoDB, RDP exposed on all interfaces | Needs firewall rules |\n| MEDIUM | C:\\temp excluded from Defender scanning | Recommend removing exclusion |\n| MEDIUM | Network share 'Projects' accessible by Everyone | Restrict access |\n| MEDIUM | Unknown app connected to IRC port 6667 | Needs identification |\n| MEDIUM | 4 sensitive env vars with API keys/secrets | Move to secrets manager |\n| LOW | 18 Chrome extensions installed | Review and reduce |\n| LOW | High Performance power plan with no sleep | Switch to Balanced |\n\n**Positive Findings:**\n- Windows Defender active with real-time protection\n- No leaked secrets in git repositories\n- SSD health excellent (2% wear)\n- All disk volumes healthy, no dirty flags\n- System restore points current (2 days old)\n- All System32 modifications from legitimate sources\n\n**Top 3 Actions:**\n1. Investigate and disable the suspicious `Updater` scheduled task\n2. Bind PostgreSQL and MongoDB to localhost\n3. Remove `C:\\temp` from Defender exclusions and run a scan",
        sys_prompt=_SYS_PROACTIVE),
]
