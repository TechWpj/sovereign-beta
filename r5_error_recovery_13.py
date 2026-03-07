"""Round 5 — Error Recovery SFT Examples (Batch 13).

Nums 4240-4259 (20 examples).
Focus: API format mismatches, tool selection correction, multi-attempt recovery, user input validation.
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

    # 4240: code_execute — UnicodeEncodeError
    _mt(4240, "Print these emojis: 🔥🚀💻",
        "<|im_start|>assistant\n"
        "THOUGHT: G:print emojis | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "print(\'🔥🚀💻\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] UnicodeEncodeError: 'charmap' codec can't encode characters in position 0-2: character maps to <undefined><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Windows console encoding issue | XX:code_execute(charmap codec, not UTF-8) | force UTF-8 output | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sys, io\\nsys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding=\'utf-8\')\\nprint(\'🔥🚀💻\')"}<|im_end|>'),

    # 4241: shell — access denied to system process
    _mt(4241, "Show me the command line of all running processes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:process command lines | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_Process | Select-Object Name, CommandLine"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [PARTIAL] Some system processes returned null CommandLine due to insufficient privileges. Showing 45 out of 120 processes.\nName          CommandLine\n----          -----------\npython.exe    python -m sovereign_titan --api\nCode.exe      \"C:\\Users\\treyd\\AppData\\...\\Code.exe\"\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:partial results | H:75 system processes need elevation | the user's processes are visible\n"
        "ANSWER: I retrieved command lines for **45 out of 120** processes. The remaining 75 are system processes that require administrator privileges to inspect. Your user processes are all visible. Want me to filter to just your processes, or do you need the system ones too?<|im_end|>"),

    # 4242: web_fetch — connection reset by peer
    _mt(4242, "Fetch the data from https://unstable-api.example.com/data",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch API data | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://unstable-api.example.com/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ConnectionError: ('Connection aborted.', ConnectionResetError(10054, 'An existing connection was forcibly closed by the remote host'))<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:connection reset | XX:web_fetch(server dropped connection) | retry once\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://unstable-api.example.com/data", "retry_after": 2}<|im_end|>'),

    # 4243: code_execute — TypeErrors from wrong function arguments
    _mt(4243, "Sort this list: [3, 1, 'apple', 2, 'banana']",
        "<|im_start|>assistant\n"
        "THOUGHT: G:sort mixed list | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [3, 1, \'apple\', 2, \'banana\']\\nresult = sorted(data)\\nprint(result)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: '<' not supported between instances of 'str' and 'int'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:can't compare str and int | XX:code_execute(mixed types) | sort by converting to str for comparison | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [3, 1, \'apple\', 2, \'banana\']\\nnums = sorted([x for x in data if isinstance(x, int)])\\nstrs = sorted([x for x in data if isinstance(x, str)])\\nprint(f\'Numbers (sorted): {nums}\')\\nprint(f\'Strings (sorted): {strs}\')\\nprint(f\'All (nums first): {nums + strs}\')"}<|im_end|>'),

    # 4244: shell — command produces too much output
    _mt(4244, "Show me all the environment variables",
        "<|im_start|>assistant\n"
        "THOUGHT: G:list all env vars | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem Env: | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Output truncated: 850 lines exceeded maximum of 200 lines. Showing first 200 lines.\nName                           Value\n----                           -----\nALLUSERSPROFILE                C:\\ProgramData\nAPPDATA                        C:\\Users\\treyd\\AppData\\Roaming\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:output truncated | XX:shell(too many env vars for display) | count and show key ones\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$count = (Get-ChildItem Env:).Count; echo \\"Total: $count environment variables\\"; echo \\"\\nKey variables:\\"; echo \\"PATH entries: $(($env:PATH -split \';\').Count)\\"; echo \\"PYTHON: $(python --version 2>&1)\\"; echo \\"HOME: $env:USERPROFILE\\"; echo \\"TEMP: $env:TEMP\\""}<|im_end|>'),

    # 4245: file_read — file with special characters in name
    _mt(4245, "Read the file report (final) v2.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read file with special chars | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Documents\\\\report (final) v2.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] FileNotFoundError: File not found at 'C:\\Users\\treyd\\Documents\\report (final) v2.txt'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file not found | XX:file_read(path may be wrong or file renamed) | search for it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\Documents -Filter \'*report*final*\' -File -ErrorAction SilentlyContinue | Select-Object Name, FullName"}<|im_end|>'),

    # 4246: calculator — parentheses mismatch
    _mt(4246, "Calculate ((5 + 3) * (2 + 1)",
        "<|im_start|>assistant\n"
        "THOUGHT: G:calculate expression | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "((5 + 3) * (2 + 1)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SyntaxError: unmatched '(' — 2 opening parentheses but only 1 closing<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:missing closing paren | XX:calculator(syntax error) | fix expression | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "((5 + 3) * (2 + 1))"}'),

    # 4247: shell — npm ci vs npm install
    _mt(4247, "Install the project dependencies exactly as in the lock file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install exact deps from lockfile | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm ci"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] npm ERR! The `npm ci` command can only install with an existing package-lock.json.\nnpm ERR! No package-lock.json found.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no lock file | XX:shell(npm ci requires package-lock.json) | generate lock file first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm install && echo \'Created package-lock.json and installed dependencies\'"}<|im_end|>'),

    # 4248: web_fetch — response is not JSON
    _mt(4248, "Get the JSON data from https://api.example.com/export",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch JSON export | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/export"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Response Content-Type is text/csv, not application/json.\nid,name,email\n1,Alice,alice@example.com\n2,Bob,bob@example.com\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:response is CSV not JSON | H:API returned CSV format | convert to JSON if needed | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv, json, io\\ncsv_data = \\\"id,name,email\\\\n1,Alice,alice@example.com\\\\n2,Bob,bob@example.com\\\"\\nreader = csv.DictReader(io.StringIO(csv_data))\\ndata = list(reader)\\nprint(json.dumps(data, indent=2))"}<|im_end|>'),

    # 4249: code_execute — import error due to virtual environment
    _mt(4249, "Import and use the torch library",
        "<|im_start|>assistant\n"
        "THOUGHT: G:use PyTorch | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import torch\\nprint(f\'PyTorch version: {torch.__version__}\')\\nprint(f\'CUDA available: {torch.cuda.is_available()}\')\\nprint(f\'Device count: {torch.cuda.device_count()}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ModuleNotFoundError: No module named 'torch'. Note: torch is installed in virtual environment 'apa_env' but code_execute is using the system Python.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:torch in venv but running system Python | XX:code_execute(wrong Python env) | use venv Python | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "C:\\\\Users\\\\treyd\\\\apa_env\\\\Scripts\\\\python.exe -c \\"import torch; print(f\'PyTorch: {torch.__version__}\'); print(f\'CUDA: {torch.cuda.is_available()}\'); print(f\'Devices: {torch.cuda.device_count()}\')\\""}<|im_end|>'),

    # 4250: shell — WSL not installed
    _mt(4250, "Run this Linux command: lsb_release -a",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run Linux command | need WSL | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl lsb_release -a"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] The Windows Subsystem for Linux has not been enabled. Please install WSL using: wsl --install<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:WSL not installed | XX:shell(WSL not enabled) | offer Windows equivalent or WSL install\n"
        "ANSWER: WSL (Windows Subsystem for Linux) isn't installed on your system. Options:\n\n1. **Install WSL**: Run `wsl --install` in an elevated PowerShell (installs Ubuntu by default)\n2. **Use Windows equivalent**: `Get-ComputerInfo | Select-Object OsName, OsVersion, WindowsBuildLabEx`\n\nWant me to show system info with the Windows command instead?<|im_end|>"),

    # 4251: web_search — special characters in query
    _mt(4251, "Search for 'C++ std::vector<int> performance vs std::array'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:C++ performance comparison | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "C++ std::vector<int> performance vs std::array"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Invalid query: angle brackets '<' and '>' are not allowed in search queries.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:special chars blocked | XX:web_search(angle brackets invalid) | escape or rephrase | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "C++ vector vs array performance benchmark comparison"}<|im_end|>'),

    # 4252: file_write — path too long on Windows
    _mt(4252, "Save the output to a deeply nested directory",
        "<|im_start|>assistant\n"
        "THOUGHT: G:save to nested path | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output\\\\data\\\\processed\\\\2024\\\\march\\\\week1\\\\batch_processing_results\\\\model_evaluation\\\\final_output\\\\detailed_analysis_report_with_comprehensive_metrics_and_visualizations.json", "content": "{}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OSError: [WinError 206] The filename or extension is too long. Windows MAX_PATH is 260 characters.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:path too long | XX:file_write(exceeds 260 char Windows limit) | use shorter path | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output\\\\analysis_report.json", "content": "{}"}<|im_end|>'),

    # 4253: code_execute — infinite loop detected
    _mt(4253, "Run: while True: pass",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run while True loop | this will hang | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "while True: pass"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ExecutionTimeout: Code execution exceeded 30-second time limit. Process terminated.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:timed out as expected | XX:code_execute(infinite loop) | explain to user\n"
        "ANSWER: The code `while True: pass` creates an **infinite loop** — it runs forever doing nothing. The execution was terminated after the 30-second timeout. Did you intend to write a loop with an exit condition? For example:\n```python\nwhile True:\n    user_input = input(\"Enter command: \")\n    if user_input == \"quit\":\n        break\n```<|im_end|>"),

    # 4254: shell — Python script error in child process
    _mt(4254, "Run the training script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run training script | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python train_specialist.py --role combined"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Traceback (most recent call last):\n  File \"train_specialist.py\", line 15, in <module>\n    from transformers import AutoModelForCausalLM\nModuleNotFoundError: No module named \'transformers\'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:transformers not installed | XX:shell(missing dependency) | this is a training script meant for Lambda Labs GPU server, not local\n"
        "ANSWER: The training script requires the `transformers` library, which isn't installed locally. This script is designed to run on a **Lambda Labs GPU server** (NVIDIA A100/H100), not on your local machine with AMD GPU.\n\nTo use it:\n1. Upload the script and training data to Lambda Labs\n2. Install dependencies there: `pip install transformers peft trl datasets`\n3. Run with CUDA GPU access\n\nWant me to prepare the training data files for upload instead?<|im_end|>"),

    # 4255: browser_interact — navigation timeout
    _mt(4255, "Open the slow-loading report page",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open report page | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "navigate", "url": "http://localhost:3000/reports/annual"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] NavigationTimeout: Page did not finish loading within 30 seconds. Page partially loaded.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:page load timeout | XX:browser_interact(slow page) | check if server is responding | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest http://localhost:3000/api/health -TimeoutSec 5 -ErrorAction SilentlyContinue | Select-Object StatusCode, StatusDescription"}<|im_end|>'),

    # 4256: dns_intel — invalid domain format
    _mt(4256, "Check DNS for http://example.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS lookup | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "http://example.com", "record_type": "A"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Invalid domain: 'http://example.com' — provide domain name only, not a URL. Remove the protocol prefix.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:passed URL instead of domain | XX:dns_intel(needs bare domain) | strip protocol | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "example.com", "record_type": "A"}<|im_end|>'),

    # 4257: container_control — insufficient disk space for image
    _mt(4257, "Pull the TensorFlow GPU Docker image",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pull TF GPU image | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "pull", "image": "tensorflow/tensorflow:latest-gpu"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] write /var/lib/docker: no space left on device. Docker image requires 8.5 GB but only 2.1 GB available in Docker data root.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Docker disk full | XX:container_control(no space) | clean up Docker resources | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker system df; echo \'---\'; echo \'Reclaimable:\'; docker system prune --dry-run 2>$null"}<|im_end|>'),

    # 4258: clipboard — access denied on remote desktop
    _mt(4258, "Copy this text to clipboard: Hello World",
        "<|im_start|>assistant\n"
        "THOUGHT: G:copy to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "copy", "text": "Hello World"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ClipboardError: Failed to access clipboard. This may be due to a remote desktop session or locked desktop.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard access failed | XX:clipboard(RDP or session issue) | save to file as workaround\n"
        "ANSWER: Clipboard access failed — this usually happens in remote desktop sessions where clipboard sharing is disabled. I've saved the text to a file instead:\n\nAlternative: I can write it to a temp file that you can open and copy from manually. Want me to do that?<|im_end|>"),

    # 4259: shell — PowerShell module not available
    _mt(4259, "Get the Active Directory user list",
        "<|im_start|>assistant\n"
        "THOUGHT: G:AD user list | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ADUser -Filter * | Select-Object Name, SamAccountName, Enabled | Format-Table"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Get-ADUser: The term 'Get-ADUser' is not recognized. The ActiveDirectory module is not installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:AD module not installed | XX:shell(no Active Directory PowerShell module) | not a domain controller\n"
        "ANSWER: The Active Directory PowerShell module isn't installed. This is normal for non-domain machines or Windows Home/Pro without RSAT tools.\n\nTo get AD cmdlets, install RSAT:\n```powershell\nAdd-WindowsCapability -Online -Name Rsat.ActiveDirectory.DS-LDS.Tools\n```\n\nAlternatively, if you just need local user accounts:\n```powershell\nGet-LocalUser | Select-Object Name, Enabled, LastLogon\n```\n\nWant me to list local users instead?<|im_end|>"),
]
