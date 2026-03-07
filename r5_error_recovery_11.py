"""Round 5 — Error Recovery SFT Examples (Batch 11).

Nums 4200-4219 (20 examples).
Focus: authentication errors, network interruptions, corrupt files, wrong tool correction.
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

    # 4200: SSH connection refused → check service and port
    _mt(4200, "SSH into my server at 192.168.1.100",
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSH to server | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh treyd@192.168.1.100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ssh: connect to host 192.168.1.100 port 22: Connection refused<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:connection refused | XX:shell(SSH port 22 not listening) | check if host is up and scan SSH port | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.100", "ports": "22,2222,8022"}<|im_end|>'),

    # 4201: git clone authentication failure
    _mt(4201, "Clone the private repo at github.com/company/internal-tools",
        "<|im_start|>assistant\n"
        "THOUGHT: G:clone private repo | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone https://github.com/company/internal-tools.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] remote: Repository not found.\nfatal: Authentication failed for 'https://github.com/company/internal-tools.git/'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:auth failed | XX:shell(no credentials for private repo) | try SSH URL if key is configured | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone git@github.com:company/internal-tools.git"}<|im_end|>'),

    # 4202: corrupt ZIP file → detect and report
    _mt(4202, "Extract the archive backup.zip",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract ZIP archive | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Expand-Archive -Path C:\\\\Users\\\\treyd\\\\Downloads\\\\backup.zip -DestinationPath C:\\\\Users\\\\treyd\\\\Downloads\\\\backup -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] End of Central Directory record could not be found. The archive is corrupt or not a valid ZIP file.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:corrupt ZIP | XX:shell(invalid archive) | check if it's actually a different format | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"f=open(\'C:/Users/treyd/Downloads/backup.zip\',\'rb\'); header=f.read(4); print(f\'Header bytes: {header.hex()}\'); f.seek(0,2); print(f\'Size: {f.tell()/1024/1024:.1f} MB\'); f.close()\\"" }<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Header bytes: 52617221\nSize: 450.3 MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:header 52617221 = 'Rar!' | H:it's a RAR file, not ZIP | rename and extract with correct tool\n"
        "ANSWER: The file `backup.zip` is actually a **RAR archive** (not ZIP). The file extension is wrong. To extract it, you'll need a RAR extractor:\n\n1. **7-Zip** can handle RAR files: `7z x backup.zip`\n2. Or rename it: `Rename-Item backup.zip backup.rar`\n\nWant me to extract it with 7-Zip?<|im_end|>"),

    # 4203: network timeout during file download
    _mt(4203, "Download the model from https://huggingface.co/model/large-file.bin",
        "<|im_start|>assistant\n"
        "THOUGHT: G:download large file | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://huggingface.co/model/large-file.bin"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ConnectionError: Connection aborted after downloading 2.1 GB of 14.5 GB. Network connection lost.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:download interrupted at 2.1/14.5 GB | XX:web_fetch(connection lost on large file) | use resumable download with curl/wget | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -L -C - -o C:\\\\Users\\\\treyd\\\\Downloads\\\\large-file.bin https://huggingface.co/model/large-file.bin --progress-bar"}<|im_end|>'),

    # 4204: wrong tool — used calculator for text task
    _mt(4204, "Count the vowels in 'supercalifragilisticexpialidocious'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:count vowels | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "count_vowels(supercalifragilisticexpialidocious)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Invalid expression: 'count_vowels' is not a recognized function. Calculator supports arithmetic only.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong tool | XX:calculator(can't do string ops) | need code_execute for string processing | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "word = \'supercalifragilisticexpialidocious\'\\nvowels = [c for c in word if c in \'aeiou\']\\nprint(f\'Vowels: {len(vowels)} out of {len(word)} characters\')\\nprint(f\'Vowel breakdown: {dict((v, vowels.count(v)) for v in set(vowels))}\')"}<|im_end|>'),

    # 4205: browser navigation fails — page not responsive
    _mt(4205, "Navigate to the settings page in my web app",
        "<|im_start|>assistant\n"
        "THOUGHT: G:go to settings page | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "http://localhost:3000/settings"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NavigationError: net::ERR_CONNECTION_REFUSED at http://localhost:3000/settings<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:localhost:3000 not responding | XX:browser_interact(server not running) | check if dev server is up | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "3000"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Port 3000: CLOSED (no service listening)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 3000 is closed | H:dev server is not running\n"
        "ANSWER: Your dev server isn't running — port 3000 is closed. You need to start it first:\n\n```bash\nnpm start   # or yarn dev, depending on your project\n```\n\nOnce it's running, I'll navigate to the settings page. Want me to start it?<|im_end|>"),

    # 4206: code_execute import fails — wrong module name
    _mt(4206, "Generate a UUID",
        "<|im_start|>assistant\n"
        "THOUGHT: G:generate UUID | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import UUID\\nprint(UUID.uuid4())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ModuleNotFoundError: No module named 'UUID'. Did you mean 'uuid'?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong casing | XX:code_execute(Python module names are lowercase) | fix import | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nprint(uuid.uuid4())"}<|im_end|>'),

    # 4207: DNS lookup for non-existent domain
    _mt(4207, "Look up the DNS records for thisdomaindoesnotexist12345.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS lookup | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "thisdomaindoesnotexist12345.com", "record_type": "A"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NXDOMAIN: Domain 'thisdomaindoesnotexist12345.com' does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:domain doesn't exist | XX:dns_intel(NXDOMAIN) | domain is not registered\n"
        "ANSWER: The domain `thisdomaindoesnotexist12345.com` does **not exist** — it returns NXDOMAIN, meaning it's not registered with any DNS registrar. If you're trying to register it, it's available. If you expected it to exist, double-check the spelling.<|im_end|>"),

    # 4208: file_delete on read-only file
    _mt(4208, "Delete the system file C:\\Windows\\System32\\drivers\\etc\\hosts.bak",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete hosts.bak | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts.bak"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] PermissionError: [WinError 5] Access is denied. File is in a protected system directory.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:access denied on system dir | XX:file_delete(needs admin privileges) | System32 requires elevation\n"
        "ANSWER: I can't delete files in `C:\\Windows\\System32` — it's a protected system directory requiring administrator privileges. To delete `hosts.bak`:\n\n1. Open PowerShell **as Administrator**\n2. Run: `Remove-Item 'C:\\Windows\\System32\\drivers\\etc\\hosts.bak'`\n\nNote: be careful modifying anything in System32. Are you sure this file should be deleted?<|im_end|>"),

    # 4209: web_fetch 403 Forbidden
    _mt(4209, "Get the content from https://api.private.com/internal/data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch internal API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.private.com/internal/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] 403 Forbidden. Response: {\"error\": \"API key required. Set X-API-Key header.\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:403 needs API key | XX:web_fetch(missing auth header) | need API key from user\n"
        "ANSWER: The API requires an API key in the `X-API-Key` header. Do you have an API key for `api.private.com`? If so, I can retry with the proper authentication header.<|im_end|>"),

    # 4210: PowerShell cmdlet not available on Home edition
    _mt(4210, "Enable BitLocker encryption on my D: drive",
        "<|im_start|>assistant\n"
        "THOUGHT: G:enable BitLocker | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Enable-BitLocker -MountPoint D: -EncryptionMethod Aes256 -UsedSpaceOnly -RecoveryPasswordProtector"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Enable-BitLocker: The term 'Enable-BitLocker' is not recognized. BitLocker is not available on Windows 11 Home edition.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:BitLocker not on Home | XX:shell(Windows Home doesn't include BitLocker) | suggest alternatives\n"
        "ANSWER: **BitLocker** is not available on Windows 11 Home edition — it requires Pro, Enterprise, or Education.\n\nAlternatives for drive encryption:\n1. **VeraCrypt** (free, open-source) — full disk or container encryption\n2. **Windows Device Encryption** — available on Home if your hardware supports it (Settings > Privacy & security > Device encryption)\n3. **Upgrade to Windows Pro** — includes BitLocker ($99 upgrade)\n\nWant me to check if Device Encryption is available on your hardware?<|im_end|>"),

    # 4211: container build fails — Dockerfile syntax error
    _mt(4211, "Build the Docker image from the Dockerfile",
        "<|im_start|>assistant\n"
        "THOUGHT: G:build Docker image | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && docker build -t sovereign:latest ."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Dockerfile parse error on line 5: unknown instruction: COPY--from=builder\n(Did you mean 'COPY --from=builder'?)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Dockerfile syntax error | XX:shell(missing space in COPY--from) | read and fix Dockerfile | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\Dockerfile"}<|im_end|>'),

    # 4212: web_search with empty query
    _mt(4212, "Search for...",
        "<|im_start|>assistant\n"
        "THOUGHT: G:user started a search but didn't finish | need clarification\n"
        "ANSWER: It looks like your search query got cut off. What would you like me to search for?<|im_end|>"),

    # 4213: code_execute — KeyError in dictionary
    _mt(4213, "Parse this JSON config and get the database port: {\"server\": {\"host\": \"localhost\"}}",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse JSON config for DB port | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nconfig = json.loads(\'{\\\"server\\\": {\\\"host\\\": \\\"localhost\\\"}}\\')\\nport = config[\\\"server\\\"][\\\"port\\\"]\\nprint(f\\\"Database port: {port}\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] KeyError: 'port' — key not found in dictionary<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port key missing from config | XX:code_execute(KeyError) | the config doesn't have a port field\n"
        "ANSWER: The JSON config doesn't contain a `port` field. The config only has:\n```json\n{\"server\": {\"host\": \"localhost\"}}\n```\n\nThe `port` key is missing. Common default ports:\n- PostgreSQL: 5432\n- MySQL: 3306\n- MongoDB: 27017\n- Redis: 6379\n\nDo you know which database you're configuring? I can add the correct default port.<|im_end|>"),

    # 4214: shell — process already terminated
    _mt(4214, "Kill the process with PID 12345",
        "<|im_start|>assistant\n"
        "THOUGHT: G:kill process 12345 | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 12345 -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Stop-Process: Cannot find a process with the process identifier 12345.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:PID not found | XX:shell(process doesn't exist or already terminated) | inform user\n"
        "ANSWER: Process **PID 12345** doesn't exist — it's either already terminated or the PID is incorrect. Want me to list running processes so you can find the right one?<|im_end|>"),

    # 4215: clipboard paste with image data
    _mt(4215, "Paste what's in my clipboard and save it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:paste clipboard contents | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Clipboard contains image data (1920x1080 bitmap), not text. Cannot paste as text.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard has image, not text | XX:clipboard(image data, can't paste as text) | save image instead | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from PIL import ImageGrab\\nimport os\\nimg = ImageGrab.grabclipboard()\\nif img:\\n    path = os.path.expanduser(\'~/Desktop/clipboard_image.png\')\\n    img.save(path)\\n    print(f\'Saved clipboard image to {path}\')\\n    print(f\'Size: {img.size}\')\\nelse:\\n    print(\'No image in clipboard\')"}<|im_end|>'),

    # 4216: external_ai provider unavailable
    _mt(4216, "Ask Claude to review this code",
        "<|im_start|>assistant\n"
        "THOUGHT: G:code review via Claude | OK | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review the following code for bugs and style issues."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ServiceUnavailable: Claude API is currently experiencing high traffic. Please try again later.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Claude API overloaded | XX:external_ai(service unavailable) | can do basic review myself\n"
        "ANSWER: The Claude API is currently unavailable due to high traffic. I can perform a basic code review myself — share the code and I'll analyze it for common bugs, style issues, and potential improvements. For a more thorough AI-assisted review, we can retry Claude in a few minutes.<|im_end|>"),

    # 4217: memory_search finds no matches
    _mt(4217, "What did I say about the Kubernetes deployment last week?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recall Kubernetes discussion | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Kubernetes deployment", "time_filter": "last_week"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No matching memories found for 'Kubernetes deployment' in the last 7 days.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no memory found | XX:memory_search(no match in timeframe) | broaden search | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Kubernetes deployment"}<|im_end|>'),

    # 4218: shell — network adapter not found
    _mt(4218, "Show me the settings for my Ethernet adapter",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Ethernet adapter settings | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter -Name \'Ethernet\' | Get-NetIPConfiguration"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Get-NetAdapter: No MSFT_NetAdapter objects found with property 'Name' equal to 'Ethernet'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:adapter name mismatch | XX:shell(no adapter named 'Ethernet' exactly) | list actual adapter names | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, LinkSpeed | Format-Table -AutoSize"}<|im_end|>'),

    # 4219: code_execute — circular import
    _mt(4219, "Run the module test: import sovereign_titan.agents.react",
        "<|im_start|>assistant\n"
        "THOUGHT: G:test module import | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sovereign_titan.agents.react\\nprint(\'Module loaded successfully\')\\nprint(dir(sovereign_titan.agents.react))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ImportError: cannot import name 'ToolRegistry' from partially initialized module 'sovereign_titan.tools.registry' (most likely due to a circular import)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:circular import | XX:code_execute(react→registry→react cycle) | diagnose the import chain\n"
        "ANSWER: There's a **circular import** between `sovereign_titan.agents.react` and `sovereign_titan.tools.registry`. This means:\n1. `react.py` imports from `registry.py`\n2. `registry.py` imports from `react.py` (directly or transitively)\n\nThis creates an infinite loop during module initialization. Common fixes:\n1. **Move the import inside the function** that uses it (lazy import)\n2. **Extract shared code** into a third module both can import\n3. **Use TYPE_CHECKING** guard: `if TYPE_CHECKING: from .react import ...`\n\nWant me to trace the exact import chain and suggest a fix?<|im_end|>"),
]
