"""Round 4: Multi-turn tool chains, error recovery, and framework-aligned examples.

These examples match the EXACT system prompts from prompts.py so the model
trains on what it will see at inference time. Includes multi-step tool chains
with OBSERVATION turns, error recovery, and app launching patterns.
"""

from typing import Dict, List

# Use the actual system prompt snippets the model will see at runtime
_TOOL_SYS = (
    "You are Sovereign Titan, an AI operating system with full access to this Windows PC.\n"
    "Current time: 2:30 PM, Wednesday\n\n"
    "Available tools: web_search, web_fetch, code_execute, calculator, file_read, file_write, "
    "file_delete, shell, memory_search, system_map, screen_capture, audio_control, system_control, "
    "container_control, software_control, screen_interact, browser_interact, window_control, "
    "clipboard, clock, external_ai, document_create, user_credentials, claude_code, academic_search, "
    "network_monitor, encrypted_traffic, dns_intel, port_scanner\n\n"
    "FORMAT: Always reply with THOUGHT then either ACTION+ACTION_INPUT or ANSWER.\n\n"
    "COMPRESSED THOUGHT FORMAT:\n"
    "THOUGHT: G:<goal> | <data_state> | T:<tool>\n"
    "- G:=goal H:=have N:=need OK=ready T:=tool !=because ~=not\n"
    "- S:N/M=step @sN=data_from_step XX:=failed ++=done ??=check --=missing"
)

_REASON_SYS = (
    "You are Sovereign Titan, an AI operating system running locally on this Windows PC.\n"
    "Current time: 2:30 PM, Wednesday\n\n"
    "Available tools: web_search, shell, code_execute, file_read, system_control, screen_interact, "
    "browser_interact, window_control, clipboard, calculator\n\n"
    "You excel at analysis, reasoning, and thoughtful responses. Use tools only when the task requires system interaction.\n\n"
    "FORMAT:\n"
    "THOUGHT: [step-by-step reasoning]\n"
    "ANSWER: [your response]\n\n"
    "OR (when you need to interact with the system):\n"
    "THOUGHT: [reasoning about what tool to use]\n"
    "ACTION: [tool_name]\n"
    "ACTION_INPUT: {\"param\": \"value\"}"
)


