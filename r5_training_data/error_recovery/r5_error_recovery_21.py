"""Round 5 — Error Recovery SFT Examples (Batch 21).

Nums 4400-4419 (20 examples).
Focus: dependency conflicts, file system errors, API versioning, runtime crashes, config mismatches.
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

    # 4400: Python segfault from C extension
    _mt(4400, "Run the image processing script",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run image processing | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\process_images.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Process exited with code -1073741819 (0xC0000005 - Access Violation)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:access violation (segfault) | H:C extension crash, likely Pillow or OpenCV | N:check which library causes it | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import PIL; print(f\'Pillow {PIL.__version__}\')\\"; python -c \\"import cv2; print(f\'OpenCV {cv2.__version__}\')\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Pillow 9.5.0\nOpenCV 4.9.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Pillow 9.5 is old and known to have segfault bugs | N:update Pillow\n"
        "ANSWER: The script crashed with an **access violation** (segfault), which typically comes from a bug in a C extension library. Pillow **9.5.0** is outdated and has known memory corruption bugs in certain image operations.\n\n**Likely fix:**\n```\npip install --upgrade Pillow\n```\n\nIf the crash persists after updating:\n1. Run with `python -X faulthandler process_images.py` to get a stack trace\n2. Check if the image files are corrupted\n3. Try processing a single image to isolate the issue\n\nWant me to upgrade Pillow and retry?<|im_end|>"),

    # 4401: Docker container can't resolve DNS
    _mt(4401, "My Docker container can't reach the internet",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Docker DNS issue | N:test connectivity from container | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run --rm alpine ping -c 2 8.8.8.8 2>&1; docker run --rm alpine nslookup google.com 2>&1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: PING 8.8.8.8 (8.8.8.8): 56 data bytes\n64 bytes from 8.8.8.8: seq=0 ttl=116 time=15.2 ms\n\nnslookup: can\'t resolve \'google.com\': Try again<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:ping works (IP reachable) but DNS fails | H:Docker DNS config broken | N:check Docker DNS settings | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run --rm alpine cat /etc/resolv.conf; echo \'=== Docker daemon config ==\'; if (Test-Path C:\\\\ProgramData\\\\docker\\\\config\\\\daemon.json) { Get-Content C:\\\\ProgramData\\\\docker\\\\config\\\\daemon.json } else { echo \'No daemon.json\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: nameserver 192.168.65.7\n=== Docker daemon config ==\nNo daemon.json<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:container uses Docker's internal DNS (192.168.65.7) which isn't resolving | H:Docker Desktop DNS proxy issue\n"
        "ANSWER: **Docker DNS resolution is broken.** IP connectivity works (ping 8.8.8.8 succeeds), but DNS resolution fails. The container is using Docker's internal DNS proxy (192.168.65.7) which isn't forwarding queries.\n\n**Fixes:**\n1. **Restart Docker Desktop** (often resolves DNS proxy issues)\n2. **Specify DNS manually**: `docker run --dns 8.8.8.8 myimage`\n3. **In daemon.json**, add: `{\"dns\": [\"8.8.8.8\", \"1.1.1.1\"]}`\n4. **Flush Docker DNS**: `docker network prune`\n\nThis is a common Docker Desktop for Windows issue, especially after sleep/resume. Want me to try option 2?<|im_end|>"),

    # 4402: Python script has invisible Unicode characters
    _mt(4402, "Why does my Python script have a syntax error? It looks correct to me",
        "<|im_start|>assistant\n"
        "THOUGHT: G:invisible syntax error | N:check the file | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\validate.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1: import json\n2: \n3: def validate(data):\n4:     if data.get(\"name\"):\n5:         return True\n6:     return False<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:code looks fine visually | H:might have invisible Unicode chars | N:check for non-ASCII bytes | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"with open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/scripts/validate.py\', \'rb\') as f: data = f.read(); non_ascii = [(i, hex(b)) for i, b in enumerate(data) if b > 127]; print(f\'Non-ASCII bytes: {non_ascii}\') if non_ascii else print(\'No non-ASCII bytes\')\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Non-ASCII bytes: [(45, '0xc2'), (46, '0xa0')]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found 0xC2A0 at byte 45-46 | H:that's a UTF-8 non-breaking space (U+00A0) | invisible but not valid Python whitespace\n"
        "ANSWER: Found the issue — there's an **invisible non-breaking space** (U+00A0, bytes `0xC2 0xA0`) at position 45 in your script. This character looks identical to a regular space but Python treats it as an invalid identifier character, causing a syntax error.\n\n**Common causes:**\n- Copied code from a web page (browsers sometimes use non-breaking spaces)\n- Edited in a word processor (Word, Google Docs)\n\n**Fix:** Replace the non-breaking space with a regular space. Want me to fix it automatically?<|im_end|>"),

    # 4403: npm audit shows critical vulnerabilities
    _mt(4403, "Check my Node.js project for security vulnerabilities",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check npm vulnerabilities | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm audit 2>&1 | Select-Object -First 30"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: # npm audit report\n\nprototype-pollution-through-deep-merge  Critical\nPath: lodash\nMore info: https://github.com/advisories/GHSA-jf85-cpcp-j695\n\nRegular Expression Denial of Service    High\nPath: minimatch\nMore info: https://github.com/advisories/GHSA-f8q6-p94x-37v3\n\n3 vulnerabilities (1 moderate, 1 high, 1 critical)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 vulns including 1 critical | N:try npm audit fix | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm audit fix"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: fixed 2 of 3 vulnerabilities\n1 vulnerability required manual review:\n  prototype-pollution-through-deep-merge in lodash (Critical)\n  No fix available — lodash@4.17.15 needs update to 4.17.21 but is pinned by react-scripts<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:2 fixed, 1 critical remains | H:lodash pinned by react-scripts | N:try force fix or override\n"
        "ANSWER: Fixed **2 of 3** vulnerabilities automatically. The remaining **critical** vulnerability:\n\n| Package | Severity | Issue |\n|---|---|---|\n| lodash 4.17.15 | Critical | Prototype pollution |\n\nIt's pinned by `react-scripts`. Options:\n1. **Override**: Add to `package.json`: `\"overrides\": {\"lodash\": \"^4.17.21\"}`\n2. **Update react-scripts**: `npm install react-scripts@latest` (may have breaking changes)\n3. **Force fix**: `npm audit fix --force` (may introduce breaking changes)\n\nOption 1 (override) is safest. Want me to apply it?<|im_end|>"),

    # 4404: Python logging not showing output
    _mt(4404, "My logging statements aren't showing anything. What's wrong?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:logging not showing output | N:check logging configuration | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import logging\\nlogger = logging.getLogger(\'myapp\')\\nlogger.debug(\'Debug message\')\\nlogger.info(\'Info message\')\\nlogger.warning(\'Warning message\')\\nprint(f\'Logger level: {logger.level} ({logging.getLevelName(logger.level)})\')\\nprint(f\'Handlers: {logger.handlers}\')\\nprint(f\'Root handlers: {logging.root.handlers}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Warning message\nLogger level: 0 (NOTSET)\nHandlers: []\nRoot handlers: [<StreamHandler <stderr> (WARNING)>]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:root handler at WARNING level | H:debug and info suppressed by default | N:explain and fix\n"
        "ANSWER: Your logger has **no handlers** and falls through to the root logger, which is set to **WARNING** level by default. That's why only the warning message appeared.\n\n**Fix — add `basicConfig` before using logging:**\n```python\nimport logging\nlogging.basicConfig(\n    level=logging.DEBUG,\n    format='%(asctime)s %(name)s %(levelname)s: %(message)s'\n)\nlogger = logging.getLogger('myapp')\nlogger.info('Now this will show!')  # Works!\n```\n\n**Common mistake:** `getLogger()` without `basicConfig()` gives you a logger with no handlers. Python only adds a default handler (WARNING level) to the root logger when something first logs. Call `basicConfig()` at the start of your program.<|im_end|>"),

    # 4405: pandas groupby with NaN values
    _mt(4405, "Group the sales data by region and sum the revenue",
        "<|im_start|>assistant\n"
        "THOUGHT: G:groupby region sum revenue | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/sales.csv\')\\nresult = df.groupby(\'region\')[\'revenue\'].sum()\\nprint(result)\\nprint(f\'\\\\nTotal: ${result.sum():,.2f}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: region\nEast      125000.0\nNorth      87500.0\nSouth     145000.0\nWest      110000.0\nName: revenue, dtype: float64\n\nTotal: $467,500.00<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:grouped and summed | N:check if any rows were dropped due to NaN regions | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/sales.csv\')\\nnull_regions = df[df[\'region\'].isna()]\\nif len(null_regions) > 0:\\n    print(f\'WARNING: {len(null_regions)} rows with null region (${null_regions[\\\"revenue\\\"].sum():,.2f} revenue) were excluded from groupby!\')\\nelse:\\n    print(\'All rows have valid regions\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: WARNING: 12 rows with null region ($23,400.00 revenue) were excluded from groupby!<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:12 rows with NaN region dropped silently | $23,400 missing from totals\n"
        "ANSWER: **Revenue by Region:**\n\n| Region | Revenue |\n|---|---|\n| South | $145,000 |\n| East | $125,000 |\n| West | $110,000 |\n| North | $87,500 |\n| **Subtotal** | **$467,500** |\n\n**Warning**: 12 rows with **missing region** values ($23,400 revenue) were silently excluded by `groupby()` — pandas drops NaN keys by default. The true total is **$490,900**. Want me to categorize those rows as \"Unknown\" and include them?<|im_end|>"),

    # 4406: subprocess timeout
    _mt(4406, "Run the benchmark suite",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run benchmarks | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -m pytest tests/benchmark/ -v --timeout=30"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: tests/benchmark/test_inference.py::test_large_context FAILED\nsubprocess.TimeoutExpired: Command timed out after 30 seconds\n\ntests/benchmark/test_embedding.py::test_batch_encode PASSED (4.2s)\ntests/benchmark/test_tool_routing.py::test_semantic_match PASSED (1.8s)\n\n1 failed, 2 passed<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:1 benchmark timed out at 30s | H:large context inference is slow | N:this is a benchmark, timeouts are expected for large contexts\n"
        "ANSWER: **Benchmark Results:**\n\n| Test | Result | Time |\n|---|---|---|\n| test_large_context | **TIMEOUT** | >30s |\n| test_batch_encode | PASSED | 4.2s |\n| test_semantic_match | PASSED | 1.8s |\n\nThe large context inference benchmark exceeded the 30-second timeout. This could be:\n1. **Expected** for very large contexts on the 7900 XT\n2. **Needs optimization** (context length, batch size)\n\nWant me to rerun with a higher timeout (`--timeout=120`) or profile the inference to find the bottleneck?<|im_end|>"),

    # 4407: environment variable with spaces breaks command
    _mt(4407, "Set the project path and run the build",
        "<|im_start|>assistant\n"
        "THOUGHT: G:set project path and build | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PROJECT_PATH=C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign; python $env:PROJECT_PATH\\\\build.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: python : The term \'C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\build.py\' is not recognized.\nThe file C:\\Users\\treyd\\OneDrive is not a valid path.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:path with spaces in OneDrive broke | H:need quotes around the path | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PROJECT_PATH=\'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\'; python \\"$env:PROJECT_PATH\\\\build.py\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Build started...\nBuild complete: 45 modules compiled successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:build succeeded with quoted path | success\n"
        "ANSWER: Build complete — **45 modules compiled**. The initial failure was because the path contains a space (in `OneDrive`). PowerShell split the unquoted path at the space. Always **quote paths** that may contain spaces: `\"$env:PROJECT_PATH\\build.py\"`.<|im_end|>"),

    # 4408: git blame on deleted line
    _mt(4408, "Who removed the rate limiting code from the API?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:find who removed rate limiting | N:search git log for deleted code | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log -p --all -S \'rate_limit\' -- \'*.py\' | Select-Object -First 40"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: commit 7a8b9c0d\nAuthor: treyd <treyd@example.com>\nDate:   Mon Mar 3 14:30:00 2026 -0800\n\n    Refactor API middleware\n\ndiff --git a/sovereign_titan/api/middleware.py b/sovereign_titan/api/middleware.py\n--- a/sovereign_titan/api/middleware.py\n+++ b/sovereign_titan/api/middleware.py\n@@ -45,12 +45,6 @@\n-class RateLimiter:\n-    def __init__(self, max_requests=100, window=60):\n-        self.max_requests = max_requests\n-        self.window = window\n-        self.requests = {}\n-\n     class CORSMiddleware:<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found deletion | H:treyd removed rate limiting on March 3 in commit 7a8b9c0d during middleware refactor\n"
        "ANSWER: The rate limiting code was removed by **treyd** on **March 3, 2026** in commit `7a8b9c0d` (\"Refactor API middleware\").\n\nThe entire `RateLimiter` class was deleted from `sovereign_titan/api/middleware.py`. To restore it:\n\n1. **Cherry-pick the old code**: `git show 7a8b9c0d^:sovereign_titan/api/middleware.py` (shows the file before deletion)\n2. **Revert the commit**: `git revert 7a8b9c0d` (if you want to undo the whole refactor)\n\nWant me to restore just the rate limiting class?<|im_end|>"),

    # 4409: pip install in wrong Python
    _mt(4409, "Install flask but it's not showing up when I import it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:flask import failing after install | N:check which Python pip installed to | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip show flask 2>$null | Select-String \'Location\'; echo \'=== Python ==\'; python -c \\"import sys; print(sys.executable)\\"; echo \'=== Pip ==\'; pip --version"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Location: C:\\Python312\\Lib\\site-packages\n=== Python ===\nC:\\Users\\treyd\\.venv\\Scripts\\python.exe\n=== Pip ===\npip 24.0 from C:\\Python312\\Lib\\site-packages\\pip (python 3.12)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pip installs to C:\\Python312 but python runs from .venv | H:pip and python point to different installations\n"
        "ANSWER: **Found the issue** — `pip` and `python` are pointing to different installations:\n\n| Command | Path |\n|---|---|\n| python | `.venv\\Scripts\\python.exe` (virtual environment) |\n| pip | `C:\\Python312\\Lib\\site-packages` (system Python) |\n\nFlask was installed in system Python, but you're running the venv Python. **Fix:**\n\n```powershell\n# Use the venv's pip:\npython -m pip install flask\n\n# Or activate the venv first:\n.\\.venv\\Scripts\\activate\npip install flask\n```\n\nAlways use `python -m pip install` to ensure pip matches your Python. Want me to install Flask in the venv?<|im_end|>"),

    # 4410: WSL path mapping issue
    _mt(4410, "Access the Windows file from inside WSL",
        "<|im_start|>assistant\n"
        "THOUGHT: G:access Windows file from WSL | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl cat C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\config.yaml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: cat: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\config.yaml: No such file or directory<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Windows path doesn't work in WSL | H:WSL mounts Windows drives under /mnt/ | N:use WSL path format | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl cat \'/mnt/c/Users/treyd/OneDrive/Desktop/sovereign/config.yaml\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: server:\n  host: localhost\n  port: 8000\ndatabase:\n  host: localhost\n  port: 5432<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:read successfully with /mnt/c/ prefix | success\n"
        "ANSWER: Here's your config:\n```yaml\nserver:\n  host: localhost\n  port: 8000\ndatabase:\n  host: localhost\n  port: 5432\n```\n\nWindows paths don't work directly in WSL. Use the **mounted drive path**:\n- `C:\\Users\\treyd\\` → `/mnt/c/Users/treyd/`\n- `D:\\Data\\` → `/mnt/d/Data/`\n\nFor the reverse (WSL → Windows): `\\\\wsl$\\Ubuntu\\home\\treyd\\`<|im_end|>"),

    # 4411: JSON with comments (JSONC)
    _mt(4411, "Parse the VS Code settings file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse VS Code settings | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nwith open(\'C:/Users/treyd/AppData/Roaming/Code/User/settings.json\') as f:\\n    settings = json.load(f)\\nfor k, v in list(settings.items())[:5]:\\n    print(f\'{k}: {v}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: json.decoder.JSONDecodeError: Expecting value: line 2 column 3 (char 4)\n// This is a comment<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:JSON parse error from comments | H:VS Code uses JSONC (JSON with Comments), standard json module can't parse it | N:strip comments first | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re, json\\n\\nwith open(\'C:/Users/treyd/AppData/Roaming/Code/User/settings.json\') as f:\\n    text = f.read()\\n\\n# Strip // comments and /* */ block comments\\ntext = re.sub(r\'//.*?$\', \'\', text, flags=re.MULTILINE)\\ntext = re.sub(r\'/\\\\*.*?\\\\*/\', \'\', text, flags=re.DOTALL)\\n# Strip trailing commas\\ntext = re.sub(r\',\\\\s*([}\\\\]])\', r\'\\\\1\', text)\\n\\nsettings = json.loads(text)\\nprint(f\'Loaded {len(settings)} settings:\')\\nfor k, v in list(settings.items())[:5]:\\n    print(f\'  {k}: {v}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Loaded 23 settings:\n  editor.fontSize: 14\n  editor.tabSize: 4\n  python.defaultInterpreterPath: C:\\Users\\treyd\\.venv\\Scripts\\python.exe\n  workbench.colorTheme: One Dark Pro\n  terminal.integrated.shell.windows: C:\\Windows\\System32\\bash.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:parsed 23 settings after stripping comments | success\n"
        "ANSWER: **VS Code Settings** (23 total, showing first 5):\n\n| Setting | Value |\n|---|---|\n| editor.fontSize | 14 |\n| editor.tabSize | 4 |\n| python.defaultInterpreterPath | .venv Python |\n| workbench.colorTheme | One Dark Pro |\n| terminal.integrated.shell | bash.exe |\n\nVS Code uses **JSONC** (JSON with Comments), which standard `json.loads()` can't parse. Had to strip `//` comments and trailing commas first. For a proper JSONC parser, use the `json5` or `commentjson` package.<|im_end|>"),

    # 4412: webpack dev server websocket error
    _mt(4412, "The React dev server shows a WebSocket connection error",
        "<|im_start|>assistant\n"
        "THOUGHT: G:WebSocket error in dev server | N:check the error details | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm start 2>&1 | Select-String -Pattern \'WebSocket|WDS|error\' | Select-Object -First 5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WDS] Disconnected!\nWebSocket connection to \'ws://localhost:3000/ws\' failed: Connection closed before receiving a handshake response<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:WebSocket for hot reload failing | H:likely a proxy or firewall blocking WS connections | N:check if running behind a proxy\n"
        "ANSWER: The **Hot Module Replacement (HMR)** WebSocket is failing. The app still works but won't auto-reload on code changes. Common causes:\n\n1. **Antivirus/firewall** blocking WebSocket connections\n2. **Proxy or VPN** interfering with WS protocol upgrade\n3. **Running in a container** without WS port forwarding\n\n**Fixes:**\n- Add to `.env`: `WDS_SOCKET_PORT=0` (auto-detect)\n- Or: `CHOKIDAR_USEPOLLING=true` (fallback to file polling)\n- Or set in `package.json`: `\"proxy\": \"http://localhost:8000\"` if using API proxy\n\nThe page will still work — you'll just need to manually refresh to see changes. Want me to apply a fix?<|im_end|>"),

    # 4413: dotenv file not loaded
    _mt(4413, "My API key environment variable isn't being loaded",
        "<|im_start|>assistant\n"
        "THOUGHT: G:env var not loaded | N:check .env file and loading | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && if (Test-Path .env) { echo \'.env exists\'; Get-Content .env | Select-String \'API_KEY\' | ForEach-Object { $parts = $_.ToString().Split(\'=\'); echo \\"$($parts[0])=****$(($parts[1])[-4..-1] -join \'\')\\" } } else { echo \'.env not found\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: .env exists\nAPI_KEY=****xyz9<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:.env exists with API_KEY | H:file exists but Python might not be loading it | N:check if python-dotenv is installed and used | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip show python-dotenv 2>$null | Select-String \'Version\'; Select-String -Path sovereign_titan/**/*.py -Pattern \'load_dotenv|dotenv\' -ErrorAction SilentlyContinue"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (no output)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:python-dotenv not installed and not imported | H:the .env file is never loaded\n"
        "ANSWER: Found the issue — **python-dotenv is not installed** and no code loads the `.env` file. The `.env` file exists with your API key, but nothing reads it.\n\n**Fix:**\n```bash\npip install python-dotenv\n```\n\nThen add to your entry point (e.g., `cli/entry.py`):\n```python\nfrom dotenv import load_dotenv\nload_dotenv()  # Loads .env into os.environ\n```\n\nAlternatively, load environment variables manually:\n```powershell\n$env:API_KEY = (Get-Content .env | Select-String 'API_KEY').ToString().Split('=',2)[1]\n```\n\nWant me to install python-dotenv and add the import?<|im_end|>"),

    # 4414: TypeError from None return
    _mt(4414, "Why is my function returning None instead of the result?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:function returns None | N:check the function | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def calculate_total(items):\\n    total = 0\\n    for item in items:\\n        total += item[\'price\'] * item[\'qty\']\\n    # Missing return statement!\\n\\nresult = calculate_total([{\'price\': 10, \'qty\': 3}, {\'price\': 5, \'qty\': 2}])\\nprint(f\'Result: {result}\')\\nprint(f\'Type: {type(result)}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Result: None\nType: <class \'NoneType\'><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:returns None | H:function has no return statement | obvious fix\n"
        "ANSWER: The function is **missing a `return` statement**. In Python, if a function doesn't explicitly return a value, it returns `None` by default.\n\n**Fix:** Add `return total` at the end:\n```python\ndef calculate_total(items):\n    total = 0\n    for item in items:\n        total += item['price'] * item['qty']\n    return total  # ← Was missing!\n```\n\nThis is one of the most common Python bugs — especially after writing the logic correctly but forgetting the return. The correct result would be **$40** (10×3 + 5×2).<|im_end|>"),

    # 4415: container volume mount permissions
    _mt(4415, "Mount my project directory into the Docker container",
        "<|im_start|>assistant\n"
        "THOUGHT: G:mount project into Docker | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run --rm -v C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign:/app python:3.12-slim ls /app"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ls: cannot access \'/app\': Permission denied<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:permission denied on mount | H:Docker Desktop file sharing not enabled for this path | N:check Docker file sharing settings\n"
        "ANSWER: The volume mount got a **permission denied** error. This typically happens on Docker Desktop for Windows when:\n\n1. **File sharing isn't enabled** for the drive/directory in Docker Desktop Settings → Resources → File Sharing\n2. **OneDrive** paths sometimes have permission restrictions for Docker\n\n**Fixes:**\n1. Open Docker Desktop → Settings → Resources → File Sharing → Add `C:\\Users\\treyd\\OneDrive\\Desktop`\n2. Or use a non-OneDrive path: copy project to `C:\\dev\\sovereign` and mount that\n3. Or use WSL 2 backend with the project stored in the WSL filesystem\n\nWant me to try copying the project to a simpler path?<|im_end|>"),

    # 4416: Python multiprocessing pickle error
    _mt(4416, "Parallelize this computation with multiprocessing",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parallelize with multiprocessing | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from multiprocessing import Pool\\n\\ndef process(x):\\n    return x ** 2\\n\\nlambda_fn = lambda x: x ** 2\\n\\nwith Pool(4) as pool:\\n    results = pool.map(lambda_fn, range(10))\\n    print(results)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: _pickle.PicklingError: Can\'t pickle <function <lambda> at 0x000001A2>: attribute lookup <lambda> on __main__ failed<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:can't pickle lambda | H:multiprocessing needs to serialize functions to send to worker processes, lambdas aren't picklable | N:use named function instead | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from multiprocessing import Pool\\n\\ndef process(x):\\n    return x ** 2\\n\\nif __name__ == \'__main__\':\\n    with Pool(4) as pool:\\n        results = pool.map(process, range(10))\\n        print(f\'Results: {results}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results: [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:worked with named function | success\n"
        "ANSWER: Results: `[0, 1, 4, 9, 16, 25, 36, 49, 64, 81]`\n\nTwo fixes applied:\n1. **Replaced lambda with named function** — `multiprocessing` uses pickle to send functions to worker processes, and lambdas aren't picklable\n2. **Added `if __name__ == '__main__'`** guard — required on Windows to prevent recursive spawning\n\nFor lambdas and closures, use `concurrent.futures.ThreadPoolExecutor` instead (threads share memory, no pickling needed).<|im_end|>"),

    # 4417: git squash confusion
    _mt(4417, "Squash my last 3 commits into one",
        "<|im_start|>assistant\n"
        "THOUGHT: G:squash last 3 commits | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: d4e5f6a Fix typo in readme\n3a4b5c6 Add error handling\n1a2b3c4 Initial rate limiter implementation\n9z8y7x6 Previous feature complete\n7w6v5u4 Update dependencies<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:want to squash d4e5f6a + 3a4b5c6 + 1a2b3c4 into one | N:use soft reset approach (interactive rebase needs terminal)\n"
        "ANSWER: I'll squash the last 3 commits (`Fix typo`, `Add error handling`, `Initial rate limiter`) into one. Since interactive rebase requires terminal input, the safest non-interactive approach is:\n\n```bash\n# Soft reset to 3 commits back (keeps all changes staged)\ngit reset --soft HEAD~3\n\n# Create a single new commit\ngit commit -m \"Add rate limiter with error handling\"\n```\n\nThis will combine all changes from those 3 commits into one new commit. **Note**: Only do this for commits that haven't been pushed yet.\n\nWant me to proceed? What commit message should the squashed commit have?<|im_end|>"),

    # 4418: aiohttp session not closed warning
    _mt(4418, "Run the async web scraper",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run async scraper | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\scraper.py 2>&1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Scraped 15 pages successfully.\nResourceWarning: unclosed <aiohttp.ClientSession object at 0x7f8b3c>\nUnclosed client session\nUnclosed connector<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:unclosed aiohttp session | H:resource leak — session not properly closed | N:need async context manager\n"
        "ANSWER: The scraper works but has a **resource leak** — the aiohttp `ClientSession` isn't being properly closed, which can cause connection pool exhaustion in long-running scripts.\n\n**Fix:** Always use `async with` for sessions:\n```python\n# Wrong:\nsession = aiohttp.ClientSession()\nawait session.get(url)\n# session never closed!\n\n# Right:\nasync with aiohttp.ClientSession() as session:\n    await session.get(url)\n# automatically closed when block exits\n```\n\nThe 15 pages were scraped successfully — this is just a cleanup warning. Want me to fix the script?<|im_end|>"),

    # 4419: network timeout with no retry
    _mt(4419, "Download the dataset from the API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:download dataset from API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/datasets/large-corpus/download"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Connection timed out after 30 seconds. The server did not respond in time.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:timeout | H:large dataset download takes longer than 30s | N:use shell with longer timeout and progress | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl.exe -L -o C:\\\\Users\\\\treyd\\\\Downloads\\\\corpus.zip --progress-bar --connect-timeout 10 --max-time 600 --retry 3 \'https://api.example.com/datasets/large-corpus/download\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ######################################### 100%\n  % Total    Received  Average Speed\n100  450M  100  450M    0     0  12.5M      0  0:00:36  0:00:36 --:--:-- 14.2M<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:downloaded 450MB in 36 seconds | success with curl and longer timeout\n"
        "ANSWER: Downloaded **450 MB** dataset to `C:\\Users\\treyd\\Downloads\\corpus.zip` in 36 seconds. The web_fetch tool has a 30-second timeout which was too short for this large download. Used `curl` with:\n- 10-minute max timeout (`--max-time 600`)\n- Automatic retry on failure (`--retry 3`)\n- Progress bar for visibility\n\nWant me to extract and inspect the dataset?<|im_end|>"),
]
