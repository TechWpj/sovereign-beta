"""Round 5 — Error Recovery SFT Examples (Batch 19).

Nums 4360-4379 (20 examples).
Focus: permission escalation, version incompatibilities, network issues, data format errors.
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

    # 4360: PowerShell script blocked by execution policy
    _mt(4360, "Run the deployment script deploy.ps1",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run deployment script | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\deploy.ps1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\scripts\\deploy.ps1 cannot be loaded because running scripts is disabled on this system. For more information, see about_Execution_Policies.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:execution policy blocks script | H:system policy is Restricted | N:bypass for this invocation | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "powershell -ExecutionPolicy Bypass -File C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\deploy.ps1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [Deploy] Starting deployment...\n[Deploy] Building project... Done\n[Deploy] Running tests... Passed\n[Deploy] Deploying to staging... Done\n[Deploy] Deployment complete.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:script ran with bypass policy | deployment succeeded\n"
        "ANSWER: Deployment completed successfully. The script was blocked by the system's execution policy (Restricted). I used `-ExecutionPolicy Bypass` for this single invocation. To permanently allow scripts, you can run `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` in an admin PowerShell.<|im_end|>"),

    # 4361: npm start fails — port already in use
    _mt(4361, "Start the React development server",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start React dev server | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm start 2>&1 | Select-Object -First 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Something is already running on port 3000.\nWould you like to run the app on another port instead? (Y/n)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:port 3000 in use | H:interactive prompt can't respond | N:find what's using 3000 or use different port | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "netstat -ano | Select-String \':3000\' | Select-String \'LISTENING\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TCP    0.0.0.0:3000    0.0.0.0:0    LISTENING    12456<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:PID 12456 on port 3000 | N:identify process | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process -Id 12456 -ErrorAction SilentlyContinue | Select-Object ProcessName, Id, StartTime"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ProcessName  Id     StartTime\n-----------  --     ---------\nnode         12456  3/6/2026 9:15:00 AM<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:old node process from 9:15 AM | H:likely a previous dev server session\n"
        "ANSWER: Port 3000 is occupied by a **stale Node.js process** (PID 12456) from 9:15 AM — likely a previous dev server that wasn't stopped. Options:\n\n1. **Kill the old process**: `taskkill /F /PID 12456` then `npm start`\n2. **Use a different port**: `$env:PORT=3001; npm start`\n\nWant me to kill the old process and restart?<|im_end|>"),

    # 4362: Python ModuleNotFoundError in virtual environment
    _mt(4362, "Run the data analysis script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run data analysis | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\analyze.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Traceback (most recent call last):\n  File \"analyze.py\", line 3, in <module>\n    import seaborn as sns\nModuleNotFoundError: No module named 'seaborn'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:seaborn not installed | H:might be in a venv that's not activated | N:check if there's a venv and requirements.txt | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && if (Test-Path .venv) { echo \'venv found\'; .venv/Scripts/python.exe -c \\'import seaborn; print(f\"seaborn {seaborn.__version__} in venv\")\\' 2>&1 } else { echo \'No .venv directory\' }; if (Test-Path requirements.txt) { Select-String -Pattern \'seaborn\' requirements.txt }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: venv found\nseaborn 0.13.2 in venv\nrequirements.txt:15:seaborn>=0.13.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:seaborn IS installed in .venv but we used system Python | N:run with venv Python | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\.venv\\\\Scripts\\\\python.exe C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\analyze.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Analysis complete. Results saved to output/analysis_report.html<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:ran with venv Python, script succeeded | important to use venv\n"
        "ANSWER: Script completed — results saved to `output/analysis_report.html`. The error occurred because the system Python was used instead of the project's virtual environment. Seaborn 0.13.2 is installed in the `.venv`. Always run with `.venv/Scripts/python.exe` or activate the venv first (`.\\.venv\\Scripts\\activate`).<|im_end|>"),

    # 4363: git clone fails — repo not found
    _mt(4363, "Clone the machine-learning-toolkit repository",
        "<|im_start|>assistant\n"
        "THOUGHT: G:clone ML toolkit repo | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop && git clone https://github.com/TechWpj/machine-learning-toolkit.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: remote: Repository not found.\nfatal: repository 'https://github.com/TechWpj/machine-learning-toolkit.git/' not found<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:repo not found | H:might be private, renamed, or wrong org | N:search GitHub | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "gh repo list TechWpj --limit 20 | Select-String -Pattern \'machine|ml|toolkit\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TechWpj/ml-toolkit    ML utilities and helpers    public    2026-02-28<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found ml-toolkit (not machine-learning-toolkit) | N:clone correct repo | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop && git clone https://github.com/TechWpj/ml-toolkit.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Cloning into 'ml-toolkit'...\nReceiving objects: 100% (234/234), done.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:cloned ml-toolkit | correct repo name was different\n"
        "ANSWER: Cloned successfully. The repository is actually named **ml-toolkit** (not machine-learning-toolkit). Found it by searching your GitHub repos. It's cloned to `C:\\Users\\treyd\\OneDrive\\Desktop\\ml-toolkit`.<|im_end|>"),

    # 4364: system_control fails — app not in AppDiscovery
    _mt(4364, "Open Blender",
        "<|im_start|>assistant\n"
        "THOUGHT: G:launch Blender | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Blender"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Application 'Blender' not found. No matching application discovered on this system.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Blender not found | H:might not be installed or installed in non-standard location | N:search for it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem \'C:\\\\Program Files\\\\\' -Directory -Filter \'*Blender*\' -ErrorAction SilentlyContinue; Get-ChildItem \'C:\\\\Program Files (x86)\\\\\' -Directory -Filter \'*Blender*\' -ErrorAction SilentlyContinue; where.exe blender 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (no output)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Blender is not installed on this system\n"
        "ANSWER: **Blender is not installed** on this system. I checked Program Files and the system PATH — it's not present anywhere.\n\nTo install Blender:\n1. **Download** from https://www.blender.org/download/\n2. **Via winget**: `winget install BlenderFoundation.Blender`\n3. **Via Steam**: Available as a free app\n\nWant me to install it via winget?<|im_end|>"),

    # 4365: code_execute with wrong pandas operation
    _mt(4365, "Merge these two DataFrames on the 'id' column",
        "<|im_start|>assistant\n"
        "THOUGHT: G:merge DataFrames | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf1 = pd.DataFrame({\'id\': [1,2,3], \'name\': [\'Alice\',\'Bob\',\'Charlie\']})\\ndf2 = pd.DataFrame({\'user_id\': [1,2,4], \'score\': [95,87,92]})\\nresult = df1.merge(df2, on=\'id\')\\nprint(result)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: KeyError: \'id\'\nMergeError: key \'id\' not found in right DataFrame, which has columns: [\'user_id\', \'score\']<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:key mismatch | H:df1 has 'id' but df2 has 'user_id' | N:use left_on/right_on | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf1 = pd.DataFrame({\'id\': [1,2,3], \'name\': [\'Alice\',\'Bob\',\'Charlie\']})\\ndf2 = pd.DataFrame({\'user_id\': [1,2,4], \'score\': [95,87,92]})\\nresult = df1.merge(df2, left_on=\'id\', right_on=\'user_id\', how=\'left\')\\nresult = result.drop(columns=[\'user_id\'])\\nprint(result.to_string(index=False))"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  id     name  score\n  1    Alice   95.0\n  2      Bob   87.0\n  3  Charlie    NaN<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:merged with left join | Charlie has NaN (no match in df2)\n"
        "ANSWER: Merged the DataFrames using a **left join** since the key columns have different names (`id` vs `user_id`):\n\n| id | name | score |\n|---|---|---|\n| 1 | Alice | 95 |\n| 2 | Bob | 87 |\n| 3 | Charlie | NaN |\n\nCharlie has no match in the second DataFrame (no user_id=3). Used `left_on='id', right_on='user_id'` to handle the column name difference.<|im_end|>"),

    # 4366: network download interrupted — partial file
    _mt(4366, "Download the latest Python installer",
        "<|im_start|>assistant\n"
        "THOUGHT: G:download Python installer | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Invoke-WebRequest -Uri \'https://www.python.org/ftp/python/3.12.2/python-3.12.2-amd64.exe\' -OutFile C:\\\\Users\\\\treyd\\\\Downloads\\\\python-3.12.2-amd64.exe"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Invoke-WebRequest : The underlying connection was closed: The connection was closed unexpectedly.\nPartial download: 12.4 MB of 28.1 MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:download interrupted | H:only got 12.4/28.1 MB | N:resume download or use curl with retry | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl.exe -L -C - -o C:\\\\Users\\\\treyd\\\\Downloads\\\\python-3.12.2-amd64.exe \'https://www.python.org/ftp/python/3.12.2/python-3.12.2-amd64.exe\' --retry 3 --retry-delay 2"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:   % Total    % Received % Xferd  Average Speed\n 100 28.1M  100 15.7M    0     0  2.1M      0  0:00:07\ncurl: (56) Recv failure: Connection was reset\nRetrying in 2 seconds...\n 100 28.1M  100 28.1M    0     0  1.8M      0  0:00:15  0:00:15 --:--:-- 2.3M<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:download completed on retry | curl resumed from partial file\n"
        "ANSWER: Downloaded **python-3.12.2-amd64.exe** (28.1 MB) to your Downloads folder. The initial download was interrupted, so I used `curl` with `-C -` (resume) and `--retry 3` to automatically retry. The download completed on the second attempt. Want me to run the installer?<|im_end|>"),

    # 4367: trying to write to a file that's open by another process
    _mt(4367, "Update the configuration in settings.json",
        "<|im_start|>assistant\n"
        "THOUGHT: G:update settings.json | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\settings.json", "content": "{\\n  \\"model\\\": \\"qwen2.5-14b\\",\\n  \\"temperature\\": 0.7,\\n  \\"max_tokens\\": 4096\\n}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: [WinError 32] The process cannot access the file because it is being used by another process: 'settings.json'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file locked by another process | N:find who has it open | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object { $_.Modules.FileName -like \'*settings.json*\' } 2>$null; handle.exe C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\settings.json 2>$null | Select-String \'pid:\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Code         pid: 7233  type: File  C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\settings.json<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:VS Code (PID 7233) has the file open | H:can't write while Code has lock\n"
        "ANSWER: The file `settings.json` is locked by **VS Code** (PID 7233). It likely has the file open in the editor.\n\n**Options:**\n1. **Close the file in VS Code** first, then I'll write the update\n2. **Save from VS Code** directly with the new content\n3. I can write to a temp file and you can rename it after closing VS Code\n\nWhich approach do you prefer?<|im_end|>"),

    # 4368: wrong Python type passed to function
    _mt(4368, "Sort this list of numbers: 5, 3, '8', 1, '2'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:sort mixed list | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [5, 3, \'8\', 1, \'2\']\\nresult = sorted(data)\\nprint(result)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: TypeError: '<' not supported between instances of 'str' and 'int'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:can't compare str and int | H:mixed types in list | N:convert all to int first | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [5, 3, \'8\', 1, \'2\']\\nprint(f\'Original: {data}  (types: {[type(x).__name__ for x in data]})\')\\nnormalized = [int(x) for x in data]\\nresult = sorted(normalized)\\nprint(f\'Sorted:   {result}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Original: [5, 3, '8', 1, '2']  (types: ['int', 'int', 'str', 'int', 'str'])\nSorted:   [1, 2, 3, 5, 8]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:sorted after converting strings to ints | success\n"
        "ANSWER: Sorted: **[1, 2, 3, 5, 8]**\n\nThe list had mixed types (some numbers as strings: '8' and '2'). Python can't compare `str` and `int` directly, so I converted everything to integers first before sorting.<|im_end|>"),

    # 4369: Docker container exits immediately
    _mt(4369, "Start the Redis container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start Redis container | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run -d --name my-redis redis"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: docker: Error response from daemon: Conflict. The container name \"/my-redis\" is already in use by container \"a1b2c3d4\". You have to remove (or rename) that container to be able to reuse that name.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:container name conflict | H:old container exists | N:check if it's running or stopped | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker ps -a --filter name=my-redis --format \'{{.ID}}\\t{{.Status}}\\t{{.Ports}}\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: a1b2c3d4\tExited (0) 3 days ago\t<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:container exists but stopped | N:restart existing container | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker start my-redis && docker ps --filter name=my-redis --format \'{{.ID}}\\t{{.Status}}\\t{{.Ports}}\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: my-redis\na1b2c3d4\tUp 2 seconds\t0.0.0.0:6379->6379/tcp<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:existing container restarted | running on port 6379\n"
        "ANSWER: Started the existing Redis container (it was stopped for 3 days). Redis is now running on **port 6379**. Used `docker start` instead of `docker run` since the container already existed.<|im_end|>"),

    # 4370: YAML parsing error
    _mt(4370, "Parse this YAML config and show the database settings",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse YAML config | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import yaml\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/config.yaml\') as f:\\n    config = yaml.safe_load(f)\\nprint(config[\'database\'])"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: yaml.scanner.ScannerError: while scanning a simple key\n  in \"config.yaml\", line 12, column 1\ncould not find expected \':\'\n  in \"config.yaml\", line 13, column 1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:YAML parse error at line 12-13 | H:malformed YAML | N:read the file to see the issue | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\config.yaml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1: server:\n2:   host: localhost\n3:   port: 8000\n4:\n5: database:\n6:   host: localhost\n7:   port: 5432\n8:   name: sovereign_db\n9:   credentials:\n10:     user: admin\n11:     password: s3cr3t\n12: logging\n13: level: DEBUG<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:line 12 missing colon after 'logging' | H:should be 'logging:' (with colon)\n"
        "ANSWER: Found the YAML error — line 12 is missing a colon:\n\n```\n# Line 12 (broken):\nlogging\n\n# Should be:\nlogging:\n```\n\nAlso, line 13 (`level: DEBUG`) needs to be indented under `logging:`. Want me to fix the file? The database settings are:\n- Host: localhost\n- Port: 5432\n- Database: sovereign_db\n- User: admin<|im_end|>"),

    # 4371: web_fetch to localhost when server is down
    _mt(4371, "Check the API documentation at localhost",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch API docs | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:8000/docs"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Connection refused — no server is listening on localhost:8000<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:connection refused | H:server not running on port 8000 | N:check if server process exists or if port is different | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -ge 8000 -and $_.LocalPort -le 9000 } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess).ProcessName}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: LocalPort  Process\n---------  -------\n8080       python\n8443       node<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no server on 8000 but python on 8080 | H:server might be running on different port\n"
        "ANSWER: No server is running on port **8000**, but I found:\n\n| Port | Process |\n|---|---|\n| 8080 | python (likely the API server) |\n| 8443 | node |\n\nThe API docs might be at `http://localhost:8080/docs` instead. Want me to:\n1. Check `http://localhost:8080/docs`\n2. Start the Titan server on port 8000 (`python -m sovereign_titan --api`)?<|im_end|>"),

    # 4372: clipboard operation fails on remote session
    _mt(4372, "Copy the output to my clipboard",
        "<|im_start|>assistant\n"
        "THOUGHT: G:copy to clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "set", "content": "Deployment complete. All services healthy."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Clipboard access failed. Cannot open clipboard — access denied. This may occur in remote/headless sessions.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard access denied | H:likely remote session or no desktop session | N:try PowerShell clipboard | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Set-Clipboard -Value \'Deployment complete. All services healthy.\'; echo \'Clipboard set successfully\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clipboard set successfully<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard set via PowerShell | success\n"
        "ANSWER: Copied to clipboard: **\"Deployment complete. All services healthy.\"** The built-in clipboard tool didn't have access, but PowerShell's `Set-Clipboard` worked. You can paste it anywhere with Ctrl+V.<|im_end|>"),

    # 4373: git diff shows unexpected binary diff
    _mt(4373, "Show me the changes I made to the project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:show git diff | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --stat"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  sovereign_titan/agents/react.py        | 15 +++--\n sovereign_titan/tools/web_search.py     |  8 ++--\n finetuned_models/model.gguf             | Bin 9834567890 -> 9834567890 bytes\n tests/test_web_search.py                | 22 ++++++\n 4 files changed, 35 insertions(+), 10 deletions(-)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:model.gguf showing in diff | H:9.2GB binary file shouldn't be tracked | N:show only text changes, warn about binary\n"
        "ANSWER: **Changes summary:**\n\n| File | Changes |\n|---|---|\n| react.py | 15 lines (5 added, 10 modified) |\n| web_search.py | 8 lines modified |\n| test_web_search.py | 22 lines added (new tests) |\n\n**Warning**: `finetuned_models/model.gguf` (9.2 GB binary) is being tracked by git. This will make your repo extremely large. You should:\n1. Add `finetuned_models/` to `.gitignore`\n2. Use `git rm --cached finetuned_models/model.gguf` to untrack it\n3. Consider Git LFS if you need to version model files\n\nWant me to show the detailed diff of the code changes?<|im_end|>"),

    # 4374: Python abstract class not properly implementing interface
    _mt(4374, "Run the plugin system tests",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run plugin tests | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -m pytest tests/test_plugins.py -x -v 2>&1 | Select-Object -First 25"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FAILED tests/test_plugins.py::test_register_custom_plugin\nTypeError: Can't instantiate abstract class WeatherPlugin with abstract method execute\n\nShort test summary info:\nFAILED tests/test_plugins.py::test_register_custom_plugin - TypeError<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:abstract method not implemented | H:WeatherPlugin extends abstract class but doesn't implement execute() | N:check the class definition\n"
        "ANSWER: The test failed because `WeatherPlugin` doesn't implement the required `execute()` abstract method from its parent class. This means the class definition is incomplete.\n\nThe fix is to add the `execute()` method to the `WeatherPlugin` class:\n```python\nclass WeatherPlugin(BasePlugin):\n    def execute(self, input_data):\n        # Implementation here\n        ...\n```\n\nWant me to find the `WeatherPlugin` class definition and add the missing method?<|im_end|>"),

    # 4375: tar extraction fails — unsupported format on Windows
    _mt(4375, "Extract the downloaded archive backup.tar.gz",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract tar.gz archive | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "tar -xzf C:\\\\Users\\\\treyd\\\\Downloads\\\\backup.tar.gz -C C:\\\\Users\\\\treyd\\\\Downloads\\\\"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: tar: Error opening archive: Failed to open 'C:\\Users\\treyd\\Downloads\\backup.tar.gz'\ntar: Error is not recoverable: exiting now<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:tar failed to open | H:Windows built-in tar may have path issues | N:try with forward slashes or 7-zip | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "if (Test-Path C:\\\\Users\\\\treyd\\\\Downloads\\\\backup.tar.gz) { echo \\"File exists: $((Get-Item C:\\\\Users\\\\treyd\\\\Downloads\\\\backup.tar.gz).Length / 1MB) MB\\"; tar -xzf \'C:/Users/treyd/Downloads/backup.tar.gz\' -C \'C:/Users/treyd/Downloads/\' } else { echo \'File not found\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File exists: 245.3 MB\n(files extracted successfully)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:extracted with forward slashes | Windows tar prefers forward slashes\n"
        "ANSWER: Extracted `backup.tar.gz` (245 MB) to your Downloads folder. The Windows `tar` command sometimes fails with backslash paths — using **forward slashes** resolved the issue. The files are now extracted in your Downloads directory.<|im_end|>"),

    # 4376: trying to access array index out of bounds
    _mt(4376, "Get the 5th element from this list: [10, 20, 30]",
        "<|im_start|>assistant\n"
        "THOUGHT: G:get 5th element | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "data = [10, 20, 30]\\nprint(f\'5th element: {data[4]}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: IndexError: list index out of range<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:index out of range | H:list has only 3 elements (indices 0-2), index 4 doesn't exist\n"
        "ANSWER: The list `[10, 20, 30]` only has **3 elements** (indices 0, 1, 2). There is no 5th element.\n\n| Index | Value |\n|---|---|\n| 0 (1st) | 10 |\n| 1 (2nd) | 20 |\n| 2 (3rd) | 30 |\n\nDid you mean the 3rd element (30), or do you need to extend the list?<|im_end|>"),

    # 4377: shell command with unescaped ampersand
    _mt(4377, "Search for files containing 'salt & pepper' in their name",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find files with ampersand in name | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -Filter *salt & pepper* -ErrorAction SilentlyContinue"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: The ampersand (&) character is not allowed. The & operator is reserved for future use.\nAt line:1 char:62\n+ Get-ChildItem C:\\Users\\treyd -Recurse -Filter *salt & pepper* ...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:ampersand not allowed in filter | H:& is a PowerShell operator | N:escape or quote properly | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.Name -like \'*salt*pepper*\' -or $_.Name -like \'*salt & pepper*\' } | Select-Object FullName, LastWriteTime | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FullName                                              LastWriteTime\n--------                                              -------------\nC:\\Users\\treyd\\Music\\Salt & Pepper - Push It.mp3       2/15/2026 8:00 PM\nC:\\Users\\treyd\\Documents\\Salt & Pepper Recipe.docx     1/20/2026 3:30 PM<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found 2 files | H:used Where-Object to avoid filter escaping issue\n"
        "ANSWER: Found **2 files** with 'salt & pepper' in the name:\n\n1. `Music\\Salt & Pepper - Push It.mp3` (Feb 15)\n2. `Documents\\Salt & Pepper Recipe.docx` (Jan 20)\n\nUsed a Where-Object filter instead of -Filter because PowerShell's `&` character requires special handling.<|im_end|>"),

    # 4378: environment variable not set for API key
    _mt(4378, "Search for machine learning papers on arxiv",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search ML papers | OK | T:academic_search\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "machine learning transformer architecture 2026", "source": "arxiv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: SEMANTIC_SCHOLAR_API_KEY not set. Academic search requires API credentials.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:API key not configured | H:academic_search needs credentials | N:use web_search as alternative | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "site:arxiv.org machine learning transformer architecture 2026"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Efficient Sparse Transformers for Long Sequences (arxiv.org/abs/2026.01234)\n2. Beyond Attention: A New Architecture for Language Models (arxiv.org/abs/2026.02345)\n3. Scaling Laws for Vision-Language Transformers (arxiv.org/abs/2026.03456)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found papers via web_search | good alternative\n"
        "ANSWER: The academic search tool needs API credentials that aren't configured. Found recent ML papers via web search instead:\n\n1. **Efficient Sparse Transformers for Long Sequences** (arxiv 2026.01234)\n2. **Beyond Attention: A New Architecture for Language Models** (arxiv 2026.02345)\n3. **Scaling Laws for Vision-Language Transformers** (arxiv 2026.03456)\n\nWant me to fetch details on any of these, or set up the Semantic Scholar API key for future searches?<|im_end|>"),

    # 4379: Windows service won't stop
    _mt(4379, "Stop the Windows Update service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:stop Windows Update service | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Stop-Service wuauserv"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Stop-Service : Service 'Windows Update (wuauserv)' cannot be stopped due to the following error: Cannot stop 'wuauserv' service on computer '.'.\nAccess is denied.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:access denied | H:stopping system services requires admin privileges\n"
        "ANSWER: Cannot stop the Windows Update service — it requires **administrator privileges**. System services like Windows Update are protected.\n\n**To stop it:**\n1. Open PowerShell **as Administrator**\n2. Run: `Stop-Service wuauserv`\n\nAlternatively: `net stop wuauserv` from an admin command prompt.\n\n**Note**: Windows Update may automatically restart the service. To prevent this, you'd also need to disable the service: `Set-Service wuauserv -StartupType Disabled` (requires admin). Want me to explain why you need to stop it? There may be a better approach for your use case.<|im_end|>"),
]
