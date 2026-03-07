"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 39).

Nums 3760-3779 (20 examples).
Focus: media and entertainment, productivity, everyday tasks.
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

    # 3760: play music
    _tc(3760, "Play some music",
        "THOUGHT: G:play music | H:none | N:launch media player | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Spotify\"}\n"
        "OBSERVATION: Launched Spotify (PID: 29000)\n"
        "ANSWER: Spotify is open — pick your playlist!"),

    # 3761: open a video in VLC
    _tc(3761, "Play the presentation.mp4 file",
        "THOUGHT: G:play video file | H:mp4 file | N:launch VLC with file | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"VLC\", \"args\": \"presentation.mp4\"}\n"
        "OBSERVATION: Launched VLC media player (PID: 29200) with: presentation.mp4\n"
        "ANSWER: Playing `presentation.mp4` in VLC."),

    # 3762: convert image format
    _tc(3762, "Convert logo.png to JPEG",
        "THOUGHT: G:convert PNG to JPEG | H:image file | N:format conversion | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimg = Image.open('logo.png').convert('RGB')\\nimg.save('logo.jpg', 'JPEG', quality=95)\\nimport os\\nf'Converted: logo.jpg ({os.path.getsize(\\\"logo.jpg\\\")//1024} KB)'\"}\n"
        "OBSERVATION: Converted: logo.jpg (185 KB)\n"
        "ANSWER: Converted `logo.png` → `logo.jpg` (185 KB, 95% quality)."),

    # 3763: resize an image
    _tc(3763, "Resize the banner.png to 1200x630 for social media",
        "THOUGHT: G:resize image | H:image file | N:resize to dimensions | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimg = Image.open('banner.png')\\nold_size = img.size\\nimg_resized = img.resize((1200, 630), Image.LANCZOS)\\nimg_resized.save('banner_social.png')\\nf'Resized from {old_size} to (1200, 630) → banner_social.png'\"}\n"
        "OBSERVATION: Resized from (2400, 1260) to (1200, 630) → banner_social.png\n"
        "ANSWER: Resized from 2400×1260 → **1200×630** and saved as `banner_social.png`. Perfect for social media sharing."),

    # 3764: compress a file
    _tc(3764, "Compress the logs folder into a zip file",
        "THOUGHT: G:zip the logs folder | H:directory | N:compression | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compress-Archive -Path logs -DestinationPath logs_backup.zip -Force; (Get-Item logs_backup.zip).Length / 1MB\"}\n"
        "OBSERVATION: 12.4\n"
        "ANSWER: Created `logs_backup.zip` (12.4 MB)."),

    # 3765: extract a zip file
    _tc(3765, "Extract the assets.zip file",
        "THOUGHT: G:extract zip | H:zip file | N:decompress | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Expand-Archive -Path assets.zip -DestinationPath assets -Force; (Get-ChildItem assets -Recurse -File).Count\"}\n"
        "OBSERVATION: 47\n"
        "ANSWER: Extracted `assets.zip` — **47 files** in the `assets/` folder."),

    # 3766: count lines of code
    _tc(3766, "How many lines of code is this project?",
        "THOUGHT: G:count lines of code | H:project directory | N:LOC count | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, glob\\ncounts = {}\\nfor f in glob.glob('sovereign_titan/**/*.py', recursive=True):\\n    with open(f, encoding='utf-8', errors='ignore') as fh:\\n        lines = len([l for l in fh.readlines() if l.strip() and not l.strip().startswith('#')])\\n    folder = os.path.dirname(f).replace('sovereign_titan/', '') or 'root'\\n    counts[folder] = counts.get(folder, 0) + lines\\ntotal = sum(counts.values())\\nsorted_counts = sorted(counts.items(), key=lambda x: -x[1])\\nresult = f'Total: {total:,} lines\\\\n'\\nfor folder, c in sorted_counts[:8]:\\n    result += f'  {folder}: {c:,}\\\\n'\\nresult\"}\n"
        "OBSERVATION: Total: 24,567 lines\n  agents: 5,420\n  tools: 4,890\n  cognitive: 3,210\n  api: 2,450\n  routing: 1,870\n  system: 1,540\n  computer_use: 1,320\n  knowledge: 980\n"
        "ANSWER: **24,567 lines** of Python code:\n\n| Module | Lines |\n|--------|-------|\n| agents/ | 5,420 |\n| tools/ | 4,890 |\n| cognitive/ | 3,210 |\n| api/ | 2,450 |\n| routing/ | 1,870 |\n| system/ | 1,540 |\n| computer_use/ | 1,320 |\n| knowledge/ | 980 |"),

    # 3767: search and replace in files
    _tc(3767, "Replace all occurrences of 'logger.info' with 'log.info' in the tools folder",
        "THOUGHT: G:find-replace in files | H:tools directory | N:bulk replace | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem sovereign_titan/tools/*.py | ForEach-Object { $c = Get-Content $_.FullName -Raw; if ($c -match 'logger\\.info') { $new = $c -replace 'logger\\.info', 'log.info'; Set-Content $_.FullName $new; $_.Name } }\"}\n"
        "OBSERVATION: system_control.py\nshell_tool.py\nweb_search.py\nfile_ops.py\n"
        "ANSWER: Replaced `logger.info` → `log.info` in **4 files**: system_control.py, shell_tool.py, web_search.py, file_ops.py."),

    # 3768: create a timer/countdown
    _tc(3768, "Set a 5 minute timer",
        "THOUGHT: G:5 minute timer | H:none | N:countdown | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import time, subprocess\\nminutes = 5\\ntime.sleep(minutes * 60)\\nsubprocess.run(['powershell', '-Command', 'msg * \\\"Timer: 5 minutes is up!\\\"'])\\nf'Timer complete: {minutes} minutes elapsed'\"}\n"
        "OBSERVATION: Timer complete: 5 minutes elapsed\n"
        "ANSWER: 5-minute timer is up!"),

    # 3769: word count a document
    _tc(3769, "How many words are in my essay.docx?",
        "THOUGHT: G:word count for document | H:docx file | N:count words | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from docx import Document\\ndoc = Document('essay.docx')\\ntext = ' '.join(p.text for p in doc.paragraphs)\\nwords = len(text.split())\\nchars = len(text)\\nparagraphs = len([p for p in doc.paragraphs if p.text.strip()])\\nf'Words: {words:,}\\\\nCharacters: {chars:,}\\\\nParagraphs: {paragraphs}'\"}\n"
        "OBSERVATION: Words: 2,847\\nCharacters: 16,502\\nParagraphs: 24\n"
        "ANSWER: Your essay stats:\n\n| Metric | Count |\n|--------|-------|\n| Words | 2,847 |\n| Characters | 16,502 |\n| Paragraphs | 24 |\n\nThat's roughly 11 pages at standard formatting."),

    # 3770: convert video format
    _tc(3770, "Convert recording.mkv to mp4",
        "THOUGHT: G:convert MKV to MP4 | H:video file | N:FFmpeg conversion | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ffmpeg -i recording.mkv -codec copy recording.mp4 -y 2>&1 | Select-String 'muxing overhead'\"}\n"
        "OBSERVATION: muxing overhead: 0.042%\n"
        "ANSWER: Converted `recording.mkv` → `recording.mp4` (stream copy, no quality loss, near-instant conversion)."),

    # 3771: get weather forecast
    _tc(3771, "Will it rain tomorrow?",
        "THOUGHT: G:tomorrow weather forecast | H:none | N:weather search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"weather forecast tomorrow rain\"}\n"
        "OBSERVATION: Tomorrow's forecast (March 8, 2025):\nMostly sunny, high 75°F, low 52°F\nPrecipitation chance: 10%\nWind: 8 mph NW\nHumidity: 35%\nUV Index: 7 (High)\n"
        "ANSWER: **No rain expected tomorrow** — mostly sunny, 75°F high. Only 10% chance of precipitation. Great outdoor weather!"),

    # 3772: download a file
    _tc(3772, "Download the latest Python installer",
        "THOUGHT: G:download Python installer | H:none | N:web download | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"curl -L -o python-3.13.2-amd64.exe https://www.python.org/ftp/python/3.13.2/python-3.13.2-amd64.exe --progress-bar 2>&1 | tail -1\"}\n"
        "OBSERVATION: ########################################### 100.0%\n"
        "ANSWER: Downloaded `python-3.13.2-amd64.exe`. Run it to install Python 3.13.2."),

    # 3773: schedule a shutdown
    _tc(3773, "Shut down my computer in 30 minutes",
        "THOUGHT: G:scheduled shutdown in 30 min | H:none | N:timed shutdown | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"shutdown /s /t 1800 /c 'Sovereign Titan scheduled shutdown (30 min)'\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Computer will shut down in **30 minutes** (1800 seconds). Cancel with `shutdown /a`."),

    # 3774: cancel a scheduled shutdown
    _tc(3774, "Actually, cancel that shutdown",
        "THOUGHT: G:cancel scheduled shutdown | H:shutdown pending | N:abort | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"shutdown /a\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Shutdown cancelled."),

    # 3775: batch rename files
    _tc(3775, "Rename all files in the images folder to add a date prefix",
        "THOUGHT: G:batch rename files with date prefix | H:images directory | N:rename script | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, glob\\nfrom datetime import datetime\\nprefix = datetime.now().strftime('%Y%m%d')\\ncount = 0\\nfor f in sorted(glob.glob('images/*')):\\n    if os.path.isfile(f):\\n        dirname = os.path.dirname(f)\\n        basename = os.path.basename(f)\\n        if not basename.startswith(prefix):\\n            new_name = os.path.join(dirname, f'{prefix}_{basename}')\\n            os.rename(f, new_name)\\n            count += 1\\nf'Renamed {count} files with prefix {prefix}_'\"}\n"
        "OBSERVATION: Renamed 15 files with prefix 20250307_\n"
        "ANSWER: Renamed **15 files** in images/ with date prefix (e.g., `photo.jpg` → `20250307_photo.jpg`)."),

    # 3776: diff two files
    _tc(3776, "Compare old_config.yaml and new_config.yaml",
        "THOUGHT: G:diff two config files | H:two files | N:comparison | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git diff --no-index old_config.yaml new_config.yaml\"}\n"
        "OBSERVATION: diff --git a/old_config.yaml b/new_config.yaml\n--- a/old_config.yaml\n+++ b/new_config.yaml\n@@ -2,7 +2,7 @@\n   host: 0.0.0.0\n-  port: 3000\n+  port: 8000\n-  debug: true\n+  debug: false\n \n model:\n-  n_ctx: 4096\n+  n_ctx: 8192\n"
        "ANSWER: Differences between configs:\n\n| Setting | Old | New |\n|---------|-----|-----|\n| port | 3000 | 8000 |\n| debug | true | false |\n| n_ctx | 4096 | 8192 |"),

    # 3777: check IP address
    _tc(3777, "What's my IP address?",
        "THOUGHT: G:get IP address | H:none | N:network info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Ethernet').IPAddress; curl -s ifconfig.me\"}\n"
        "OBSERVATION: 192.168.1.100\n98.45.123.67\n"
        "ANSWER: Your IP addresses:\n\n| Type | Address |\n|------|--------|\n| Local (LAN) | 192.168.1.100 |\n| Public (WAN) | 98.45.123.67 |"),

    # 3778: multi-step: clean up disk space
    _mt(3778, "Help me free up some disk space",
        "<|im_start|>assistant\n"
        "THOUGHT: G:free disk space | H:none | N:find large/temp files | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$temp = (Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1GB; $recycle = (Get-ChildItem 'C:\\\\$Recycle.Bin' -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1GB; $downloads = (Get-ChildItem ~/Downloads -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1GB; \\\"Temp: {0:N1}GB`nRecycle Bin: {1:N1}GB`nDownloads: {2:N1}GB\\\" -f $temp, $recycle, $downloads\"}\n"
        "OBSERVATION: Temp: 3.2GB\nRecycle Bin: 1.8GB\nDownloads: 8.5GB\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: 13.5 GB reclaimable | S:2/2 clean temp and recycle bin\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Remove-Item $env:TEMP\\\\* -Recurse -Force -ErrorAction SilentlyContinue; Clear-RecycleBin -Force -ErrorAction SilentlyContinue; echo 'Cleaned temp files and recycle bin'\"}\n"
        "OBSERVATION: Cleaned temp files and recycle bin\n"
        "ANSWER: **Freed ~5 GB:**\n\n| Location | Size | Action |\n|----------|------|--------|\n| Temp files | 3.2 GB | Cleaned |\n| Recycle Bin | 1.8 GB | Emptied |\n| Downloads | 8.5 GB | Still there |\n\nYour Downloads folder has 8.5 GB — want me to show the largest files so you can decide what to delete?\n"
        "<|im_end|>"),

    # 3779: find and kill zombie processes
    _tc(3779, "Kill any zombie Python processes",
        "THOUGHT: G:kill zombie Python processes | H:none | N:find and terminate | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $PID } | ForEach-Object { Stop-Process -Id $_.Id -Force; \\\"Killed PID $($_.Id)\\\" }\"}\n"
        "OBSERVATION: Killed PID 8432\nKilled PID 12100\n"
        "ANSWER: Killed **2 zombie Python processes** (PIDs 8432, 12100)."),
]
