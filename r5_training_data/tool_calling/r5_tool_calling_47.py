"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 47).

Nums 3920-3939 (20 examples).
Focus: environment variables, PATH manipulation, registry queries, Windows services.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3920: list environment variables
    _tc(3920, "Show me my PATH variable",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- PATH contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to split PATH on semicolons and list entries. (Risk: Low, Time: Fast)\n"
        "Option B: shell with $env:PATH raw. (Risk: Low, hard to read unsplit)\n"
        "Selection: Option A --- splitting produces readable numbered list.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns each PATH entry on its own line.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:PATH -split ';' | ForEach-Object { $_ }\"}"),

    # 3921: check a specific Windows service
    _tc(3921, "Is the Windows Update service running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- service state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Service wuauserv. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sc query wuauserv. (Risk: Low, less structured)\n"
        "Selection: Option A --- Get-Service returns clean objects with Status and StartType.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns service name, status (Running/Stopped), and start type.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Service wuauserv | Select-Object Name,Status,StartType\"}"),

    # 3922: set an environment variable
    _tc(3922, "Set CUDA_VISIBLE_DEVICES to 0",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- SetEnvironmentVariable API is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with [System.Environment]::SetEnvironmentVariable for User scope. (Risk: Low, Time: Fast)\n"
        "Option B: shell with setx command. (Risk: Low, less control over scope)\n"
        "Selection: Option A --- .NET method gives explicit scope control (User vs Machine).\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Sets CUDA_VISIBLE_DEVICES=0 as a persistent user environment variable.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"[System.Environment]::SetEnvironmentVariable('CUDA_VISIBLE_DEVICES', '0', 'User'); echo 'Set CUDA_VISIBLE_DEVICES=0 for current user'\"}"),

    # 3923: query Windows registry
    _tc(3923, "What's my Windows product name from the registry?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- registry values are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ItemProperty on CurrentVersion registry key. (Risk: Low, Time: Fast)\n"
        "Option B: shell with reg query. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell property access returns the value directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the Windows product name string.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-ItemProperty 'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion').ProductName\"}"),

    # 3924: list running services
    _tc(3924, "How many services are running right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- service states are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Service filtered to Running, count + sample. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sc queryex. (Risk: Low, verbose and less structured)\n"
        "Selection: Option A --- PowerShell pipeline gives count and formatted sample.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total running service count and first 10 names.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$running = Get-Service | Where-Object Status -eq Running; \\\"$($running.Count) services running\\\"; $running | Select-Object -First 10 Name,DisplayName | Format-Table -AutoSize\"}"),

    # 3925: stop a service
    _tc(3925, "Stop the Print Spooler service",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- service management is a standard operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Stop-Service -Force then verify status. (Risk: Low, Time: Fast)\n"
        "Option B: shell with net stop Spooler. (Risk: Low, less structured output)\n"
        "Selection: Option A --- Stop-Service + Get-Service confirms the stop succeeded.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Stops the Spooler service and confirms Stopped status.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Stop-Service -Name Spooler -Force; Get-Service Spooler | Select-Object Status\"}"),

    # 3926: check installed Python packages
    _tc(3926, "What Python packages do I have installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip list --format=columns. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pkg_resources. (Risk: Low, slower)\n"
        "Selection: Option A --- pip list is the standard way to enumerate installed packages.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns package names and versions in columnar format.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip list --format=columns 2>$null | Select-Object -First 20\"}"),

    # 3927: check disk health
    _tc(3927, "How's my disk health?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk health status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-PhysicalDisk for health and media type. (Risk: Low, Time: Fast)\n"
        "Option B: shell with wmic diskdrive. (Risk: Low, wmic is deprecated)\n"
        "Selection: Option A --- Get-PhysicalDisk returns modern structured health data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns disk names, types (SSD/HDD), health status, and sizes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-PhysicalDisk | Select-Object FriendlyName,MediaType,HealthStatus,Size,@{N='SizeGB';E={[math]::Round($_.Size/1GB)}} | Format-Table -AutoSize\"}"),

    # 3928: check Windows Defender status
    _tc(3928, "Is Windows Defender active?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- antivirus status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-MpComputerStatus. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sc query WinDefend. (Risk: Low, less detailed)\n"
        "Selection: Option A --- MpComputerStatus gives antivirus, real-time, and signature details.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns antivirus enabled, real-time protection, and signature last updated.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated\"}"),

    # 3929: find large files
    _tc(3929, "Find files over 1GB on my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file sizes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem filtered by Length > 1GB. (Risk: Low, Time: Medium)\n"
        "Option B: shell with forfiles /S. (Risk: Low, less size filtering)\n"
        "Selection: Option A --- PowerShell Where-Object with GB comparison is precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns files over 1 GB with sizes, names, and directories.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/Desktop -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Sort-Object Length -Descending | Select-Object @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}},Name,DirectoryName | Format-Table -AutoSize\"}"),

    # 3930: check startup programs
    _tc(3930, "What programs start with Windows?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- startup items are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-CimInstance Win32_StartupCommand. (Risk: Low, Time: Fast)\n"
        "Option B: shell with reg query Run keys. (Risk: Low, misses non-registry startups)\n"
        "Selection: Option A --- CIM query covers registry, startup folder, and all sources.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns startup program names, commands, and locations.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location | Format-Table -AutoSize -Wrap\"}"),

    # 3931: check network adapters
    _tc(3931, "Show my network adapters",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network adapter state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetAdapter. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ipconfig /all. (Risk: Low, verbose)\n"
        "Selection: Option A --- Get-NetAdapter returns clean tabular data with status and speed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns adapter names, descriptions, status, and link speed.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetAdapter | Select-Object Name,InterfaceDescription,Status,LinkSpeed | Format-Table -AutoSize\"}"),

    # 3932: get public IP
    _tc(3932, "What's my public IP?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- public IP is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Invoke-RestMethod to ipify API. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch on an IP detection page. (Risk: Low, more data to parse)\n"
        "Selection: Option A --- ipify returns a clean JSON response with just the IP.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the public IPv4 address.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Invoke-RestMethod -Uri 'https://api.ipify.org?format=json').ip\"}"),

    # 3933: check firewall status
    _tc(3933, "Is my firewall on?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- firewall state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetFirewallProfile. (Risk: Low, Time: Fast)\n"
        "Option B: shell with netsh advfirewall show allprofiles. (Risk: Low, verbose)\n"
        "Selection: Option A --- Get-NetFirewallProfile returns clean enabled/disabled per profile.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Domain, Private, and Public profile enabled status.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetFirewallProfile | Select-Object Name,Enabled | Format-Table -AutoSize\"}"),

    # 3934: check battery (laptop scenario --- will show N/A on desktop)
    _tc(3934, "What's my battery level?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- may or may not have a battery depending on hardware\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-CimInstance Win32_Battery conditional. (Risk: Low, Time: Fast)\n"
        "Option B: shell with powercfg /batteryreport. (Risk: Low, generates a full report)\n"
        "Selection: Option A --- CIM query with null check gracefully handles desktops.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns battery percentage or 'No battery detected' for desktops.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$batt = Get-CimInstance Win32_Battery; if ($batt) { \\\"$($batt.EstimatedChargeRemaining)% - $($batt.BatteryStatus)\\\" } else { 'No battery detected (desktop PC)' }\"}"),

    # 3935: check GPU temperature
    _tc(3935, "How hot is my GPU?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GPU temperature is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with OpenHardwareMonitor CIM query, fallback to rocm-smi. (Risk: Low, Time: Fast)\n"
        "Option B: shell with rocm-smi only. (Risk: Low, misses non-AMD GPUs)\n"
        "Selection: Option A --- trying OHM first with rocm-smi fallback covers both paths.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GPU edge, junction, and memory temperatures in Celsius.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$gpu = Get-CimInstance -Namespace root/OpenHardwareMonitor -ClassName Sensor -ErrorAction SilentlyContinue | Where-Object { $_.SensorType -eq 'Temperature' -and $_.Name -like '*GPU*' }; if ($gpu) { \\\"GPU: $($gpu.Value)C\\\" } else { rocm-smi --showtemp 2>$null }\"}"),

    # 3936: scheduled task query
    _tc(3936, "Do I have any scheduled tasks for backups?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- scheduled task inventory is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ScheduledTask filtered by *backup*. (Risk: Low, Time: Fast)\n"
        "Option B: shell with schtasks /query. (Risk: Low, verbose output)\n"
        "Selection: Option A --- PowerShell Where-Object gives clean filtered results with next run time.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns backup-related tasks with state and next run time.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ScheduledTask | Where-Object { $_.TaskName -like '*backup*' -or $_.TaskName -like '*Backup*' } | Select-Object TaskName,State,@{N='NextRun';E={(Get-ScheduledTaskInfo $_.TaskName).NextRunTime}} | Format-Table -AutoSize\"}"),

    # 3937: check recent Windows updates
    _tc(3937, "What were the last Windows updates installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- update history is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-HotFix sorted by date. (Risk: Low, Time: Fast)\n"
        "Option B: shell with wmic qfe list. (Risk: Low, wmic is deprecated)\n"
        "Selection: Option A --- Get-HotFix gives clean KB IDs, descriptions, and install dates.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last 5 updates with KB IDs, types, and install dates.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5 HotFixID,Description,InstalledOn | Format-Table -AutoSize\"}"),

    # 3938: check user accounts
    _tc(3938, "What user accounts exist on this PC?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- user account list is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-LocalUser. (Risk: Low, Time: Fast)\n"
        "Option B: shell with net user. (Risk: Low, less detail)\n"
        "Selection: Option A --- Get-LocalUser shows enabled status and last logon.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns user account names, enabled status, and last logon times.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-LocalUser | Select-Object Name,Enabled,LastLogon | Format-Table -AutoSize\"}"),

    # 3939: check system uptime details
    _tc(3939, "When was this computer last rebooted?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- boot time is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Win32_OperatingSystem LastBootUpTime and calculated uptime. (Risk: Low, Time: Fast)\n"
        "Option B: shell with systeminfo | findstr Boot. (Risk: Low, slower)\n"
        "Selection: Option A --- CIM query gives precise boot time with uptime calculation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns last boot timestamp and uptime in days/hours/minutes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime; $up = (Get-Date) - $boot; \\\"Last boot: $($boot.ToString('yyyy-MM-dd HH:mm:ss'))\\nUptime: $($up.Days)d $($up.Hours)h $($up.Minutes)m\\\"\"}"),
]
