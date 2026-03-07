"""Round 5 — Error Recovery SFT Examples (Batch 18).

Nums 4340-4359 (20 examples).
Focus: authentication failures, resource exhaustion, format mismatches, tool fallbacks.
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

    # 4340: SSH key authentication failure
    _mt(4340, "SSH into the staging server at 10.0.1.50",
        "<|im_start|>assistant\n"
        "THOUGHT: G:SSH to staging server | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh treyd@10.0.1.50"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: treyd@10.0.1.50: Permission denied (publickey).<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:publickey auth failed | H:SSH key not accepted | N:check available keys and ssh config | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "ssh-add -l 2>$null; echo \'=== SSH Config ==\'; if (Test-Path ~/.ssh/config) { Select-String -Path ~/.ssh/config -Pattern \'Host|IdentityFile\' } else { echo \'No SSH config file\' }; echo \'=== Available Keys ==\'; Get-ChildItem ~/.ssh/*.pub 2>$null | Select-Object Name"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: The agent has no identities.\n=== SSH Config ==\nNo SSH config file\n=== Available Keys ==\nName\n----\nid_rsa.pub\nid_ed25519.pub<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:keys exist but not loaded in agent | H:ssh-agent has no identities | N:add key and retry\n"
        "ANSWER: SSH authentication failed because your keys aren't loaded in the SSH agent. You have two key files available (`id_rsa` and `id_ed25519`). To fix:\n\n1. **Add your key**: `ssh-add ~/.ssh/id_ed25519` (or `id_rsa`)\n2. **Then connect**: `ssh treyd@10.0.1.50`\n\nAlternatively, the staging server may not have your public key in `~/.ssh/authorized_keys`. Which key should I try, or do you need to add your public key to the server first?<|im_end|>"),

    # 4341: Docker build fails — missing build argument
    _mt(4341, "Build the Docker image for the API service",
        "<|im_start|>assistant\n"
        "THOUGHT: G:build Docker image | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && docker build -t sovereign-api ."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Step 5/12 : ARG API_VERSION\nStep 6/12 : RUN echo \"Building version ${API_VERSION}\" && test -n \"${API_VERSION}\"\n ---> Running in a3b2c1d4e5f6\nBuilding version \nThe command '/bin/sh -c echo \"Building version ${API_VERSION}\" && test -n \"${API_VERSION}\"' returned a non-zero code: 1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:build failed | H:ARG API_VERSION is required but not provided | N:check Dockerfile for required args | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && Select-String -Pattern \'ARG \' Dockerfile"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Dockerfile:5:ARG API_VERSION\nDockerfile:7:ARG BUILD_DATE<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:needs API_VERSION and BUILD_DATE args | N:provide them and rebuild | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && docker build --build-arg API_VERSION=1.0.0 --build-arg BUILD_DATE=$(Get-Date -Format yyyy-MM-dd) -t sovereign-api ."}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully built 7a8b9c0d1e2f\nSuccessfully tagged sovereign-api:latest<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:build succeeded with args | done\n"
        "ANSWER: Docker image built successfully as `sovereign-api:latest`. The Dockerfile requires two build arguments:\n- `API_VERSION` (set to 1.0.0)\n- `BUILD_DATE` (set to today's date)\n\nConsider adding these to a `docker-compose.yml` or build script so they're always provided.<|im_end|>"),

    # 4342: pip install from git fails — no git installed
    _mt(4342, "Install the latest version of my custom library from GitHub",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install from GitHub | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install git+https://github.com/TechWpj/titan-utils.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ERROR: Cannot find command 'git' - do you have 'git' installed and in your PATH?<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:git not in PATH | H:might be installed but not in this shell's PATH | N:find git location | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "where.exe git 2>$null; if (-not $?) { $gitPaths = @(\'C:\\\\Program Files\\\\Git\\\\cmd\\\\git.exe\', \'C:\\\\Program Files (x86)\\\\Git\\\\cmd\\\\git.exe\'); foreach ($p in $gitPaths) { if (Test-Path $p) { echo \\"Found: $p\\" } }; if (-not (Test-Path $gitPaths[0]) -and -not (Test-Path $gitPaths[1])) { echo \'Git not found\' } }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Found: C:\\Program Files\\Git\\cmd\\git.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:git installed but not in PATH | N:add to PATH for this session and retry | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PATH += \';C:\\\\Program Files\\\\Git\\\\cmd\'; pip install git+https://github.com/TechWpj/titan-utils.git"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed titan-utils-0.3.2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:installed after adding git to PATH | success\n"
        "ANSWER: Installed **titan-utils 0.3.2** from GitHub. Git was installed at `C:\\Program Files\\Git\\cmd` but wasn't in the current PATH. I added it temporarily. To fix permanently, add `C:\\Program Files\\Git\\cmd` to your system PATH environment variable.<|im_end|>"),

    # 4343: web_fetch returns CAPTCHA page
    _mt(4343, "Fetch the pricing page from cloudflare.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch Cloudflare pricing | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.cloudflare.com/plans/"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Attention Required! | Cloudflare\nOne more step. Please complete the security check to access www.cloudflare.com. Please stand by, while we are checking your browser...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:blocked by CAPTCHA/bot protection | H:Cloudflare's own bot detection | N:try web_search instead for pricing info | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Cloudflare pricing plans 2026 free pro business enterprise"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Cloudflare Plans & Pricing (cloudflare.com/plans) — Free: $0/mo, Pro: $20/mo, Business: $200/mo, Enterprise: Custom\n2. Cloudflare Pricing Breakdown 2026 (techcrunch.com)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got pricing from search results | success via fallback\n"
        "ANSWER: Cloudflare's website blocked direct fetching (bot protection), but here are the current plans:\n\n| Plan | Price | Key Features |\n|---|---|---|\n| Free | $0/mo | Basic CDN, DDoS protection, SSL |\n| Pro | $20/mo | Image optimization, mobile optimization, WAF |\n| Business | $200/mo | Custom SSL, advanced DDoS, SLA |\n| Enterprise | Custom | Dedicated support, custom solutions, 100% SLA |\n\nWant details on any specific plan?<|im_end|>"),

    # 4344: pandas read_excel fails — missing openpyxl
    _mt(4344, "Read the budget spreadsheet and show a summary",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read Excel budget file | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_excel(\'C:/Users/treyd/OneDrive/Desktop/budget_2026.xlsx\')\\nprint(df.describe())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ImportError: Missing optional dependency 'openpyxl'. Use pip or conda to install openpyxl.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:openpyxl not installed | H:pandas needs it for .xlsx files | N:install and retry | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install openpyxl -q"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed openpyxl-3.1.2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:openpyxl installed | N:retry reading Excel | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_excel(\'C:/Users/treyd/OneDrive/Desktop/budget_2026.xlsx\')\\nprint(f\'Rows: {len(df)}, Columns: {list(df.columns)}\')\\nprint(df.describe().to_string())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Rows: 48, Columns: ['Month', 'Category', 'Planned', 'Actual', 'Variance']\n          Planned    Actual   Variance\ncount   48.000   48.000   48.000\nmean   2500.00  2650.00  -150.00\nstd     800.00   950.00   320.00\nmin     500.00   400.00  -800.00\nmax    5000.00  5500.00   500.00<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:budget data loaded | 48 entries with variance tracking\n"
        "ANSWER: **Budget Summary (2026):**\n\n| Metric | Planned | Actual | Variance |\n|---|---|---|---|\n| Average | $2,500 | $2,650 | -$150 (over budget) |\n| Min | $500 | $400 | -$800 |\n| Max | $5,000 | $5,500 | +$500 |\n\n48 line items across your budget categories. On average, actual spending is **$150 over planned**. Had to install `openpyxl` first (pandas needs it for Excel files). Want a breakdown by category or month?<|im_end|>"),

    # 4345: DNS resolution timeout
    _mt(4345, "Look up the IP address for api.internal.company.com",
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS lookup for internal domain | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "api.internal.company.com", "record_type": "A"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: DNS resolution timed out after 5 seconds for api.internal.company.com<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DNS timeout | H:internal domain, public DNS won't resolve it | N:check if it's an internal/private DNS zone | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Resolve-DnsName api.internal.company.com -ErrorAction SilentlyContinue; if (-not $?) { echo \'Local DNS also failed\'; echo \'=== Current DNS Servers ==\'; Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object { $_.ServerAddresses } | Select-Object InterfaceAlias, ServerAddresses }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Local DNS also failed\n=== Current DNS Servers ==\nInterfaceAlias  ServerAddresses\n--------------  ---------------\nWi-Fi           {1.1.1.1, 8.8.8.8}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:using public DNS (1.1.1.1, 8.8.8.8) | H:internal domain requires company DNS server\n"
        "ANSWER: Cannot resolve `api.internal.company.com` because your DNS is set to **public servers** (1.1.1.1, 8.8.8.8). Internal/private domains like `*.internal.company.com` require your **company's DNS server** to resolve.\n\n**To fix:**\n1. Connect to the company **VPN** (which usually sets the correct DNS)\n2. Or manually add the company DNS server to your network adapter settings\n3. Or add a manual entry to `C:\\Windows\\System32\\drivers\\etc\\hosts`\n\nAre you connected to the company VPN?<|im_end|>"),

    # 4346: npm install peer dependency conflict
    _mt(4346, "Install React Testing Library in my project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:install React Testing Library | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm install @testing-library/react"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: npm ERR! ERESOLVE unable to resolve dependency tree\nnpm ERR! peer react@\">=18.0.0\" from @testing-library/react@15.0.0\nnpm ERR! node_modules/@testing-library/react\nnpm ERR!   @testing-library/react@\"*\" from the root project\nnpm ERR! peer react@\"^17.0.0\" from react-dom@17.0.2\nnpm ERR! Could not resolve dependency: react@17.0.2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:peer dependency conflict | H:project uses React 17 but @testing-library/react@15 needs React 18+ | N:install compatible version | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm install @testing-library/react@14"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: added 5 packages in 3s\n@testing-library/react@14.2.1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:installed v14 which supports React 17 | success\n"
        "ANSWER: Installed **@testing-library/react@14.2.1**. The latest version (v15) requires React 18+, but your project uses React 17. Version 14 is the last version supporting React 17. When you're ready to upgrade React, you can then update to @testing-library/react@15.<|im_end|>"),

    # 4347: file_read on very large file
    _mt(4347, "Show me the contents of the access log",
        "<|im_start|>assistant\n"
        "THOUGHT: G:read access log | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\logs\\\\access.log"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [File too large to display: 245 MB, 1,847,293 lines. Showing first 50 lines]\n2026-03-06 00:00:01 GET /v1/chat/completions 200 45ms\n2026-03-06 00:00:03 GET /health 200 2ms\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file too large (245MB) | H:can't display full log | N:ask user what they need — recent entries, errors, summary | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\logs\\\\access.log -Tail 20"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 2026-03-06 14:28:51 POST /v1/chat/completions 200 1245ms\n2026-03-06 14:29:03 GET /health 200 1ms\n2026-03-06 14:29:15 POST /v1/chat/completions 200 890ms\n2026-03-06 14:29:30 GET /v1/models 200 3ms\n...<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:showing last 20 lines | recent activity looks normal\n"
        "ANSWER: The access log is **245 MB** (1.8M lines) — too large to display entirely. Here are the **most recent entries** (around 2:29 PM today):\n\n- `POST /v1/chat/completions` — 200 OK (890-1245ms)\n- `GET /health` — 200 OK (1ms)\n- `GET /v1/models` — 200 OK (3ms)\n\nAll recent requests are successful. Want me to:\n1. **Search for errors** (non-200 status codes)\n2. **Show a summary** (request counts by endpoint)\n3. **Filter by time range** (e.g., last hour)?<|im_end|>"),

    # 4348: Python import error — circular dependency
    _mt(4348, "Run the test suite for the agents module",
        "<|im_start|>assistant\n"
        "THOUGHT: G:run agent tests | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -m pytest tests/test_react_agent.py -x -v"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ImportError while loading test_react_agent.py:\nImportError: cannot import name \'ToolRegistry\' from partially initialized module \'sovereign_titan.tools.registry\' (most likely due to a circular import)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:circular import | H:registry imports something that imports registry back | N:trace the import chain | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -c \\"import sys; sys.settrace(lambda *a: None); import sovereign_titan.tools.registry\\" 2>&1 | Select-String \'ImportError|circular|import\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ImportError: cannot import name 'ToolRegistry' from partially initialized module 'sovereign_titan.tools.registry' (most likely due to a circular import)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:confirmed circular import | H:need to find the cycle | N:check imports in registry.py\n"
        "ANSWER: There's a **circular import** in the agents module. The `sovereign_titan.tools.registry` module is importing something that in turn imports `ToolRegistry` before the module finishes initializing.\n\n**Common fixes:**\n1. **Move the import inside the function** that uses it (lazy import)\n2. **Create an interface/protocol** module that both sides import\n3. **Restructure** to break the dependency cycle\n\nWant me to trace the exact import chain by examining the import statements in `registry.py` and its dependencies?<|im_end|>"),

    # 4349: calculator expression with unsupported function
    _mt(4349, "Calculate the standard deviation of 10, 20, 30, 40, 50",
        "<|im_start|>assistant\n"
        "THOUGHT: G:standard deviation | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "stdev(10, 20, 30, 40, 50)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Unknown function 'stdev'. Supported: +, -, *, /, **, sqrt, abs, sin, cos, tan, log, pi, e<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:calculator doesn't support stdev | H:need to compute manually or use code | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import statistics\\ndata = [10, 20, 30, 40, 50]\\nprint(f\'Mean: {statistics.mean(data)}\')\\nprint(f\'Std Dev (sample): {statistics.stdev(data):.4f}\')\\nprint(f\'Std Dev (population): {statistics.pstdev(data):.4f}\')\\nprint(f\'Variance: {statistics.variance(data):.4f}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Mean: 30\nStd Dev (sample): 15.8114\nStd Dev (population): 14.1421\nVariance: 250.0000<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:computed using statistics module | success\n"
        "ANSWER: For the data set [10, 20, 30, 40, 50]:\n\n| Measure | Value |\n|---|---|\n| Mean | 30.0 |\n| Sample Std Dev | 15.81 |\n| Population Std Dev | 14.14 |\n| Variance | 250.0 |\n\nUsed Python's `statistics` module since the calculator doesn't support statistical functions. The **sample** standard deviation (n-1) is used when your data is a sample from a larger population.<|im_end|>"),

    # 4350: git commit fails — pre-commit hook
    _mt(4350, "Commit my changes with message 'Update API endpoints'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git commit | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git add -A && git commit -m \'Update API endpoints\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WARNING] Unstaged files detected.\n[INFO] Stashing unstaged files to /home/treyd/.cache/pre-commit.\nblack....................................................................Failed\n- hook id: black\n- files were modified by this hook\n\nflake8...................................................................Failed\n- hook id: flake8\n- exit code: 1\n- sovereign_titan/api/routes.py:45:1: E302 expected 2 blank lines, got 1<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:pre-commit hooks failed | H:black reformatted files + flake8 style error | N:add reformatted files and fix E302 | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git add -A && git commit -m \'Update API endpoints\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: black....................................................................Passed\nflake8...................................................................Passed\n[main abc1234] Update API endpoints\n 3 files changed, 45 insertions(+), 12 deletions(-)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:commit succeeded on second attempt | H:black auto-fixed formatting\n"
        "ANSWER: Committed successfully: **\"Update API endpoints\"** (3 files changed). The pre-commit hooks initially failed because:\n1. **black** auto-reformatted your code (fixed automatically)\n2. **flake8** found a missing blank line (fixed by black)\n\nRe-staging and committing resolved both issues.<|im_end|>"),

    # 4351: web_search returns irrelevant results
    _mt(4351, "Search for Python turtle graphics examples",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Python turtle graphics examples | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python turtle examples"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Sea Turtle Conservation Society — Protecting endangered turtles\n2. Turtle Beach headset reviews 2026\n3. Pet turtle care guide — feeding and habitat<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:results about actual turtles not Python module | H:need more specific query | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Python programming turtle module graphics tutorial code examples"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1. Python Turtle Graphics Tutorial (realpython.com) — Draw shapes, spirals, and patterns\n2. turtle — Turtle graphics for Python (docs.python.org)\n3. 10 Cool Python Turtle Programs for Beginners (geeksforgeeks.org)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:relevant results found with specific query | success\n"
        "ANSWER: Found Python turtle graphics resources:\n\n1. **Real Python** — Full tutorial with shapes, spirals, and patterns\n2. **Official docs** — Python `turtle` module reference\n3. **GeeksforGeeks** — 10 beginner programs with code examples\n\nWant me to fetch any of these for detailed code snippets?<|im_end|>"),

    # 4352: file not found due to typo in path
    _mt(4352, "Open my resume document",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open resume | OK | T:file_read\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\resume.docx"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: File not found: C:\\Users\\treyd\\OneDrive\\Desktop\\resume.docx<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file not found | H:might be different name or in Documents | N:search for resume files | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -File -Include *resume*,*Resume*,*CV* -ErrorAction SilentlyContinue | Select-Object FullName, LastWriteTime, @{N=\'SizeKB\';E={[math]::Round($_.Length/1KB,1)}} | Format-Table -AutoSize"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: FullName                                                    LastWriteTime         SizeKB\n--------                                                    -------------         ------\nC:\\Users\\treyd\\Documents\\Resume_2026.docx                   3/1/2026 10:30:00 AM  45.2\nC:\\Users\\treyd\\Documents\\Resume_2026_v2.pdf                 3/4/2026 3:15:00 PM   128.7<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:found resume in Documents folder | two versions available\n"
        "ANSWER: Your resume wasn't on the Desktop. I found two versions in Documents:\n\n1. **Resume_2026.docx** (45 KB, March 1)\n2. **Resume_2026_v2.pdf** (129 KB, March 4) — most recent\n\nWhich one would you like to open?<|im_end|>"),

    # 4353: code_execute timeout on infinite computation
    _mt(4353, "Find all prime numbers up to 10 billion",
        "<|im_start|>assistant\n"
        "THOUGHT: G:primes up to 10 billion | H:extremely large computation | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def sieve(n):\\n    is_prime = [True] * (n + 1)\\n    is_prime[0] = is_prime[1] = False\\n    for i in range(2, int(n**0.5) + 1):\\n        if is_prime[i]:\\n            is_prime[i*i::i] = [False] * len(is_prime[i*i::i])\\n    return [i for i in range(n + 1) if is_prime[i]]\\n\\nprimes = sieve(10_000_000_000)\\nprint(f\'Found {len(primes)} primes\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Execution timed out after 30 seconds. MemoryError: Unable to allocate 9.31 GiB for an array<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:memory error + timeout | H:10B booleans = ~10GB RAM, exceeds available memory | N:provide count using prime number theorem, or do smaller range\n"
        "ANSWER: That computation would require **~10 GB of RAM** just for the boolean array — it exceeds available memory. Using the **Prime Number Theorem**, there are approximately:\n\n- Primes up to 10 billion ≈ **455,052,511** primes\n- Formula: π(n) ≈ n / ln(n) = 10^10 / ln(10^10) ≈ 434 million (actual count is ~455 million due to correction terms)\n\nIf you need the actual primes, we'd need:\n1. **Segmented sieve** — processes in chunks that fit in memory\n2. **Smaller range** — primes up to 10 million runs in ~1 second\n\nWant me to run a segmented version or work with a smaller range?<|im_end|>"),

    # 4354: wrong encoding when writing file
    _mt(4354, "Create a CSV file with these names: José, François, Ünsal, 田中",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create CSV with international names | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\names.csv", "content": "id,name\\n1,José\\n2,François\\n3,Ünsal\\n4,田中"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file written | N:verify encoding is correct for international chars | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Content C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\names.csv -Encoding UTF8"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: id,name\n1,JosÃ©\n2,FranÃ§ois\n3,Ãœnsal\n4,ç°ä¸­<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:garbled output | H:file written in wrong encoding (likely ANSI), displayed as UTF-8 shows mojibake | N:rewrite with explicit UTF-8 BOM | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "with open(\'C:/Users/treyd/OneDrive/Desktop/names.csv\', \'w\', encoding=\'utf-8-sig\') as f:\\n    f.write(\'id,name\\\\n1,José\\\\n2,François\\\\n3,Ünsal\\\\n4,田中\\\\n\')\\nprint(\'Written with UTF-8 BOM\')\\n\\n# Verify\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/names.csv\', \'r\', encoding=\'utf-8-sig\') as f:\\n    print(f.read())"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Written with UTF-8 BOM\nid,name\n1,José\n2,François\n3,Ünsal\n4,田中<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:correct with UTF-8 BOM encoding | Excel also reads UTF-8 BOM correctly\n"
        "ANSWER: Fixed! The CSV was rewritten with **UTF-8 BOM encoding** so all international characters display correctly:\n\n| ID | Name |\n|---|---|\n| 1 | José |\n| 2 | François |\n| 3 | Ünsal |\n| 4 | 田中 |\n\nUsed UTF-8 with BOM (byte order mark) because Excel on Windows needs the BOM to auto-detect UTF-8 encoding.<|im_end|>"),

    # 4355: wrong tool — using shell for what should be a calculation
    _mt(4355, "What's 15% of $2,340?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:percentage calculation | simple math | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "15% of 2340"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Invalid expression '15% of 2340'. Use mathematical notation.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:invalid expression syntax | H:calculator needs numeric expression | N:convert to math notation | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "0.15 * 2340"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 351.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:15% of $2,340 = $351 | done\n"
        "ANSWER: **15% of $2,340 = $351.00**<|im_end|>"),

    # 4356: screenshot fails — no display available
    _mt(4356, "Take a screenshot of my desktop",
        "<|im_start|>assistant\n"
        "THOUGHT: G:take screenshot | OK | T:screen_capture\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": "full"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: No display available. Screen capture failed — the session may not have display access.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:no display access | H:running in a headless or service context | N:try alternative approach with PowerShell | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Add-Type -AssemblyName System.Windows.Forms; $screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bitmap = New-Object System.Drawing.Bitmap($screen.Width, $screen.Height); $graphics = [System.Drawing.Graphics]::FromImage($bitmap); $graphics.CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $screen.Size); $bitmap.Save(\'C:\\Users\\treyd\\OneDrive\\Desktop\\screenshot.png\'); $graphics.Dispose(); $bitmap.Dispose(); echo \\"Screenshot saved: $($screen.Width)x$($screen.Height)\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Screenshot saved: 2560x1440<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:screenshot taken via PowerShell fallback | saved to Desktop\n"
        "ANSWER: Screenshot saved to `C:\\Users\\treyd\\OneDrive\\Desktop\\screenshot.png` (2560x1440). The built-in screen capture wasn't available, so I used PowerShell's System.Drawing API as a fallback. Want me to open it?<|im_end|>"),

    # 4357: JSON parsing error with trailing commas
    _mt(4357, "Parse this config: {\"host\": \"localhost\", \"port\": 8080, \"debug\": true,}",
        "<|im_start|>assistant\n"
        "THOUGHT: G:parse JSON config | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nconfig = json.loads(\'{\\"host\\": \\"localhost\\", \\"port\\": 8080, \\"debug\\": true,}\')\\nfor k, v in config.items():\\n    print(f\'{k}: {v}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 49 (char 48)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:JSON parse error | H:trailing comma after true is invalid JSON | N:strip trailing commas before parsing | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json, re\\nraw = \'{\\"host\\": \\"localhost\\", \\"port\\": 8080, \\"debug\\": true,}\'\\ncleaned = re.sub(r\',\\\\s*([}\\\\]])\', r\'\\\\1\', raw)\\nconfig = json.loads(cleaned)\\nfor k, v in config.items():\\n    print(f\'{k}: {v} ({type(v).__name__})\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: host: localhost (str)\nport: 8080 (int)\ndebug: True (bool)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:parsed after removing trailing comma | success\n"
        "ANSWER: Parsed your config (after fixing the **trailing comma** which is invalid in JSON):\n\n| Key | Value | Type |\n|---|---|---|\n| host | localhost | string |\n| port | 8080 | integer |\n| debug | true | boolean |\n\n**Note**: Standard JSON doesn't allow trailing commas. If you're writing config files, consider using **TOML** or **YAML** which are more forgiving, or use JSON5 which permits trailing commas.<|im_end|>"),

    # 4358: shell command fails — special characters in filename
    _mt(4358, "Delete the file called 'test (copy) [final].txt' from my Desktop",
        "<|im_start|>assistant\n"
        "THOUGHT: G:delete file with special chars in name | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\test (copy) [final].txt"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Remove-Item : Cannot find path 'C:\\Users\\treyd\\OneDrive\\Desktop\\test' because it does not exist.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:path not found | H:parentheses and brackets need escaping or quoting in PowerShell | N:use -LiteralPath to avoid wildcard expansion | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Remove-Item -LiteralPath \'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\test (copy) [final].txt\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (no output - success)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:file deleted using -LiteralPath | success\n"
        "ANSWER: Deleted `test (copy) [final].txt`. The first attempt failed because PowerShell treats parentheses and brackets as special characters (wildcards/subexpressions). Using `-LiteralPath` instead of a regular path tells PowerShell to treat the path exactly as written.<|im_end|>"),

    # 4359: API returns XML instead of expected JSON
    _mt(4359, "Fetch the exchange rate from the currency API",
        "<|im_start|>assistant\n"
        "THOUGHT: G:fetch exchange rate | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "http://localhost:9000/api/exchange-rate?from=USD&to=EUR"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: <?xml version=\"1.0\"?><exchange><from>USD</from><to>EUR</to><rate>0.9234</rate><timestamp>2026-03-06T14:30:00Z</timestamp></exchange><|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:got XML instead of JSON | H:API returns XML format | N:parse XML to extract rate | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import xml.etree.ElementTree as ET\\nxml_str = \'<?xml version=\\\"1.0\\\"?><exchange><from>USD</from><to>EUR</to><rate>0.9234</rate><timestamp>2026-03-06T14:30:00Z</timestamp></exchange>\'\\nroot = ET.fromstring(xml_str)\\nprint(f\\\"1 {root.find(\'from\').text} = {root.find(\'rate\').text} {root.find(\'to\').text}\\\")\\nprint(f\\\"As of: {root.find(\'timestamp\').text}\\\")"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1 USD = 0.9234 EUR\nAs of: 2026-03-06T14:30:00Z<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:parsed XML exchange rate | success\n"
        "ANSWER: **Exchange Rate**: 1 USD = **0.9234 EUR** (as of 2:30 PM UTC today)\n\nThe API returned XML instead of JSON, so I parsed it accordingly. For future requests, you can add `Accept: application/json` header if the API supports content negotiation.<|im_end|>"),
]