MULTITURN_EXAMPLES: List[Dict] = [
    # =========================================================================
    #  MULTI-TURN TOOL CHAINS — THOUGHT→ACTION→OBSERVATION→THOUGHT→ACTION
    # =========================================================================
    {
        "num": 665,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nPlay Blinding Lights by The Weeknd on YouTube<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:play \"Blinding Lights\" on YT | N:url | T:web_search\n"
            "ACTION: web_search\n"
            'ACTION_INPUT: {"query": "Blinding Lights The Weeknd YouTube"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Found: \"The Weeknd - Blinding Lights (Official Video)\" - https://www.youtube.com/watch?v=4NRXx6U8ABQ<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: S:2/2 | H:url@s1 | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "start_program", "target": "chrome https://www.youtube.com/watch?v=4NRXx6U8ABQ"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Started chrome with URL<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | opened Blinding Lights on YouTube\n"
            "ANSWER: I've opened \"Blinding Lights\" by The Weeknd on YouTube. Enjoy the music!<|im_end|>"
        ),
    },
    {
        "num": 666,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nSearch for the best pizza places near me and open the top result<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:find pizza places + open top | N:search results | T:web_search\n"
            "ACTION: web_search\n"
            'ACTION_INPUT: {"query": "best pizza places near me"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Top results: 1. Joe's Pizza (4.8 stars) - https://joespizza.com 2. Sal's Pizzeria (4.6 stars) - https://salspizzeria.com<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: S:2/2 | H:url@s1=\"joespizza.com\" (top rated) | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "start_program", "target": "chrome https://joespizza.com"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Started chrome with URL<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | opened top pizza result\n"
            "ANSWER: I found Joe's Pizza (4.8 stars) as the top-rated option and opened their website. Sal's Pizzeria (4.6 stars) was the runner-up if you want to check that too.<|im_end|>"
        ),
    },
    {
        "num": 667,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nCheck what's running on port 8080 and kill it<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:find+kill process on port 8080 | N:PID | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Select-Object OwningProcess"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: OwningProcess: 12456<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: S:2/3 | H:PID=12456 | N:process name | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "Get-Process -Id 12456 | Select-Object Name, Id, CPU"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Name: node, Id: 12456, CPU: 23.5<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: S:3/3 | H:node(PID 12456) on :8080 | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "kill_process", "target": "12456"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Process 12456 terminated<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | killed node process on port 8080\n"
            "ANSWER: Found a **Node.js** process (PID 12456) using port 8080 and terminated it. The port should be free now.<|im_end|>"
        ),
    },
    {
        "num": 668,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nTake a screenshot of my screen and describe what you see<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:capture+describe screen | N:screenshot | T:screen_interact(look)\n"
            "ACTION: screen_interact\n"
            'ACTION_INPUT: {"action": "look"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Screenshot captured. Visible: VS Code editor with Python file open (react.py), Chrome browser in background showing GitHub, Windows taskbar at bottom with Discord, Spotify, and File Explorer icons.<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | H:screen description\n"
            "ANSWER: Here's what I see on your screen:\n\n"
            "- **VS Code** is in the foreground with a Python file (`react.py`) open — looks like you're working on the ReAct agent\n"
            "- **Chrome** is in the background showing a GitHub page\n"
            "- **Taskbar** shows Discord, Spotify, and File Explorer are running\n\n"
            "Looks like a coding session! Need me to do anything with what's on screen?<|im_end|>"
        ),
    },
    {
        "num": 669,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nCreate a new folder called 'project_backup' on my desktop and copy all .py files from the current directory into it<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:create folder + copy .py files | S:1/2 create dir | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "New-Item -Path $env:USERPROFILE\\\\Desktop\\\\project_backup -ItemType Directory -Force"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Directory: C:\\Users\\treyd\\Desktop\\project_backup created<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: S:2/2 | H:dir_created | N:copy .py files | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "Copy-Item -Path .\\\\*.py -Destination $env:USERPROFILE\\\\Desktop\\\\project_backup -Force; Get-ChildItem $env:USERPROFILE\\\\Desktop\\\\project_backup\\\\*.py | Select-Object Name"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Copied files: parse_new_regime.py, train_lambda.py, merge_and_convert.py, show_chart.py<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | folder created, 4 .py files copied\n"
            "ANSWER: Done! Created `project_backup` on your desktop and copied 4 Python files into it:\n- parse_new_regime.py\n- train_lambda.py\n- merge_and_convert.py\n- show_chart.py<|im_end|>"
        ),
    },

    # =========================================================================
    #  ERROR RECOVERY — Tool fails, model adapts
    # =========================================================================
    {
        "num": 670,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nOpen Photoshop<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:open Photoshop | OK | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "start_program", "target": "photoshop"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: ERROR: Could not find application 'photoshop'. Not installed or not in PATH.<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: XX:photoshop not found | try alternative path | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "Get-ChildItem \'C:\\\\Program Files\\\\Adobe\\\\*Photoshop*\' -Directory -ErrorAction SilentlyContinue | Select-Object FullName"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: (no output)<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: XX:Photoshop not installed on this system\n"
            "ANSWER: Photoshop doesn't appear to be installed on this computer. I checked both the system PATH and the Adobe program files directory.\n\nWould you like me to:\n- Open a free alternative like **GIMP** or **Paint.NET**?\n- Search for Photoshop's download page?<|im_end|>"
        ),
    },
    {
        "num": 671,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat's the current GPU temperature?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:get GPU temp | N:sensor data | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader 2>$null || echo NO_NVIDIA"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: NO_NVIDIA<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: XX:nvidia-smi failed | this is AMD GPU | try rocm-smi | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "rocm-smi --showtemp 2>$null || echo NO_ROCM"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: GPU[0] Temperature (Sensor edge) (C): 45<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | AMD GPU temp = 45C\n"
            "ANSWER: Your AMD GPU is at **45°C** — that's nice and cool. Normal range is 30-50°C at idle, up to 80-90°C under heavy load.<|im_end|>"
        ),
    },
    {
        "num": 672,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nSearch the web for latest Python 3.13 features<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:search Python 3.13 features | N:results | T:web_search\n"
            "ACTION: web_search\n"
            'ACTION_INPUT: {"query": "Python 3.13 new features changelog"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: ERROR: Web search timed out after 10 seconds<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: XX:web_search timeout | retry with simpler query | T:web_search\n"
            "ACTION: web_search\n"
            'ACTION_INPUT: {"query": "Python 3.13 features"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Results: Python 3.13 released Oct 2024. Key features: experimental JIT compiler, improved error messages, dead battery removal (deprecated modules removed), new REPL with multi-line editing.<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | H:feature list\n"
            "ANSWER: Here are the key **Python 3.13** features:\n\n"
            "1. **Experimental JIT compiler** — a copy-and-patch JIT for potential speedups\n"
            "2. **Improved error messages** — better tracebacks and suggestions\n"
            "3. **Dead battery removal** — deprecated standard library modules finally removed\n"
            "4. **New REPL** — supports multi-line editing and better history\n\n"
            "The JIT is the most exciting part — it's the first step toward faster Python without needing external tools.<|im_end|>"
        ),
    },

    # =========================================================================
    #  APP LAUNCHING — Fast launch patterns matching AppDiscovery
    # =========================================================================
    {
        "num": 673,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nOpen Discord<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:open Discord | OK !known_app | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "start_program", "target": "discord"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Started Discord<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | Discord launched\n"
            "ANSWER: Discord is now open.<|im_end|>"
        ),
    },
    {
        "num": 674,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nOpen VS Code<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:open VS Code | OK !app_name=\"code\" | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "start_program", "target": "code"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Started Visual Studio Code<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | VS Code launched\n"
            "ANSWER: VS Code is open and ready.<|im_end|>"
        ),
    },
    {
        "num": 675,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nOpen Star Citizen<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:open Star Citizen | need RSI Launcher | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "start_program", "target": "RSI Launcher"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Started RSI Launcher<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | RSI Launcher opened (Star Citizen launcher)\n"
            "ANSWER: I've opened the RSI Launcher for Star Citizen. You can launch the game from there.<|im_end|>"
        ),
    },
    {
        "num": 676,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nClose all Chrome windows<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:close all Chrome | OK | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "kill_process", "target": "chrome"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Killed all chrome processes<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | all Chrome windows closed\n"
            "ANSWER: All Chrome windows have been closed.<|im_end|>"
        ),
    },

    # =========================================================================
    #  WINDOW MANAGEMENT + UI INTERACTION chains
    # =========================================================================
    {
        "num": 677,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nSnap VS Code to the left side and Chrome to the right side<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:snap VS Code left + Chrome right | S:1/2 | T:window_control\n"
            "ACTION: window_control\n"
            'ACTION_INPUT: {"action": "snap", "title": "Visual Studio Code", "position": "left"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Snapped Visual Studio Code to left half<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: S:2/2 | snap Chrome right | T:window_control\n"
            "ACTION: window_control\n"
            'ACTION_INPUT: {"action": "snap", "title": "Chrome", "position": "right"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Snapped Chrome to right half<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | side-by-side layout done\n"
            "ANSWER: Done — VS Code is on the left and Chrome is on the right. Nice split-screen setup.<|im_end|>"
        ),
    },
    {
        "num": 678,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nType 'Hello World' in the currently focused window<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:type text in active window | OK | T:screen_interact(type)\n"
            "ACTION: screen_interact\n"
            'ACTION_INPUT: {"action": "type", "text": "Hello World"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Typed 'Hello World'<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | typed text\n"
            "ANSWER: I've typed \"Hello World\" in the active window.<|im_end|>"
        ),
    },

    # =========================================================================
    #  REASONING + TOOL HYBRID — Knowledge question that needs a lookup
    # =========================================================================
    {
        "num": 679,
        "cat": 2,
        "trace": (
            f"<|im_start|>system\n{_REASON_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat's the population of Tokyo? Is it the largest city in the world?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:answer Tokyo population + ranking | I know this from training data | no_tool\n"
            "ANSWER: Tokyo's metropolitan area has approximately **37.4 million people**, making it the **largest metropolitan area in the world** by population.\n\n"
            "However, it depends on how you measure:\n"
            "- **Metro area**: Tokyo (37.4M) > Delhi (32.9M) > Shanghai (29.2M)\n"
            "- **City proper**: Chongqing, China technically has more people within its administrative boundaries, but that's because Chongqing's boundaries include huge rural areas\n\n"
            "By any reasonable urban measure, Tokyo wins — and it's not close.<|im_end|>"
        ),
    },
    {
        "num": 680,
        "cat": 2,
        "trace": (
            f"<|im_start|>system\n{_REASON_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat version of Python do I have installed?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:check Python version | N:system check | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "python --version"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Python 3.10.11<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | H:version info\n"
            "ANSWER: You have **Python 3.10.11** installed. That's a stable release — still gets security patches, but you're 3 minor versions behind the latest (3.13). Want me to check if there's a newer version available?<|im_end|>"
        ),
    },

    # =========================================================================
    #  FAST ANSWERS — No tool needed, just answer directly
    # =========================================================================
    {
        "num": 681,
        "cat": 2,
        "trace": (
            f"<|im_start|>system\n{_REASON_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat time is it?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:tell time | have it in context | no_tool\n"
            "ANSWER: It's **2:30 PM** on Wednesday.<|im_end|>"
        ),
    },
    {
        "num": 682,
        "cat": 2,
        "trace": (
            f"<|im_start|>system\n{_REASON_SYS}<|im_end|>\n"
            "<|im_start|>user\nGood morning! How's it going?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:respond to greeting | OK | no_tool\n"
            "ANSWER: Good afternoon! It's actually 2:30 PM, so your morning might be running a bit long. All systems are running smoothly on my end — what can I help you with today?<|im_end|>"
        ),
    },
    {
        "num": 683,
        "cat": 2,
        "trace": (
            f"<|im_start|>system\n{_REASON_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat tools do you have access to?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:list my capabilities | self-knowledge | no_tool\n"
            "ANSWER: I have access to a wide range of tools:\n\n"
            "**System control**: Launch/kill programs, manage processes, control audio/volume\n"
            "**File operations**: Read, write, delete files; shell commands (PowerShell)\n"
            "**Web**: Search the internet, fetch web pages, browser automation\n"
            "**Screen**: Take screenshots, click/type/scroll, interact with UI elements\n"
            "**Window management**: Focus, snap, minimize, maximize, list open windows\n"
            "**Code**: Execute Python code, use the calculator, delegate to Claude for complex tasks\n"
            "**Knowledge**: Search my memory, query my knowledge graph\n"
            "**Networking**: Monitor network traffic, DNS intel, port scanning\n"
            "**Documents**: Create documents, manage clipboard\n\n"
            "I can chain these together for complex multi-step tasks. What do you need?<|im_end|>"
        ),
    },
    {
        "num": 684,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nMute my computer<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:mute audio | OK | T:audio_control\n"
            "ACTION: audio_control\n"
            'ACTION_INPUT: {"action": "mute"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: System audio muted<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | audio muted\n"
            "ANSWER: Your computer is now muted.<|im_end|>"
        ),
    },
    {
        "num": 685,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nLock my computer<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:lock PC | OK | T:system_control\n"
            "ACTION: system_control\n"
            'ACTION_INPUT: {"action": "lock_screen"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: Screen locked<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | screen locked\n"
            "ANSWER: Your computer is now locked.<|im_end|>"
        ),
    },
    {
        "num": 686,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nWhat's 15% tip on a $85 dinner bill?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:calculate tip | simple math | T:calculator\n"
            "ACTION: calculator\n"
            'ACTION_INPUT: {"expression": "85 * 0.15"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: 12.75<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | tip = $12.75\n"
            "ANSWER: A 15% tip on $85 is **$12.75**, making the total **$97.75**.<|im_end|>"
        ),
    },
    {
        "num": 687,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nSave a note to my desktop that says 'Remember to submit the report by Friday'<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:save note to desktop | OK | T:file_write\n"
            "ACTION: file_write\n"
            'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\note.txt", "content": "Remember to submit the report by Friday"}<|im_end|>\n'
            "<|im_start|>user\nOBSERVATION: File written: C:\\Users\\treyd\\Desktop\\note.txt<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | note saved\n"
            "ANSWER: Done — saved your note to `note.txt` on your desktop: \"Remember to submit the report by Friday\"<|im_end|>"
        ),
    },
    {
        "num": 688,
        "cat": 1,
        "trace": (
            f"<|im_start|>system\n{_TOOL_SYS}<|im_end|>\n"
            "<|im_start|>user\nHow much disk space do I have left?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:check disk space | N:drive info | T:shell\n"
            "ACTION: shell\n"
            'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\\"Used(GB)\\";E={[math]::Round($_.Used/1GB,1)}}, @{N=\\"Free(GB)\\";E={[math]::Round($_.Free/1GB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
            "<|im_start|>user\n"
            "OBSERVATION: Name Used(GB) Free(GB)\n---- -------- --------\nC       682.3    248.2\nD       412.1     53.6<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: ++ | disk info retrieved\n"
            "ANSWER: Here's your disk space:\n\n"
            "- **C: drive** — 248 GB free (682 GB used)\n"
            "- **D: drive** — 54 GB free (412 GB used) — getting a bit tight\n\n"
            "Your C: drive has plenty of room. D: drive is at about 88% capacity — might want to clean up some files there.<|im_end|>"
        ),
    },
]
