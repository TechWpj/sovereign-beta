"""Round 5 — Error Recovery SFT Examples (Batch 12).

Nums 4220-4239 (20 examples).
Focus: timeout handling, partial success recovery, environment mismatches, graceful degradation.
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

    # 4220: pip install version conflict
    _mt(4220, "Install tensorflow",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install tensorflow | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install tensorflow"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ERROR: Could not find a version that satisfies the requirement tensorflow\nERROR: No matching distribution found for tensorflow\nNote: Python 3.13 is not yet supported by tensorflow.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:TF not available for Python 3.13 | XX:shell(no compatible wheel) | check supported versions\n"
        "ANSWER: TensorFlow doesn't support **Python 3.13** yet. Options:\n1. **Use a compatible Python version** (3.9-3.12) in a virtual environment:\n   ```\n   py -3.12 -m venv tf_env\n   tf_env\\Scripts\\activate\n   pip install tensorflow\n   ```\n2. **Use PyTorch** instead (usually supports newer Python versions faster)\n3. **Install tf-nightly** which may have early 3.13 support:\n   ```\n   pip install tf-nightly\n   ```\n\nWhich approach would you prefer?<|im_end|>"),

    # 4221: git stash apply conflict
    _mt(4221, "Apply my stashed changes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:apply git stash | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git stash apply"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] CONFLICT (content): Merge conflict in sovereign_titan/cli/entry.py\nAuto-merging sovereign_titan/cli/entry.py failed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:stash apply conflicted | XX:shell(stash changes clash with current branch) | show conflicts | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --name-only --diff-filter=U && echo \'---Conflict markers:\' && Select-String -Path sovereign_titan/cli/entry.py -Pattern \'<<<<<<<|=======|>>>>>>>\' | Select-Object LineNumber, Line"}<|im_end|>'),

    # 4222: code_execute — file not found
    _mt(4222, "Read and analyze config.yaml",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read config.yaml | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import yaml\\nwith open(\'config.yaml\') as f:\\n    config = yaml.safe_load(f)\\nfor key, value in config.items():\\n    print(f\'{key}: {value}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] FileNotFoundError: [Errno 2] No such file or directory: 'config.yaml'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file not found | XX:code_execute(config.yaml not in current dir) | search for it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter \'config.yaml\' -File -ErrorAction SilentlyContinue | Select-Object FullName"}<|im_end|>'),

    # 4223: docker exec fails — container not running
    _mt(4223, "Run a command inside my web container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:exec into container | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker exec -it web-app ls /app"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Error response from daemon: Container web-app is not running<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:container stopped | XX:shell(container exists but not running) | start it first | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker start web-app && docker exec web-app ls /app"}<|im_end|>'),

    # 4224: shell — path with spaces fails
    _mt(4224, "List the files in Program Files",
        "<|im_start|>assistant\n"
        "THOUGHT: G:list Program Files | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Program Files | Select-Object Name -First 20"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Get-ChildItem: Cannot find path 'C:\\Program' because it does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:path with spaces | XX:shell(space in path not quoted) | re-run with quotes | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem \'C:\\\\Program Files\' | Select-Object Name -First 20"}<|im_end|>'),

    # 4225: web_fetch returns truncated response
    _mt(4225, "Get the full API documentation from https://docs.api.com/reference",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch API docs | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://docs.api.com/reference"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Response truncated: received 50,000 characters (max: 10,000 displayed). Showing first 10,000 characters only.\n\n# API Reference\n## Authentication\nAll endpoints require Bearer token...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:response truncated | XX:web_fetch(doc too large) | extract specific sections | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://docs.api.com/reference", "extract": "endpoints and parameters only"}<|im_end|>'),

    # 4226: code_execute — wrong Python version syntax
    _mt(4226, "Use match/case to parse this command",
        "<|im_start|>assistant\n"
        "THOUGHT: G:use match/case pattern matching | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "command = \'open discord\'\\nmatch command.split():\\n    case [\'open\', app]:\\n        print(f\'Opening {app}\')\\n    case [\'close\', app]:\\n        print(f\'Closing {app}\')\\n    case _:\\n        print(\'Unknown command\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SyntaxError: invalid syntax (line 2). Note: match/case requires Python 3.10+. Current Python: 3.9.7<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python 3.9 doesn't support match/case | XX:code_execute(syntax needs 3.10+) | use if/elif equivalent | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "command = \'open discord\'\\nparts = command.split()\\nif len(parts) == 2 and parts[0] == \'open\':\\n    print(f\'Opening {parts[1]}\')\\nelif len(parts) == 2 and parts[0] == \'close\':\\n    print(f\'Closing {parts[1]}\')\\nelse:\\n    print(\'Unknown command\')"}'),

    # 4227: shell — git rebase onto wrong branch
    _mt(4227, "Rebase my feature branch onto main",
        "<|im_start|>assistant\n"
        "THOUGHT: G:rebase onto main | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git rebase main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] fatal: invalid upstream 'main'. The branch 'main' does not exist locally.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:main doesn't exist locally | XX:shell(no local main branch) | check available branches | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git branch -a | Select-Object -First 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: * feature/training-data\n  master\n  remotes/origin/main\n  remotes/origin/master<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:local branch is 'master', remote has 'main' | H:need to fetch origin/main or use master\n"
        "ANSWER: Your local default branch is `master`, not `main`. The remote has both `origin/main` and `origin/master`. Options:\n\n1. **Rebase onto local master**: `git rebase master`\n2. **Rebase onto remote main**: `git fetch origin && git rebase origin/main`\n\nWhich would you like?<|im_end|>"),

    # 4228: file_write — disk quota exceeded
    _mt(4228, "Save this large dataset to output.json",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write large JSON | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output.json", "content": "[large dataset content...]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] OSError: OneDrive storage quota exceeded. Available: 23 MB, Required: 850 MB.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:OneDrive quota full | XX:file_write(storage limit exceeded) | save to local drive instead | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\Desktop\\\\output.json", "content": "[large dataset content...]"}<|im_end|>'),

    # 4229: container — image architecture mismatch
    _mt(4229, "Run the ARM-based container image",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "arm64v8/nginx:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] exec format error: the image is built for linux/arm64 but this system is linux/amd64.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:architecture mismatch | XX:container_control(ARM image on AMD64 host) | use correct arch | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "nginx:latest"}<|im_end|>'),

    # 4230: web_search API key expired
    _mt(4230, "Search for ROCm 7.1 installation guide",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search ROCm installation | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "ROCm 7.1 installation guide Windows"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] AuthenticationError: API key has expired. Please renew your search API credentials.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:search API key expired | XX:web_search(auth failure) | try web_fetch for known URL instead | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://rocm.docs.amd.com/en/latest/deploy/windows/quick_start.html"}<|im_end|>'),

    # 4231: code_execute — timezone import error
    _mt(4231, "What time is it in Tokyo right now?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:current time in Tokyo | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nimport pytz\\ntokyo = pytz.timezone(\'Asia/Tokyo\')\\nnow = datetime.now(tokyo)\\nprint(f\'Tokyo time: {now.strftime(\\\"%Y-%m-%d %H:%M:%S %Z\\\")}\')"}' "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ModuleNotFoundError: No module named 'pytz'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pytz not installed | XX:code_execute(missing pytz) | use stdlib zoneinfo (Python 3.9+) | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nfrom zoneinfo import ZoneInfo\\ntokyo = ZoneInfo(\'Asia/Tokyo\')\\nnow = datetime.now(tokyo)\\nprint(f\'Tokyo time: {now.strftime(\\\"%Y-%m-%d %H:%M:%S %Z\\\")}\')"}'),

    # 4232: shell — service start fails due to dependency
    _mt(4232, "Start the MongoDB service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start MongoDB service | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Service MongoDB"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Start-Service: Service 'MongoDB Server (MongoDB)' cannot be started due to the following error: Cannot start service MongoDB on computer '.'. The service did not respond to the start request in a timely fashion.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:service start timeout | XX:shell(MongoDB didn't start in time) | check logs for root cause | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content \'C:\\\\Program Files\\\\MongoDB\\\\Server\\\\7.0\\\\log\\\\mongod.log\' -Tail 20 -ErrorAction SilentlyContinue; Get-WinEvent -FilterHashtable @{LogName=\'Application\'; ProviderName=\'MongoDB\'; StartTime=(Get-Date).AddMinutes(-5)} -MaxEvents 5 -ErrorAction SilentlyContinue | Select-Object Message"}<|im_end|>'),

    # 4233: calculator — invalid expression syntax
    _mt(4233, "Calculate 15% of 230",
        "<|im_start|>assistant\n"
        "THOUGHT: G:15% of 230 | OK | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "15% of 230"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] SyntaxError: invalid expression. Use arithmetic operators (*, /, +, -, **, %). '%' is the modulo operator, not percentage.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong syntax | XX:calculator(% means modulo, not percentage) | convert to multiplication | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "0.15 * 230"}<|im_end|>'),

    # 4234: shell — npm script not found
    _mt(4234, "Run the dev server with npm",
        "<|im_start|>assistant\n"
        "THOUGHT: G:npm dev server | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm run dev"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] npm ERR! Missing script: \"dev\"\nnpm ERR! Available scripts: start, build, test, lint<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no 'dev' script | XX:shell(script name wrong) | 'start' is available | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm run start"}<|im_end|>'),

    # 4235: browser_interact — element obscured by popup
    _mt(4235, "Click the login button on the page",
        "<|im_start|>assistant\n"
        "THOUGHT: G:click login button | OK | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "Login"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ElementClickInterceptedError: Element 'Login' is not clickable at point (500, 300). Another element <div class=\"cookie-banner\"> would receive the click.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:cookie banner blocking | XX:browser_interact(popup overlay blocking click) | dismiss cookie banner first | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "Accept Cookies"}<|im_end|>'),

    # 4236: code_execute — indentation error
    _mt(4236, "Run this Python function:\ndef greet(name):\nreturn f'Hello {name}'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run user's function | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def greet(name):\\nreturn f\'Hello {name}\'\\nprint(greet(\'World\'))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] IndentationError: expected an indented block after function definition on line 1\n  return f'Hello {name}'\n  ^<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:missing indentation | XX:code_execute(return not indented under def) | fix indentation | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def greet(name):\\n    return f\'Hello {name}\'\\nprint(greet(\'World\'))"}<|im_end|>'),

    # 4237: window_control — multiple windows with same name
    _mt(4237, "Close the Notepad window",
        "<|im_start|>assistant\n"
        "THOUGHT: G:close Notepad | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "close", "window_name": "Notepad"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Multiple windows found matching 'Notepad': 3 instances. Closed the first one (Untitled - Notepad). 2 remaining.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 Notepad windows, closed 1 | H:2 remaining | ask user\n"
        "ANSWER: Closed one Notepad window (\"Untitled\"). There are still **2 more Notepad windows** open. Want me to close them all?<|im_end|>"),

    # 4238: shell — command requires elevation
    _mt(4238, "Show me the Wi-Fi passwords saved on my computer",
        "<|im_start|>assistant\n"
        "THOUGHT: G:show saved WiFi passwords | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netsh wlan show profiles | Select-String \'All User Profile\' | ForEach-Object { $name = ($_ -split \': \')[1].Trim(); $pass = netsh wlan show profile name=$name key=clear | Select-String \'Key Content\'; echo \\"$name : $($pass -replace \'.*: \',\'\')\\" }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] You need to run this command as an administrator to view key content.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:needs admin | XX:shell(key content requires elevation) | can show profile names without admin\n"
        "ANSWER: Viewing saved Wi-Fi passwords requires **administrator privileges**. I can show you the saved network names, but to see passwords, you'd need to:\n\n1. Open PowerShell as Administrator\n2. Run: `netsh wlan show profile name=\"NetworkName\" key=clear`\n\nWant me to list just the saved network names instead?<|im_end|>"),

    # 4239: web_fetch — content encoding error
    _mt(4239, "Fetch the page at https://legacy.example.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch legacy page | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://legacy.example.com"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ContentDecodingError: Failed to decode response using gzip. Response may use non-standard encoding.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:encoding error | XX:web_fetch(gzip decode failed) | try with curl which handles encoding better | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sL --compressed https://legacy.example.com | Select-Object -First 50"}<|im_end|>'),
]
