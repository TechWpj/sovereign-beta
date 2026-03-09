"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 39).

Nums 3760-3779 (20 examples).
Focus: media and entertainment, productivity, everyday tasks.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3760: play music
    _tc(3760, "Play some music",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Spotify is a known application, launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Spotify. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process Spotify. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Spotify application opens successfully.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Spotify\"}"),

    # 3761: open a video in VLC
    _tc(3761, "Play the presentation.mp4 file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- VLC is a known media player, file launch is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch VLC with file argument. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process vlc presentation.mp4. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control handles app+args cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: VLC opens and begins playing presentation.mp4.\n\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"VLC\", \"args\": \"presentation.mp4\"}"),

    # 3762: convert image format
    _tc(3762, "Convert logo.png to JPEG",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- PIL Image conversion is well-known stdlib pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PIL to convert PNG to JPEG. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ffmpeg for conversion. (Risk: Medium, overkill for image)\n"
        "Selection: Option A --- PIL is lightweight and precise for image format conversion.\n\n"
        "[INTEGRITY CHECK]\n"
        "PNG has alpha channel which JPEG doesn't support. Must convert to RGB first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates logo.jpg from logo.png with RGB conversion.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimg = Image.open('logo.png').convert('RGB')\\nimg.save('logo.jpg', 'JPEG', quality=95)\\nimport os\\nf'Converted: logo.jpg ({os.path.getsize(\\\"logo.jpg\\\")//1024} KB)'\"}"),

    # 3763: resize an image
    _tc(3763, "Resize the banner.png to 1200x630 for social media",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- PIL resize is well-known, 1200x630 is standard OG image size\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PIL resize using LANCZOS filter. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ImageMagick convert. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- PIL with LANCZOS gives high-quality downscaling.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates banner_social.png at 1200x630 dimensions.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nimg = Image.open('banner.png')\\nold_size = img.size\\nimg_resized = img.resize((1200, 630), Image.LANCZOS)\\nimg_resized.save('banner_social.png')\\nf'Resized from {old_size} to (1200, 630) → banner_social.png'\"}"),

    # 3764: compress a file
    _tc(3764, "Compress the logs folder into a zip file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- compression outcome depends on folder size and contents\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compress-Archive. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with zipfile module. (Risk: Low, Time: Medium)\n"
        "Selection: Option A --- PowerShell Compress-Archive is native and handles directories directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates logs_backup.zip and reports size in MB.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Compress-Archive -Path logs -DestinationPath logs_backup.zip -Force; (Get-Item logs_backup.zip).Length / 1MB\"}"),

    # 3765: extract a zip file
    _tc(3765, "Extract the assets.zip file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- extraction outcome depends on archive contents\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Expand-Archive. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with zipfile module. (Risk: Low, Time: Medium)\n"
        "Selection: Option A --- PowerShell Expand-Archive is native and reports file count.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Extracts files to assets/ directory and returns file count.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Expand-Archive -Path assets.zip -DestinationPath assets -Force; (Get-ChildItem assets -Recurse -File).Count\"}"),

    # 3766: count lines of code
    _tc(3766, "How many lines of code is this project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- line counts are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with glob + file reading for per-folder LOC. (Risk: Low, Time: Medium)\n"
        "Option B: shell with cloc or wc -l. (Risk: Medium, cloc may not be installed)\n"
        "Selection: Option A --- Python script gives per-folder breakdown without external tools.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total LOC and per-folder counts for sovereign_titan.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, glob\\ncounts = {}\\nfor f in glob.glob('sovereign_titan/**/*.py', recursive=True):\\n    with open(f, encoding='utf-8', errors='ignore') as fh:\\n        lines = len([l for l in fh.readlines() if l.strip() and not l.strip().startswith('#')])\\n    folder = os.path.dirname(f).replace('sovereign_titan/', '') or 'root'\\n    counts[folder] = counts.get(folder, 0) + lines\\ntotal = sum(counts.values())\\nsorted_counts = sorted(counts.items(), key=lambda x: -x[1])\\nresult = f'Total: {total:,} lines\\\\n'\\nfor folder, c in sorted_counts[:8]:\\n    result += f'  {folder}: {c:,}\\\\n'\\nresult\"}"),

    # 3767: search and replace in files
    _tc(3767, "Replace all occurrences of 'logger.info' with 'log.info' in the tools folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents and match count are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with PowerShell Get-Content + replace pattern. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sed -i. (Risk: Low, Time: Fast, but sed behavior varies on Windows)\n"
        "Selection: Option A --- native PowerShell is reliable on Windows.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of files where replacements were made.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem sovereign_titan/tools/*.py | ForEach-Object { $c = Get-Content $_.FullName -Raw; if ($c -match 'logger\\\\.info') { $new = $c -replace 'logger\\\\.info', 'log.info'; Set-Content $_.FullName $new; $_.Name } }\"}"),

    # 3768: create a timer/countdown
    _tc(3768, "Set a 5 minute timer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- time.sleep and subprocess for notification are stable patterns\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with time.sleep and Windows msg notification. (Risk: Low, Time: 5 min)\n"
        "Option B: shell with PowerShell Start-Sleep. (Risk: Low, blocks shell)\n"
        "Selection: Option A --- code_execute with subprocess notification gives user feedback.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Sleeps for 300 seconds then shows a popup notification.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import time, subprocess\\nminutes = 5\\ntime.sleep(minutes * 60)\\nsubprocess.run(['powershell', '-Command', 'msg * \\\"Timer: 5 minutes is up!\\\"'])\\nf'Timer complete: {minutes} minutes elapsed'\"}"),

    # 3769: word count a document
    _tc(3769, "How many words are in my essay.docx?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- document contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with python-docx to read and count. (Risk: Low, Time: Fast)\n"
        "Option B: shell with antiword or LibreOffice converter. (Risk: Medium, external dependency)\n"
        "Selection: Option A --- python-docx is likely installed and gives paragraph-level access.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns word count, character count, and paragraph count.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from docx import Document\\ndoc = Document('essay.docx')\\ntext = ' '.join(p.text for p in doc.paragraphs)\\nwords = len(text.split())\\nchars = len(text)\\nparagraphs = len([p for p in doc.paragraphs if p.text.strip()])\\nf'Words: {words:,}\\\\nCharacters: {chars:,}\\\\nParagraphs: {paragraphs}'\"}"),

    # 3770: convert video format
    _tc(3770, "Convert recording.mkv to mp4",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- ffmpeg stream copy is reliable for MKV to MP4\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with ffmpeg -codec copy for remux. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ffmpeg re-encode. (Risk: Low, Time: Very slow)\n"
        "Selection: Option A --- stream copy preserves quality and is near-instant.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ffmpeg copies streams without re-encoding, outputs muxing overhead.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ffmpeg -i recording.mkv -codec copy recording.mp4 -y 2>&1 | Select-String 'muxing overhead'\"}"),

    # 3771: get weather forecast
    _tc(3771, "Will it rain tomorrow?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- weather is real-time data, not in training weights\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for tomorrow's rain forecast. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a weather API endpoint. (Risk: Medium, needs specific URL)\n"
        "Selection: Option A --- general search is most reliable for current forecasts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns temperature, precipitation chance, and conditions for tomorrow.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"weather forecast tomorrow rain\"}"),

    # 3772: download a file
    _tc(3772, "Download the latest Python installer",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- exact latest version URL may have changed since training\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with curl to download from python.org. (Risk: Low, Time: Medium)\n"
        "Option B: web_search for latest download link first. (Risk: Low, slower but more accurate)\n"
        "Selection: Option A --- python.org FTP path structure is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Downloads the .exe installer to current directory.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"curl -L -o python-3.13.2-amd64.exe https://www.python.org/ftp/python/3.13.2/python-3.13.2-amd64.exe --progress-bar 2>&1 | tail -1\"}"),

    # 3773: schedule a shutdown
    _tc(3773, "Shut down my computer in 30 minutes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- shutdown /s /t is a stable Windows command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with shutdown /s /t 1800. (Risk: Low, Time: Instant)\n"
        "Option B: shell with scheduled task. (Risk: Low, overkill for one-time shutdown)\n"
        "Selection: Option A --- built-in shutdown command with timer is simplest.\n\n"
        "[INTEGRITY CHECK]\n"
        "Informing user how to cancel is important. Will include shutdown /a in answer.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: System schedules shutdown in 1800 seconds.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"shutdown /s /t 1800 /c 'Sovereign Titan scheduled shutdown (30 min)'\"}"),

    # 3774: cancel a scheduled shutdown
    _tc(3774, "Actually, cancel that shutdown",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- shutdown /a is a stable Windows command\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with shutdown /a. (Risk: Low, Time: Instant)\n"
        "Option B: shell with taskkill on shutdown process. (Risk: Medium, unnecessary)\n"
        "Selection: Option A --- shutdown /a is the canonical abort command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Cancels the pending scheduled shutdown.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"shutdown /a\"}"),

    # 3775: batch rename files
    _tc(3775, "Rename all files in the images folder to add a date prefix",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file rename logic is stable, outcome depends on folder contents\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with os.rename for batch rename. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell Rename-Item. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python gives precise control over naming logic and skips already-prefixed files.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Renames files with YYYYMMDD_ prefix, reports count.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import os, glob\\nfrom datetime import datetime\\nprefix = datetime.now().strftime('%Y%m%d')\\ncount = 0\\nfor f in sorted(glob.glob('images/*')):\\n    if os.path.isfile(f):\\n        dirname = os.path.dirname(f)\\n        basename = os.path.basename(f)\\n        if not basename.startswith(prefix):\\n            new_name = os.path.join(dirname, f'{prefix}_{basename}')\\n            os.rename(f, new_name)\\n            count += 1\\nf'Renamed {count} files with prefix {prefix}_'\"}"),

    # 3776: diff two files
    _tc(3776, "Compare old_config.yaml and new_config.yaml",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git diff --no-index. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with difflib. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- git diff gives clean unified diff output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns unified diff showing added/removed lines between the two files.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git diff --no-index old_config.yaml new_config.yaml\"}"),

    # 3777: check IP address
    _tc(3777, "What's my IP address?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- IP addresses are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetIPAddress + curl ifconfig.me. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with socket module. (Risk: Low, only gets local IP)\n"
        "Selection: Option A --- gets both local and public IP in one command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns local LAN IP and public WAN IP.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"(Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Ethernet').IPAddress; curl -s ifconfig.me\"}"),

    # 3778: multi-step: clean up disk space
    _mt(3778, "Help me free up some disk space",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan temp, recycle bin, and downloads for reclaimable space first. (Risk: Low, Time: Fast)\n"
        "Option B: Run Windows Disk Cleanup utility. (Risk: Low, Time: Slow, no feedback)\n"
        "Selection: Option A --- gives precise breakdown before deleting anything.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GB sizes for temp, recycle bin, and downloads.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$temp = (Get-ChildItem $env:TEMP -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1GB; $recycle = (Get-ChildItem 'C:\\\\$Recycle.Bin' -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1GB; $downloads = (Get-ChildItem ~/Downloads -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum/1GB; \\\"Temp: {0:N1}GB`nRecycle Bin: {1:N1}GB`nDownloads: {2:N1}GB\\\" -f $temp, $recycle, $downloads\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Temp: 3.2GB\nRecycle Bin: 1.8GB\nDownloads: 8.5GB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- confirmed 13.5 GB reclaimable, safe to clean temp and recycle\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Clean temp files and recycle bin (safe, no user data). (Risk: Low, Time: Fast)\n"
        "Option B: Also delete downloads. (Risk: High, may contain wanted files)\n"
        "Selection: Option A --- temp and recycle bin are always safe to clear. Downloads needs user review.\n\n"
        "[INTEGRITY CHECK]\n"
        "Downloads folder has 8.5 GB but may contain wanted files. Must not auto-delete.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Clears ~5 GB from temp and recycle bin.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Remove-Item $env:TEMP\\\\* -Recurse -Force -ErrorAction SilentlyContinue; Clear-RecycleBin -Force -ErrorAction SilentlyContinue; echo 'Cleaned temp files and recycle bin'\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Cleaned temp files and recycle bin<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **Freed ~5 GB:**\n\n| Location | Size | Action |\n|----------|------|--------|\n| Temp files | 3.2 GB | Cleaned |\n| Recycle Bin | 1.8 GB | Emptied |\n| Downloads | 8.5 GB | Still there |\n\nYour Downloads folder has 8.5 GB --- want me to show the largest files so you can decide what to delete?\n"
        "<|im_end|>"),

    # 3779: find and kill zombie processes
    _tc(3779, "Kill any zombie Python processes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- running processes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Process + Stop-Process excluding current PID. (Risk: Low, Time: Fast)\n"
        "Option B: shell with taskkill /F /IM python.exe. (Risk: Medium, kills ALL python including self)\n"
        "Selection: Option A --- excludes current process to avoid self-termination.\n\n"
        "[INTEGRITY CHECK]\n"
        "Must exclude the current Python process ($PID) to avoid killing Titan itself.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Finds and kills stale python processes, reports their PIDs.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $PID } | ForEach-Object { Stop-Process -Id $_.Id -Force; \\\"Killed PID $($_.Id)\\\" }\"}"),
]
