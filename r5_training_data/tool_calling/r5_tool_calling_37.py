"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 37).

Nums 3720-3739 (20 examples).
Focus: natural conversation triggers — casual phrasings mapped to correct tools.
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

    # 3720: casual app launch
    _tc(3720, "hey can you fire up discord for me",
        "THOUGHT: G:open Discord | H:none | N:launch app | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Discord\"}\n"
        "OBSERVATION: Launched Discord (PID: 28100)\n"
        "ANSWER: Discord is open."),

    # 3721: casual volume change
    _tc(3721, "turn it down a bit, too loud",
        "THOUGHT: G:lower volume | H:none | N:reduce volume | T:audio_control\n"
        "ACTION: audio_control\n"
        "ACTION_INPUT: {\"action\": \"set_volume\", \"level\": 25}\n"
        "OBSERVATION: Volume set to 25%\n"
        "ANSWER: Turned it down to 25%."),

    # 3722: casual web search
    _tc(3722, "look up how to center a div in CSS",
        "THOUGHT: G:CSS center div | H:none | N:search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"how to center a div CSS flexbox grid\"}\n"
        "OBSERVATION: Methods to center a div:\n1. Flexbox: display:flex; justify-content:center; align-items:center\n2. Grid: display:grid; place-items:center\n3. Margin auto: margin:0 auto (horizontal only)\n4. Position absolute + transform: top:50%;left:50%;transform:translate(-50%,-50%)\n"
        "ANSWER: **Easiest ways to center a div:**\n\n```css\n/* Flexbox (recommended) */\n.parent {\n  display: flex;\n  justify-content: center;\n  align-items: center;\n}\n\n/* Grid (even simpler) */\n.parent {\n  display: grid;\n  place-items: center;\n}\n```\n\nFlexbox is the most widely used approach."),

    # 3723: casual file check
    _tc(3723, "what's in the config file",
        "THOUGHT: G:read config file | H:likely config.yaml or similar | N:read | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"config.yaml\"}\n"
        "OBSERVATION: server:\n  host: 0.0.0.0\n  port: 8000\n  debug: false\n\nmodel:\n  path: finetuned_models/qwen2.5-14b-instruct-q5_k_m.gguf\n  n_ctx: 8192\n  n_gpu_layers: -1\n  flash_attn: true\n\nlogging:\n  level: INFO\n  file: logs/titan.log\n"
        "ANSWER: Your `config.yaml`:\n\n| Section | Setting | Value |\n|---------|---------|-------|\n| Server | Host/Port | 0.0.0.0:8000 |\n| Server | Debug | false |\n| Model | File | qwen2.5-14b-instruct-q5_k_m.gguf |\n| Model | Context | 8192 tokens |\n| Model | GPU layers | All (-1) |\n| Model | Flash attn | true |\n| Logging | Level | INFO |"),

    # 3724: casual screenshot
    _tc(3724, "screenshot please",
        "THOUGHT: G:take screenshot | H:none | N:capture screen | T:screen_capture\n"
        "ACTION: screen_capture\n"
        "ACTION_INPUT: {\"region\": \"full\"}\n"
        "OBSERVATION: Screenshot saved: screenshot_20250307_160000.png (1920x1080)\n"
        "ANSWER: Screenshot saved as `screenshot_20250307_160000.png`."),

    # 3725: casual process kill
    _tc(3725, "chrome is eating all my RAM, kill it",
        "THOUGHT: G:kill Chrome | H:high RAM usage | N:terminate | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"kill\", \"target\": \"chrome\"}\n"
        "OBSERVATION: Killed 8 chrome.exe processes (freed ~1.8 GB RAM)\n"
        "ANSWER: Killed all Chrome processes — freed **1.8 GB RAM**."),

    # 3726: casual time query
    _tc(3726, "what time is it in london",
        "THOUGHT: G:London time | H:none | N:timezone lookup | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from datetime import datetime\\nimport zoneinfo\\nlon = datetime.now(zoneinfo.ZoneInfo('Europe/London'))\\nf'{lon:%I:%M %p %Z} ({lon:%A, %B %d})'\"}\n"
        "OBSERVATION: 09:45 PM GMT (Friday, March 07)\n"
        "ANSWER: It's **9:45 PM GMT** in London (Friday, March 7)."),

    # 3727: casual math
    _tc(3727, "split $247.80 four ways",
        "THOUGHT: G:split bill 4 ways | H:$247.80 | N:divide | T:calculator\n"
        "ACTION: calculator\n"
        "ACTION_INPUT: {\"expression\": \"247.80 / 4\"}\n"
        "OBSERVATION: 61.95\n"
        "ANSWER: **$61.95 each** (4 ways from $247.80)."),

    # 3728: casual code request
    _tc(3728, "write me a quick script to rename all jpg files to lowercase",
        "THOUGHT: G:rename JPG files to lowercase | H:none | N:Python script | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, glob\\ncount = 0\\nfor f in glob.glob('*.JPG') + glob.glob('*.Jpg') + glob.glob('*.JPEG'):\\n    new_name = f.lower()\\n    if f != new_name:\\n        os.rename(f, new_name)\\n        count += 1\\nf'Renamed {count} files to lowercase'\"}\n"
        "OBSERVATION: Renamed 12 files to lowercase\n"
        "ANSWER: Renamed **12 files** to lowercase (e.g., `IMG_001.JPG` → `img_001.jpg`)."),

    # 3729: casual system info
    _tc(3729, "how much ram am i using right now",
        "THOUGHT: G:current RAM usage | H:none | N:system info | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"memory\"}\n"
        "OBSERVATION: RAM Usage:\n  Total: 32,768 MB (32 GB)\n  Used: 18,432 MB (56.3%)\n  Available: 14,336 MB (43.7%)\n  Cached: 8,200 MB\n  Top consumers: chrome.exe (2.1 GB), python.exe (2.0 GB), discord.exe (890 MB)\n"
        "ANSWER: **RAM: 18.4 / 32 GB used (56%)**\n\nTop consumers:\n| Process | RAM |\n|---------|-----|\n| Chrome | 2.1 GB |\n| Python (Titan) | 2.0 GB |\n| Discord | 890 MB |\n\n14.3 GB available."),

    # 3730: casual app close
    _tc(3730, "close spotify",
        "THOUGHT: G:close Spotify | H:none | N:kill process | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"kill\", \"target\": \"spotify\"}\n"
        "OBSERVATION: Killed Spotify.exe (PID: 18432)\n"
        "ANSWER: Spotify closed."),

    # 3731: casual web browse
    _tc(3731, "take me to reddit",
        "THOUGHT: G:open Reddit | H:none | N:browser navigate | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://reddit.com\"}\n"
        "OBSERVATION: Navigated to https://reddit.com (title: Reddit - Pair into the Unknown)\n"
        "ANSWER: Reddit is open in your browser."),

    # 3732: casual copy
    _tc(3732, "copy that ip address for me: 192.168.1.100",
        "THOUGHT: G:copy IP to clipboard | H:text given | N:clipboard copy | T:clipboard\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"copy\", \"text\": \"192.168.1.100\"}\n"
        "OBSERVATION: Copied to clipboard: 192.168.1.100 (13 characters)\n"
        "ANSWER: Copied `192.168.1.100` to clipboard."),

    # 3733: casual lookup
    _tc(3733, "who made pytorch",
        "THOUGHT: G:PyTorch creator | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **PyTorch** was created by **Meta AI** (formerly Facebook AI Research). Lead developers: Adam Paszke, Sam Gross, Soumith Chintala, and Gregory Chanan. First released in 2016, open-sourced under the PyTorch Foundation (Linux Foundation) in 2022."),

    # 3734: casual diagnostic
    _tc(3734, "my internet feels slow, check it",
        "THOUGHT: G:diagnose slow internet | H:none | N:bandwidth check | T:network_monitor\n"
        "ACTION: network_monitor\n"
        "ACTION_INPUT: {\"action\": \"bandwidth\"}\n"
        "OBSERVATION: Interface: Ethernet\n  Download: 0.8 MB/s\n  Upload: 0.2 MB/s\n  Total received: 2.1 GB\n  Packet loss: 2.3%\n  Latency: 85ms (avg)\n"
        "ANSWER: Your internet **is slow** right now:\n\n| Metric | Value | Normal |\n|--------|-------|---------|\n| Download | 0.8 MB/s | ~50 MB/s |\n| Latency | 85ms | ~15ms |\n| Packet loss | 2.3% | 0% |\n\nThe 2.3% packet loss is the likely culprit. Try:\n1. Restart your router\n2. Check for background downloads\n3. Test with a different DNS (1.1.1.1)"),

    # 3735: casual file operation
    _tc(3735, "make a new folder called experiments on my desktop",
        "THOUGHT: G:create experiments folder on desktop | H:desktop path | N:create directory | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mkdir ~/Desktop/experiments\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Created `experiments` folder on your desktop."),

    # 3736: casual lock
    _tc(3736, "lock the pc im heading out",
        "THOUGHT: G:lock computer | H:none | N:lock workstation | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"lock\"}\n"
        "OBSERVATION: Workstation locked\n"
        "ANSWER: Computer locked. See you later!"),

    # 3737: casual multi-step query
    _mt(3737, "find that python decorator article I was reading and open it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find Python decorator article | H:none | N:memory search | T:memory_search S:1/2\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"Python decorator article reading\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-03-05] User was reading https://realpython.com/primer-on-python-decorators/\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: found the URL | S:2/2 open it\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://realpython.com/primer-on-python-decorators/\"}\n"
        "OBSERVATION: Navigated to https://realpython.com/primer-on-python-decorators/ (title: Primer on Python Decorators)\n"
        "ANSWER: Found it — opened the Real Python decorators article.\n"
        "<|im_end|>"),

    # 3738: casual question + direct answer
    _tc(3738, "whats a good port to run my dev server on",
        "THOUGHT: G:recommend dev server port | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: Common dev server ports:\n\n| Port | Typical Use |\n|------|-------------|\n| 3000 | React, Next.js, Create React App |\n| 4200 | Angular |\n| 5000 | Flask |\n| 5173 | Vite |\n| 8000 | Django, FastAPI, Titan |\n| 8080 | General-purpose alt HTTP |\n| 8888 | Jupyter Notebook |\n\nPick any port **above 1024** that isn't already in use. `3000` and `8000` are the most conventional."),

    # 3739: casual multi-step automation
    _mt(3739, "save what's on my screen and email it to me",
        "<|im_start|>assistant\n"
        "THOUGHT: G:screenshot then prepare for email | H:none | N:capture + clipboard | T:screen_capture S:1/2\n"
        "ACTION: screen_capture\n"
        "ACTION_INPUT: {\"region\": \"full\"}\n"
        "OBSERVATION: Screenshot saved: screenshot_20250307_161500.png (1920x1080)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: screenshot saved | S:2/2 open email with attachment\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Process 'mailto:?subject=Screenshot&body=See attached screenshot from Sovereign Titan'\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Screenshot saved as `screenshot_20250307_161500.png` and opened your email client. Attach the screenshot file from the current directory to send it.\n"
        "<|im_end|>"),
]
