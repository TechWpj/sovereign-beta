"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 34).

Nums 3660-3679 (20 examples).
Focus: system control (launch, kill, services, power), system map, audio control.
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

    # 3660: launch an app
    _tc(3660, "Open Spotify",
        "THOUGHT: G:open Spotify | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Spotify\"}\n"
        "OBSERVATION: Launched Spotify (PID: 18432)\n"
        "ANSWER: Spotify is open."),

    # 3661: launch with arguments
    _tc(3661, "Open VS Code with the sovereign project folder",
        "THOUGHT: G:open VS Code with project | H:project path | N:launch with args | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Visual Studio Code\", \"args\": \"C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\"}\n"
        "OBSERVATION: Launched Visual Studio Code (PID: 21500) with args: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\n"
        "ANSWER: VS Code opened with the sovereign project folder."),

    # 3662: kill a process
    _tc(3662, "Kill the Notepad process",
        "THOUGHT: G:kill Notepad | H:none | N:terminate process | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"kill\", \"target\": \"notepad\"}\n"
        "OBSERVATION: Killed notepad.exe (PID: 14500)\n"
        "ANSWER: Notepad has been closed."),

    # 3663: kill by PID
    _tc(3663, "Kill process ID 12345",
        "THOUGHT: G:kill process by PID | H:PID 12345 | N:terminate | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"kill\", \"target\": \"12345\"}\n"
        "OBSERVATION: Killed process PID 12345 (chrome.exe)\n"
        "ANSWER: Process 12345 (chrome.exe) terminated."),

    # 3664: restart a service
    _tc(3664, "Restart the Windows Audio service",
        "THOUGHT: G:restart Windows Audio | H:none | N:service restart | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"restart_service\", \"target\": \"Audiosrv\"}\n"
        "OBSERVATION: Restarted service: Windows Audio (Audiosrv)\n"
        "ANSWER: Windows Audio service restarted. Sound should be working now."),

    # 3665: lock the screen
    _tc(3665, "Lock my computer",
        "THOUGHT: G:lock screen | H:none | N:lock workstation | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"lock\"}\n"
        "OBSERVATION: Workstation locked\n"
        "ANSWER: Computer locked."),

    # 3666: sleep the computer
    _tc(3666, "Put my computer to sleep",
        "THOUGHT: G:sleep computer | H:none | N:sleep mode | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"sleep\"}\n"
        "OBSERVATION: Entering sleep mode...\n"
        "ANSWER: Computer is going to sleep."),

    # 3667: get system hardware info
    _tc(3667, "What's my CPU and RAM info?",
        "THOUGHT: G:CPU and RAM info | H:none | N:hardware query | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"hardware\"}\n"
        "OBSERVATION: CPU: AMD Ryzen 9 7900X (12 cores, 24 threads, 4.7 GHz base / 5.6 GHz boost)\nRAM: 32 GB DDR5-6000 (2x16 GB, dual-channel)\nGPU: AMD Radeon RX 7900 XT (20 GB GDDR6)\nMotherboard: MSI PRO B650-VC WIFI\nStorage: Samsung 990 PRO 2TB NVMe (1.8 TB free)\n"
        "ANSWER: Your system specs:\n\n| Component | Details |\n|-----------|--------|\n| CPU | AMD Ryzen 9 7900X (12c/24t, 5.6 GHz boost) |\n| RAM | 32 GB DDR5-6000 (dual-channel) |\n| GPU | AMD RX 7900 XT (20 GB VRAM) |\n| Motherboard | MSI PRO B650-VC WIFI |\n| Storage | Samsung 990 PRO 2TB (1.8 TB free) |"),

    # 3668: get running processes
    _tc(3668, "What processes are using the most CPU?",
        "THOUGHT: G:top CPU-consuming processes | H:none | N:process list | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"processes\"}\n"
        "OBSERVATION: Top processes by CPU:\n  PID     CPU%  MEM(MB)  Name\n  12456   15.2  2,048    python.exe (Sovereign Titan)\n  8900    8.5   1,200    chrome.exe\n  23400   6.3   890      steam.exe\n  14200   3.1   450      discord.exe\n  1040    2.8   120      svchost.exe\n"
        "ANSWER: Top CPU consumers:\n\n| Process | PID | CPU | Memory |\n|---------|-----|-----|--------|\n| Python (Titan) | 12456 | 15.2% | 2 GB |\n| Chrome | 8900 | 8.5% | 1.2 GB |\n| Steam | 23400 | 6.3% | 890 MB |\n| Discord | 14200 | 3.1% | 450 MB |\n| svchost | 1040 | 2.8% | 120 MB |"),

    # 3669: get disk info
    _tc(3669, "How much disk space do I have left?",
        "THOUGHT: G:check disk space | H:none | N:disk info | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"storage\"}\n"
        "OBSERVATION: Drives:\n  C: 1.8 TB total, 1.2 TB free (67% free) - Samsung 990 PRO NVMe\n  D: 3.7 TB total, 2.1 TB free (57% free) - WD Blue HDD\n"
        "ANSWER: Disk space:\n\n| Drive | Total | Free | % Free |\n|-------|-------|------|--------|\n| C: (NVMe) | 1.8 TB | 1.2 TB | 67% |\n| D: (HDD) | 3.7 TB | 2.1 TB | 57% |\n\nPlenty of space on both drives."),

    # 3670: get peripheral info
    _tc(3670, "What peripherals are connected?",
        "THOUGHT: G:connected peripherals | H:none | N:device list | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"peripherals\"}\n"
        "OBSERVATION: Connected peripherals:\n  Monitors: 2x LG ULTRAGEAR+ (2560x1440 @ 165Hz, DisplayPort)\n  Keyboard: Logitech G Pro X (USB)\n  Mouse: Logitech G502 X PLUS (Wireless)\n  Audio: Focusrite Scarlett 2i2 (USB Audio)\n  Webcam: Logitech C920 HD Pro (USB)\n  Controller: Xbox Wireless Controller (Bluetooth)\n"
        "ANSWER: Connected peripherals:\n\n| Device | Model | Connection |\n|--------|-------|------------|\n| Monitors (×2) | LG ULTRAGEAR+ 1440p 165Hz | DisplayPort |\n| Keyboard | Logitech G Pro X | USB |\n| Mouse | Logitech G502 X PLUS | Wireless |\n| Audio Interface | Focusrite Scarlett 2i2 | USB |\n| Webcam | Logitech C920 HD Pro | USB |\n| Controller | Xbox Wireless | Bluetooth |"),

    # 3671: mute audio
    _tc(3671, "Mute my computer",
        "THOUGHT: G:mute audio | H:none | N:mute toggle | T:audio_control\n"
        "ACTION: audio_control\n"
        "ACTION_INPUT: {\"action\": \"mute\"}\n"
        "OBSERVATION: Audio muted\n"
        "ANSWER: Audio muted."),

    # 3672: set volume
    _tc(3672, "Set the volume to 40%",
        "THOUGHT: G:set volume to 40% | H:none | N:volume adjust | T:audio_control\n"
        "ACTION: audio_control\n"
        "ACTION_INPUT: {\"action\": \"set_volume\", \"level\": 40}\n"
        "OBSERVATION: Volume set to 40%\n"
        "ANSWER: Volume set to **40%**."),

    # 3673: unmute
    _tc(3673, "Unmute the audio",
        "THOUGHT: G:unmute audio | H:none | N:unmute | T:audio_control\n"
        "ACTION: audio_control\n"
        "ACTION_INPUT: {\"action\": \"unmute\"}\n"
        "OBSERVATION: Audio unmuted (volume: 40%)\n"
        "ANSWER: Audio unmuted — volume is at 40%."),

    # 3674: get volume level
    _tc(3674, "What's my volume level?",
        "THOUGHT: G:check volume level | H:none | N:get volume | T:audio_control\n"
        "ACTION: audio_control\n"
        "ACTION_INPUT: {\"action\": \"get_volume\"}\n"
        "OBSERVATION: Volume: 40%, Muted: false, Device: Focusrite Scarlett 2i2\n"
        "ANSWER: Volume: **40%** (unmuted). Output device: Focusrite Scarlett 2i2."),

    # 3675: play/pause media
    _tc(3675, "Pause the music",
        "THOUGHT: G:pause media | H:none | N:media control | T:audio_control\n"
        "ACTION: audio_control\n"
        "ACTION_INPUT: {\"action\": \"pause\"}\n"
        "OBSERVATION: Media paused\n"
        "ANSWER: Music paused."),

    # 3676: check GPU usage
    _tc(3676, "How much GPU memory am I using?",
        "THOUGHT: G:GPU memory usage | H:none | N:GPU stats | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"gpu\"}\n"
        "OBSERVATION: GPU: AMD Radeon RX 7900 XT\n  VRAM Total: 20,480 MB\n  VRAM Used: 12,340 MB (60.3%)\n  GPU Clock: 2,450 MHz\n  Temperature: 65°C\n  Fan Speed: 42%\n  Power Draw: 220W / 315W TDP\n"
        "ANSWER: GPU stats (RX 7900 XT):\n\n| Metric | Value |\n|--------|-------|\n| VRAM | 12.3 / 20 GB (60%) |\n| Clock | 2,450 MHz |\n| Temperature | 65°C |\n| Fan | 42% |\n| Power | 220W / 315W |"),

    # 3677: multi-step: open multiple apps
    _mt(3677, "Open Chrome, Discord, and Spotify",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open three apps | H:none | N:launch each | T:system_control S:1/3\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Google Chrome\"}\n"
        "OBSERVATION: Launched Google Chrome (PID: 19200)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: Chrome opened | S:2/3\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Discord\"}\n"
        "OBSERVATION: Launched Discord (PID: 19350)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: Discord opened | S:3/3\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Spotify\"}\n"
        "OBSERVATION: Launched Spotify (PID: 19500)\n"
        "ANSWER: All three apps are open:\n- Chrome (PID 19200)\n- Discord (PID 19350)\n- Spotify (PID 19500)\n"
        "<|im_end|>"),

    # 3678: get uptime
    _tc(3678, "How long has my computer been running?",
        "THOUGHT: G:system uptime | H:none | N:uptime query | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | ForEach-Object { '{0}d {1}h {2}m' -f $_.Days, $_.Hours, $_.Minutes }\"}\n"
        "OBSERVATION: 3d 7h 42m\n"
        "ANSWER: Your computer has been running for **3 days, 7 hours, 42 minutes**."),

    # 3679: check battery / power status
    _tc(3679, "What's my power consumption like?",
        "THOUGHT: G:power consumption info | H:none | N:system power | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"powercfg /energy /duration 1 /output NUL 2>$null; Get-CimInstance Win32_Processor | Select-Object Name, CurrentVoltage, MaxClockSpeed; Get-CimInstance Win32_PowerPlan | Where-Object IsActive -eq $true | Select-Object ElementName\"}\n"
        "OBSERVATION: Name                : AMD Ryzen 9 7900X 12-Core Processor\nCurrentVoltage      : 12\nMaxClockSpeed       : 4700\n\nElementName\n-----------\nBalanced\n"
        "ANSWER: Power info:\n\n| Setting | Value |\n|---------|-------|\n| CPU | AMD Ryzen 9 7900X (4.7 GHz base) |\n| Power Plan | Balanced |\n| CPU Voltage | 1.2V |\n\nYou're on the **Balanced** power plan. Switch to High Performance for max gaming/compute performance."),
]
