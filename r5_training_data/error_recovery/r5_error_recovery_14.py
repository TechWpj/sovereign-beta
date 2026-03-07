"""Round 5 — Error Recovery SFT Examples (Batch 14).

Nums 4260-4279 (20 examples).
Focus: concurrent access errors, serialization failures, hardware limitations, recovery chains.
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

    # 4260: code_execute — OverflowError with large numbers
    _mt(4260, "Calculate 10^10000",
        "<|im_start|>assistant\n"
        "THOUGHT: G:compute 10^10000 | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "result = 10**10000\\nprint(result)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Output truncated: result is 10001 digits. First 100 digits: 1000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:result too long to display | H:10^10000 is 1 followed by 10000 zeros | summarize\n"
        "ANSWER: 10^10000 is a number with **10,001 digits** — it's 1 followed by 10,000 zeros. Too large to display meaningfully. For context:\n- 10^80 ≈ atoms in the observable universe\n- 10^10000 is unimaginably larger than anything physical<|im_end|>"),

    # 4261: shell — scheduled task access denied
    _mt(4261, "Create a scheduled task to run my backup",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create scheduled task | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Register-ScheduledTask -TaskName \'NightlyBackup\' -Action (New-ScheduledTaskAction -Execute \'python\' -Argument \'backup.py\') -Trigger (New-ScheduledTaskTrigger -Daily -At 3am)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Register-ScheduledTask: Access is denied. You need administrator privileges to create tasks in the root folder.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:admin required for task registration | XX:shell(elevation needed) | create in user-accessible path or use schtasks\n"
        "ANSWER: Creating scheduled tasks requires administrator privileges. Alternatives:\n\n1. **Run PowerShell as Administrator** and retry\n2. **Use Task Scheduler GUI**: `taskschd.msc` (can create user-level tasks)\n3. **Use schtasks.exe** (sometimes works without elevation for user tasks):\n   ```\n   schtasks /create /tn \"NightlyBackup\" /tr \"python backup.py\" /sc daily /st 03:00\n   ```\n\nWhich approach would you like?<|im_end|>"),

    # 4262: web_fetch — chunked transfer encoding issue
    _mt(4262, "Download the streaming API response from our server",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch streaming response | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/stream/events"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ChunkedEncodingError: Response ended prematurely. Received 2048 bytes of chunked transfer before connection was reset.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:chunked response cut off | XX:web_fetch(streaming response needs different handling) | use shell with curl for streaming | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl -sN https://api.example.com/stream/events --max-time 10 | Select-Object -First 20"}<|im_end|>'),

    # 4263: code_execute — pickle security warning
    _mt(4263, "Load the saved model from model_state.pkl",
        "<|im_start|>assistant\n"
        "THOUGHT: G:load pickle file | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pickle\\nwith open(\'model_state.pkl\', \'rb\') as f:\\n    model = pickle.load(f)\\nprint(type(model))\\nprint(model)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [SECURITY WARNING] Loading pickle files can execute arbitrary code. File origin unverified. Proceed with caution.\n\n<class 'dict'>\n{'accuracy': 0.92, 'params': {...}}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pickle loaded with security warning | H:file contained a dict, looks safe | inform user about security concern\n"
        "ANSWER: Loaded `model_state.pkl` successfully — it contains a dictionary with `accuracy: 0.92` and model parameters.\n\n**Security note**: Pickle files can execute arbitrary code when loaded. Only load pickle files from trusted sources. For safer serialization, consider using JSON, `safetensors` (for ML models), or `torch.save()` with `weights_only=True`.<|im_end|>"),

    # 4264: shell — git commit with no staged changes
    _mt(4264, "Commit my changes",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git commit | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git commit -m \\"update features\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] On branch master\nnothing to commit, working tree clean<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:nothing to commit | XX:shell(no staged changes) | check if there are unstaged changes\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status --short"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (empty output)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:working tree is completely clean | no changes at all\n"
        "ANSWER: There are no changes to commit — your working tree is completely clean. All files match the latest commit. Make some changes first, then I can commit them.<|im_end|>"),

    # 4265: web_search — query too long
    _mt(4265, "Search for 'how to configure AMD Radeon RX 7900 XT with ROCm 7.1 on Windows 11 for llama.cpp with HIP backend targeting gfx1100 architecture with flash attention enabled and f16 KV cache'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:very specific search | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "how to configure AMD Radeon RX 7900 XT with ROCm 7.1 on Windows 11 for llama.cpp with HIP backend targeting gfx1100 architecture with flash attention enabled and f16 KV cache"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Query too long: maximum 256 characters, received 164 words. Please shorten your query.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:query too long | XX:web_search(exceeds char limit) | extract key terms | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "llama.cpp ROCm HIP gfx1100 Windows flash attention setup"}<|im_end|>'),

    # 4266: file_delete — directory not empty
    _mt(4266, "Delete the old output folder",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete output folder | OK | T:file_delete\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] IsADirectoryError: Cannot delete — path is a directory with 47 files. Use shell for recursive directory deletion.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:can't delete directory with file_delete | XX:file_delete(only handles files) | use shell | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$dir = \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\output\'; $count = (Get-ChildItem $dir -Recurse -File).Count; $size = (Get-ChildItem $dir -Recurse -File | Measure-Object Length -Sum).Sum; echo \\\"Directory contains $count files ($([math]::Round($size/1MB,1)) MB). Confirm deletion?\\\"" }<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Directory contains 47 files (23.5 MB). Confirm deletion?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:47 files, 23.5MB | need user confirmation before deleting\n"
        "ANSWER: The `output` folder contains **47 files** (23.5 MB). Want me to delete the entire folder? This action is permanent.<|im_end|>"),

    # 4267: code_execute — pandas column not found
    _mt(4267, "Get the average salary from the employees.csv file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:average salary from CSV | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'employees.csv\')\\nprint(f\\\"Average salary: ${df[\'salary\'].mean():,.2f}\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] KeyError: 'salary'. Available columns: ['Name', 'Department', 'Annual_Compensation', 'Start_Date']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:column is 'Annual_Compensation' not 'salary' | XX:code_execute(wrong column name) | use correct column | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'employees.csv\')\\nprint(f\\\"Average compensation: ${df[\'Annual_Compensation\'].mean():,.2f}\\\")\\nprint(f\\\"Median: ${df[\'Annual_Compensation\'].median():,.2f}\\\")\\nprint(f\\\"Range: ${df[\'Annual_Compensation\'].min():,.2f} - ${df[\'Annual_Compensation\'].max():,.2f}\\\")"}<|im_end|>'),

    # 4268: shell — pip install from requirements fails on one package
    _mt(4268, "Install all dependencies from requirements.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install from requirements.txt | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install -r requirements.txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [PARTIAL ERROR] Successfully installed 23 packages.\nFailed to install 2:\n  - pyaudio==0.2.14: error building PortAudio (missing C compiler or headers)\n  - mysqlclient==2.2.1: error building wheel (missing mysql-config)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:2 of 25 packages failed | XX:shell(native build deps missing) | 23 succeeded, report failures\n"
        "ANSWER: **23 of 25 packages installed successfully.** Two failed because they need native build tools:\n\n1. **pyaudio** — needs PortAudio C headers. Fix: `pip install pipwin && pipwin install pyaudio`\n2. **mysqlclient** — needs MySQL development files. Fix: `pip install mysqlclient` after installing [MySQL Connector/C](https://dev.mysql.com/downloads/connector/c/), or use `pip install pymysql` as a pure-Python alternative.\n\nWant me to try the alternative installation methods?<|im_end|>"),

    # 4269: browser_interact — stale element reference
    _mt(4269, "Click the dropdown menu and select the third option",
        "<|im_start|>assistant\n"
        "THOUGHT: G:interact with dropdown | OK | T:browser_interact S:1/2\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "dropdown-menu"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clicked dropdown-menu. Menu expanded showing 5 options.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:dropdown expanded | select third option | T:browser_interact S:2/2\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "click", "target": "option-3"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] StaleElementReferenceError: Element 'option-3' is no longer attached to the DOM. The page content may have changed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DOM changed after dropdown opened | XX:browser_interact(stale reference) | re-open and select | T:browser_interact\n"
        "ACTION: browser_interact\n"
        'ACTION_INPUT: {"action": "select", "target": "dropdown-menu", "value": "3"}<|im_end|>'),

    # 4270: code_execute — AttributeError on None object
    _mt(4270, "Get the user's display name from the API response",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse API response for display name | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nresponse = json.loads(\'{\\\"user\\\": null}\')\\nprint(response[\\\"user\\\"][\\\"display_name\\\"])"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: 'NoneType' object is not subscriptable<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:user field is null | XX:code_execute(API returned null for user) | handle gracefully | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nresponse = json.loads(\'{\\\"user\\\": null}\')\\nuser = response.get(\\\"user\\\")\\nif user:\\n    print(f\\\"Display name: {user.get(\'display_name\', \'N/A\')}\\\")\\nelse:\\n    print(\\\"No user data returned — user may not exist or session may be expired.\\\")"}<|im_end|>'),

    # 4271: shell — symbolic link creation fails
    _mt(4271, "Create a shortcut to the project folder on my desktop",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create symlink on desktop | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType SymbolicLink -Path C:\\\\Users\\\\treyd\\\\Desktop\\\\sovereign -Target C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] New-Item: Administrator privilege required for creating symbolic links.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:symlinks need admin | XX:shell(elevation required) | create a shortcut (.lnk) instead which doesn't need elevation | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$shell = New-Object -ComObject WScript.Shell; $shortcut = $shell.CreateShortcut(\'C:\\\\Users\\\\treyd\\\\Desktop\\\\sovereign.lnk\'); $shortcut.TargetPath = \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\'; $shortcut.Save(); echo \'Created desktop shortcut to sovereign project\'"}<|im_end|>'),

    # 4272: web_fetch — content too large
    _mt(4272, "Fetch the full Wikipedia article on machine learning",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch Wikipedia article | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/wiki/Machine_learning"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Response size 450KB exceeds recommended 100KB. Content truncated to first 10,000 characters. The article has 15 major sections.\n\n# Machine Learning\nMachine learning (ML) is a subset of artificial intelligence...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:article truncated | H:only got intro | use Wikipedia API for structured access | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://en.wikipedia.org/api/rest_v1/page/summary/Machine_learning"}<|im_end|>'),

    # 4273: code_execute — ImportError from relative import
    _mt(4273, "Test the utility functions in sovereign_titan/utils.py",
        "<|im_start|>assistant\n"
        "THOUGHT: G:test utility functions | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from sovereign_titan.utils import sanitize_path, format_size\\nprint(sanitize_path(\'../../etc/passwd\'))\\nprint(format_size(1048576))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] ImportError: attempted relative import beyond top-level package. The module expects to be run from the project root.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:import path issue | XX:code_execute(not running from project root) | set sys.path | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sys\\nsys.path.insert(0, \'C:/Users/treyd/OneDrive/Desktop/sovereign\')\\nfrom sovereign_titan.utils import sanitize_path, format_size\\nprint(sanitize_path(\'../../etc/passwd\'))\\nprint(format_size(1048576))"}<|im_end|>'),

    # 4274: shell — git checkout blocked by uncommitted changes
    _mt(4274, "Switch to the develop branch",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git checkout develop | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git checkout develop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] error: Your local changes to the following files would be overwritten by checkout:\n\tsovereign_titan/agents/react.py\n\tsovereign_titan/tools/shell_tool.py\nPlease commit your changes or stash them before you switch branches.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:uncommitted changes block checkout | XX:shell(need to stash or commit first) | offer options\n"
        "ANSWER: Can't switch branches — you have uncommitted changes in 2 files that would be overwritten. Options:\n\n1. **Stash changes** (save for later):\n   ```\n   git stash && git checkout develop\n   ```\n2. **Commit changes** (save permanently):\n   ```\n   git add -A && git commit -m \"WIP\" && git checkout develop\n   ```\n3. **Discard changes** (lose them): `git checkout -- .` then switch\n\nWhich would you prefer?<|im_end|>"),

    # 4275: container — OOM killed
    _mt(4275, "Run the data processing container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run data processing container | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "data-processor:latest", "name": "processor"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] Container exited with code 137 (OOMKilled). The container exceeded its memory limit of 512MB.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:OOM killed at 512MB | XX:container_control(not enough memory) | restart with higher memory limit | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "data-processor:latest", "name": "processor", "memory": "2g"}<|im_end|>'),

    # 4276: code_execute — PermissionError writing to protected dir
    _mt(4276, "Save the output to C:\\Windows\\output.txt",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write to C:\\Windows | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'C:/Windows/output.txt\', \'w\') as f:\\n    f.write(\'Processing complete\')\\nprint(\'Saved to C:/Windows/output.txt\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] PermissionError: [Errno 13] Permission denied: 'C:/Windows/output.txt'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:can't write to Windows dir | XX:code_execute(system dir is protected) | save to user dir instead | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import os\\npath = os.path.expanduser(\'~/Desktop/output.txt\')\\nwith open(path, \'w\') as f:\\n    f.write(\'Processing complete\')\\nprint(f\'Saved to {path}\')"}<|im_end|>'),

    # 4277: shell — dotnet command not found
    _mt(4277, "Build the .NET project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:build .NET project | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "dotnet build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] dotnet: The term 'dotnet' is not recognized. .NET SDK is not installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:.NET SDK not installed | XX:shell(dotnet not available) | suggest installation\n"
        "ANSWER: The **.NET SDK** is not installed on your system. To install it:\n\n1. **winget**: `winget install Microsoft.DotNet.SDK.8`\n2. **Download**: https://dotnet.microsoft.com/download\n3. **Chocolatey**: `choco install dotnet-sdk`\n\nWhich installation method would you prefer?<|im_end|>"),

    # 4278: web_fetch — HTTP 503 Service Unavailable
    _mt(4278, "Check the status of our production API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check API status | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.production.company.com/health"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] HTTP 503 Service Unavailable. Response: {\"status\": \"maintenance\", \"estimated_return\": \"2024-03-06T15:00:00Z\", \"message\": \"Scheduled database migration in progress\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:API in maintenance mode | H:scheduled DB migration, returning at 15:00 UTC\n"
        "ANSWER: Your production API is currently **down for scheduled maintenance** — a database migration is in progress.\n\n- **Status**: Maintenance mode (503)\n- **Estimated return**: 15:00 UTC (3:00 PM)\n- **Reason**: Scheduled database migration\n\nThis appears to be planned downtime, not an outage. The API should be back online soon.<|im_end|>"),

    # 4279: code_execute — JSON serialization error
    _mt(4279, "Convert this Python object to JSON: datetime.now()",
        "<|im_start|>assistant\n"
        "THOUGHT: G:serialize datetime to JSON | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nfrom datetime import datetime\\ndata = {\\\"timestamp\\\": datetime.now(), \\\"status\\\": \\\"ok\\\"}\\nprint(json.dumps(data))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [ERROR] TypeError: Object of type datetime is not JSON serializable<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:datetime not JSON serializable | XX:code_execute(need custom serializer) | convert to ISO string | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nfrom datetime import datetime\\ndata = {\\\"timestamp\\\": datetime.now().isoformat(), \\\"status\\\": \\\"ok\\\"}\\nprint(json.dumps(data, indent=2))"}<|im_end|>'),
]
