"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 37).

Nums 3720-3739 (20 examples).
Focus: natural conversation triggers --- casual phrasings mapped to correct tools.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3720: casual app launch
    _tc(3720, "hey can you fire up discord for me",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a common app, launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Discord. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control is the dedicated app launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord launches with a PID.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Discord"}'),

    # 3721: casual volume change
    _tc(3721, "turn it down a bit, too loud",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- volume adjustment is a standard audio action\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control set_volume to a lower level (25%). (Risk: Low, Time: Instant)\n"
        "Option B: audio_control with relative decrease. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- set_volume with explicit level is predictable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Volume set to 25%.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "set_volume", "level": 25}'),

    # 3722: casual web search
    _tc(3722, "look up how to center a div in CSS",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- CSS centering methods are well-known but evolve\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for CSS centering techniques. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, methods are stable)\n"
        "Selection: Option A --- web_search provides the most current best practices.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns flexbox, grid, and margin:auto centering methods.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "how to center a div CSS flexbox grid"}'),

    # 3723: casual file check
    _tc(3723, "what's in the config file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- config file contents are user-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read config.yaml. (Risk: Low, Time: Instant)\n"
        "Option B: shell type config.yaml. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns YAML content with server, model, and logging configuration.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.yaml"}'),

    # 3724: casual screenshot
    _tc(3724, "screenshot please",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen content is live visual data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture full region. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell screenshot script. (Risk: Medium, more complex)\n"
        "Selection: Option A --- screen_capture is purpose-built for screenshots.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Saves a full-resolution PNG screenshot.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}'),

    # 3725: casual process kill
    _tc(3725, "chrome is eating all my RAM, kill it",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- process termination is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill chrome. (Risk: Low, Time: Instant)\n"
        "Option B: shell taskkill /IM chrome.exe /F. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control handles multi-process apps like Chrome.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: All Chrome processes killed, freed ~1-2 GB RAM.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "chrome"}'),

    # 3726: casual time query
    _tc(3726, "what time is it in london",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with zoneinfo for London time. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for London time. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- code_execute with zoneinfo is instant and exact.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current London time in 12-hour format with timezone.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nimport zoneinfo\\nlon = datetime.now(zoneinfo.ZoneInfo(\'Europe/London\'))\\nf\'{lon:%I:%M %p %Z} ({lon:%A, %B %d})\'"}'),

    # 3727: casual math
    _tc(3727, "split $247.80 four ways",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- division is basic arithmetic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator 247.80 / 4. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer from mental math. (Risk: Low, but calculator is exact)\n"
        "Selection: Option A --- calculator guarantees precision.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns 61.95.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "247.80 / 4"}'),

    # 3728: casual code request
    _tc(3728, "write me a quick script to rename all jpg files to lowercase",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- file renaming with glob is standard Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with os.rename and glob for JPG files. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell Rename-Item. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- code_execute provides Python script user can reuse.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Renames all .JPG/.Jpg/.JPEG files to lowercase equivalents.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import os, glob\\ncount = 0\\nfor f in glob.glob(\'*.JPG\') + glob.glob(\'*.Jpg\') + glob.glob(\'*.JPEG\'):\\n    new_name = f.lower()\\n    if f != new_name:\\n        os.rename(f, new_name)\\n        count += 1\\nf\'Renamed {count} files to lowercase\'"}'),

    # 3729: casual system info
    _tc(3729, "how much ram am i using right now",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- RAM usage is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map memory query. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-Process | Measure-Object. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_map memory gives formatted usage with top consumers.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total, used, available RAM with top consuming processes.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "memory"}'),

    # 3730: casual app close
    _tc(3730, "close spotify",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- process kill is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control kill spotify. (Risk: Low, Time: Instant)\n"
        "Option B: window_control close Spotify. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- system_control kill ensures full termination.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify.exe terminated.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "kill", "target": "spotify"}'),

    # 3731: casual web browse
    _tc(3731, "take me to reddit",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Reddit URL is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact navigate to reddit.com. (Risk: Low, Time: Fast)\n"
        "Option B: system_control launch with URL. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- browser_interact is the dedicated browser tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser navigates to Reddit homepage.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://reddit.com"}'),

    # 3732: casual copy
    _tc(3732, "copy that ip address for me: 192.168.1.100",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- clipboard copy is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy with the IP text. (Risk: Low, Time: Instant)\n"
        "Option B: shell Set-Clipboard. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- clipboard tool is purpose-built for copy/paste.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: IP address copied to system clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "192.168.1.100"}'),

    # 3733: casual lookup
    _tc(3733, "who made pytorch",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- PyTorch history is well-documented stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for PyTorch history. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **PyTorch** was created by **Meta AI** (formerly Facebook AI Research). Lead developers: Adam Paszke, Sam Gross, Soumith Chintala, and Gregory Chanan. First released in 2016, open-sourced under the PyTorch Foundation (Linux Foundation) in 2022."),

    # 3734: casual diagnostic
    _tc(3734, "my internet feels slow, check it",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- network performance is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: network_monitor bandwidth check. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ping/tracert. (Risk: Low, Time: Slower, less comprehensive)\n"
        "Selection: Option A --- network_monitor provides structured bandwidth metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns download/upload speed, packet loss, and latency.\n\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "bandwidth"}'),

    # 3735: casual file operation
    _tc(3735, "make a new folder called experiments on my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- mkdir is a standard filesystem operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell mkdir ~/Desktop/experiments. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with os.makedirs. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- shell mkdir is the simplest approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created at ~/Desktop/experiments.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "mkdir ~/Desktop/experiments"}'),

    # 3736: casual lock
    _tc(3736, "lock the pc im heading out",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- lock workstation is standard\n"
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

    # 3737: casual multi-step query
    _mt(3737, "find that python decorator article I was reading and open it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user's reading history is episodic data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for Python decorator article, then open it. (Risk: Low, Time: Moderate)\n"
        "Option B: web_search for Python decorator articles. (Risk: Medium, may not find the specific one)\n"
        "Selection: Option A --- memory_search retrieves the exact URL from stored history.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not guess the URL.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memory with the article URL.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Python decorator article reading"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Memories found:\n1. [2025-03-05] User was reading https://realpython.com/primer-on-python-decorators/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- found the URL, browser navigation is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: browser_interact navigate to the URL. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process with URL. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- browser_interact is the dedicated browser tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Browser opens the Real Python decorators article.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "https://realpython.com/primer-on-python-decorators/"}<|im_end|>'),

    # 3738: casual question + direct answer
    _tc(3738, "whats a good port to run my dev server on",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- common dev ports are well-established conventions\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for dev server ports. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- port conventions are stable and well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Common dev server ports:\n\n"
        "| Port | Typical Use |\n"
        "|------|-------------|\n"
        "| 3000 | React, Next.js, Create React App |\n"
        "| 4200 | Angular |\n"
        "| 5000 | Flask |\n"
        "| 5173 | Vite |\n"
        "| 8000 | Django, FastAPI, Titan |\n"
        "| 8080 | General-purpose alt HTTP |\n"
        "| 8888 | Jupyter Notebook |\n\n"
        "Pick any port **above 1024** that isn't already in use. `3000` and `8000` are the most conventional."),

    # 3739: casual multi-step automation
    _mt(3739, "save what's on my screen and email it to me",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- screen content is live visual data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture then shell to open mail client with attachment. (Risk: Low, Time: Moderate)\n"
        "Option B: screen_capture then clipboard. (Risk: Low, but doesn't email)\n"
        "Selection: Option A --- two-step: capture then open email client.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Saves a full-resolution PNG screenshot.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Screenshot saved: screenshot_20250307_161500.png (1920x1080)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- mailto: protocol opens default email client\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Start-Process with mailto: link. (Risk: Low, Time: Fast)\n"
        "Option B: browser_interact to open webmail. (Risk: Medium, don't know which email provider)\n"
        "Selection: Option A --- mailto: opens whatever email client is configured.\n\n"
        "[INTEGRITY CHECK]\n"
        "User will need to manually attach the screenshot file to the email.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Email client opens with pre-filled subject line.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Process \'mailto:?subject=Screenshot&body=See attached screenshot from Sovereign Titan\'"}<|im_end|>'),
]
