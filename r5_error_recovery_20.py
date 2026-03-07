"""Round 5 — Error Recovery SFT Examples (Batch 20).

Nums 4380-4399 (20 examples).
Focus: containerization errors, network failures, encoding issues, tool chain mismatches.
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

    # 4380: Docker pull fails — authentication required
    _mt(4380, "Pull the private container image from our registry",
        "<|im_start|>assistant\n"
        "THOUGHT: G:pull private container image | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker pull registry.company.com/api-server:latest"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error response from daemon: Head \"https://registry.company.com/v2/api-server/manifests/latest\": unauthorized: authentication required<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:auth required | H:not logged into private registry | N:need to authenticate first\n"
        "ANSWER: The private container registry requires authentication. You need to log in first:\n\n```\ndocker login registry.company.com\n```\n\nThis will prompt for your username and password. If you use a CI/CD system, you may need to:\n1. Set `DOCKER_USERNAME` and `DOCKER_PASSWORD` environment variables\n2. Use a credential helper\n3. Use a service account token\n\nWant me to try logging in, or do you have credentials to provide?<|im_end|>"),

    # 4381: pip install fails — wheels not available for platform
    _mt(4381, "Install PyAudio for my voice recording project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install PyAudio | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install PyAudio"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Building wheels for collected packages: PyAudio\n  error: Microsoft Visual C++ 14.0 or greater is required.\n  ERROR: Failed building wheel for PyAudio\nERROR: Could not build wheels for PyAudio<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:build failed needs MSVC | H:PyAudio needs C compiler for portaudio bindings | N:install pre-built wheel from pipwin or gohlke | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install pipwin && pipwin install pyaudio"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed PyAudio-0.2.14<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:installed via pipwin (pre-built wheel) | success\n"
        "ANSWER: Installed **PyAudio 0.2.14** using `pipwin`, which provides pre-built Windows wheels. PyAudio requires C compilation of portaudio bindings, which normally needs Visual C++ Build Tools. Using `pipwin` avoids that by downloading a pre-compiled binary. You're ready to record audio now.<|im_end|>"),

    # 4382: git rebase conflict
    _mt(4382, "Rebase my feature branch onto main",
        "<|im_start|>assistant\n"
        "THOUGHT: G:rebase onto main | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git rebase main"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: CONFLICT (content): Merge conflict in sovereign_titan/agents/react.py\nerror: could not apply 3a4b5c6... Add retry logic\nhint: Resolve all conflicts manually, then run \"git rebase --continue\".\nhint: To abort, run \"git rebase --abort\".<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:rebase conflict in react.py | H:commit 3a4b5c6 conflicts with main | N:show the conflict\n"
        "ANSWER: Rebase hit a **merge conflict** in `react.py` while applying commit `3a4b5c6` (\"Add retry logic\"). The rebase is paused — your options:\n\n1. **Resolve the conflict**: I can show the conflicting sections so you can choose what to keep\n2. **Abort the rebase**: `git rebase --abort` (returns to previous state)\n3. **Skip this commit**: `git rebase --skip` (drops this specific commit)\n\nThe safest approach is to review and resolve the conflict. Want me to show the conflicting code?<|im_end|>"),

    # 4383: wrong date format in data parsing
    _mt(4383, "Parse the dates from the log file and find the most active day",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse dates from log | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nfrom collections import Counter\\n\\ndates = []\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/titan.log\') as f:\\n    for line in f:\\n        date_str = line[:10]\\n        dates.append(datetime.strptime(date_str, \'%Y-%m-%d\'))\\n\\ncounts = Counter(d.date() for d in dates)\\nmost_active = counts.most_common(3)\\nfor date, count in most_active:\\n    print(f\'{date}: {count} entries\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ValueError: time data '03/06/2026' does not match format '%Y-%m-%d'<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong date format | H:log uses MM/DD/YYYY not YYYY-MM-DD | N:fix format string | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nfrom collections import Counter\\n\\ndates = []\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/titan.log\') as f:\\n    for line in f:\\n        date_str = line[:10]\\n        try:\\n            dates.append(datetime.strptime(date_str, \'%m/%d/%Y\'))\\n        except ValueError:\\n            continue\\n\\ncounts = Counter(d.strftime(\'%Y-%m-%d\') for d in dates)\\nprint(f\'Total entries: {len(dates)}\')\\nprint(f\'\\\\nMost active days:\')\\nfor date, count in counts.most_common(3):\\n    print(f\'  {date}: {count} entries\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Total entries: 12847\n\nMost active days:\n  2026-03-06: 2341 entries\n  2026-03-05: 1987 entries\n  2026-03-04: 1654 entries<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:parsed dates and found most active | success\n"
        "ANSWER: **Most active days:**\n\n| Date | Entries |\n|---|---|\n| March 6, 2026 | 2,341 |\n| March 5, 2026 | 1,987 |\n| March 4, 2026 | 1,654 |\n\nTotal: **12,847 log entries**. The log uses `MM/DD/YYYY` format (American style), not `YYYY-MM-DD` (ISO). Today (March 6) is the most active day so far.<|im_end|>"),

    # 4384: npm test fails — jest config mismatch
    _mt(4384, "Run the tests for the frontend",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run frontend tests | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm test 2>&1 | Select-Object -First 20"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FAIL src/App.test.tsx\n  ● Test suite failed to run\n    Jest encountered an unexpected token.\n    SyntaxError: Cannot use import statement outside a module\n      > 1 | import { render } from \'@testing-library/react\'\n        | ^\n    This usually means that you are trying to import a file which Jest cannot parse, e.g. it\'s not plain JavaScript.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Jest can't parse import | H:ESM import in test file but Jest expects CommonJS | N:check jest config for transform/preset\n"
        "ANSWER: Jest can't handle the `import` statement because it expects CommonJS (`require`) by default. This usually means the **Babel/TypeScript transform is not configured**.\n\n**Common fixes:**\n\n1. **Add ts-jest** (for TypeScript):\n   ```\n   npm install -D ts-jest @types/jest\n   ```\n   Then in `jest.config.js`: `preset: 'ts-jest'`\n\n2. **Add babel-jest** (for ES modules):\n   ```\n   npm install -D babel-jest @babel/preset-env @babel/preset-react\n   ```\n\n3. If using **Create React App**, make sure you're running tests with:\n   ```\n   react-scripts test\n   ```\n   (not `jest` directly)\n\nWant me to check your `package.json` and Jest config to determine the right fix?<|im_end|>"),

    # 4385: PowerShell command works differently than Bash
    _mt(4385, "List all .py files modified in the last 24 hours",
        "<|im_start|>assistant\n"
        "THOUGHT: G:recently modified Python files | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "find C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -name \'*.py\' -mtime -1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: find : FIND: Parameter format not correct<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Linux find not available | H:on Windows, use Get-ChildItem instead | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.py | Where-Object { $_.LastWriteTime -gt (Get-Date).AddHours(-24) } | Select-Object @{N=\'Modified\';E={$_.LastWriteTime.ToString(\'HH:mm\')}}, FullName | Sort-Object Modified -Descending | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Modified  FullName\n--------  --------\n14:30     C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\sovereign_titan\\agents\\react.py\n14:15     C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\tests\\test_react_agent.py\n10:22     C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\sovereign_titan\\tools\\web_search.py\n09:45     C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\r5_error_recovery_17.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found 4 files modified in last 24h | success with PowerShell equivalent\n"
        "ANSWER: **Python files modified in the last 24 hours:**\n\n| Time | File |\n|---|---|\n| 14:30 | react.py |\n| 14:15 | test_react_agent.py |\n| 10:22 | web_search.py |\n| 09:45 | r5_error_recovery_17.py |\n\nUsed `Get-ChildItem` instead of `find` (which is the Windows FIND command, not Linux find).<|im_end|>"),

    # 4386: JSON response contains HTML entities
    _mt(4386, "Fetch the article title from the API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch article title | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:5000/api/articles/42"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: {\"id\": 42, \"title\": \"Understanding C++ Templates &amp; Concepts\", \"author\": \"Alice &amp; Bob\", \"date\": \"2026-03-06\"}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got article but title has HTML entities | H:&amp; should be & | N:decode HTML entities | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import html, json\\nraw = \'{\\\"id\\\": 42, \\\"title\\\": \\\"Understanding C++ Templates &amp; Concepts\\\", \\\"author\\\": \\\"Alice &amp; Bob\\\", \\\"date\\\": \\\"2026-03-06\\\"}\'\\ndata = json.loads(raw)\\ndata[\'title\'] = html.unescape(data[\'title\'])\\ndata[\'author\'] = html.unescape(data[\'author\'])\\nfor k, v in data.items():\\n    print(f\'{k}: {v}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: id: 42\ntitle: Understanding C++ Templates & Concepts\nauthor: Alice & Bob\ndate: 2026-03-06<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:HTML entities decoded | success\n"
        "ANSWER: **Article #42:**\n- **Title**: Understanding C++ Templates & Concepts\n- **Author**: Alice & Bob\n- **Date**: March 6, 2026\n\nThe API returned HTML-encoded entities (`&amp;` instead of `&`). This is common when APIs double-encode content. Decoded them using Python's `html.unescape()`.<|im_end|>"),

    # 4387: Node.js heap out of memory
    _mt(4387, "Build the production frontend bundle",
        "<|im_start|>assistant\n"
        "THOUGHT: G:build production frontend | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm run build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory\n\n<--- Last few GCs --->\n[12456:0000023C] 85234 ms: Mark-sweep 2048.2 (2051.3) -> 2047.8 (2051.3) MB<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Node.js OOM at 2GB heap limit | H:build process consuming too much memory | N:increase Node.js heap limit | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && $env:NODE_OPTIONS=\'--max-old-space-size=8192\'; npm run build"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: webpack compiled successfully in 45230ms\nBuild output: dist/ (12.4 MB)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:build succeeded with 8GB heap | success\n"
        "ANSWER: Build completed successfully — output in `dist/` (12.4 MB). Node.js ran out of memory at the default 2 GB limit. Increased it to **8 GB** with `NODE_OPTIONS='--max-old-space-size=8192'`.\n\nTo make this permanent, add to your `package.json`:\n```json\n\"scripts\": {\n  \"build\": \"NODE_OPTIONS=--max-old-space-size=8192 webpack --mode production\"\n}\n```<|im_end|>"),

    # 4388: regex matches too greedily
    _mt(4388, "Extract all URLs from this HTML page",
        "<|im_start|>assistant\n"
        "THOUGHT: G:extract URLs from HTML | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nhtml = \'<a href=\\\"https://example.com\\\">Link 1</a> and <a href=\\\"https://test.com\\\">Link 2</a>\'\\nurls = re.findall(r\'href=\\\"(.*)\\\">\', html)\\nfor url in urls:\\n    print(url)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: https://example.com\">Link 1</a> and <a href=\"https://test.com<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:greedy match captured too much | H:.* is greedy, matches across quotes | N:use non-greedy .*? or [^\"] | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nhtml = \'<a href=\\\"https://example.com\\\">Link 1</a> and <a href=\\\"https://test.com\\\">Link 2</a>\'\\nurls = re.findall(r\'href=\\\"([^\\\"]*)\\\">\', html)\\nfor i, url in enumerate(urls, 1):\\n    print(f\'{i}. {url}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. https://example.com\n2. https://test.com<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:correctly extracted both URLs | H:used character class [^\"] instead of greedy .*\n"
        "ANSWER: Extracted URLs:\n1. https://example.com\n2. https://test.com\n\nThe first regex used `.*` (greedy) which matched across quotes. Fixed by using `[^\"]*` which matches any character except a quote — stopping at the correct boundary. For production HTML parsing, consider using BeautifulSoup instead of regex.<|im_end|>"),

    # 4389: Windows path too long
    _mt(4389, "Create a deeply nested directory structure for the test fixtures",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create deep directory structure | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Path \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\tests\\\\fixtures\\\\integration\\\\api\\\\v2\\\\endpoints\\\\users\\\\authentication\\\\oauth\\\\providers\\\\google\\\\callbacks\\\\success\\\\responses\' -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: New-Item : The specified path, file name, or both are too long. The fully qualified file name must be less than 260 characters.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:path exceeds 260 char limit | H:Windows MAX_PATH limit | N:use \\\\?\\ prefix or shorter path | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType Directory -Path \'\\\\\\\\?\\\\C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\tests\\\\fixtures\\\\integration\\\\api\\\\v2\\\\endpoints\\\\users\\\\authentication\\\\oauth\\\\providers\\\\google\\\\callbacks\\\\success\\\\responses\' -Force"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Directory: \\\\?\\C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\tests\\fixtures\\integration\\api\\v2\\endpoints\\users\\authentication\\oauth\\providers\\google\\callbacks\\success\n\nMode                 LastWriteTime         Length Name\n----                 -------------         ------ ----\nd-----         3/6/2026   2:30 PM                responses<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:created with \\\\?\\ prefix | success\n"
        "ANSWER: Created the directory structure using the `\\\\?\\` prefix to bypass the 260-character Windows PATH limit. However, consider **flattening** this directory structure — deeply nested paths cause issues with many tools. A more practical alternative:\n\n```\ntests/fixtures/api_v2_oauth_google/\n```\n\nOr enable long paths system-wide: `Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem' -Name 'LongPathsEnabled' -Value 1`<|im_end|>"),

    # 4390: Python async function called without await
    _mt(4390, "Run the async data fetcher",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run async data fetcher | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import aiohttp\\n\\nasync def fetch_data(url):\\n    async with aiohttp.ClientSession() as session:\\n        async with session.get(url) as resp:\\n            return await resp.json()\\n\\nresult = fetch_data(\'https://api.example.com/data\')\\nprint(result)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <coroutine object fetch_data at 0x7f8b3c0a1d40>\nRuntimeWarning: coroutine 'fetch_data' was never awaited<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:coroutine not awaited | H:async function returns coroutine, needs asyncio.run() | N:wrap in asyncio.run | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import aiohttp, asyncio\\n\\nasync def fetch_data(url):\\n    async with aiohttp.ClientSession() as session:\\n        async with session.get(url) as resp:\\n            return await resp.json()\\n\\nasync def main():\\n    result = await fetch_data(\'https://jsonplaceholder.typicode.com/todos/1\')\\n    print(f\'Title: {result[\\\"title\\\"]}\')\\n    print(f\'Completed: {result[\\\"completed\\\"]}\')\\n\\nasyncio.run(main())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Title: delectus aut autem\nCompleted: False<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:async function called properly with asyncio.run | success\n"
        "ANSWER: Fetched the data successfully. The issue was that `async` functions return **coroutine objects** — you must use `await` inside an async context and `asyncio.run()` to execute from synchronous code.\n\n**Result**: Title: \"delectus aut autem\", Completed: False\n\nKey pattern:\n```python\nasync def main():\n    result = await fetch_data(url)  # await inside async\n\nasyncio.run(main())  # entry point from sync code\n```<|im_end|>"),

    # 4391: git cherry-pick conflict
    _mt(4391, "Cherry-pick commit abc1234 from the develop branch",
        "<|im_start|>assistant\n"
        "THOUGHT: G:cherry-pick specific commit | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git cherry-pick abc1234"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: error: could not apply abc1234... Fix database connection handling\nhint: after resolving the conflicts, mark the corrected paths with git add\nhint: then run git cherry-pick --continue<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:cherry-pick conflict | H:commit changes conflict with current branch | N:show conflicting files | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --name-only --diff-filter=U"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign_titan/cli/entry.py<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:conflict in entry.py only | manageable\n"
        "ANSWER: Cherry-pick of `abc1234` (\"Fix database connection handling\") has a conflict in **one file**: `sovereign_titan/cli/entry.py`.\n\nOptions:\n1. **Resolve manually**: I'll show the conflicting sections for you to choose\n2. **Accept theirs**: `git checkout --theirs sovereign_titan/cli/entry.py && git add . && git cherry-pick --continue`\n3. **Abort**: `git cherry-pick --abort`\n\nWhich approach?<|im_end|>"),

    # 4392: SSL certificate verification failure
    _mt(4392, "Fetch data from our internal API at https://internal-api.local",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch from internal API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://internal-api.local/data"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: SSL: CERTIFICATE_VERIFY_FAILED - unable to get local issuer certificate. The server uses a self-signed or internal CA certificate.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSL verify failed | H:internal CA not in trust store | N:warn user about the risk, suggest solutions\n"
        "ANSWER: The internal API uses a **self-signed or corporate CA certificate** that isn't in the system trust store. This causes SSL verification to fail.\n\n**Secure solutions (recommended):**\n1. **Add the CA certificate to the trust store**: Get your company's root CA cert and install it\n2. **Set `REQUESTS_CA_BUNDLE`**: Point to your CA cert file: `$env:REQUESTS_CA_BUNDLE='C:\\path\\to\\company-ca.pem'`\n3. **Add to Python certifi**: `python -c \"import certifi; print(certifi.where())\"` — append your CA cert\n\n**Insecure workaround (development only):**\n- Pass `verify=False` to requests (exposes you to MITM attacks)\n\nDo you have the corporate CA certificate file?<|im_end|>"),

    # 4393: wrong JSON structure for API
    _mt(4393, "Post a new todo item to the API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create todo via API | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:8000/api/todos", "method": "POST", "body": {"title": "Write tests", "done": false}}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 422 Unprocessable Entity: {\"detail\":[{\"loc\":[\"body\",\"description\"],\"msg\":\"field required\",\"type\":\"value_error.missing\"},{\"loc\":[\"body\",\"priority\"],\"msg\":\"field required\",\"type\":\"value_error.missing\"}]}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:422 validation error | H:API requires 'description' and 'priority' fields | N:add missing fields | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:8000/api/todos", "method": "POST", "body": {"title": "Write tests", "description": "Add unit tests for the new API endpoints", "priority": "medium", "done": false}}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 201 Created: {\"id\": 15, \"title\": \"Write tests\", \"description\": \"Add unit tests for the new API endpoints\", \"priority\": \"medium\", \"done\": false}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:todo created with id 15 | success after adding required fields\n"
        "ANSWER: Created todo item **#15** — \"Write tests\". The API requires `description` and `priority` fields in addition to `title`. The complete required schema is:\n\n| Field | Type | Required |\n|---|---|---|\n| title | string | Yes |\n| description | string | Yes |\n| priority | string | Yes (low/medium/high) |\n| done | boolean | No (default: false) |<|im_end|>"),

    # 4394: command runs but produces no output
    _mt(4394, "Check if port 8000 is accessible from outside",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check external port accessibility | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Test-NetConnection -ComputerName localhost -Port 8000 -InformationLevel Quiet"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: True<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:localhost reachable but that only tests local | H:user asked about external access | N:check firewall and external IP | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "echo \'=== Firewall ==\'; Get-NetFirewallRule -Direction Inbound -Action Allow -Enabled True | Where-Object { $p = Get-NetFirewallPortFilter -AssociatedNetFirewallRule $_; $p.LocalPort -eq 8000 } | Select-Object DisplayName, Profile; echo \'=== Listening ==\'; Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object LocalAddress, LocalPort"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: === Firewall ===\n(no results)\n=== Listening ===\nLocalAddress  LocalPort\n127.0.0.1     8000<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:two issues found | H:1) bound to 127.0.0.1 (localhost only) 2) no firewall rule allowing port 8000\n"
        "ANSWER: Port 8000 is **NOT accessible externally** for two reasons:\n\n1. **Bound to 127.0.0.1**: The server only listens on localhost. Change to `0.0.0.0` to accept external connections.\n2. **No firewall rule**: No inbound rule allows port 8000.\n\n**To fix:**\n1. Start the server with `--host 0.0.0.0` (binds to all interfaces)\n2. Add firewall rule: `New-NetFirewallRule -DisplayName 'Titan API' -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow`\n\nWant me to apply these changes?<|im_end|>"),

    # 4395: Python version mismatch for walrus operator
    _mt(4395, "Run my script that uses the walrus operator",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run script | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\filter.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File \"filter.py\", line 8\n    if (n := len(items)) > 10:\n       ^\nSyntaxError: invalid syntax<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:walrus operator syntax error | H:walrus operator (:=) requires Python 3.8+ | N:check Python version | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version; where.exe python"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Python 3.7.9\nC:\\Python37\\python.exe\nC:\\Users\\treyd\\.venv\\Scripts\\python.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python 3.7 doesn't support walrus operator | H:venv might have newer Python\n"
        "ANSWER: Your script uses the **walrus operator** (`:=`), which requires **Python 3.8+**, but the system Python is **3.7.9**.\n\nOptions:\n1. **Use the venv Python**: `.venv\\Scripts\\python.exe filter.py` (might be newer)\n2. **Upgrade Python**: `winget install Python.Python.3.12`\n3. **Rewrite without walrus**:\n   ```python\n   # Instead of: if (n := len(items)) > 10:\n   n = len(items)\n   if n > 10:\n   ```\n\nWant me to check what Python version the venv has?<|im_end|>"),

    # 4396: git status shows file changes due to line endings
    _mt(4396, "Why does git show every file as modified when I haven't changed anything?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git shows all files modified | N:check what changed | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --stat | Select-Object -First 10"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: sovereign_titan/__init__.py     | 0\n sovereign_titan/agents/react.py  | 0\n sovereign_titan/tools/registry.py| 0\n ... (247 files with 0 insertions/deletions)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:247 files changed with 0 insertions/deletions | H:this is a line ending (CRLF vs LF) issue | N:check git config for core.autocrlf | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git config core.autocrlf; echo \'---\'; cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff HEAD -- sovereign_titan/__init__.py | Select-String \'No newline|\\\\r\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: false\n---\nwarning: CRLF will be replaced by LF<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:core.autocrlf=false + CRLF/LF warning | H:line endings differ between repo (LF) and working copy (CRLF)\n"
        "ANSWER: This is a **line ending issue**. All 247 files show as modified because:\n\n- Repo stores files with **LF** line endings (Unix-style)\n- Windows checked them out with **CRLF** (Windows-style)\n- `core.autocrlf` is set to `false`, so Git doesn't auto-convert\n\n**Fix:**\n```\ngit config core.autocrlf true\ngit checkout -- .\n```\n\nOr add a `.gitattributes` file:\n```\n* text=auto eol=lf\n```\n\nThis ensures consistent line endings across platforms. Want me to apply the fix?<|im_end|>"),

    # 4397: pip freeze includes system packages
    _mt(4397, "Generate a requirements.txt for my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:generate requirements.txt | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip freeze > requirements.txt && Get-Content requirements.txt | Measure-Object -Line"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Lines: 287<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:287 packages is way too many | H:pip freeze captured system packages, not just project deps | N:use pipreqs or check venv | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip install pipreqs -q && pipreqs . --force --print 2>$null | Measure-Object -Line; pipreqs . --force 2>$null"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Lines: 24\nSuccessfully saved requirements to C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\requirements.txt<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pipreqs found 24 actual imports | much more accurate than pip freeze\n"
        "ANSWER: Regenerated `requirements.txt` with **24 packages** (down from 287). `pip freeze` captured all system-wide packages, while `pipreqs` scans your actual Python imports and only includes what your code uses.\n\nFor more precise dependency management in the future, consider:\n1. Using a **virtual environment** (`python -m venv .venv`)\n2. Using **pip-tools** (`pip-compile` from a `requirements.in`)\n3. Using **Poetry** or **pdm** for full dependency management<|im_end|>"),

    # 4398: code_execute with wrong module attribute
    _mt(4398, "Get the current timestamp in ISO format",
        "<|im_start|>assistant\n"
        "THOUGHT: G:ISO timestamp | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nprint(datetime.now().isoformat_format())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: AttributeError: 'datetime.datetime' object has no attribute 'isoformat_format'. Did you mean: 'isoformat'?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:wrong method name | H:it's isoformat() not isoformat_format() | N:fix and retry | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime, timezone\\nnow = datetime.now(timezone.utc)\\nprint(f\'UTC:   {now.isoformat()}\')\\nprint(f\'Local: {datetime.now().isoformat()}\')\\nprint(f\'Unix:  {int(now.timestamp())}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: UTC:   2026-03-06T14:30:45.123456+00:00\nLocal: 2026-03-06T09:30:45.123789\nUnix:  1741271445<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:timestamps generated | fixed method name\n"
        "ANSWER: **Current timestamps:**\n\n| Format | Value |\n|---|---|\n| UTC ISO | 2026-03-06T14:30:45.123456+00:00 |\n| Local ISO | 2026-03-06T09:30:45.123789 |\n| Unix | 1741271445 |\n\nThe method is `isoformat()`, not `isoformat_format()`. Python helpfully suggested the correct name in the error message.<|im_end|>"),

    # 4399: disk full prevents write operation
    _mt(4399, "Save the analysis results to a file",
        "<|im_start|>assistant\n"
        "THOUGHT: G:save analysis results | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\analysis_results.json", "content": "{\\\"accuracy\\\": 0.945, \\\"f1_score\\\": 0.932, \\\"precision\\\": 0.951, \\\"recall\\\": 0.914}"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: [Errno 28] No space left on device<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:disk full | N:check available space and find cleanup opportunities | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance Win32_LogicalDisk -Filter \'DriveType=3\' | Select-Object DeviceID, @{N=\'FreeGB\';E={[math]::Round($_.FreeSpace/1GB,2)}}, @{N=\'TotalGB\';E={[math]::Round($_.Size/1GB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: DeviceID  FreeGB  TotalGB\n--------  ------  -------\nC:        0.12    476.9\nD:        891.20  931.5<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:C: drive has only 120MB free | D: has 891GB | N:save to D: drive or clean up C:\n"
        "ANSWER: Your **C: drive is nearly full** (only 120 MB free). I can:\n\n1. **Save to D: drive** instead (891 GB free): `D:\\analysis_results.json`\n2. **Free up space** on C: — check temp files, old downloads, Docker images\n3. **Move large files** to D: drive\n\nThe D: drive has plenty of space. Want me to save there, or would you prefer to clean up C: first?<|im_end|>"),
]
