"""Round 5 — Proactive Background SFT Examples (Batch 07).

Nums 7120-7139 (20 examples).
Focus: performance optimization, security monitoring, cleanup automation, health checks.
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

    # 7120: check for Windows Defender real-time protection status
    _tc(7120, "User idle for 8 minutes. Last activity: browsing web.",
        "THOUGHT: G:verify Defender real-time protection | security audit | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AntivirusEnabled, AntispywareEnabled, NISEnabled, IoavProtectionEnabled | Format-List"}'),

    # 7121: monitor disk I/O for potential bottlenecks
    _mt(7121, "User idle for 12 minutes. Last activity: compiling project.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check disk I/O after compilation | H:compiling is I/O heavy | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Counter \'\\\\PhysicalDisk(*)\\\\Avg. Disk Queue Length\', \'\\\\PhysicalDisk(*)\\\\% Disk Time\', \'\\\\PhysicalDisk(*)\\\\Disk Bytes/sec\' -SampleInterval 2 -MaxSamples 3 | ForEach-Object { $_.CounterSamples } | Where-Object { $_.InstanceName -ne \'_total\' } | Select-Object InstanceName, @{N=\'Counter\';E={$_.Path.Split(\'\\\\\')[-1]}}, @{N=\'Value\';E={[math]::Round($_.CookedValue, 2)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: InstanceName  Counter              Value\n-----------  -------              -----\n0 c:         Avg. Disk Queue Length  0.12\n0 c:         % Disk Time            8.3\n0 c:         Disk Bytes/sec         2450000\n1 d:         Avg. Disk Queue Length  0.01\n1 d:         % Disk Time            0.4\n1 d:         Disk Bytes/sec         150000<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:C: drive 8.3% busy, queue 0.12 — normal | D: drive idle | no bottleneck\n"
        "ANSWER: **Disk I/O Status** (post-compilation check):\n\n| Drive | Disk Time | Queue Length | Throughput | Status |\n|---|---|---|---|---|\n| C: | 8.3% | 0.12 | 2.5 MB/s | Normal |\n| D: | 0.4% | 0.01 | 150 KB/s | Idle |\n\nNo disk bottleneck detected. Compilation I/O has settled. Queue lengths are well below the concern threshold (>2.0).<|im_end|>"),

    # 7122: scan for open ports that shouldn't be exposed
    _mt(7122, "User idle for 20 minutes. Last activity: stopped working.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:scan for unexpected open ports | security audit while idle | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Select-Object LocalAddress, LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Where-Object { $_.LocalAddress -eq \'0.0.0.0\' -or $_.LocalAddress -eq \'::\' } | Sort-Object LocalPort | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: LocalAddress  LocalPort  Process\n------------  ---------  -------\n0.0.0.0       135        svchost\n0.0.0.0       445        System\n0.0.0.0       3389       svchost\n0.0.0.0       5357       svchost\n0.0.0.0       8000       python\n0.0.0.0       49664      svchost<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 3389 (RDP) open on 0.0.0.0 | H:RDP exposed to all interfaces — security risk on home network | N:check if firewall restricts it\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule -DisplayName \'*Remote Desktop*\' | Where-Object { $_.Enabled -eq \'True\' } | Select-Object DisplayName, Direction, Action, Profile | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: DisplayName                           Direction  Action  Profile\n-----------                           ---------  ------  -------\nRemote Desktop - User Mode (TCP-In)   Inbound    Allow   Domain, Private, Public<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:RDP allowed on ALL profiles including Public | security concern\n"
        "ANSWER: **Port Security Scan Results:**\n\n| Port | Process | Risk |\n|---|---|---|\n| 135 | svchost (RPC) | Standard Windows |\n| 445 | System (SMB) | Normal, ensure firewall blocks external |\n| **3389** | **RDP** | **WARNING — open on Public profile** |\n| 5357 | svchost (WSDAPI) | Standard discovery |\n| 8000 | python (Titan) | Expected — our server |\n\n**Action needed**: RDP (port 3389) is allowed on the **Public** network profile, which means it's accessible when connected to public WiFi. Recommend restricting to Domain and Private profiles only. Want me to apply this fix?<|im_end|>"),

    # 7123: check for duplicate large files
    _tc(7123, "User idle for 15 minutes. Last activity: downloading files.",
        "THOUGHT: G:find duplicate large files after downloads | cleanup opportunity | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Downloads -File -Recurse | Where-Object { $_.Length -gt 10MB } | Group-Object Length | Where-Object { $_.Count -gt 1 } | ForEach-Object { $_.Group | Select-Object Name, @{N=\'SizeMB\';E={[math]::Round($_.Length/1MB,1)}}, LastWriteTime } | Format-Table -AutoSize"}'),

    # 7124: verify Windows Update service health
    _mt(7124, "User idle for 25 minutes. System uptime: 7 days.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:7 days uptime, check Windows Update status | H:may have pending updates | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$session = New-Object -ComObject Microsoft.Update.Session; $searcher = $session.CreateUpdateSearcher(); $results = $searcher.Search(\'IsInstalled=0\'); echo \\"Pending updates: $($results.Updates.Count)\\"; $results.Updates | Select-Object -First 5 Title, @{N=\'SizeMB\';E={[math]::Round($_.MaxDownloadSize/1MB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Pending updates: 3\nTitle                                              SizeMB\n-----                                              ------\n2026-03 Cumulative Update for Windows 11 (KB590123)  450.2\nMalicious Software Removal Tool - March 2026          67.8\nIntel - System - 3/1/2026                             12.4<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 pending updates including cumulative | H:should install soon for security\n"
        "ANSWER: **Windows Update Status** (7 days uptime):\n\n| Update | Size | Priority |\n|---|---|---|\n| 2026-03 Cumulative Update (KB590123) | 450 MB | High — security patches |\n| Malicious Software Removal Tool | 68 MB | Medium |\n| Intel System Driver | 12 MB | Low |\n\n**3 pending updates** totaling ~530 MB. The cumulative update includes security patches and should be installed soon. A reboot will be required. Want me to schedule installation for a convenient time?<|im_end|>"),

    # 7125: check for memory leaks in running processes
    _tc(7125, "User idle for 30 minutes. System has been running all day.",
        "THOUGHT: G:check for memory leaks | H:long session, processes may be leaking | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object { $_.WorkingSet64 -gt 500MB } | Select-Object ProcessName, Id, @{N=\'WorkingSetMB\';E={[math]::Round($_.WorkingSet64/1MB)}}, @{N=\'PrivateMB\';E={[math]::Round($_.PrivateMemorySize64/1MB)}}, @{N=\'HandleCount\';E={$_.HandleCount}}, @{N=\'ThreadCount\';E={$_.Threads.Count}} | Sort-Object WorkingSetMB -Descending | Format-Table -AutoSize"}'),

    # 7126: audit startup programs for performance
    _mt(7126, "User idle for 10 minutes. Boot time was slow today.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:audit startup programs | H:user noticed slow boot | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Format-Table -AutoSize; echo \'=== Last Boot Time ==\'; (Get-CimInstance Win32_OperatingSystem).LastBootUpTime; echo \'=== Boot Duration ==\'; $bcd = Get-WinEvent -FilterHashtable @{LogName=\'Diagnostics-Performance\';Id=100} -MaxEvents 1 -ErrorAction SilentlyContinue; if ($bcd) { echo \\"$([math]::Round($bcd.Properties[1].Value / 1000, 1)) seconds\\" }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name                    Command                                  Location\n----                    -------                                  --------\nDiscord                 C:\\Users\\treyd\\AppData\\Local\\Discord\\Up... HKU\nSpotify                 C:\\Users\\treyd\\AppData\\Roaming\\Spotify...  HKU\nSteam                   C:\\Program Files (x86)\\Steam\\steam.exe     HKU\nOneDrive                C:\\Program Files\\Microsoft OneDrive\\On...  HKU\nAdobe Creative Cloud    C:\\Program Files\\Adobe\\Adobe Creative...   HKU\nCorsairService          C:\\Program Files\\Corsair\\CORSAIR iCUE...   HKU\nRazerSynapse            C:\\Program Files (x86)\\Razer\\Synapse3...   HKU\n\n=== Last Boot Time ==\n3/6/2026 7:45:12 AM\n=== Boot Duration ==\n48.3 seconds<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:7 startup programs, 48.3s boot | H:Discord, Spotify, Steam can be deferred\n"
        "ANSWER: **Boot Performance Audit:**\n\n- **Boot time**: 48.3 seconds (target: <30s for SSD)\n- **Startup programs**: 7 found\n\n| Program | Impact | Recommendation |\n|---|---|---|\n| Discord | Medium | Delay — not needed at boot |\n| Spotify | Medium | Delay — start when needed |\n| Steam | High | Delay — large footprint |\n| OneDrive | Keep | Needed for file sync |\n| Adobe CC | Medium | Delay — start when needed |\n| Corsair iCUE | Low | Keep if using RGB |\n| Razer Synapse | Low | Keep for peripherals |\n\nDisabling Discord, Spotify, Steam, and Adobe CC from startup could reduce boot time by ~15-20 seconds. Want me to disable any of these?<|im_end|>"),

    # 7127: check SSL certificate expiry for local services
    _tc(7127, "User idle for 18 minutes. Local development services running.",
        "THOUGHT: G:check SSL certs on local services | dev environment health | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Cert:\\\\LocalMachine\\\\My | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) } | Select-Object Subject, @{N=\'Expires\';E={$_.NotAfter.ToString(\'yyyy-MM-dd\')}}, @{N=\'DaysLeft\';E={($_.NotAfter - (Get-Date)).Days}}, Thumbprint | Format-Table -AutoSize"}'),

    # 7128: scan for world-writable directories in project
    _tc(7128, "User idle for 14 minutes. Last activity: editing project files.",
        "THOUGHT: G:check file permissions on project | security posture | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Directory -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $acl = Get-Acl $_.FullName -ErrorAction SilentlyContinue; $everyone = $acl.Access | Where-Object { $_.IdentityReference -eq \'Everyone\' -and $_.FileSystemRights -match \'Write\' }; if ($everyone) { $_.FullName } } | Select-Object -First 10"}'),

    # 7129: check for Python package security advisories
    _mt(7129, "User idle for 22 minutes. Python development environment active.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check pip packages for known vulnerabilities | security audit | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip audit --format json 2>$null | python -c \\"import sys,json; d=json.load(sys.stdin); vulns=d.get(\'vulnerabilities\',[]); print(f\'Found {len(vulns)} vulnerabilities\'); [print(f\'  {v[\\\"name\\\"]} {v[\\\"installed_version\\\"]}: {v[\\\"advisory\\\"][:80]}\') for v in vulns[:10]]\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found 2 vulnerabilities\n  requests 2.28.0: CVE-2023-32681 - Unintended leak of Proxy-Authorization header\n  cryptography 41.0.0: CVE-2024-26130 - NULL pointer dereference in PKCS12 parsing<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:2 vulnerabilities found | H:requests and cryptography have known CVEs | recommend upgrade\n"
        "ANSWER: **Python Package Security Audit:**\n\n| Package | Version | CVE | Severity |\n|---|---|---|---|\n| requests | 2.28.0 | CVE-2023-32681 | Medium — proxy auth header leak |\n| cryptography | 41.0.0 | CVE-2024-26130 | High — NULL pointer dereference |\n\n**Recommended**: Upgrade both packages:\n```\npip install --upgrade requests cryptography\n```\n\nThe cryptography vulnerability is particularly important as it could cause crashes during PKCS12 certificate parsing. Want me to upgrade these now?<|im_end|>"),

    # 7130: monitor network bandwidth usage
    _tc(7130, "User idle for 5 minutes. Multiple applications running.",
        "THOUGHT: G:check current network bandwidth usage | performance monitoring | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapterStatistics | Select-Object Name, @{N=\'ReceivedMB\';E={[math]::Round($_.ReceivedBytes/1MB,1)}}, @{N=\'SentMB\';E={[math]::Round($_.SentBytes/1MB,1)}}, ReceivedUnicastPackets, SentUnicastPackets | Format-Table -AutoSize"}'),

    # 7131: check for stale Docker images
    _mt(7131, "User idle for 16 minutes. Docker Desktop running.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:audit Docker images for cleanup | disk space optimization | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker images --format \'{{.Repository}}\\t{{.Tag}}\\t{{.Size}}\\t{{.CreatedSince}}\' | Sort-Object; echo \'=== Dangling ==\'; docker images -f dangling=true --format \'{{.ID}}\\t{{.Size}}\'; echo \'=== System ==\'; docker system df"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: postgres\t16\t420MB\t3 weeks ago\npostgres\t15\t415MB\t2 months ago\nredis\t7-alpine\t30MB\t1 month ago\npython\t3.11-slim\t130MB\t5 weeks ago\npython\t3.10-slim\t125MB\t3 months ago\nnginx\tlatest\t188MB\t2 months ago\n=== Dangling ==\nsha256:abc123\t450MB\nsha256:def456\t320MB\n=== System ==\nImages: 8, Size: 2.08GB\nContainers: 3, Size: 15MB\nVolumes: 4, Size: 890MB\nBuild Cache: 1.2GB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:2 dangling images (770MB), old python 3.10 and postgres 15 | potential 1.3GB cleanup\n"
        "ANSWER: **Docker Storage Audit:**\n\n| Category | Size |\n|---|---|\n| Images | 2.08 GB (8 images) |\n| Containers | 15 MB |\n| Volumes | 890 MB |\n| Build Cache | 1.2 GB |\n| **Total** | **~4.2 GB** |\n\n**Cleanup opportunities:**\n- 2 dangling images: 770 MB (`docker image prune`)\n- Old postgres:15: 415 MB (have postgres:16)\n- Old python:3.10-slim: 125 MB (have 3.11)\n- Build cache: 1.2 GB (`docker builder prune`)\n\n**Potential savings: ~2.5 GB**. Want me to clean up?<|im_end|>"),

    # 7132: check for uncommitted git changes across projects
    _tc(7132, "User idle for 20 minutes. Last activity: coding session.",
        "THOUGHT: G:check for uncommitted work across projects | prevent data loss | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $gitDir = Join-Path $_.FullName \'.git\'; if (Test-Path $gitDir) { $status = git -C $_.FullName status --porcelain 2>$null; if ($status) { echo \\"$($_.Name): $($status.Count) uncommitted changes\\" } else { echo \\"$($_.Name): clean\\" } } }"}'),

    # 7133: monitor GPU temperature and utilization
    _mt(7133, "User idle for 8 minutes. GPU model loaded.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check GPU health while model loaded | H:7900 XT running inference | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "& \'C:\\\\Program Files\\\\AMD\\\\ROCm\\\\7.1\\\\bin\\\\rocm-smi\' --showtemp --showuse --showmemuse --showpower 2>$null; if (-not $?) { echo \'ROCm SMI not available, trying WMI\'; Get-CimInstance Win32_VideoController | Select-Object Name, @{N=\'VRAM_MB\';E={[math]::Round($_.AdapterRAM/1MB)}} }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: GPU[0]: Temperature: 62°C\nGPU[0]: GPU use(%): 15\nGPU[0]: GPU memory use(%): 72\nGPU[0]: VRAM Total: 20480 MB\nGPU[0]: VRAM Used: 14745 MB\nGPU[0]: Power: 85W<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:GPU 62°C, 15% util, 72% VRAM (14.7/20GB) | H:model loaded, low activity, healthy temps\n"
        "ANSWER: **GPU Health Check** (RX 7900 XT):\n\n| Metric | Value | Status |\n|---|---|---|\n| Temperature | 62°C | Good (throttle at 110°C) |\n| Utilization | 15% | Idle — model loaded but not inferring |\n| VRAM | 14.7 / 20 GB (72%) | Normal for loaded model |\n| Power Draw | 85W | Low (TDP: 315W) |\n\nGPU is healthy. Model is loaded and ready, consuming expected VRAM. Temperature well within limits.<|im_end|>"),

    # 7134: check Windows Firewall for overly permissive rules
    _tc(7134, "User idle for 25 minutes. Security audit cycle.",
        "THOUGHT: G:audit firewall rules for overly permissive entries | security hardening | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetFirewallRule -Direction Inbound -Action Allow -Enabled True | Where-Object { $p = Get-NetFirewallPortFilter -AssociatedNetFirewallRule $_; $p.LocalPort -eq \'Any\' -and $p.Protocol -ne \'Any\' } | Select-Object -First 10 DisplayName, @{N=\'Profile\';E={$_.Profile.ToString()}}, @{N=\'Program\';E={(Get-NetFirewallApplicationFilter -AssociatedNetFirewallRule $_).Program}} | Format-Table -AutoSize"}'),

    # 7135: check for orphaned temporary files
    _mt(7135, "User idle for 30 minutes. Disk space monitoring triggered.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:clean orphaned temp files | disk maintenance while idle | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$tempDirs = @($env:TEMP, \'C:\\\\Windows\\\\Temp\'); $totalSize = 0; $totalFiles = 0; foreach ($dir in $tempDirs) { $items = Get-ChildItem $dir -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) }; $size = ($items | Measure-Object Length -Sum).Sum; $count = ($items | Measure-Object).Count; $totalSize += $size; $totalFiles += $count; echo \\"$dir`: $count files, $([math]::Round($size/1MB,1)) MB (older than 7 days)\\" }; echo \\"Total: $totalFiles files, $([math]::Round($totalSize/1MB,1)) MB reclaimable\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: C:\\Users\\treyd\\AppData\\Local\\Temp: 342 files, 1450.3 MB (older than 7 days)\nC:\\Windows\\Temp: 28 files, 85.7 MB (older than 7 days)\nTotal: 370 files, 1536.0 MB reclaimable<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:1.5 GB of stale temp files | H:safe to clean files older than 7 days\n"
        "ANSWER: **Temp File Cleanup Opportunity:**\n\n| Location | Files | Size |\n|---|---|---|\n| User Temp | 342 | 1,450 MB |\n| Windows Temp | 28 | 86 MB |\n| **Total** | **370** | **1,536 MB** |\n\nAll files are over 7 days old and safe to remove. This would reclaim **1.5 GB** of disk space. Want me to clean them up?<|im_end|>"),

    # 7136: check for failed login attempts
    _tc(7136, "User idle for 15 minutes. Evening security check.",
        "THOUGHT: G:check for failed login attempts | brute force detection | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-WinEvent -FilterHashtable @{LogName=\'Security\';Id=4625} -MaxEvents 20 -ErrorAction SilentlyContinue | Select-Object TimeCreated, @{N=\'Account\';E={$_.Properties[5].Value}}, @{N=\'Source\';E={$_.Properties[19].Value}}, @{N=\'Reason\';E={$_.Properties[8].Value}} | Format-Table -AutoSize"}'),

    # 7137: verify backup schedule integrity
    _tc(7137, "User idle for 35 minutes. Weekly maintenance window.",
        "THOUGHT: G:verify backup task health | data protection check | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ScheduledTask | Where-Object { $_.TaskName -like \'*backup*\' -or $_.TaskName -like \'*Backup*\' } | Select-Object TaskName, State, @{N=\'LastRun\';E={$_.LastRunTime}}, @{N=\'LastResult\';E={$_.LastTaskResult}}, @{N=\'NextRun\';E={$_.NextRunTime}} | Format-Table -AutoSize"}'),

    # 7138: check Windows service recovery settings
    _mt(7138, "User idle for 20 minutes. System stability audit.",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check critical service recovery settings | ensure auto-restart on failure | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$critical = @(\'wuauserv\',\'WinDefend\',\'mpssvc\',\'Dnscache\',\'EventLog\'); foreach ($svc in $critical) { $info = sc.exe qfailure $svc 2>$null; $resetPeriod = ($info | Select-String \'RESET_PERIOD\').ToString().Trim(); $action = ($info | Select-String \'RESTART\').ToString().Trim() 2>$null; $name = (Get-Service $svc).DisplayName; echo \\"$name`: $resetPeriod | $action\\" }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Windows Update: RESET_PERIOD (in seconds) : 86400 | RESTART -- Delay = 60000 milliseconds\nWindows Defender Antivirus Service: RESET_PERIOD (in seconds) : 0 | \nWindows Defender Firewall: RESET_PERIOD (in seconds) : 86400 | RESTART -- Delay = 120000 milliseconds\nDNS Client: RESET_PERIOD (in seconds) : 86400 | RESTART -- Delay = 30000 milliseconds\nWindows Event Log: RESET_PERIOD (in seconds) : 86400 | RESTART -- Delay = 60000 milliseconds<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Defender has no restart-on-failure configured | H:reset period 0 means no recovery action\n"
        "ANSWER: **Critical Service Recovery Audit:**\n\n| Service | Auto-Restart | Delay | Status |\n|---|---|---|---|\n| Windows Update | Yes | 60s | OK |\n| **Defender AV** | **No** | — | **Warning** |\n| Defender Firewall | Yes | 120s | OK |\n| DNS Client | Yes | 30s | OK |\n| Event Log | Yes | 60s | OK |\n\n**Issue found**: Windows Defender Antivirus has **no automatic recovery** configured. If the service crashes, it won't restart automatically, leaving the system unprotected. Recommend configuring restart-on-failure. Want me to set it up?<|im_end|>"),

    # 7139: check for high memory page file usage
    _tc(7139, "User idle for 12 minutes. System running with many applications.",
        "THOUGHT: G:check page file usage | memory pressure indicator | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_PageFileUsage | Select-Object Name, @{N=\'CurrentUseMB\';E={$_.CurrentUsage}}, @{N=\'AllocatedMB\';E={$_.AllocatedBaseSize}}, @{N=\'PeakUseMB\';E={$_.PeakUsage}}; echo \'=== Commit Charge ==\'; $os = Get-CimInstance Win32_OperatingSystem; echo \\"Committed: $([math]::Round(($os.TotalVirtualMemorySize - $os.FreeVirtualMemory)/1MB,1)) GB\\"; echo \\"Limit: $([math]::Round($os.TotalVirtualMemorySize/1MB,1)) GB\\"; echo \\"Available Physical: $([math]::Round($os.FreePhysicalMemory/1MB,1)) GB\\""}'),
]
