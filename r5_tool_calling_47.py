"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 47).

Nums 3920-3939 (20 examples).
Focus: environment variables, PATH manipulation, registry queries, Windows services.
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

    # 3920: list environment variables
    _tc(3920, "Show me my PATH variable",
        "THOUGHT: G:show PATH env var | H:none | N:env query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:PATH -split ';' | ForEach-Object { $_ }\"}\n"
        "OBSERVATION: C:\\Windows\\system32\nC:\\Windows\nC:\\Program Files\\AMD\\ROCm\\7.1\\bin\nC:\\Users\\treyd\\.cargo\\bin\nC:\\Program Files\\nodejs\nC:\\Python311\\Scripts\nC:\\Python311\n"
        "ANSWER: Your PATH entries:\n\n1. `C:\\Windows\\system32`\n2. `C:\\Windows`\n3. `C:\\Program Files\\AMD\\ROCm\\7.1\\bin`\n4. `C:\\Users\\treyd\\.cargo\\bin`\n5. `C:\\Program Files\\nodejs`\n6. `C:\\Python311\\Scripts`\n7. `C:\\Python311`"),

    # 3921: check a specific Windows service
    _tc(3921, "Is the Windows Update service running?",
        "THOUGHT: G:check Windows Update service status | H:none | N:service query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service wuauserv | Select-Object Name,Status,StartType\"}\n"
        "OBSERVATION: Name     Status StartType\n----     ------ ---------\nwuauserv Running Automatic\n"
        "ANSWER: **Windows Update** (wuauserv) is **running** with Automatic start type."),

    # 3922: set an environment variable
    _tc(3922, "Set CUDA_VISIBLE_DEVICES to 0",
        "THOUGHT: G:set env var CUDA_VISIBLE_DEVICES | H:value 0 | N:env set | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"[System.Environment]::SetEnvironmentVariable('CUDA_VISIBLE_DEVICES', '0', 'User'); echo 'Set CUDA_VISIBLE_DEVICES=0 for current user'\"}\n"
        "OBSERVATION: Set CUDA_VISIBLE_DEVICES=0 for current user\n"
        "ANSWER: Set `CUDA_VISIBLE_DEVICES=0` as a user environment variable. Restart any open terminals for it to take effect."),

    # 3923: query Windows registry
    _tc(3923, "What's my Windows product name from the registry?",
        "THOUGHT: G:Windows product name from registry | H:none | N:registry query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion').ProductName\"}\n"
        "OBSERVATION: Windows 11 Home\n"
        "ANSWER: Your Windows product name is **Windows 11 Home**."),

    # 3924: list running services
    _tc(3924, "How many services are running right now?",
        "THOUGHT: G:count running services | H:none | N:service enumeration | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$running = Get-Service | Where-Object Status -eq Running; \\\"$($running.Count) services running\\\"; $running | Select-Object -First 10 Name,DisplayName | Format-Table -AutoSize\"}\n"
        "OBSERVATION: 142 services running\nName                  DisplayName\n----                  -----------\nAudioSrv              Windows Audio\nBrokerInfrastructure  Background Tasks Infrastructure\nCoreMessagingRegistrar CoreMessaging\nCryptSvc              Cryptographic Services\nDcomLaunch            DCOM Server Process Launcher\nDeviceAssociationSer  Device Association Service\nDhcp                  DHCP Client\nDnscache              DNS Client\nDPS                   Diagnostic Policy Service\nEventLog              Windows Event Log\n"
        "ANSWER: **142 services** are currently running. Top 10:\n\n| Service | Description |\n|---------|-------------|\n| AudioSrv | Windows Audio |\n| CryptSvc | Cryptographic Services |\n| DcomLaunch | DCOM Server Process Launcher |\n| Dhcp | DHCP Client |\n| Dnscache | DNS Client |\n| EventLog | Windows Event Log |\n| ... | ... |"),

    # 3925: stop a service
    _tc(3925, "Stop the Print Spooler service",
        "THOUGHT: G:stop Print Spooler | H:none | N:service stop | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Stop-Service -Name Spooler -Force; Get-Service Spooler | Select-Object Status\"}\n"
        "OBSERVATION: Status\n------\nStopped\n"
        "ANSWER: **Print Spooler** service stopped. Restart it with `Start-Service Spooler` when needed."),

    # 3926: check installed Python packages
    _tc(3926, "What Python packages do I have installed?",
        "THOUGHT: G:list Python packages | H:none | N:pip list | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip list --format=columns 2>$null | Select-Object -First 20\"}\n"
        "OBSERVATION: Package              Version\n-------------------- ----------\naiohttp              3.9.3\ncertifi              2024.2.2\ncolorama             0.4.6\nfastapi              0.110.0\nhttpx                0.27.0\nllama-cpp-python     0.2.56\nnumpy                1.26.4\npandas               2.2.1\npsutil               5.9.8\npydantic             2.6.3\npytest               8.1.1\npywinauto            0.6.8\nrich                 13.7.1\nsentence-transformers 2.5.1\ntorch                2.2.1\ntransformers         4.38.2\nuvicorn              0.28.0\n"
        "ANSWER: You have **17+** Python packages installed. Key ones:\n\n| Package | Version |\n|---------|---------|\n| fastapi | 0.110.0 |\n| llama-cpp-python | 0.2.56 |\n| numpy | 1.26.4 |\n| pandas | 2.2.1 |\n| torch | 2.2.1 |\n| transformers | 4.38.2 |\n| sentence-transformers | 2.5.1 |\n| pywinauto | 0.6.8 |"),

    # 3927: check disk health
    _tc(3927, "How's my disk health?",
        "THOUGHT: G:disk health check | H:none | N:SMART or disk info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PhysicalDisk | Select-Object FriendlyName,MediaType,HealthStatus,Size,@{N='SizeGB';E={[math]::Round($_.Size/1GB)}} | Format-Table -AutoSize\"}\n"
        "OBSERVATION: FriendlyName              MediaType HealthStatus     Size SizeGB\n------------              --------- ------------     ---- ------\nSamsung SSD 990 PRO 2TB   SSD       Healthy    2000398934016   1863\nWDC WD40EZRZ-00GXCB0      HDD       Healthy    4000787030016   3726\n"
        "ANSWER: Both disks are **Healthy**:\n\n| Disk | Type | Size | Status |\n|------|------|------|--------|\n| Samsung SSD 990 PRO | SSD | 1.86 TB | Healthy |\n| WDC WD40EZRZ | HDD | 3.73 TB | Healthy |"),

    # 3928: check Windows Defender status
    _tc(3928, "Is Windows Defender active?",
        "THOUGHT: G:Windows Defender status | H:none | N:antivirus query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated\"}\n"
        "OBSERVATION: AntivirusEnabled RealTimeProtectionEnabled AntivirusSignatureLastUpdated\n---------------- ------------------------- ----------------------------\n            True                      True 3/7/2025 6:30:00 AM\n"
        "ANSWER: **Windows Defender** is active:\n- Antivirus: **Enabled**\n- Real-time protection: **Enabled**\n- Signatures last updated: **March 7, 2025 6:30 AM**"),

    # 3929: find large files
    _tc(3929, "Find files over 1GB on my desktop",
        "THOUGHT: G:find large files on desktop | H:>1GB threshold | N:file search | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/Desktop -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Sort-Object Length -Descending | Select-Object @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}},Name,DirectoryName | Format-Table -AutoSize\"}\n"
        "OBSERVATION: SizeGB Name                              DirectoryName\n------ ----                              -------------\n 14.20 qwen2.5-14b-instruct-q8_0.gguf    C:\\Users\\treyd\\Desktop\\sovereign\n  3.80 training_data_backup.tar           C:\\Users\\treyd\\Desktop\n  1.50 rocm_sdk_full.exe                  C:\\Users\\treyd\\Desktop\n"
        "ANSWER: 3 files over 1 GB on your Desktop:\n\n| Size | File |\n|------|------|\n| 14.2 GB | qwen2.5-14b-instruct-q8_0.gguf |\n| 3.8 GB | training_data_backup.tar |\n| 1.5 GB | rocm_sdk_full.exe |"),

    # 3930: check startup programs
    _tc(3930, "What programs start with Windows?",
        "THOUGHT: G:list startup programs | H:none | N:startup items | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location | Format-Table -AutoSize -Wrap\"}\n"
        "OBSERVATION: Name            Command                                  Location\n----            -------                                  --------\nDiscord         C:\\Users\\treyd\\AppData\\Local\\Discord\\Update.exe --processStart Discord.exe Startup\nOneDrive        C:\\Program Files\\Microsoft OneDrive\\OneDrive.exe /background              HKU\nSecurityHealth  C:\\Windows\\system32\\SecurityHealthSystray.exe                              HKLM\nRealtek HD Audio C:\\Program Files\\Realtek\\Audio\\HDA\\RtkNGUI64.exe                         HKLM\n"
        "ANSWER: **4 startup programs**:\n\n1. **Discord** — auto-update + launch\n2. **OneDrive** — background sync\n3. **SecurityHealth** — Windows Defender tray\n4. **Realtek HD Audio** — audio manager\n\nDisable any with Task Manager > Startup tab."),

    # 3931: check network adapters
    _tc(3931, "Show my network adapters",
        "THOUGHT: G:list network adapters | H:none | N:network info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetAdapter | Select-Object Name,InterfaceDescription,Status,LinkSpeed | Format-Table -AutoSize\"}\n"
        "OBSERVATION: Name         InterfaceDescription              Status LinkSpeed\n----         --------------------              ------ ---------\nEthernet     Realtek Gaming 2.5GbE              Up     2.5 Gbps\nWi-Fi        Intel Wi-Fi 6E AX211              Up     1.2 Gbps\nBluetooth    Bluetooth Device (PAN)             Disconnected 3 Mbps\n"
        "ANSWER: **3 network adapters**:\n\n| Adapter | Status | Speed |\n|---------|--------|-------|\n| Ethernet (Realtek 2.5GbE) | Up | 2.5 Gbps |\n| Wi-Fi (Intel AX211) | Up | 1.2 Gbps |\n| Bluetooth (PAN) | Disconnected | — |"),

    # 3932: get public IP
    _tc(3932, "What's my public IP?",
        "THOUGHT: G:get public IP address | H:none | N:external IP | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Invoke-RestMethod -Uri 'https://api.ipify.org?format=json').ip\"}\n"
        "OBSERVATION: 73.162.45.128\n"
        "ANSWER: Your public IP is **73.162.45.128**."),

    # 3933: check firewall status
    _tc(3933, "Is my firewall on?",
        "THOUGHT: G:check firewall status | H:none | N:firewall query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetFirewallProfile | Select-Object Name,Enabled | Format-Table -AutoSize\"}\n"
        "OBSERVATION: Name    Enabled\n----    -------\nDomain     True\nPrivate    True\nPublic     True\n"
        "ANSWER: **Firewall is ON** for all profiles:\n- Domain: Enabled\n- Private: Enabled\n- Public: Enabled"),

    # 3934: check battery (laptop scenario — will show N/A on desktop)
    _tc(3934, "What's my battery level?",
        "THOUGHT: G:battery level | H:none | N:power query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$batt = Get-CimInstance Win32_Battery; if ($batt) { \\\"$($batt.EstimatedChargeRemaining)% - $($batt.BatteryStatus)\\\" } else { 'No battery detected (desktop PC)' }\"}\n"
        "OBSERVATION: No battery detected (desktop PC)\n"
        "ANSWER: **No battery detected** — you're on a desktop PC with direct power."),

    # 3935: check GPU temperature
    _tc(3935, "How hot is my GPU?",
        "THOUGHT: G:GPU temperature | H:AMD RX 7900 XT | N:temp sensor | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$gpu = Get-CimInstance -Namespace root/OpenHardwareMonitor -ClassName Sensor -ErrorAction SilentlyContinue | Where-Object { $_.SensorType -eq 'Temperature' -and $_.Name -like '*GPU*' }; if ($gpu) { \\\"GPU: $($gpu.Value)C\\\" } else { rocm-smi --showtemp 2>$null }\"}\n"
        "OBSERVATION: ============================ ROCm System Management Interface ============================\nGPU[0] : Temperature (Sensor edge) (C): 42.0\nGPU[0] : Temperature (Sensor junction) (C): 45.0\nGPU[0] : Temperature (Sensor memory) (C): 40.0\n"
        "ANSWER: GPU temps (RX 7900 XT):\n\n| Sensor | Temp |\n|--------|------|\n| Edge | 42°C |\n| Junction | 45°C |\n| Memory | 40°C |\n\nAll within normal range (throttle at ~110°C junction)."),

    # 3936: scheduled task query
    _tc(3936, "Do I have any scheduled tasks for backups?",
        "THOUGHT: G:find backup scheduled tasks | H:none | N:task scheduler query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ScheduledTask | Where-Object { $_.TaskName -like '*backup*' -or $_.TaskName -like '*Backup*' } | Select-Object TaskName,State,@{N='NextRun';E={(Get-ScheduledTaskInfo $_.TaskName).NextRunTime}} | Format-Table -AutoSize\"}\n"
        "OBSERVATION: TaskName              State NextRun\n--------              ----- -------\nDailyProjectBackup    Ready 3/8/2025 2:00:00 AM\nWeeklyFullBackup      Ready 3/9/2025 3:00:00 AM\n"
        "ANSWER: **2 backup tasks** scheduled:\n\n| Task | Status | Next Run |\n|------|--------|----------|\n| DailyProjectBackup | Ready | Mar 8, 2:00 AM |\n| WeeklyFullBackup | Ready | Mar 9, 3:00 AM |"),

    # 3937: check recent Windows updates
    _tc(3937, "What were the last Windows updates installed?",
        "THOUGHT: G:recent Windows updates | H:none | N:update history | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5 HotFixID,Description,InstalledOn | Format-Table -AutoSize\"}\n"
        "OBSERVATION: HotFixID   Description     InstalledOn\n--------   -----------     -----------\nKB5034765  Security Update  3/5/2025\nKB5034441  Update           2/28/2025\nKB5033375  Security Update  2/15/2025\nKB5032288  Update           1/30/2025\nKB5031455  Security Update  1/15/2025\n"
        "ANSWER: Last 5 Windows updates:\n\n| KB | Type | Date |\n|----|------|------|\n| KB5034765 | Security Update | Mar 5, 2025 |\n| KB5034441 | Update | Feb 28, 2025 |\n| KB5033375 | Security Update | Feb 15, 2025 |\n| KB5032288 | Update | Jan 30, 2025 |\n| KB5031455 | Security Update | Jan 15, 2025 |"),

    # 3938: check user accounts
    _tc(3938, "What user accounts exist on this PC?",
        "THOUGHT: G:list user accounts | H:none | N:user query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-LocalUser | Select-Object Name,Enabled,LastLogon | Format-Table -AutoSize\"}\n"
        "OBSERVATION: Name               Enabled LastLogon\n----               ------- ---------\nAdministrator        False\nDefaultAccount       False\nGuest                False\ntreyd                 True 3/7/2025 8:00:00 AM\nWDAGUtilityAccount   False\n"
        "ANSWER: **5 accounts** (1 active):\n\n| Account | Enabled | Last Logon |\n|---------|---------|------------|\n| treyd | Yes | Today 8:00 AM |\n| Administrator | No | Never |\n| Guest | No | Never |\n| DefaultAccount | No | Never |\n| WDAGUtilityAccount | No | Never |"),

    # 3939: check system uptime details
    _tc(3939, "When was this computer last rebooted?",
        "THOUGHT: G:last reboot time | H:none | N:uptime/boot time | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime; $up = (Get-Date) - $boot; \\\"Last boot: $($boot.ToString('yyyy-MM-dd HH:mm:ss'))\\nUptime: $($up.Days)d $($up.Hours)h $($up.Minutes)m\\\"\"}\n"
        "OBSERVATION: Last boot: 2025-03-04 01:15:33\nUptime: 3d 15h 14m\n"
        "ANSWER: Last reboot: **March 4, 2025 at 1:15 AM** (uptime: 3 days, 15 hours)."),
]
