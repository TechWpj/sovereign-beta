"""Round 5 — Error Recovery SFT Examples (Batch 24).

Nums 4460-4479 (20 examples).
Focus: package manager issues, runtime errors, service failures, data corruption.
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

    # 4460: yarn install fails with integrity check
    _tc(4460, "Install the project dependencies with yarn",
        "THOUGHT: G:yarn install | H:yarn project | N:install deps | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"yarn install\"}\n"
        "OBSERVATION: error Integrity check failed for \"react\" (computed integrity doesn't match our records)\n"
        "THOUGHT: XX:shell(yarn integrity check failed — cached package corrupted) | FIX: clean cache\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"yarn cache clean && yarn install\"}\n"
        "OBSERVATION: success Saved lockfile.\nDone in 45.2s.\n"
        "THOUGHT: installed after clearing corrupted cache\n"
        "ANSWER: Dependencies installed. The integrity check failure was caused by a corrupted package in yarn's cache. Cleared the cache and reinstalled successfully."),

    # 4461: Python script fails with PermissionError on Windows
    _tc(4461, "Delete the old log files",
        "THOUGHT: G:delete old log files | H:log directory | N:file deletion | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Remove-Item logs/*.log -Force\"}\n"
        "OBSERVATION: Remove-Item: The process cannot access the file 'C:\\project\\logs\\app.log' because it is being used by another process.\n"
        "THOUGHT: XX:shell(file locked by another process) | FIX: find what's locking it\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Where-Object {$_.Modules.FileName -like '*logs*'} | Select-Object Name, Id | Format-Table\"}\n"
        "OBSERVATION: Name   Id\n----   --\npython 18320\n"
        "THOUGHT: Python process has the log file open — can delete other logs, inform about locked one\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem logs/*.log | Where-Object {$_.Name -ne 'app.log'} | Remove-Item -Force; (Get-ChildItem logs/*.log).Name\"}\n"
        "OBSERVATION: app.log\n"
        "ANSWER: Deleted all log files except `app.log`, which is currently locked by the Python process (PID 18320). To delete it:\n1. Stop the Python process first, or\n2. Configure log rotation so the application releases old log files automatically"),

    # 4462: Docker build fails — COPY file not found
    _tc(4462, "Build my Docker image",
        "THOUGHT: G:build Docker image | H:Dockerfile | N:docker build | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker build -t myapp .\"}\n"
        "OBSERVATION: COPY failed: file not found in build context or excluded by .dockerignore: stat requirements.txt: file does not exist\n"
        "THOUGHT: XX:shell(requirements.txt not in build context — maybe wrong dir or .dockerignore) | FIX: check\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"ls requirements.txt && cat .dockerignore 2>/dev/null | grep -i req\"}\n"
        "OBSERVATION: requirements.txt\n*.txt\n"
        "THOUGHT: requirements.txt exists but .dockerignore has *.txt which excludes it!\n"
        "ANSWER: Your `.dockerignore` contains `*.txt` which excludes `requirements.txt` from the Docker build context. Fix by adding an exception to `.dockerignore`:\n\n```\n*.txt\n!requirements.txt\n```\n\nThe `!` prefix creates an exception, allowing `requirements.txt` through while still ignoring other `.txt` files."),

    # 4463: npm audit finds critical vulnerabilities
    _tc(4463, "Check if my project has any security vulnerabilities",
        "THOUGHT: G:check for vulnerabilities | H:npm project | N:security audit | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm audit\"}\n"
        "OBSERVATION: found 12 vulnerabilities (3 low, 5 moderate, 3 high, 1 critical)\n\ncritical: Prototype Pollution in lodash\n  Package: lodash\n  Dependency of: react-scripts\n  Path: react-scripts > webpack > lodash\n  More info: https://github.com/advisories/GHSA-xxxx\n"
        "THOUGHT: 12 vulnerabilities including 1 critical in lodash (transitive dependency) | try auto-fix\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm audit fix\"}\n"
        "OBSERVATION: fixed 8 of 12 vulnerabilities in 1245 scanned packages\n4 vulnerabilities require manual review\n"
        "THOUGHT: 8 fixed automatically, 4 remain (likely breaking changes)\n"
        "ANSWER: **Security audit results:**\n- Fixed 8 of 12 vulnerabilities automatically\n- 4 remaining require manual review (they need major version bumps that might break things)\n\nThe critical lodash vulnerability is in `react-scripts`'s dependency chain. Options:\n1. `npm audit fix --force` — force fix (may introduce breaking changes)\n2. Update `react-scripts` to latest version\n3. If using Create React App, consider migrating to Vite (CRA is deprecated)"),

    # 4464: Python multiprocessing fails on Windows
    _tc(4464, "Run my parallel processing script",
        "THOUGHT: G:run parallel processing | H:Python multiprocessing | N:execute | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python parallel.py\"}\n"
        "OBSERVATION: RuntimeError: \n        An attempt has been made to start a new process before the\n        current process has finished its bootstrapping phase.\n        This probably means that you are not using fork to start your\n        child processes and you have forgotten to use the proper idiom\n        in the main module:\n\n            if __name__ == '__main__':\n                ...\n"
        "THOUGHT: XX:shell(missing if __name__ == '__main__' guard — required on Windows for multiprocessing) | INFO: explain\n"
        "ANSWER: Your multiprocessing script needs the `if __name__ == '__main__':` guard. On Windows, Python uses `spawn` (not `fork`) to create child processes, which re-imports the module — without the guard, it creates infinite processes.\n\n**Fix:**\n```python\nfrom multiprocessing import Pool\n\ndef process(item):\n    return item * 2\n\nif __name__ == '__main__':  # Required on Windows!\n    with Pool(4) as pool:\n        results = pool.map(process, range(100))\n    print(results)\n```\n\nEverything that creates processes must be inside the `if __name__ == '__main__':` block."),

    # 4465: Git merge conflict in binary file
    _tc(4465, "Merge the feature branch into main",
        "THOUGHT: G:merge feature branch | H:git repo | N:git merge | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git merge feature/new-design\"}\n"
        "OBSERVATION: Auto-merging src/app.py\nCONFLICT (content): Merge conflict in src/app.py\nwarning: Cannot merge binary files: assets/logo.png\nAutomatic merge failed; fix conflicts and then commit the result.\n"
        "THOUGHT: XX:shell(merge conflict in code + binary file conflict) | INFO: explain resolution\n"
        "ANSWER: Merge has two conflicts:\n\n**1. `src/app.py`** — text conflict (resolvable):\n- Open the file, find `<<<<<<<` markers\n- Choose the correct code from each side\n- Stage: `git add src/app.py`\n\n**2. `assets/logo.png`** — binary conflict (can't auto-merge):\n- Choose which version to keep:\n  - Keep ours: `git checkout --ours assets/logo.png`\n  - Keep theirs: `git checkout --theirs assets/logo.png`\n- Stage: `git add assets/logo.png`\n\nAfter resolving both: `git commit` to complete the merge."),

    # 4466: Flask app returns 500 with no error details
    _mt(4466, "My Flask API is returning 500 errors but I can't see why",
        "<|im_start|>assistant\n"
        "THOUGHT: G:diagnose Flask 500 errors | H:Flask app | N:enable debug logging | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"curl -s http://localhost:5000/api/users | head -5\"}\n"
        "OBSERVATION: <!DOCTYPE HTML PUBLIC>\n<title>500 Internal Server Error</title>\n<h1>Internal Server Error</h1>\n<p>The server encountered an internal error</p>\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: generic 500 — Flask not showing traceback (debug mode off) | check app logs\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"tail -20 flask.log 2>/dev/null || echo 'No flask.log found'\"}\n"
        "OBSERVATION: No flask.log found\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: no log file — check stderr from the Flask process or enable debug mode\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:FLASK_DEBUG=1; flask run 2>&1 | Select-Object -First 30\"}\n"
        "OBSERVATION: * Running on http://127.0.0.1:5000\n* Debugger is active!\nTraceback (most recent call last):\n  File \"app.py\", line 42, in get_users\n    users = db.session.query(User).all()\nsqlalchemy.exc.OperationalError: (sqlite3.OperationalError) no such table: users\n"
        "ANSWER: Found the issue: **SQLAlchemy `OperationalError` — the `users` table doesn't exist** in your SQLite database.\n\nThe 500 error was hidden because Flask debug mode was off and no logging was configured.\n\n**Fix:**\n```python\n# In your Flask app, create tables:\nwith app.app_context():\n    db.create_all()\n```\n\nOr run your migration: `flask db upgrade`\n"
        "<|im_end|>"),

    # 4467: pip install from private registry fails
    _tc(4467, "Install the internal analytics package",
        "THOUGHT: G:install internal package | H:pip | N:install from private registry | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip install company-analytics\"}\n"
        "OBSERVATION: ERROR: Could not find a version that satisfies the requirement company-analytics\nERROR: No matching distribution found for company-analytics\n"
        "THOUGHT: XX:shell(package not on PyPI — it's an internal package) | FIX: need private index URL\n"
        "ANSWER: `company-analytics` isn't on the public PyPI — it's an internal package. You need to specify your company's private package registry:\n\n```bash\npip install company-analytics --index-url https://pypi.company.com/simple/\n```\n\nOr add it to `pip.conf` (permanent):\n```ini\n[global]\nextra-index-url = https://pypi.company.com/simple/\n```\n\nIf it's a Git repository:\n```bash\npip install git+https://github.com/company/analytics.git\n```"),

    # 4468: JavaScript heap snapshot too large
    _tc(4468, "My Node.js app keeps running out of memory",
        "THOUGHT: G:diagnose Node.js memory issue | H:Node.js app | N:memory profiling | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"node --max-old-space-size=4096 --expose-gc -e \\\"const v8 = require('v8'); console.log(JSON.stringify(v8.getHeapStatistics(), null, 2))\\\"\"}\n"
        "OBSERVATION: {\n  \"total_heap_size\": 4194304,\n  \"used_heap_size\": 2831648,\n  \"heap_size_limit\": 4294967296\n}\n"
        "THOUGHT: heap limit at 4GB — check what's consuming memory in the actual app\n"
        "ANSWER: Your Node.js app's default heap limit (~1.7GB) is likely too small. Common causes of Node.js memory issues:\n\n**Quick fixes:**\n1. Increase heap: `node --max-old-space-size=4096 app.js` (4GB)\n2. For production: set in `NODE_OPTIONS` env var\n\n**Root cause investigation:**\n1. **Memory leak detection**: Run with `--inspect` and use Chrome DevTools Memory tab\n2. **Common leaks**:\n   - Event listeners not removed (`.on()` without `.off()`)\n   - Growing arrays/maps (caches without eviction)\n   - Closures capturing large scopes\n   - Global variables accumulating data\n3. **Take heap snapshots**: Compare snapshots over time to find growing objects\n\n```bash\nnode --inspect --max-old-space-size=4096 app.js\n# Then open chrome://inspect in Chrome\n```"),

    # 4469: Python venv activation fails in PowerShell
    _tc(4469, "Activate the Python virtual environment",
        "THOUGHT: G:activate venv | H:Python venv | N:activate | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"source venv/bin/activate\"}\n"
        "OBSERVATION: source: not found\n"
        "THOUGHT: XX:shell(source is bash syntax — we're in PowerShell on Windows) | FIX: use PowerShell activation script\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \".\\\\venv\\\\Scripts\\\\Activate.ps1\"}\n"
        "OBSERVATION: (venv) PS C:\\project>\n"
        "THOUGHT: activated using Windows PowerShell syntax\n"
        "ANSWER: Virtual environment activated. On Windows PowerShell, use `.\\venv\\Scripts\\Activate.ps1` instead of `source venv/bin/activate` (which is for bash/Linux)."),

    # 4470: React build fails — out of memory during CSS extraction
    _tc(4470, "Build the React app for production",
        "THOUGHT: G:production React build | H:React project | N:build | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm run build\"}\n"
        "OBSERVATION: <--- Last few GCs --->\n[12345:0x5555b8] 89234 ms: Mark-sweep (reduce) 2047.9 (2048.0) -> 2047.3 (2048.0) MB\nFATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory\nDuring CSS extraction (MiniCssExtractPlugin)\n"
        "THOUGHT: XX:shell(OOM during CSS extraction — large CSS bundle or duplicate imports) | FIX: increase memory + investigate\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$env:NODE_OPTIONS='--max-old-space-size=8192'; npm run build\"}\n"
        "OBSERVATION: Creating an optimized production build...\nCompiled successfully.\n\nFile sizes after gzip:\n  245.6 kB  build/static/js/main.chunk.js\n  89.4 kB   build/static/css/main.chunk.css\n"
        "THOUGHT: build succeeded with more memory — CSS is 89KB which is reasonable\n"
        "ANSWER: Production build completed. The CSS extraction phase needed more memory — I increased the Node.js heap to 8GB. Your final CSS bundle is 89KB (reasonable).\n\nTo make this permanent, add to `package.json`:\n```json\n\"scripts\": {\n  \"build\": \"cross-env NODE_OPTIONS=--max-old-space-size=8192 react-scripts build\"\n}\n```\n\nIf this keeps happening, check for duplicate CSS imports or unused stylesheets."),

    # 4471: SQLite database locked by another process
    _tc(4471, "Query the application database",
        "THOUGHT: G:query SQLite database | H:app.db | N:SQL query | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ncur = conn.cursor()\\ncur.execute('SELECT COUNT(*) FROM orders')\\nresult = cur.fetchone()[0]\\nconn.close()\\nresult\"}\n"
        "OBSERVATION: sqlite3.OperationalError: database is locked\n"
        "THOUGHT: XX:code_execute(database locked — another process has a write lock) | FIX: use WAL mode or find locking process\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Process | Where-Object {$_.Modules.FileName -like '*app.db*' -or $_.Name -eq 'python'} | Select-Object Name, Id | Format-Table\"}\n"
        "OBSERVATION: Name   Id\n----   --\npython 18320\npython 21456\n"
        "THOUGHT: two Python processes — one likely has a long-running transaction | try with timeout\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db', timeout=10)\\ncur = conn.cursor()\\ncur.execute('SELECT COUNT(*) FROM orders')\\nresult = cur.fetchone()[0]\\nconn.close()\\nresult\"}\n"
        "OBSERVATION: 15847\n"
        "ANSWER: **15,847 orders** in the database. The initial query failed because another Python process had the database locked. I added a 10-second timeout which waited for the lock to release. To prevent this permanently, enable WAL mode: `PRAGMA journal_mode=WAL;` — it allows concurrent reads while writing."),

    # 4472: Git refuses to checkout — untracked files would be overwritten
    _tc(4472, "Switch to the develop branch",
        "THOUGHT: G:checkout develop branch | H:git repo | N:branch switch | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git checkout develop\"}\n"
        "OBSERVATION: error: The following untracked working tree files would be overwritten by checkout:\n\tconfig/settings.json\n\t.env.local\nPlease move or remove them before you switch branches.\n"
        "THOUGHT: XX:shell(untracked local files conflict with files in develop branch) | FIX: stash or rename\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mkdir -p /tmp/backup && cp config/settings.json .env.local /tmp/backup/ && git checkout develop\"}\n"
        "OBSERVATION: Switched to branch 'develop'\n"
        "THOUGHT: backed up files and switched\n"
        "ANSWER: Switched to `develop` branch. Your untracked `config/settings.json` and `.env.local` files conflicted with files in the develop branch. I backed them up to `/tmp/backup/` before switching. You can restore them later if needed."),

    # 4473: Docker container exits immediately
    _tc(4473, "My Docker container keeps exiting immediately after start",
        "THOUGHT: G:diagnose Docker container exit | H:Docker | N:check logs | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"docker logs $(docker ps -a -q --latest) 2>&1 | tail -10\"}\n"
        "OBSERVATION: /docker-entrypoint.sh: line 15: exec: node: not found\n"
        "THOUGHT: node not found — likely using wrong base image or missing node installation\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"head -5 Dockerfile\"}\n"
        "OBSERVATION: FROM alpine:latest\nWORKDIR /app\nCOPY . .\nRUN npm install\nCMD [\"node\", \"server.js\"]\n"
        "THOUGHT: using alpine:latest which doesn't have Node.js — should use node:alpine\n"
        "ANSWER: Your container exits because `node` isn't installed. The Dockerfile uses `alpine:latest` (plain Linux) instead of `node:alpine` (Linux + Node.js).\n\n**Fix line 1 of your Dockerfile:**\n```dockerfile\nFROM node:18-alpine  # instead of FROM alpine:latest\n```\n\nThen rebuild: `docker build -t myapp . && docker run myapp`"),

    # 4474: Python asyncio RuntimeError — event loop already running
    _tc(4474, "Run my async function in the Jupyter notebook",
        "THOUGHT: G:run async in Jupyter | H:Jupyter + asyncio | N:execute | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import asyncio\\nasync def fetch_data():\\n    await asyncio.sleep(1)\\n    return 'data'\\nasyncio.run(fetch_data())\"}\n"
        "OBSERVATION: RuntimeError: asyncio.run() cannot be called from a running event loop\n"
        "THOUGHT: XX:code_execute(Jupyter already has an event loop running — can't nest asyncio.run()) | FIX: use await directly or nest_asyncio\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import asyncio\\nimport nest_asyncio\\nnest_asyncio.apply()\\n\\nasync def fetch_data():\\n    await asyncio.sleep(1)\\n    return 'data'\\nasyncio.run(fetch_data())\"}\n"
        "OBSERVATION: 'data'\n"
        "ANSWER: Got the data. Jupyter notebooks already run an asyncio event loop, so `asyncio.run()` fails. I used `nest_asyncio.apply()` to allow nested event loops. Alternatively, in Jupyter you can use `await` directly:\n```python\nresult = await fetch_data()  # works in Jupyter cells\n```"),

    # 4475: npm run dev fails — port already in use
    _tc(4475, "Start the Next.js development server",
        "THOUGHT: G:start Next.js dev server | H:Next.js project | N:npm run dev | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"npm run dev\"}\n"
        "OBSERVATION: Error: listen EADDRINUSE: address already in use :::3000\n"
        "THOUGHT: XX:shell(port 3000 already in use) | FIX: find and kill the process or use different port\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | Select-Object OwningProcess | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Name, Id\"}\n"
        "OBSERVATION: Name Id\n---- --\nnode 15230\n"
        "THOUGHT: old Node.js process on port 3000 — kill it and restart\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Stop-Process -Id 15230 -Force; npm run dev\"}\n"
        "OBSERVATION: ready - started server on 0.0.0.0:3000, url: http://localhost:3000\n"
        "ANSWER: Next.js dev server is running at http://localhost:3000. An old Node.js process was already using port 3000 — I killed it and restarted."),

    # 4476: Python logging silently swallowed
    _tc(4476, "Why aren't my log messages showing up?",
        "THOUGHT: G:Python logging not showing | H:Python app | N:diagnose logging config | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -c \\\"import logging; logging.info('test message')\\\"\"}\n"
        "OBSERVATION: \n"
        "THOUGHT: no output — root logger defaults to WARNING level, info messages are below threshold\n"
        "ANSWER: Python's root logger defaults to **WARNING** level — `logging.info()` and `logging.debug()` messages are silently dropped.\n\n**Fix — set the level at the start of your app:**\n```python\nimport logging\nlogging.basicConfig(level=logging.INFO)  # or DEBUG\nlogging.info('Now this appears!')  # ✓\n```\n\n**Or use a proper config:**\n```python\nlogging.basicConfig(\n    level=logging.INFO,\n    format='%(asctime)s %(levelname)s %(name)s: %(message)s',\n    handlers=[logging.StreamHandler(), logging.FileHandler('app.log')]\n)\n```\n\nCommon gotcha: If `basicConfig()` was already called (even by a library), subsequent calls are ignored. Use `logging.root.setLevel(logging.INFO)` to force it."),

    # 4477: Poetry lock file conflict
    _tc(4477, "Install dependencies with Poetry",
        "THOUGHT: G:Poetry install | H:Poetry project | N:install | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"poetry install\"}\n"
        "OBSERVATION: Warning: poetry.lock is not consistent with pyproject.toml. You may be getting improper dependencies. Run `poetry lock [--no-update]` to fix it.\n\nSolverProblemError: Because project depends on both django (>=4.2) and djangorestframework (>=3.14), version solving failed.\n"
        "THOUGHT: XX:shell(lock file out of sync + dependency conflict) | FIX: re-lock and resolve\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"poetry lock --no-update && poetry install\"}\n"
        "OBSERVATION: Resolving dependencies... (15.3s)\nWriting lock file\nInstalling dependencies from lock file\n\nInstalling django (4.2.11)\nInstalling djangorestframework (3.14.0)\n"
        "THOUGHT: re-locking resolved the conflict\n"
        "ANSWER: Dependencies installed. The `poetry.lock` file was out of sync with `pyproject.toml`. Running `poetry lock --no-update` re-resolved dependencies without changing versions unnecessarily, then installed successfully."),

    # 4478: git commit fails — pre-commit hook error
    _tc(4478, "Commit my changes",
        "THOUGHT: G:git commit | H:staged changes | N:commit | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git commit -m 'Add user authentication'\"}\n"
        "OBSERVATION: black....................................................................Failed\n- hook id: black\n- files were modified by this hook\n\nreformatted src/auth.py\n1 file reformatted.\n"
        "THOUGHT: XX:shell(pre-commit hook ran black formatter which modified files — commit aborted) | FIX: re-stage and commit\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git add src/auth.py && git commit -m 'Add user authentication'\"}\n"
        "OBSERVATION: black....................................................................Passed\nflake8...................................................................Passed\n[main abc1234] Add user authentication\n 1 file changed, 45 insertions(+)\n"
        "THOUGHT: committed after re-staging the reformatted file\n"
        "ANSWER: Committed successfully. The pre-commit hook ran `black` which reformatted `src/auth.py`. The first commit was aborted because files were modified by the hook. I re-staged the reformatted file and committed again — all hooks passed."),

    # 4479: Python requests returns HTML instead of JSON
    _tc(4479, "Fetch the API data from the weather service",
        "THOUGHT: G:fetch weather API data | H:API URL | N:HTTP request | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import requests\\nresponse = requests.get('https://api.weather.com/v1/forecast')\\ndata = response.json()\\ndata\"}\n"
        "OBSERVATION: requests.exceptions.JSONDecodeError: Expecting value: line 1 column 1 (char 0)\n"
        "THOUGHT: XX:code_execute(response isn't JSON — check what we got) | FIX: inspect response\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import requests\\nresponse = requests.get('https://api.weather.com/v1/forecast')\\nf'Status: {response.status_code}\\\\nContent-Type: {response.headers.get(\\\"content-type\\\")}\\\\nBody: {response.text[:200]}'\"}\n"
        "OBSERVATION: Status: 401\\nContent-Type: text/html\\nBody: <html><body><h1>401 Unauthorized</h1><p>API key is required. Please include your API key in the request.</p></body></html>\n"
        "THOUGHT: 401 Unauthorized — API requires authentication, returned HTML error page instead of JSON\n"
        "ANSWER: The weather API returned a **401 Unauthorized** error — an API key is required. The response was HTML (not JSON), which caused the decode error.\n\n**Fix** — include your API key:\n```python\nresponse = requests.get(\n    'https://api.weather.com/v1/forecast',\n    headers={'Authorization': 'Bearer YOUR_API_KEY'}\n    # or params={'apiKey': 'YOUR_API_KEY'}\n)\n```\n\nAlways check `response.status_code` before calling `.json()` to handle errors gracefully."),
]
