"""Round 5 — Error Recovery SFT Examples (Batch 11).

Nums 4200-4219 (20 examples).
Focus: authentication errors, network interruptions, corrupt files, wrong tool correction.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4200: SSH connection refused → check service and port
    _mt(4200, "SSH into my server at 192.168.1.100",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- SSH to LAN host depends on SSH being enabled.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ssh treyd@192.168.1.100. (Risk: medium --- SSH may not be enabled, Time: fast)\n"
        "Option B: Test port 22 connectivity first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try SSH directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: SSH session or connection refused.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh treyd@192.168.1.100"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ssh: connect to host 192.168.1.100 port 22: Connection refused<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. SSH port 22 connection refused.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Scan common SSH ports (22, 2222, 8022). (Risk: low)\n"
        "Option B: Ping the host. (Risk: low)\n"
        "Selection: Option A --- check if SSH is on a non-standard port.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port scan results showing which ports are open.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "192.168.1.100", "ports": "22,2222,8022"}<|im_end|>'),

    # 4201: git clone authentication failure
    _mt(4201, "Clone the private repo at github.com/company/internal-tools",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- private repos need authentication.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Clone via HTTPS. (Risk: medium --- needs auth, Time: moderate)\n"
        "Option B: Clone via SSH. (Risk: medium --- needs key, Time: moderate)\n"
        "Selection: Option A --- try HTTPS first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Repo cloned or authentication failure.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone https://github.com/company/internal-tools.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] remote: Repository not found.\nfatal: Authentication failed for 'https://github.com/company/internal-tools.git/'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. HTTPS authentication failed for private repo.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Try SSH URL if key is configured. (Risk: medium)\n"
        "Option B: Use gh auth login. (Risk: low)\n"
        "Selection: Option A --- try SSH as fallback.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Clone via SSH succeeds if key is configured.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git clone git@github.com:company/internal-tools.git"}<|im_end|>'),

    # 4202: corrupt ZIP file → detect and report
    _mt(4202, "Extract the archive backup.zip",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- Expand-Archive is the standard ZIP tool.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Expand-Archive. (Risk: medium --- file may be corrupt, Time: fast)\n"
        "Option B: Test archive integrity first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try extraction directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Files extracted or corrupt archive error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Expand-Archive -Path C:\\\\Users\\\\treyd\\\\Downloads\\\\backup.zip -DestinationPath C:\\\\Users\\\\treyd\\\\Downloads\\\\backup -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] End of Central Directory record could not be found. The archive is corrupt or not a valid ZIP file.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Archive is invalid --- not a proper ZIP file.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check file header to identify actual format. (Risk: low)\n"
        "Option B: Try 7-Zip for better recovery. (Risk: low)\n"
        "Selection: Option A --- identify the real file format from header bytes.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: File header reveals the actual archive format.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"f=open(\'C:/Users/treyd/Downloads/backup.zip\',\'rb\'); header=f.read(4); print(f\'Header bytes: {header.hex()}\'); f.seek(0,2); print(f\'Size: {f.tell()/1024/1024:.1f} MB\'); f.close()\\"" }<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Header bytes: 52617221\nSize: 450.3 MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Header 52617221 = 'Rar!' --- it is a RAR file, not ZIP.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The file `backup.zip` is actually a **RAR archive** (not ZIP). The file extension is wrong. To extract it, you'll need a RAR extractor:\n\n1. **7-Zip** can handle RAR files: `7z x backup.zip`\n2. Or rename it: `Rename-Item backup.zip backup.rar`\n\nWant me to extract it with 7-Zip?<|im_end|>"),

    # 4203: network timeout during file download
    _mt(4203, "Download the model from https://huggingface.co/model/large-file.bin",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- large file downloads can be interrupted.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the file. (Risk: high --- 14.5GB via web_fetch, Time: very slow)\n"
        "Option B: Use curl with resume support. (Risk: low, Time: slow)\n"
        "Selection: Option A --- try web_fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Connection timeout or interruption for large file.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://huggingface.co/model/large-file.bin"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ConnectionError: Connection aborted after downloading 2.1 GB of 14.5 GB. Network connection lost.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Download interrupted at 2.1 GB of 14.5 GB.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use curl with -C for resumable download. (Risk: low)\n"
        "Option B: Use aria2 for parallel download. (Risk: low)\n"
        "Selection: Option A --- curl -C resumes from the interrupted point.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Download resumes from 2.1 GB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -L -C - -o C:\\\\Users\\\\treyd\\\\Downloads\\\\large-file.bin https://huggingface.co/model/large-file.bin --progress-bar"}<|im_end|>'),

    # 4204: wrong tool — used calculator for text task
    _mt(4204, "Count the vowels in 'supercalifragilisticexpialidocious'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.50 --- calculator cannot do string operations.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use calculator. (Risk: high --- wrong tool for strings, Time: fast)\n"
        "Option B: Use code_execute. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try calculator.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator error since it only handles arithmetic.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "count_vowels(supercalifragilisticexpialidocious)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Invalid expression: 'count_vowels' is not a recognized function. Calculator supports arithmetic only.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Calculator only supports arithmetic, not string operations.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use code_execute for string processing. (Risk: low)\n"
        "Option B: Count manually. (Risk: low)\n"
        "Selection: Option A --- Python can count vowels easily.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Vowel count and breakdown for the word.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "word = \'supercalifragilisticexpialidocious\'\\nvowels = [c for c in word if c in \'aeiou\']\\nprint(f\'Vowels: {len(vowels)} out of {len(word)} characters\')\\nprint(f\'Vowel breakdown: {dict((v, vowels.count(v)) for v in set(vowels))}\')"}<|im_end|>'),

    # 4205: browser navigation fails — page not responsive
    _mt(4205, "Navigate to the settings page in my web app",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- localhost:3000 may not be running.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Navigate to localhost:3000/settings. (Risk: medium --- server may be down, Time: fast)\n"
        "Option B: Check if server is running first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try navigation directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Settings page loads or connection refused.\n\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "http://localhost:3000/settings"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NavigationError: net::ERR_CONNECTION_REFUSED at http://localhost:3000/settings<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Connection refused --- dev server is not running.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if port 3000 is in use. (Risk: low)\n"
        "Option B: Start the dev server. (Risk: low)\n"
        "Selection: Option A --- verify the port status.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port 3000 is closed.\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "3000"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Port 3000: CLOSED (no service listening)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Port 3000 is closed --- server is not running.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Your dev server isn't running — port 3000 is closed. You need to start it first:\n\n```bash\nnpm start   # or yarn dev, depending on your project\n```\n\nOnce it's running, I'll navigate to the settings page. Want me to start it?<|im_end|>"),

    # 4206: code_execute import fails — wrong module name
    _mt(4206, "Generate a UUID",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Python uuid module is lowercase.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: import UUID (uppercase). (Risk: high --- wrong casing, Time: fast)\n"
        "Option B: import uuid (lowercase). (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt import.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: ModuleNotFoundError due to wrong case.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import UUID\\nprint(UUID.uuid4())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ModuleNotFoundError: No module named 'UUID'. Did you mean 'uuid'?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Python modules are lowercase --- 'uuid' not 'UUID'.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Fix to lowercase import. (Risk: low)\n"
        "Option B: Use os.urandom instead. (Risk: low)\n"
        "Selection: Option A --- correct the import casing.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: UUID4 generated and printed.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nprint(uuid.uuid4())"}<|im_end|>'),

    # 4207: DNS lookup for non-existent domain
    _mt(4207, "Look up the DNS records for thisdomaindoesnotexist12345.com",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- domain likely does not exist.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel lookup. (Risk: low, Time: fast)\n"
        "Option B: web_fetch to check. (Risk: low, Time: fast)\n"
        "Selection: Option A --- dns_intel is the right tool.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: NXDOMAIN --- domain does not exist.\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "thisdomaindoesnotexist12345.com", "record_type": "A"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NXDOMAIN: Domain 'thisdomaindoesnotexist12345.com' does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Domain does not exist as predicted.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The domain `thisdomaindoesnotexist12345.com` does **not exist** — it returns NXDOMAIN, meaning it's not registered with any DNS registrar. If you're trying to register it, it's available. If you expected it to exist, double-check the spelling.<|im_end|>"),

    # 4208: file_delete on read-only file
    _mt(4208, "Delete the system file C:\\Windows\\System32\\drivers\\etc\\hosts.bak",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.55 --- System32 files require admin access.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete on System32 path. (Risk: high --- protected, Time: fast)\n"
        "Option B: Use elevated PowerShell. (Risk: medium, Time: fast)\n"
        "Selection: Option A --- attempt deletion.\n\n"
        "[INTEGRITY CHECK]\n"
        "System32 is a protected directory. Verify this file should be deleted.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PermissionError --- System32 requires admin.\n\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts.bak"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] PermissionError: [WinError 5] Access is denied. File is in a protected system directory.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Access denied for System32 as expected.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: I can't delete files in `C:\\Windows\\System32` — it's a protected system directory requiring administrator privileges. To delete `hosts.bak`:\n\n1. Open PowerShell **as Administrator**\n2. Run: `Remove-Item 'C:\\Windows\\System32\\drivers\\etc\\hosts.bak'`\n\nNote: be careful modifying anything in System32. Are you sure this file should be deleted?<|im_end|>"),

    # 4209: web_fetch 403 Forbidden
    _mt(4209, "Get the content from https://api.private.com/internal/data",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.55 --- private APIs require authentication.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the URL. (Risk: medium --- may need auth, Time: fast)\n"
        "Option B: Ask for API key first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the fetch.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 403 Forbidden requiring API key.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.private.com/internal/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] 403 Forbidden. Response: {\"error\": \"API key required. Set X-API-Key header.\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. API requires X-API-Key header.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The API requires an API key in the `X-API-Key` header. Do you have an API key for `api.private.com`? If so, I can retry with the proper authentication header.<|im_end|>"),

    # 4210: PowerShell cmdlet not available on Home edition
    _mt(4210, "Enable BitLocker encryption on my D: drive",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.50 --- BitLocker is not available on Windows Home.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Enable-BitLocker on D:. (Risk: high --- may not be available, Time: fast)\n"
        "Option B: Check Windows edition first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt the command.\n\n"
        "[INTEGRITY CHECK]\n"
        "BitLocker requires Pro/Enterprise edition.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Command not recognized on Windows Home.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Enable-BitLocker -MountPoint D: -EncryptionMethod Aes256 -UsedSpaceOnly -RecoveryPasswordProtector"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Enable-BitLocker: The term 'Enable-BitLocker' is not recognized. BitLocker is not available on Windows 11 Home edition.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. BitLocker not available on Windows 11 Home.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: **BitLocker** is not available on Windows 11 Home edition — it requires Pro, Enterprise, or Education.\n\nAlternatives for drive encryption:\n1. **VeraCrypt** (free, open-source) — full disk or container encryption\n2. **Windows Device Encryption** — available on Home if your hardware supports it (Settings > Privacy & security > Device encryption)\n3. **Upgrade to Windows Pro** — includes BitLocker ($99 upgrade)\n\nWant me to check if Device Encryption is available on your hardware?<|im_end|>"),

    # 4211: container build fails — Dockerfile syntax error
    _mt(4211, "Build the Docker image from the Dockerfile",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- Dockerfile may have syntax errors.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: docker build directly. (Risk: medium --- syntax errors possible, Time: moderate)\n"
        "Option B: Validate Dockerfile first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try building directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Image built or Dockerfile parse error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && docker build -t sovereign:latest ."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Dockerfile parse error on line 5: unknown instruction: COPY--from=builder\n(Did you mean 'COPY --from=builder'?)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Missing space in 'COPY--from' (should be 'COPY --from').\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read the Dockerfile to fix the syntax. (Risk: low)\n"
        "Option B: Fix the line blindly. (Risk: medium)\n"
        "Selection: Option A --- read the file to understand context.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dockerfile contents showing the syntax error at line 5.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\Dockerfile"}<|im_end|>'),

    # 4212: web_search with empty query
    _mt(4212, "Search for...",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.10 --- query is incomplete.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: It looks like your search query got cut off. What would you like me to search for?<|im_end|>"),

    # 4213: code_execute — KeyError in dictionary
    _mt(4213, "Parse this JSON config and get the database port: {\"server\": {\"host\": \"localhost\"}}",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- config may not have a 'port' field.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Access config['server']['port']. (Risk: medium --- key may be missing, Time: fast)\n"
        "Option B: Use .get() with default. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try direct access.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port value or KeyError if missing.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nconfig = json.loads('{\\\"server\\\": {\\\"host\\\": \\\"localhost\\\"}}')\\nport = config['server']['port']\\nprint(f'Database port: {port}')\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] KeyError: 'port' — key not found in dictionary<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 'port' key does not exist in the config.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The JSON config doesn't contain a `port` field. The config only has:\n```json\n{\"server\": {\"host\": \"localhost\"}}\n```\n\nThe `port` key is missing. Common default ports:\n- PostgreSQL: 5432\n- MySQL: 3306\n- MongoDB: 27017\n- Redis: 6379\n\nDo you know which database you're configuring? I can add the correct default port.<|im_end|>"),

    # 4214: shell — process already terminated
    _mt(4214, "Kill the process with PID 12345",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.80 --- PID may not exist.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Stop-Process -Id 12345 -Force. (Risk: low, Time: instant)\n"
        "Option B: Check if process exists first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try killing directly.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Process terminated or not-found error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Process -Id 12345 -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Stop-Process: Cannot find a process with the process identifier 12345.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. PID 12345 does not exist or already terminated.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: Process **PID 12345** doesn't exist — it's either already terminated or the PID is incorrect. Want me to list running processes so you can find the right one?<|im_end|>"),

    # 4215: clipboard paste with image data
    _mt(4215, "Paste what's in my clipboard and save it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- clipboard may contain text or image.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Paste clipboard text. (Risk: medium --- may be image, Time: fast)\n"
        "Option B: Check clipboard type first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- attempt paste.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Text content or image-data notification.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Clipboard contains image data (1920x1080 bitmap), not text. Cannot paste as text.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Clipboard has image data, not text.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Save clipboard image using PIL. (Risk: low)\n"
        "Option B: Inform user. (Risk: low)\n"
        "Selection: Option A --- save the image automatically.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Image saved to Desktop as PNG.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from PIL import ImageGrab\\nimport os\\nimg = ImageGrab.grabclipboard()\\nif img:\\n    path = os.path.expanduser(\'~/Desktop/clipboard_image.png\')\\n    img.save(path)\\n    print(f\'Saved clipboard image to {path}\')\\n    print(f\'Size: {img.size}\')\\nelse:\\n    print(\'No image in clipboard\')"}<|im_end|>'),

    # 4216: external_ai provider unavailable
    _mt(4216, "Ask Claude to review this code",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- external AI services may be unavailable.\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Call Claude via external_ai. (Risk: medium --- service may be down, Time: moderate)\n"
        "Option B: Review code locally. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try Claude first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Code review from Claude or service unavailable.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review the following code for bugs and style issues."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ServiceUnavailable: Claude API is currently experiencing high traffic. Please try again later.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Claude API is overloaded.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: The Claude API is currently unavailable due to high traffic. I can perform a basic code review myself — share the code and I'll analyze it for common bugs, style issues, and potential improvements. For a more thorough AI-assisted review, we can retry Claude in a few minutes.<|im_end|>"),

    # 4217: memory_search finds no matches
    _mt(4217, "What did I say about the Kubernetes deployment last week?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.30 --- depends on stored session memory.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Search memory for recent Kubernetes discussion. (Risk: low, Time: fast)\n"
        "Option B: Search without time filter. (Risk: low, Time: fast)\n"
        "Selection: Option A --- search within last week.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Matching memories or no results.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Kubernetes deployment", "time_filter": "last_week"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: No matching memories found for 'Kubernetes deployment' in the last 7 days.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No memories found in the last week.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Broaden search without time filter. (Risk: low)\n"
        "Option B: Ask user for more context. (Risk: low)\n"
        "Selection: Option A --- search all-time for the topic.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Older memories about Kubernetes, if any.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "Kubernetes deployment"}<|im_end|>'),

    # 4218: shell — network adapter not found
    _mt(4218, "Show me the settings for my Ethernet adapter",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.70 --- adapter name may not be 'Ethernet' exactly.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Get-NetAdapter -Name 'Ethernet'. (Risk: medium --- name may differ, Time: fast)\n"
        "Option B: List all adapters first. (Risk: low, Time: fast)\n"
        "Selection: Option A --- try the common name.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Adapter settings or name-not-found error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter -Name \'Ethernet\' | Get-NetIPConfiguration"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Get-NetAdapter: No MSFT_NetAdapter objects found with property 'Name' equal to 'Ethernet'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. No adapter named 'Ethernet' exactly.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: List all network adapters. (Risk: low)\n"
        "Option B: Use wildcard search. (Risk: low)\n"
        "Selection: Option A --- show all adapter names.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List of all network adapters with names and status.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, LinkSpeed | Format-Table -AutoSize"}<|im_end|>'),

    # 4219: code_execute — circular import
    _mt(4219, "Run the module test: import sovereign_titan.agents.react",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.65 --- circular imports are a known issue in complex packages.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Import the module directly. (Risk: medium --- circular imports, Time: fast)\n"
        "Option B: Check import chain first. (Risk: low, Time: moderate)\n"
        "Selection: Option A --- try the import.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Module loaded or circular import error.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sovereign_titan.agents.react\\nprint(\'Module loaded successfully\')\\nprint(dir(sovereign_titan.agents.react))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ImportError: cannot import name 'ToolRegistry' from partially initialized module 'sovereign_titan.tools.registry' (most likely due to a circular import)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Circular import between react.py and registry.py.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state limitation directly.\n\n"
        "ANSWER: There's a **circular import** between `sovereign_titan.agents.react` and `sovereign_titan.tools.registry`. This means:\n1. `react.py` imports from `registry.py`\n2. `registry.py` imports from `react.py` (directly or transitively)\n\nThis creates an infinite loop during module initialization. Common fixes:\n1. **Move the import inside the function** that uses it (lazy import)\n2. **Extract shared code** into a third module both can import\n3. **Use TYPE_CHECKING** guard: `if TYPE_CHECKING: from .react import ...`\n\nWant me to trace the exact import chain and suggest a fix?<|im_end|>"),
]
