"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 40).

Nums 3780-3799 (20 examples).
Focus: system administration, Windows-specific tasks, PowerShell workflows.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3780: check Windows activation
    _tc(3780, "Is my Windows activated?",
        "THOUGHT: G:check Windows activation | H:none | N:license status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance SoftwareLicensingProduct | Where-Object PartialProductKey).LicenseStatus\"}\n"
        "OBSERVATION: 1\n"
        "ANSWER: Yes, Windows is **activated** (license status: 1 = Licensed)."),

    # 3781: check Windows version
    _tc(3781, "What version of Windows am I running?",
        "THOUGHT: G:Windows version info | H:none | N:OS version | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"[System.Environment]::OSVersion.VersionString; (Get-ItemProperty 'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion').DisplayVersion\"}\n"
        "OBSERVATION: Microsoft Windows NT 10.0.26200.0\n24H2\n"
        "ANSWER: **Windows 11 24H2** (build 26200)."),

    # 3782: check startup programs
    _tc(3782, "What programs start when I boot up?",
        "THOUGHT: G:list startup programs | H:none | N:startup items | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location | Format-Table -AutoSize\"}\n"
        "OBSERVATION: Name               Command                                    Location\n----               -------                                    --------\nDiscord            C:\\Users\\treyd\\AppData\\Local\\Discord\\...    HKU\nSteam              C:\\Program Files (x86)\\Steam\\steam.exe      HKU\nOneDrive           C:\\Program Files\\Microsoft OneDrive\\...     HKU\nSecurityHealth     C:\\Windows\\System32\\SecurityHealthSystray   HKLM\nRealtek Audio      C:\\Program Files\\Realtek\\Audio\\...          HKLM\n"
        "ANSWER: Startup programs:\n\n| Program | Location |\n|---------|----------|\n| Discord | User startup |\n| Steam | User startup |\n| OneDrive | User startup |\n| Windows Security | System |\n| Realtek Audio | System |\n\nDisable any via Task Manager → Startup tab."),

    # 3783: manage Windows services
    _tc(3783, "Show me all running services",
        "THOUGHT: G:list running services | H:none | N:service list | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service | Where-Object Status -eq Running | Select-Object -First 10 Name, DisplayName | Format-Table\"}\n"
        "OBSERVATION: Name          DisplayName\n----          -----------\nAudioEndpoint Windows Audio Endpoint Builder\nAudiosrv      Windows Audio\nBFE           Base Filtering Engine\nBrokerInfra   Background Tasks Infrastructure Service\nCoreMessaging CoreMessaging\nCryptSvc      Cryptographic Services\nDcomLaunch    DCOM Server Process Launcher\nDHCP          DHCP Client\nDnscache      DNS Client\nEventLog      Windows Event Log\n"
        "ANSWER: First 10 running services:\n\n| Service | Description |\n|---------|-------------|\n| AudioEndpoint | Audio Endpoint Builder |\n| Audiosrv | Windows Audio |\n| BFE | Base Filtering Engine |\n| CryptSvc | Cryptographic Services |\n| DHCP | DHCP Client |\n| Dnscache | DNS Client |\n| EventLog | Event Log |\n\nAll core Windows services — nothing unusual."),

    # 3784: check event logs for errors
    _tc(3784, "Show me recent system errors from the event log",
        "THOUGHT: G:recent system errors | H:none | N:event log | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-EventLog -LogName System -EntryType Error -Newest 5 | Select-Object TimeGenerated, Source, Message | Format-List\"}\n"
        "OBSERVATION: TimeGenerated : 3/7/2025 2:30:00 PM\nSource        : Service Control Manager\nMessage       : The Docker Desktop Service service terminated unexpectedly.\n\nTimeGenerated : 3/6/2025 11:45:00 AM\nSource        : DCOM\nMessage       : The server {AB8902B4-...} did not register with DCOM within the required timeout.\n"
        "ANSWER: Recent system errors:\n\n| Time | Source | Error |\n|------|--------|-------|\n| Mar 7, 2:30 PM | Service Control Manager | Docker Desktop Service terminated unexpectedly |\n| Mar 6, 11:45 AM | DCOM | Server registration timeout |\n\nThe Docker crash is the main concern — Docker Desktop may need a restart."),

    # 3785: check disk health
    _tc(3785, "Check if my SSD is healthy",
        "THOUGHT: G:SSD health check | H:none | N:disk health | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, @{N='SizeGB';E={[math]::Round($_.Size/1GB)}} | Format-Table\"}\n"
        "OBSERVATION: FriendlyName         MediaType HealthStatus OperationalStatus SizeGB\n-----------          --------- ------------ ----------------- ------\nSamsung SSD 990 PRO  SSD       Healthy      OK                  1863\n"
        "ANSWER: Your Samsung 990 PRO (1.8 TB) is **Healthy** — operating normally."),

    # 3786: manage environment variables
    _tc(3786, "Add ROCm to my PATH environment variable",
        "THOUGHT: G:add ROCm to PATH | H:none | N:env variable update | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$rocm = 'C:\\\\Program Files\\\\AMD\\\\ROCm\\\\7.1\\\\bin'; $current = [Environment]::GetEnvironmentVariable('PATH', 'User'); if ($current -notlike \\\"*$rocm*\\\") { [Environment]::SetEnvironmentVariable('PATH', \\\"$current;$rocm\\\", 'User'); 'Added ROCm to PATH' } else { 'ROCm already in PATH' }\"}\n"
        "OBSERVATION: ROCm already in PATH\n"
        "ANSWER: ROCm (`C:\\Program Files\\AMD\\ROCm\\7.1\\bin`) is **already in your PATH**."),

    # 3787: system restore point
    _tc(3787, "Create a system restore point before I install new drivers",
        "THOUGHT: G:create restore point | H:none | N:system protection | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Checkpoint-Computer -Description 'Pre-driver-update' -RestorePointType MODIFY_SETTINGS\"}\n"
        "OBSERVATION: WARNING: A new system restore point cannot be created because one has already been created within the past 1440 minutes.\n"
        "ANSWER: A restore point was already created in the last 24 hours, so Windows won't create another one. You're protected — the existing restore point will work if you need to roll back."),

    # 3788: check Windows Update status
    _tc(3788, "Are there any Windows updates available?",
        "THOUGHT: G:check Windows updates | H:none | N:update status | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$session = New-Object -ComObject Microsoft.Update.Session; $searcher = $session.CreateUpdateSearcher(); $result = $searcher.Search('IsInstalled=0'); $result.Updates | Select-Object -First 5 Title | Format-Table\"}\n"
        "OBSERVATION: Title\n-----\n2025-03 Cumulative Update for Windows 11 Version 24H2 (KB5035942)\n.NET 8.0.3 Security Update (KB5035953)\n"
        "ANSWER: **2 updates available:**\n\n1. Windows 11 24H2 cumulative update (KB5035942)\n2. .NET 8.0.3 security update (KB5035953)\n\nInstall via Settings → Windows Update, or I can trigger it."),

    # 3789: check scheduled tasks
    _tc(3789, "Show me the scheduled tasks I've created",
        "THOUGHT: G:list custom scheduled tasks | H:none | N:task scheduler | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ScheduledTask | Where-Object { $_.TaskPath -eq '\\\\' -and $_.Author -like '*treyd*' } | Select-Object TaskName, State, @{N='NextRun';E={($_ | Get-ScheduledTaskInfo).NextRunTime}} | Format-Table\"}\n"
        "OBSERVATION: TaskName                    State NextRun\n--------                    ----- -------\nTitanReminder_ServerLogs    Ready 3/7/2025 5:00:00 PM\nWeeklyBackup                Ready 3/9/2025 2:00:00 AM\n"
        "ANSWER: Your scheduled tasks:\n\n| Task | State | Next Run |\n|------|-------|----------|\n| TitanReminder_ServerLogs | Ready | Today 5:00 PM |\n| WeeklyBackup | Ready | Sunday 2:00 AM |"),

    # 3790: manage Windows features
    _tc(3790, "Is WSL installed?",
        "THOUGHT: G:check WSL installation | H:none | N:Windows feature | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"wsl --status 2>&1 | head -5\"}\n"
        "OBSERVATION: Default Distribution: Ubuntu-22.04\nDefault Version: 2\n\nWindows Subsystem for Linux was last updated on 2/28/2025.\nThe Windows Subsystem for Linux kernel can be manually updated with 'wsl --update'.\n"
        "ANSWER: Yes, **WSL 2** is installed:\n- Default distro: Ubuntu 22.04\n- Last updated: Feb 28, 2025\n\nYou can update the kernel with `wsl --update`."),

    # 3791: check battery/power plan (desktop)
    _tc(3791, "What power plan am I using?",
        "THOUGHT: G:check power plan | H:none | N:power configuration | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"powercfg /getactivescheme\"}\n"
        "OBSERVATION: Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)\n"
        "ANSWER: You're on the **Balanced** power plan. For maximum performance, switch to High Performance:\n```\npowercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c\n```"),

    # 3792: check system boot time
    _tc(3792, "When was my last reboot?",
        "THOUGHT: G:last reboot time | H:none | N:boot time | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-CimInstance Win32_OperatingSystem).LastBootUpTime\"}\n"
        "OBSERVATION: 3/4/2025 8:15:42 AM\n"
        "ANSWER: Last reboot: **March 4, 2025 at 8:15 AM** — 3 days ago."),

    # 3793: find large files
    _tc(3793, "Find the largest files on my C drive",
        "THOUGHT: G:find largest files | H:C drive | N:file size scan | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 10 @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}}, FullName | Format-Table\"}\n"
        "OBSERVATION: SizeGB FullName\n------ --------\n 10.42 C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\finetuned_models\\qwen2.5-14b-instruct-q5_k_m.gguf\n  5.80 C:\\Users\\treyd\\AppData\\Local\\Docker\\wsl\\data\\ext4.vhdx\n  3.20 C:\\pagefile.sys\n  2.10 C:\\hiberfil.sys\n  1.50 C:\\Users\\treyd\\Downloads\\dataset.zip\n"
        "ANSWER: Largest files on C:\\:\n\n| Size | File |\n|------|------|\n| 10.4 GB | Qwen2.5-14B model (GGUF) |\n| 5.8 GB | Docker WSL disk |\n| 3.2 GB | Page file |\n| 2.1 GB | Hibernate file |\n| 1.5 GB | Downloads/dataset.zip |\n\nThe model file is necessary. You could free 1.5 GB by deleting `dataset.zip` from Downloads."),

    # 3794: manage hosts file
    _tc(3794, "Add a local DNS entry for myapp.local pointing to 127.0.0.1",
        "THOUGHT: G:add hosts file entry | H:none | N:hosts edit | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Add-Content -Path C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts -Value '127.0.0.1 myapp.local' -Force; Select-String 'myapp.local' C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts\"}\n"
        "OBSERVATION: hosts:25:127.0.0.1 myapp.local\n"
        "ANSWER: Added `127.0.0.1 myapp.local` to your hosts file. You can now access `http://myapp.local` in your browser."),

    # 3795: check SSL certificates on machine
    _tc(3795, "Show my installed SSL certificates",
        "THOUGHT: G:list installed certificates | H:none | N:cert store | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem Cert:\\\\CurrentUser\\\\My | Select-Object Thumbprint, Subject, NotAfter | Format-Table\"}\n"
        "OBSERVATION: Thumbprint                               Subject                    NotAfter\n----------                               -------                    --------\nA1B2C3D4E5F6A7B8C9D0E1F2A3B4C5D6E7F8A9B0 CN=localhost               6/15/2025\nF0E1D2C3B4A5F6E7D8C9B0A1F2E3D4C5B6A7F8E9 CN=treyd@example.com       12/31/2025\n"
        "ANSWER: Your installed SSL certificates:\n\n| Subject | Expires | Thumbprint |\n|---------|---------|------------|\n| localhost | Jun 15, 2025 | A1B2C3... |\n| treyd@example.com | Dec 31, 2025 | F0E1D2... |\n\nBoth certificates are current."),

    # 3796: multi-step: full system audit
    _mt(3796, "Give me a complete system overview",
        "<|im_start|>assistant\n"
        "THOUGHT: G:full system overview | H:none | N:hardware + software | T:system_map S:1/2\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"hardware\"}\n"
        "OBSERVATION: CPU: AMD Ryzen 9 7900X (12c/24t, 5.6 GHz boost)\nRAM: 32 GB DDR5-6000\nGPU: AMD RX 7900 XT (20 GB VRAM)\nStorage: Samsung 990 PRO 2TB + WD Blue 4TB\nOS: Windows 11 24H2\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: hardware info collected | S:2/2 get utilization\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; $mem = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1); $uptime = (Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime; \\\"CPU: ${cpu}%`nFree RAM: ${mem} GB`nUptime: $($uptime.Days)d $($uptime.Hours)h\\\"\"}\n"
        "OBSERVATION: CPU: 12%\nFree RAM: 14.2 GB\nUptime: 3d 7h\n"
        "ANSWER: **System Overview:**\n\n**Hardware:**\n| Component | Spec |\n|-----------|------|\n| CPU | Ryzen 9 7900X (12c/24t) |\n| RAM | 32 GB DDR5-6000 |\n| GPU | RX 7900 XT (20 GB) |\n| Storage | 2TB NVMe + 4TB HDD |\n| OS | Windows 11 24H2 |\n\n**Current Usage:**\n| Metric | Value |\n|--------|-------|\n| CPU | 12% |\n| Free RAM | 14.2 / 32 GB |\n| Uptime | 3 days, 7 hours |\n\nSystem is healthy with plenty of headroom.\n"
        "<|im_end|>"),

    # 3797: generate SSH key
    _tc(3797, "Generate a new SSH key for GitHub",
        "THOUGHT: G:generate SSH key | H:none | N:ssh-keygen | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ssh-keygen -t ed25519 -C 'trey@github' -f ~/.ssh/id_ed25519_github -N '\\\"\\\"'\"}\n"
        "OBSERVATION: Generating public/private ed25519 key pair.\nYour identification has been saved in C:\\Users\\treyd/.ssh/id_ed25519_github\nYour public key has been saved in C:\\Users\\treyd/.ssh/id_ed25519_github.pub\n"
        "ANSWER: SSH key generated:\n- Private: `~/.ssh/id_ed25519_github`\n- Public: `~/.ssh/id_ed25519_github.pub`\n\nAdd the public key to GitHub: Settings → SSH keys → New SSH key."),

    # 3798: check listening services
    _tc(3798, "What services are listening on my machine?",
        "THOUGHT: G:list listening services | H:none | N:netstat | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -State Listen | Select-Object LocalPort, @{N='Process';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Sort-Object LocalPort -Unique | Format-Table\"}\n"
        "OBSERVATION: LocalPort Process\n--------- -------\n      135 svchost\n      445 System\n     5040 svchost\n     8000 python\n"
        "ANSWER: Listening services:\n\n| Port | Process | Purpose |\n|------|---------|--------|\n| 135 | svchost | RPC |\n| 445 | System | SMB |\n| 5040 | svchost | Windows service |\n| 8000 | python | Sovereign Titan |"),

    # 3799: flush DNS cache
    _tc(3799, "Flush my DNS cache",
        "THOUGHT: G:flush DNS cache | H:none | N:DNS flush | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Clear-DnsClientCache; Get-DnsClientCache | Measure-Object | Select-Object Count\"}\n"
        "OBSERVATION: Count\n-----\n    0\n"
        "ANSWER: DNS cache flushed — 0 entries remaining. Fresh lookups for all domains."),
]
