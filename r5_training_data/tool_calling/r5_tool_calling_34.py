"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 34).

Nums 3660-3679 (20 examples).
Focus: system control (launch, kill, services, power), system map, audio control.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3660: launch an app
    _tc(3660, "Open Spotify",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Spotify is a common app, system_control launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Spotify. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Spotify. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify launches and returns a PID.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Spotify"}'),

    # 3661: launch with arguments
    _tc(3661, "Open VS Code with the sovereign project folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VS Code launch with folder arg is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch VS Code with project path arg. (Risk: Low, Time: Fast)\n"
        "Option B: shell code.exe with path. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control handles app resolution and args.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VS Code opens with the sovereign project folder loaded.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Visual Studio Code", "args": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}'),

    # 3662: kill a process
    _tc(3662, "Kill the Notepad process",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- process termination is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill notepad. (Risk: Low, Time: Instant)\n"
        "Option B: shell taskkill /IM notepad.exe. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control handles process resolution.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad.exe terminated with PID reported.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "notepad"}'),

    # 3663: kill by PID
    _tc(3663, "Kill process ID 12345",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- kill by PID is a direct operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill by PID string. (Risk: Low, Time: Instant)\n"
        "Option B: shell Stop-Process -Id 12345. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control handles both name and PID targets.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Process 12345 terminated, reports the process name.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "12345"}'),

    # 3664: restart a service
    _tc(3664, "Restart the Windows Audio service",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Audiosrv is the standard Windows Audio service name\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control restart_service Audiosrv. (Risk: Low, Time: Seconds)\n"
        "Option B: shell Restart-Service Audiosrv. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- system_control handles service management.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Windows Audio service restarts successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "restart_service", "target": "Audiosrv"}'),

    # 3665: lock the screen
    _tc(3665, "Lock my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- lock workstation is a standard system action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control lock. (Risk: Low, Time: Instant)\n"
        "Option B: shell rundll32 user32.dll,LockWorkStation. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control lock is the dedicated action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Workstation locks immediately.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "lock"}'),

    # 3666: sleep the computer
    _tc(3666, "Put my computer to sleep",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- sleep mode is a standard power action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control sleep. (Risk: Low, Time: Instant)\n"
        "Option B: shell rundll32 powrprof.dll,SetSuspendState. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control sleep is the dedicated action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Computer enters sleep mode.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "sleep"}'),

    # 3667: get system hardware info
    _tc(3667, "What's my CPU and RAM info?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- hardware specs are system-specific runtime data\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map hardware query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-CimInstance Win32_Processor. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_map aggregates all hardware info in one call.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU model, core count, RAM size, GPU, and storage info.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "hardware"}'),

    # 3668: get running processes
    _tc(3668, "What processes are using the most CPU?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process list is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map processes query. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-Process | Sort-Object CPU. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_map provides formatted process table.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top processes sorted by CPU usage with PID and memory.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "processes"}'),

    # 3669: get disk info
    _tc(3669, "How much disk space do I have left?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map storage query. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-PSDrive -PSProvider FileSystem. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_map gives formatted drive info.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns per-drive total, free, and percentage for all mounted drives.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "storage"}'),

    # 3670: get peripheral info
    _tc(3670, "What peripherals are connected?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- connected devices are runtime hardware state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map peripherals query. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-PnpDevice. (Risk: Low, verbose output)\n"
        "Selection: Option A --- system_map peripherals gives a curated device list.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns monitors, keyboard, mouse, audio, webcam, and controller info.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "peripherals"}'),

    # 3671: mute audio
    _tc(3671, "Mute my computer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- audio mute is a standard system action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control mute. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact with volume mute hotkey. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- audio_control is the dedicated audio tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System audio muted.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "mute"}'),

    # 3672: set volume
    _tc(3672, "Set the volume to 40%",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- volume set is a standard audio action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control set_volume to 40. (Risk: Low, Time: Instant)\n"
        "Option B: shell with nircmd. (Risk: Medium, external tool dependency)\n"
        "Selection: Option A --- audio_control is purpose-built for volume.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Volume set to 40%.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 40}'),

    # 3673: unmute
    _tc(3673, "Unmute the audio",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- unmute is a standard audio action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control unmute. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact with volume mute toggle hotkey. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- audio_control unmute is the dedicated action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Audio unmuted, reports current volume level.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "unmute"}'),

    # 3674: get volume level
    _tc(3674, "What's my volume level?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- volume level is live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control get_volume. (Risk: Low, Time: Instant)\n"
        "Option B: shell with PowerShell audio COM. (Risk: Medium, complex)\n"
        "Selection: Option A --- audio_control is the dedicated query tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current volume percentage, mute status, and output device.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "get_volume"}'),

    # 3675: play/pause media
    _tc(3675, "Pause the music",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- media pause is a standard audio action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control pause. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact with media pause hotkey. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- audio_control handles media transport controls.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Media playback paused.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "pause"}'),

    # 3676: check GPU usage
    _tc(3676, "How much GPU memory am I using?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GPU utilization is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map gpu query. (Risk: Low, Time: Fast)\n"
        "Option B: shell rocm-smi for AMD GPU. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_map gpu provides structured metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns VRAM used/total, clock speed, temperature, fan, and power.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "gpu"}'),

    # 3677: multi-step: open multiple apps
    _mt(3677, "Open Chrome, Discord, and Spotify",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- all three are common apps with known names\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch each app sequentially. (Risk: Low, Time: Fast per app)\n"
        "Option B: shell Start-Process for all three in one command. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control gives per-app PID confirmation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Chrome launches with a PID.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Google Chrome"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Launched Google Chrome (PID: 19200)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome launched, Discord is next\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Discord. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- continue sequential launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord launches with a PID.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Launched Discord (PID: 19350)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Chrome and Discord launched, Spotify is last\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Spotify. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- final app in the sequence.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify launches with a PID.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Spotify"}<|im_end|>'),

    # 3678: get uptime
    _tc(3678, "How long has my computer been running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- system uptime is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell uptime calculation. (Risk: Low, Time: Fast)\n"
        "Option B: system_map hardware query. (Risk: Low, but returns more than needed)\n"
        "Selection: Option A --- shell gives precise uptime in days/hours/minutes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns uptime in days, hours, and minutes format.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | ForEach-Object { \'{0}d {1}h {2}m\' -f $_.Days, $_.Hours, $_.Minutes }"}'),

    # 3679: check battery / power status
    _tc(3679, "What's my power consumption like?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- power state is live system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell WMI queries for CPU and power plan. (Risk: Low, Time: Fast)\n"
        "Option B: system_map hardware query. (Risk: Low, returns broader info)\n"
        "Selection: Option A --- shell targets power-specific WMI classes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU name, voltage, clock speed, and active power plan.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powercfg /energy /duration 1 /output NUL 2>$null; Get-CimInstance Win32_Processor | Select-Object Name, CurrentVoltage, MaxClockSpeed; Get-CimInstance Win32_PowerPlan | Where-Object IsActive -eq $true | Select-Object ElementName"}'),
]
