"""Round 5 — Error Recovery SFT Examples (Batch 04).

Nums 4060-4079 (20 examples).
Focus: resource conflicts, permission issues, API failures, state mismatches.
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

    # 4060: file locked by another process → inform user
    _mt(4060, "Delete the database.db file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete database.db | OK | T:file_delete S:1/2\n"
        "ACTION: file_delete\n"
        'ACTION_INPUT: {"path": "database.db"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: PermissionError: [WinError 32] The process cannot access the file because it is being used by another process: 'database.db'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:find locking process | H:file locked | XX:file_delete(locked) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Process | Where-Object { $_.Modules.FileName -like \'*database*\' } | Select-Object Id, ProcessName"}<|im_end|>'),

    # 4061: container port already in use → pick different port
    _mt(4061, "Start a MySQL container on port 3306",
        "<|im_start|>assistant\n"
        "THOUGHT: G:start MySQL container | OK | T:container_control S:1/2\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name mysql -p 3306:3306 -e MYSQL_ROOT_PASSWORD=root mysql:8"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: docker: Error response from daemon: driver failed programming external connectivity: Bind for 0.0.0.0:3306 failed: port is already allocated.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use alternate port | H:3306 occupied | XX:container_control(port conflict) | T:container_control S:2/2\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "target": "docker", "command": "docker run -d --name mysql -p 3307:3306 -e MYSQL_ROOT_PASSWORD=root mysql:8"}<|im_end|>'),

    # 4062: git merge conflict → inform user
    _mt(4062, "Merge the feature branch into main",
        "<|im_start|>assistant\n"
        "THOUGHT: G:merge feature into main | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git merge feature/dashboard"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Auto-merging src/components/App.tsx\nCONFLICT (content): Merge conflict in src/components/App.tsx\nAutomatic merge failed; fix conflicts and then commit the result.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:show conflict details | H:merge conflict in App.tsx | XX:shell(merge conflict) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git diff --name-only --diff-filter=U"}<|im_end|>'),

    # 4063: web_fetch 403 forbidden → inform user
    _mt(4063, "Fetch the content from this private API endpoint",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch private API | OK | T:web_fetch S:1/1\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.company.com/v2/internal/reports"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: HTTP 403 Forbidden — The request was understood but the server refuses to authorize it.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:403 means auth required | XX:web_fetch(403 Forbidden)\n"
        "ANSWER: The API returned 403 Forbidden — it requires authentication. You'll need to provide an API key or access token. If you have credentials, I can store them securely and include them in the request header. Otherwise, check with your team for the correct authentication method (API key, OAuth token, etc.).<|im_end|>"),

    # 4064: code_execute memory error → reduce data size
    _mt(4064, "Load the entire 8GB dataset into memory",
        "<|im_start|>assistant\n"
        "THOUGHT: G:load large dataset | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\\"huge_dataset.csv\\")\\nprint(df.shape)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: MemoryError: Unable to allocate 7.8 GiB for an array with shape (1048576000, 12) and data type float64<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:too large for RAM, use chunked reading | XX:code_execute(MemoryError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\nchunks = pd.read_csv(\\"huge_dataset.csv\\", chunksize=100000)\\ntotal_rows = 0\\nfor chunk in chunks:\\n    total_rows += len(chunk)\\nprint(f\\"Total rows: {total_rows}\\")\\nprint(\\"Tip: Use chunksize parameter to process in batches\\")"}<|im_end|>'),

    # 4065: system_control app not found → search for it
    _mt(4065, "Open Photoshop",
        "<|im_start|>assistant\n"
        "THOUGHT: G:launch Photoshop | OK | T:system_control S:1/2\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "photoshop"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Application 'photoshop' not found. It may not be installed.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Photoshop not installed | XX:system_control(not found) | suggest alternatives\n"
        "ANSWER: Adobe Photoshop is not installed on this system. Free alternatives you can use: **GIMP** (full-featured image editor), **Paint.NET** (simpler, Windows-only), or **Photopea** (browser-based, very similar to Photoshop). Would you like me to install GIMP or open Photopea in your browser?<|im_end|>"),

    # 4066: clipboard empty when trying to paste → inform
    _mt(4066, "Paste whatever is on my clipboard into a new file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:paste clipboard to file | N:clipboard content | T:clipboard S:1/1\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Clipboard is empty — no text content available.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:clipboard empty | XX:clipboard(empty)\n"
        "ANSWER: Your clipboard is empty — there's no text to paste. Copy some text first (Ctrl+C) and then I can save it to a file for you.<|im_end|>"),

    # 4067: shell npm install fails → clear cache and retry
    _mt(4067, "Install the project dependencies",
        "<|im_start|>assistant\n"
        "THOUGHT: G:npm install | OK | T:shell S:1/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm install"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: npm ERR! code ERESOLVE\nnpm ERR! ERESOLVE could not resolve\nnpm ERR! While resolving: react-scripts@5.0.1\nnpm ERR! Found: react@19.0.0\nnpm ERR! node_modules/react\nnpm ERR!   react@\"^19.0.0\" from the root project<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:dependency conflict, use legacy peer deps | XX:shell(ERESOLVE) | T:shell S:2/3\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\projects\\\\webapp && npm install --legacy-peer-deps"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: added 1247 packages in 45s<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:installed with legacy peers | H:dependency conflict resolved\n"
        "ANSWER: Dependencies installed successfully using `--legacy-peer-deps` to resolve the conflict between react-scripts 5.0.1 and React 19. The conflict exists because react-scripts hasn't been updated to declare React 19 as a peer dependency yet. Consider migrating to Vite or updating react-scripts when a compatible version is released.<|im_end|>"),

    # 4068: port_scanner connection refused → host may be down
    _mt(4068, "Scan the server at 10.0.0.50",
        "<|im_start|>assistant\n"
        "THOUGHT: G:scan 10.0.0.50 | OK | T:port_scanner S:1/2\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "10.0.0.50", "ports": "22,80,443,3306,5432,8080"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Connection failed — host 10.0.0.50 is unreachable (no route to host).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:host unreachable, check connectivity | XX:port_scanner(unreachable) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName 10.0.0.50 -InformationLevel Detailed"}<|im_end|>'),

    # 4069: verify_screen model unavailable → use screenshot instead
    _mt(4069, "Check if the installation wizard completed",
        "<|im_start|>assistant\n"
        "THOUGHT: G:verify install wizard | OK | T:verify_screen S:1/2\n"
        "ACTION: verify_screen\n"
        'ACTION_INPUT: {"query": "Is an installation complete or finish screen visible?"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: VLM model not available. Moondream2 is not loaded.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fall back to screenshot | H:VLM unavailable | XX:verify_screen(model not loaded) | T:screen_capture S:2/2\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}<|im_end|>'),

    # 4070: shell command produces unexpected output → parse carefully
    _mt(4070, "How much RAM is being used?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:RAM usage | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "systeminfo | findstr Memory"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Command timed out after 120 seconds. systeminfo can be slow on some systems.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:use faster WMI query | XX:shell(timeout, systeminfo too slow) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_OperatingSystem | Select-Object @{N=\'TotalGB\';E={[math]::Round($_.TotalVisibleMemorySize/1MB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.FreePhysicalMemory/1MB,2)}}, @{N=\'UsedGB\';E={[math]::Round(($_.TotalVisibleMemorySize - $_.FreePhysicalMemory)/1MB,2)}}"}<|im_end|>'),

    # 4071: ui_inspect window not found → list available windows
    _mt(4071, "Show me the menu items in the Outlook window",
        "<|im_start|>assistant\n"
        "THOUGHT: G:inspect Outlook menus | OK | T:ui_inspect S:1/2\n"
        "ACTION: ui_inspect\n"
        'ACTION_INPUT: {"window_name": "Outlook", "element_type": "menu"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Window 'Outlook' not found. No matching window is currently open.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Outlook not open | XX:ui_inspect(window not found) | T:system_control S:2/2\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "outlook"}<|im_end|>'),

    # 4072: code_execute syntax error in user code → fix and run
    _mt(4072, "Run this Python code: for i in range(10) print(i)",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run user code | OK | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10) print(i)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: SyntaxError: expected ':' (line 1)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:fix syntax, missing colon | XX:code_execute(SyntaxError) | T:code_execute S:2/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "for i in range(10):\\n    print(i)"}<|im_end|>'),

    # 4073: encrypted_traffic no traffic captured → inform user
    _mt(4073, "Analyze encrypted traffic patterns",
        "<|im_start|>assistant\n"
        "THOUGHT: G:analyze encrypted traffic | OK | T:encrypted_traffic S:1/1\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze", "interface": "default"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No encrypted traffic captured in the last 60 seconds. Network may be idle or capture interface is misconfigured.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no traffic | XX:encrypted_traffic(no data)\n"
        "ANSWER: No encrypted traffic was detected in the last 60 seconds. This could mean your network is idle, or the capture interface isn't configured correctly. Try generating some traffic first (open a website) and I'll try again, or I can check which network interface is active.<|im_end|>"),

    # 4074: file_write disk full → check space and inform
    _mt(4074, "Save this large dataset to output.json",
        "<|im_start|>assistant\n"
        "THOUGHT: G:write output.json | OK | T:file_write S:1/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "output.json", "content": "[very large JSON data...]"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: OSError: [Errno 28] No space left on device<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:disk full | XX:file_write(no space) | check available space | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N=\'UsedGB\';E={[math]::Round($_.Used/1GB,2)}}, @{N=\'FreeGB\';E={[math]::Round($_.Free/1GB,2)}} | Format-Table -AutoSize"}<|im_end|>'),

    # 4075: memory_search returns irrelevant results → refine query
    _mt(4075, "What did I say about the database migration strategy?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recall database migration | OK | T:memory_search S:1/2\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "database migration"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found 1 result: \"Migrated to Python 3.12 on January 15\" — relevance: 0.42<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:low relevance, refine query | H:got Python migration not DB | XX:memory_search(irrelevant) | T:memory_search S:2/2\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "SQL database schema migration strategy alembic"}<|im_end|>'),

    # 4076: shell pip install conflict with system package → use venv
    _mt(4076, "Install the latest version of numpy",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install numpy | OK | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install numpy --upgrade"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: error: externally-managed-environment\n\n× This environment is externally managed\n╰─> To install Python packages system-wide, try apt install python3-xyz<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:externally managed, use venv | XX:shell(externally managed) | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -m venv .venv && .venv\\\\Scripts\\\\activate && pip install numpy --upgrade"}<|im_end|>'),

    # 4077: web_search rate limited → wait and inform
    _mt(4077, "Search for the latest AI research papers",
        "<|im_start|>assistant\n"
        "THOUGHT: G:search AI research papers | OK | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "latest AI research papers 2026", "max_results": 5}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Rate limited. Too many requests in the last minute. Please wait before trying again.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rate limited, try academic search instead | XX:web_search(rate limited) | T:academic_search S:2/2\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "artificial intelligence machine learning 2026", "max_results": 5}<|im_end|>'),

    # 4078: document_create invalid format → use supported format
    _mt(4078, "Create a document in .docx format",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create .docx document | OK | T:document_create S:1/2\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "docx", "filename": "report.docx", "content": "Monthly Report\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Unsupported format 'docx'. Supported formats: txt, md, html, csv, json.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:docx not supported, use md | XX:document_create(unsupported format) | T:document_create S:2/2\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "md", "filename": "report.md", "content": "# Monthly Report\\n\\n## Summary\\n\\n## Key Metrics\\n\\n## Action Items\\n"}<|im_end|>'),

    # 4079: user_credentials key not found → inform user
    _mt(4079, "Use my saved GitHub token to create a repo",
        "<|im_start|>assistant\n"
        "THOUGHT: G:retrieve GitHub token | N:stored credential | T:user_credentials S:1/1\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "retrieve", "service": "github", "key": "token"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: No credential found for service 'github' with key 'token'.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no GitHub token stored | XX:user_credentials(not found)\n"
        "ANSWER: I don't have a GitHub token stored. To set one up: (1) Go to GitHub → Settings → Developer settings → Personal access tokens → Generate new token, (2) give me the token and I'll store it securely. Alternatively, if you already have `gh` CLI installed, you can run `gh auth login` to authenticate directly.<|im_end|>"),
]
