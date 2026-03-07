"""Round 5 — Error Recovery SFT Examples (Batch 09).

Nums 4160-4179 (20 examples).
Focus: network failures, disk full, encoding errors, stale handles.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 4160: DNS resolution failure → fallback to IP
    _mt(4160, "Fetch the homepage of my internal server at devbox.local",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch devbox.local | OK | T:web_fetch S:1/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://devbox.local"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] DNS resolution failed: could not resolve hostname 'devbox.local'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS failed | XX:web_fetch(DNS can't resolve .local) | try mDNS or ask for IP | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName devbox.local -ErrorAction SilentlyContinue | Select-Object -First 1 IPAddress"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: IPAddress: 192.168.1.42<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:resolved to 192.168.1.42 | retry with IP | T:web_fetch S:2/2\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://192.168.1.42"}<|im_end|>'),

    # 4161: disk full when writing file → inform user
    _mt(4161, "Save this report to C:\\Users\\treyd\\Documents\\annual_report.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write report file | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\annual_report.txt", "content": "Annual Report 2025\\n==================\\n..."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OSError: [Errno 28] No space left on device<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:disk full | XX:file_write(no space) | check available space and report\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive C | Select-Object @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,1)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,1)}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: UsedGB  FreeGB\n------  ------\n930.2   0.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:only 100MB free on 930GB drive | cannot write until space is freed\n"
        "ANSWER: Your C: drive is virtually full — only **0.1 GB free** out of 930 GB. I can't save the report until you free up space.\n\nQuick wins to reclaim space:\n1. Empty the Recycle Bin\n2. Clear temp files: `Disk Cleanup` or `cleanmgr`\n3. Move large files (Downloads, Videos) to an external drive\n\nWant me to scan for large files that could be removed?<|im_end|>"),

    # 4162: encoding error reading file → retry with correct encoding
    _mt(4162, "Read the file data_export.csv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read CSV file | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\data_export.csv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:UTF-8 decode failed | XX:file_read(encoding mismatch) | likely UTF-16 BOM (0xff) | T:shell to detect and read\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import chardet; raw = open(\'data_export.csv\', \'rb\').read(10000); print(chardet.detect(raw))\\"" }<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: {'encoding': 'UTF-16', 'confidence': 0.99, 'language': ''}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:confirmed UTF-16 | re-read with correct encoding | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'data_export.csv\', encoding=\'utf-16\') as f:\\n    lines = f.readlines()[:20]\\nfor line in lines:\\n    print(line.rstrip())"}<|im_end|>'),

    # 4163: stale file handle on Windows → retry after delay
    _mt(4163, "Delete the temp file build_output.tmp",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete temp file | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\build_output.tmp"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] PermissionError: [WinError 32] The process cannot access the file because it is being used by another process<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file locked | XX:file_delete(locked by process) | find which process holds it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object { $_.Modules.FileName -like \'*build_output*\' } | Select-Object Id, ProcessName -ErrorAction SilentlyContinue; handle build_output.tmp 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Id  ProcessName\n--  -----------\n5124  python<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:python PID 5124 holds the file | H:need user permission to kill or wait\n"
        "ANSWER: The file `build_output.tmp` is locked by a Python process (PID 5124). To delete it, I need to either:\n1. Close that Python process first\n2. Wait until it releases the file\n\nShould I terminate PID 5124? If it's a build process, it might still be running.<|im_end|>"),

    # 4164: connection timeout on web_fetch → retry with longer timeout
    _mt(4164, "Get the API docs from https://slow-docs.example.com/api/reference",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch API docs | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://slow-docs.example.com/api/reference"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TimeoutError: Connection timed out after 10 seconds<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:timeout | XX:web_fetch(10s timeout too short) | retry with extended timeout\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://slow-docs.example.com/api/reference", "timeout": 30}<|im_end|>'),

    # 4165: calculator overflow → use code_execute instead
    _mt(4165, "What's 2^1000?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:compute 2^1000 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "2**1000"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OverflowError: Result too large for floating-point representation<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:overflow | XX:calculator(float overflow for 2^1000) | Python handles arbitrary precision | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 2**1000\\nprint(f\\"2^1000 = {result}\\")\\nprint(f\\"\\\\nDigits: {len(str(result))}\\")"}<|im_end|>'),

    # 4166: web_search returns no results → broaden query
    _mt(4166, "Search for 'Qwen2.5-14B-Instruct GGUF ROCm performance benchmarks gfx1100'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search for benchmark data | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Qwen2.5-14B-Instruct GGUF ROCm performance benchmarks gfx1100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No results found for this query.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no results | XX:web_search(too specific) | broaden query | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Qwen2.5 14B GGUF llama.cpp ROCm benchmark"}<|im_end|>'),

    # 4167: PowerShell access denied to registry → elevate or report
    _mt(4167, "Show me all the startup entries in the registry",
        "<|im_start|>assistant\n"
        "THOUGHT: G:registry startup entries | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ItemProperty HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Access to the registry key 'HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run' is denied.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:HKLM denied | XX:shell(no admin rights for HKLM) | try HKCU which doesn't need elevation | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ItemProperty HKCU:\\\\SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run | Format-List"}<|im_end|>'),

    # 4168: docker not running → inform user
    _mt(4168, "List my Docker containers",
        "<|im_start|>assistant\n"
        "THOUGHT: G:list Docker containers | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "list"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Cannot connect to the Docker daemon. Is the Docker daemon running?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Docker not running | XX:container_control(daemon not started) | try to start it\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Docker Desktop"}<|im_end|>'),

    # 4169: git push rejected (non-fast-forward) → pull first
    _mt(4169, "Push my changes to the remote",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git push | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git push origin master"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ! [rejected]        master -> master (non-fast-forward)\nerror: failed to push some refs\nhint: Updates were rejected because the remote contains work that you do not have locally.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:push rejected | XX:shell(remote has new commits) | need to pull and merge first\n"
        "ANSWER: Your push was rejected because the remote has commits you don't have locally. You need to pull first:\n\n1. `git pull origin master` — fetch and merge remote changes\n2. Resolve any merge conflicts if they arise\n3. Then push again\n\nWant me to run `git pull origin master`?<|im_end|>"),

    # 4170: screenshot tool fails on locked screen
    _mt(4170, "Take a screenshot of my screen",
        "<|im_start|>assistant\n"
        "THOUGHT: G:capture screen | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"action": "screenshot"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Screen capture failed: display session is locked or inactive<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:screen locked | XX:screen_capture(session locked) | cannot capture locked screen\n"
        "ANSWER: I can't take a screenshot because your screen session appears to be locked or inactive. Please unlock your screen first, then I'll try again.<|im_end|>"),

    # 4171: port already in use → find conflicting process
    _mt(4171, "Start a web server on port 8080",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start server on 8080 | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m http.server 8080"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OSError: [Errno 10048] Only one usage of each socket address is normally permitted<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 8080 in use | XX:shell(address already bound) | find what's using it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Select-Object LocalPort, OwningProcess, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess).ProcessName}}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: LocalPort  OwningProcess  Process\n---------  -------------  -------\n     8080          12456  java<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:java on PID 12456 using port 8080 | inform user\n"
        "ANSWER: Port 8080 is already in use by a **Java** process (PID 12456). Options:\n1. Use a different port: `python -m http.server 8081`\n2. Stop the Java process first\n\nWhich would you prefer?<|im_end|>"),

    # 4172: npm install fails with peer dependency conflict
    _mt(4172, "Install React 18 in my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install React 18 | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\project && npm install react@18 react-dom@18"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] npm ERR! ERESOLVE unable to resolve dependency tree\nnpm ERR! peer react@\"^17.0.0\" from react-scripts@4.0.3\nnpm ERR! Could not resolve dependency: react@18.3.1 from the root project<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:peer dep conflict | XX:shell(react-scripts 4.x requires React 17) | need to upgrade react-scripts too or use legacy peer deps\n"
        "ANSWER: The install failed because `react-scripts@4.0.3` requires React 17, not 18. Two options:\n\n1. **Upgrade react-scripts too** (recommended):\n   ```\n   npm install react@18 react-dom@18 react-scripts@5\n   ```\n2. **Force install** (may cause issues):\n   ```\n   npm install react@18 react-dom@18 --legacy-peer-deps\n   ```\n\nOption 1 is safer. Want me to proceed with upgrading react-scripts as well?<|im_end|>"),

    # 4173: file_read on binary file → detect and handle
    _mt(4173, "Read the file model.bin",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read model.bin | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\model.bin"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Cannot display binary file content. File size: 14.2 GB. Detected format: GGUF<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:binary file | XX:file_read(binary GGUF can't be displayed as text) | inspect metadata instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import struct; f=open(\'model.bin\',\'rb\'); magic=f.read(4); print(f\'Magic: {magic}\'); f.seek(0,2); print(f\'Size: {f.tell()/1024**3:.1f} GB\'); f.close()\\"" }<|im_end|>'),

    # 4174: clipboard empty when trying to paste
    _mt(4174, "Paste what's in my clipboard into a new file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read clipboard and save | N:clipboard contents | T:clipboard S:1/2\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [EMPTY] Clipboard is empty — no text content available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard empty | XX:clipboard(nothing to paste) | inform user\n"
        "ANSWER: Your clipboard is currently empty — there's no text content to save. Copy some text first (`Ctrl+C`), then ask me again and I'll save it to a file.<|im_end|>"),

    # 4175: shell command hangs → timeout and report
    _mt(4175, "Ping google.com 100 times",
        "<|im_start|>assistant\n"
        "THOUGHT: G:ping google 100 times | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ping google.com -n 100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Command timed out after 30 seconds. Partial output:\nPinging google.com [142.250.80.46] with 32 bytes of data:\nReply from 142.250.80.46: bytes=32 time=12ms TTL=117\nReply from 142.250.80.46: bytes=32 time=11ms TTL=117\n... (8 replies received before timeout)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:timed out | XX:shell(100 pings takes too long) | run shorter ping and report latency\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ping google.com -n 10 | Select-String -Pattern \'Average|Reply\'"}<|im_end|>'),

    # 4176: web_fetch SSL certificate error
    _mt(4176, "Fetch https://self-signed.internal.company.com/api/health",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch internal API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://self-signed.internal.company.com/api/health"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SSLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSL error | XX:web_fetch(self-signed cert) | use shell with curl -k for internal endpoint | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sk https://self-signed.internal.company.com/api/health"}<|im_end|>'),

    # 4177: code_execute import error → install missing package
    _mt(4177, "Run pandas analysis on sales_data.csv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pandas analysis | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'sales_data.csv\')\\nprint(df.describe())\\nprint(f\'\\\\nTotal revenue: ${df[\"revenue\"].sum():,.2f}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ModuleNotFoundError: No module named 'pandas'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pandas not installed | XX:code_execute(missing module) | install then retry | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install pandas -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed pandas-2.2.1 numpy-1.26.4 python-dateutil-2.9.0 pytz-2024.1 six-1.16.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pandas installed | retry analysis | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'sales_data.csv\')\\nprint(df.describe())\\nprint(f\'\\\\nTotal revenue: ${df[\"revenue\"].sum():,.2f}\')"}<|im_end|>'),

    # 4178: window_control target not found → list windows and suggest
    _mt(4178, "Move Photoshop to my second monitor",
        "<|im_start|>assistant\n"
        "THOUGHT: G:move Photoshop to monitor 2 | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "move_to_monitor", "window_name": "Adobe Photoshop", "monitor": 2}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Window not found: 'Adobe Photoshop'. No matching window title.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:window not found | XX:window_control(Photoshop not open or different title) | list open windows | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object { $_.MainWindowTitle -ne \'\' } | Select-Object ProcessName, MainWindowTitle | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName    MainWindowTitle\n-----------    ---------------\nPhotoshop      flower_edit.psd @ 100% (RGB/8)\nCode           prompts.py - sovereign - Visual Studio Code\nchrome         Google - Chrome<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found Photoshop with title 'flower_edit.psd...' | retry with actual title | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "move_to_monitor", "window_name": "flower_edit.psd", "monitor": 2}<|im_end|>'),

    # 4179: academic_search returns paywalled results → try alternative source
    _mt(4179, "Find papers on transformer attention mechanisms",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search transformer attention papers | OK | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "transformer attention mechanisms survey"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [RESULTS] 5 papers found but all behind paywall:\n1. 'A Survey of Transformers' - Tianyang Lin et al. (2022) [paywall]\n2. 'Efficient Transformers: A Survey' - Yi Tay et al. (2022) [paywall]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:all paywalled | XX:academic_search(no open access) | try arXiv directly via web_search | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "transformer attention mechanisms survey site:arxiv.org"}<|im_end|>'),
]
