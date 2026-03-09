"""Round 5 — Error Recovery SFT Examples (Batch 21).

Nums 4400-4419 (20 examples).
Focus: dependency conflicts, file system errors, API versioning, runtime crashes, config mismatches.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, mt as _mt


EXAMPLES: List[Dict] = [

    # 4400: Python segfault from C extension
    _mt(4400, "Run the image processing script",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- script depends on C extension libraries.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the script directly. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Check dependencies first. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- attempt execution, diagnose errors.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Script processes images or fails with clear error.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\process_images.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Process exited with code -1073741819 (0xC0000005 - Access Violation)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Access violation (segfault) --- C extension crash, likely Pillow or OpenCV.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check which imaging libraries are installed and their versions. (Risk: LOW)\n"
        "Option B: Run with faulthandler enabled. (Risk: LOW)\n"
        "Selection: Option A --- identify outdated libraries that have known crash bugs.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Pillow or OpenCV version output with possible outdated version.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"import PIL; print(f\'Pillow {PIL.__version__}\')\\"; python -c \\"import cv2; print(f\'OpenCV {cv2.__version__}\')\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Pillow 9.5.0\nOpenCV 4.9.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Pillow 9.5.0 is outdated and has known memory corruption bugs.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state the likely root cause directly.\n\n"
        "ANSWER: The script crashed with an **access violation** (segfault), which typically comes from a bug in a C extension library. Pillow **9.5.0** is outdated and has known memory corruption bugs in certain image operations.\n\n**Likely fix:**\n```\npip install --upgrade Pillow\n```\n\nIf the crash persists after updating:\n1. Run with `python -X faulthandler process_images.py` to get a stack trace\n2. Check if the image files are corrupted\n3. Try processing a single image to isolate the issue\n\nWant me to upgrade Pillow and retry?<|im_end|>"),

    # 4401: Docker container can't resolve DNS
    _mt(4401, "My Docker container can't reach the internet",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- Docker networking state unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Test IP connectivity and DNS separately. (Risk: LOW, Time: fast)\n"
        "Option B: Check Docker network settings. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- isolate whether it is IP or DNS failure.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Either ping fails (no connectivity) or DNS fails (name resolution broken).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run --rm alpine ping -c 2 8.8.8.8 2>&1; docker run --rm alpine nslookup google.com 2>&1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: PING 8.8.8.8 (8.8.8.8): 56 data bytes\n64 bytes from 8.8.8.8: seq=0 ttl=116 time=15.2 ms\n\nnslookup: can\'t resolve \'google.com\': Try again<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. IP works but DNS fails --- Docker DNS proxy is broken.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check DNS config inside container and Docker daemon config. (Risk: LOW)\n"
        "Option B: Restart Docker Desktop. (Risk: LOW)\n"
        "Selection: Option A --- diagnose the root cause in DNS configuration.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Container resolv.conf shows Docker internal DNS which is malfunctioning.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run --rm alpine cat /etc/resolv.conf; echo \'=== Docker daemon config ==\'; if (Test-Path C:\\\\ProgramData\\\\docker\\\\config\\\\daemon.json) { Get-Content C:\\\\ProgramData\\\\docker\\\\config\\\\daemon.json } else { echo \'No daemon.json\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: nameserver 192.168.65.7\n=== Docker daemon config ==\nNo daemon.json<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Container uses Docker internal DNS (192.168.65.7) which is not forwarding queries. No daemon.json to override.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state the root cause and all fix options.\n\n"
        "ANSWER: **Docker DNS resolution is broken.** IP connectivity works (ping 8.8.8.8 succeeds), but DNS resolution fails. The container is using Docker's internal DNS proxy (192.168.65.7) which isn't forwarding queries.\n\n**Fixes:**\n1. **Restart Docker Desktop** (often resolves DNS proxy issues)\n2. **Specify DNS manually**: `docker run --dns 8.8.8.8 myimage`\n3. **In daemon.json**, add: `{\"dns\": [\"8.8.8.8\", \"1.1.1.1\"]}`\n4. **Flush Docker DNS**: `docker network prune`\n\nThis is a common Docker Desktop for Windows issue, especially after sleep/resume. Want me to try option 2?<|im_end|>"),

    # 4402: Python script has invisible Unicode characters
    _mt(4402, "Why does my Python script have a syntax error? It looks correct to me",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- invisible characters are a common hidden cause.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read the file to inspect the code. (Risk: LOW, Time: fast)\n"
        "Option B: Check for non-ASCII bytes directly. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- read the file first, then check binary if code looks fine.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Code may look correct visually but contain invisible Unicode characters.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\validate.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: 1: import json\n2: \n3: def validate(data):\n4:     if data.get(\"name\"):\n5:         return True\n6:     return False<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Code looks syntactically correct. Likely invisible Unicode characters.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check for non-ASCII bytes in the file. (Risk: LOW)\n"
        "Option B: Re-run the script to see the exact error. (Risk: LOW)\n"
        "Selection: Option A --- scan for hidden non-ASCII bytes.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Non-ASCII bytes found at specific offset (e.g., non-breaking space).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python -c \\"with open(\'C:/Users/treyd/OneDrive/Desktop/sovereign/scripts/validate.py\', \'rb\') as f: data = f.read(); non_ascii = [(i, hex(b)) for i, b in enumerate(data) if b > 127]; print(f\'Non-ASCII bytes: {non_ascii}\') if non_ascii else print(\'No non-ASCII bytes\')\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Non-ASCII bytes: [(45, '0xc2'), (46, '0xa0')]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found 0xC2A0 (UTF-8 non-breaking space) at byte 45-46.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the root cause clearly.\n\n"
        "ANSWER: Found the issue --- there's an **invisible non-breaking space** (U+00A0, bytes `0xC2 0xA0`) at position 45 in your script. This character looks identical to a regular space but Python treats it as an invalid identifier character, causing a syntax error.\n\n**Common causes:**\n- Copied code from a web page (browsers sometimes use non-breaking spaces)\n- Edited in a word processor (Word, Google Docs)\n\n**Fix:** Replace the non-breaking space with a regular space. Want me to fix it automatically?<|im_end|>"),

    # 4403: npm audit shows critical vulnerabilities
    _mt(4403, "Check my Node.js project for security vulnerabilities",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- project vulnerability state unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm audit. (Risk: LOW, Time: fast)\n"
        "Option B: Check package.json for known vulnerable packages. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- npm audit is the standard security check.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Audit report with vulnerability counts and severity levels.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm audit 2>&1 | Select-Object -First 30"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: # npm audit report\n\nprototype-pollution-through-deep-merge  Critical\nPath: lodash\nMore info: https://github.com/advisories/GHSA-jf85-cpcp-j695\n\nRegular Expression Denial of Service    High\nPath: minimatch\nMore info: https://github.com/advisories/GHSA-f8q6-p94x-37v3\n\n3 vulnerabilities (1 moderate, 1 high, 1 critical)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 3 vulnerabilities found including 1 critical in lodash.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run npm audit fix to auto-patch. (Risk: LOW)\n"
        "Option B: npm audit fix --force for breaking changes. (Risk: HIGH)\n"
        "Selection: Option A --- safe auto-fix first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Some vulnerabilities fixed automatically, critical lodash may need manual review.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm audit fix"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: fixed 2 of 3 vulnerabilities\n1 vulnerability required manual review:\n  prototype-pollution-through-deep-merge in lodash (Critical)\n  No fix available — lodash@4.17.15 needs update to 4.17.21 but is pinned by react-scripts<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 2 fixed, but critical lodash vulnerability remains pinned by react-scripts.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: present all options with their tradeoffs.\n\n"
        "ANSWER: Fixed **2 of 3** vulnerabilities automatically. The remaining **critical** vulnerability:\n\n| Package | Severity | Issue |\n|---|---|---|\n| lodash 4.17.15 | Critical | Prototype pollution |\n\nIt's pinned by `react-scripts`. Options:\n1. **Override**: Add to `package.json`: `\"overrides\": {\"lodash\": \"^4.17.21\"}`\n2. **Update react-scripts**: `npm install react-scripts@latest` (may have breaking changes)\n3. **Force fix**: `npm audit fix --force` (may introduce breaking changes)\n\nOption 1 (override) is safest. Want me to apply it?<|im_end|>"),

    # 4404: Python logging not showing output
    _mt(4404, "My logging statements aren't showing anything. What's wrong?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- logging misconfiguration is a well-known issue.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Test logging configuration with code_execute. (Risk: LOW, Time: fast)\n"
        "Option B: Read the user's logging config file. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- reproduce the issue to diagnose.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Logger level and handlers will reveal why messages are suppressed.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import logging\\nlogger = logging.getLogger(\'myapp\')\\nlogger.debug(\'Debug message\')\\nlogger.info(\'Info message\')\\nlogger.warning(\'Warning message\')\\nprint(f\'Logger level: {logger.level} ({logging.getLevelName(logger.level)})\')\\nprint(f\'Handlers: {logger.handlers}\')\\nprint(f\'Root handlers: {logging.root.handlers}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Warning message\nLogger level: 0 (NOTSET)\nHandlers: []\nRoot handlers: [<StreamHandler <stderr> (WARNING)>]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- root logger at WARNING, no handler on named logger.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the root cause directly.\n\n"
        "ANSWER: Your logger has **no handlers** and falls through to the root logger, which is set to **WARNING** level by default. That's why only the warning message appeared.\n\n**Fix --- add `basicConfig` before using logging:**\n```python\nimport logging\nlogging.basicConfig(\n    level=logging.DEBUG,\n    format='%(asctime)s %(name)s %(levelname)s: %(message)s'\n)\nlogger = logging.getLogger('myapp')\nlogger.info('Now this will show!')  # Works!\n```\n\n**Common mistake:** `getLogger()` without `basicConfig()` gives you a logger with no handlers. Python only adds a default handler (WARNING level) to the root logger when something first logs. Call `basicConfig()` at the start of your program.<|im_end|>"),

    # 4405: pandas groupby with NaN values
    _mt(4405, "Group the sales data by region and sum the revenue",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- groupby is standard, but NaN handling is a gotcha.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: groupby region and sum revenue. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Check for NaN regions first. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- execute the groupby, then verify for dropped NaN rows.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Revenue summed by region. NaN regions may be silently dropped.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/sales.csv\')\\nresult = df.groupby(\'region\')[\'revenue\'].sum()\\nprint(result)\\nprint(f\'\\\\nTotal: ${result.sum():,.2f}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: region\nEast      125000.0\nNorth      87500.0\nSouth     145000.0\nWest      110000.0\nName: revenue, dtype: float64\n\nTotal: $467,500.00<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Groupby returned results. But need to verify NaN rows were not silently dropped.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check for null region rows that were excluded. (Risk: LOW)\n"
        "Option B: Accept the results as complete. (Risk: MEDIUM)\n"
        "Selection: Option A --- pandas groupby drops NaN keys by default, must verify.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: May find rows with null regions excluded from the groupby total.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'C:/Users/treyd/OneDrive/Desktop/sales.csv\')\\nnull_regions = df[df[\'region\'].isna()]\\nif len(null_regions) > 0:\\n    print(f\'WARNING: {len(null_regions)} rows with null region (${null_regions[\\\"revenue\\\"].sum():,.2f} revenue) were excluded from groupby!\')\\nelse:\\n    print(\'All rows have valid regions\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: WARNING: 12 rows with null region ($23,400.00 revenue) were excluded from groupby!<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. 12 rows with $23,400 revenue silently excluded by groupby.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: report the data gap directly.\n\n"
        "ANSWER: **Revenue by Region:**\n\n| Region | Revenue |\n|---|---|\n| South | $145,000 |\n| East | $125,000 |\n| West | $110,000 |\n| North | $87,500 |\n| **Subtotal** | **$467,500** |\n\n**Warning**: 12 rows with **missing region** values ($23,400 revenue) were silently excluded by `groupby()` --- pandas drops NaN keys by default. The true total is **$490,900**. Want me to categorize those rows as \"Unknown\" and include them?<|im_end|>"),

    # 4406: subprocess timeout
    _mt(4406, "Run the benchmark suite",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- benchmark runtime is unpredictable.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run pytest benchmarks with 30s timeout. (Risk: MEDIUM, Time: variable)\n"
        "Option B: Run with a higher timeout. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- use standard timeout, increase if needed.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Benchmarks complete or some may timeout on large context tests.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -m pytest tests/benchmark/ -v --timeout=30"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: tests/benchmark/test_inference.py::test_large_context FAILED\nsubprocess.TimeoutExpired: Command timed out after 30 seconds\n\ntests/benchmark/test_embedding.py::test_batch_encode PASSED (4.2s)\ntests/benchmark/test_tool_routing.py::test_semantic_match PASSED (1.8s)\n\n1 failed, 2 passed<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Large context inference timed out at 30s. 2 other benchmarks passed.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: timeout may be expected for large contexts on this GPU.\n\n"
        "ANSWER: **Benchmark Results:**\n\n| Test | Result | Time |\n|---|---|---|\n| test_large_context | **TIMEOUT** | >30s |\n| test_batch_encode | PASSED | 4.2s |\n| test_semantic_match | PASSED | 1.8s |\n\nThe large context inference benchmark exceeded the 30-second timeout. This could be:\n1. **Expected** for very large contexts on the 7900 XT\n2. **Needs optimization** (context length, batch size)\n\nWant me to rerun with a higher timeout (`--timeout=120`) or profile the inference to find the bottleneck?<|im_end|>"),

    # 4407: environment variable with spaces breaks command
    _mt(4407, "Set the project path and run the build",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- path with spaces in OneDrive needs quoting.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Set env var and run build. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Quote the path in the env var. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt direct assignment.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Build script runs using the project path.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PROJECT_PATH=C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign; python $env:PROJECT_PATH\\\\build.py"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: python : The term \'C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\build.py\' is not recognized.\nThe file C:\\Users\\treyd\\OneDrive is not a valid path.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Unquoted path split at the space in 'OneDrive'.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Quote the env var value and the expansion. (Risk: LOW)\n"
        "Option B: Use cd to the directory first. (Risk: LOW)\n"
        "Selection: Option A --- proper quoting fixes the space issue.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Quoted path executes build.py successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "$env:PROJECT_PATH=\'C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\'; python \\"$env:PROJECT_PATH\\\\build.py\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Build started...\nBuild complete: 45 modules compiled successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- build succeeded with quoted path.\n\n"
        "ANSWER: Build complete --- **45 modules compiled**. The initial failure was because the path contains a space (in `OneDrive`). PowerShell split the unquoted path at the space. Always **quote paths** that may contain spaces: `\"$env:PROJECT_PATH\\build.py\"`.<|im_end|>"),

    # 4408: git blame on deleted line
    _mt(4408, "Who removed the rate limiting code from the API?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- requires git history search.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git log -S to find commits that added/removed 'rate_limit'. (Risk: LOW, Time: fast)\n"
        "Option B: git blame on the file. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- -S (pickaxe) finds deletions, blame only shows current lines.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Commit that deleted rate_limit code with author and date.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log -p --all -S \'rate_limit\' -- \'*.py\' | Select-Object -First 40"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: commit 7a8b9c0d\nAuthor: treyd <treyd@example.com>\nDate:   Mon Mar 3 14:30:00 2026 -0800\n\n    Refactor API middleware\n\ndiff --git a/sovereign_titan/api/middleware.py b/sovereign_titan/api/middleware.py\n--- a/sovereign_titan/api/middleware.py\n+++ b/sovereign_titan/api/middleware.py\n@@ -45,12 +45,6 @@\n-class RateLimiter:\n-    def __init__(self, max_requests=100, window=60):\n-        self.max_requests = max_requests\n-        self.window = window\n-        self.requests = {}\n-\n     class CORSMiddleware:<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- found the deletion commit.\n\n"
        "ANSWER: The rate limiting code was removed by **treyd** on **March 3, 2026** in commit `7a8b9c0d` (\"Refactor API middleware\").\n\nThe entire `RateLimiter` class was deleted from `sovereign_titan/api/middleware.py`. To restore it:\n\n1. **Cherry-pick the old code**: `git show 7a8b9c0d^:sovereign_titan/api/middleware.py` (shows the file before deletion)\n2. **Revert the commit**: `git revert 7a8b9c0d` (if you want to undo the whole refactor)\n\nWant me to restore just the rate limiting class?<|im_end|>"),

    # 4409: pip install in wrong Python
    _mt(4409, "Install flask but it's not showing up when I import it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- pip/Python mismatch is a common issue.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check which Python pip installs to vs which python runs. (Risk: LOW, Time: fast)\n"
        "Option B: Reinstall flask. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- diagnose the pip/python mismatch.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: pip and python point to different installations.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip show flask 2>$null | Select-String \'Location\'; echo \'=== Python ==\'; python -c \\"import sys; print(sys.executable)\\"; echo \'=== Pip ==\'; pip --version"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Location: C:\\Python312\\Lib\\site-packages\n=== Python ===\nC:\\Users\\treyd\\.venv\\Scripts\\python.exe\n=== Pip ===\npip 24.0 from C:\\Python312\\Lib\\site-packages\\pip (python 3.12)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- pip installs to Python 3.12 system, python runs from .venv.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the root cause clearly.\n\n"
        "ANSWER: **Found the issue** --- `pip` and `python` are pointing to different installations:\n\n| Command | Path |\n|---|---|\n| python | `.venv\\Scripts\\python.exe` (virtual environment) |\n| pip | `C:\\Python312\\Lib\\site-packages` (system Python) |\n\nFlask was installed in system Python, but you're running the venv Python. **Fix:**\n\n```powershell\n# Use the venv's pip:\npython -m pip install flask\n\n# Or activate the venv first:\n.\\.venv\\Scripts\\activate\npip install flask\n```\n\nAlways use `python -m pip install` to ensure pip matches your Python. Want me to install Flask in the venv?<|im_end|>"),

    # 4410: WSL path mapping issue
    _mt(4410, "Access the Windows file from inside WSL",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- WSL path mapping is well-known but easy to forget.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Pass Windows path directly to WSL. (Risk: HIGH, Time: fast)\n"
        "Option B: Convert to /mnt/c/ path first. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt with Windows path.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Windows path likely fails in WSL. Needs /mnt/c/ prefix.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl cat C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\config.yaml"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: cat: C:\\Users\\treyd\\OneDrive\\Desktop\\sovereign\\config.yaml: No such file or directory<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Windows paths do not work in WSL. Need /mnt/c/ path format.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Convert to WSL /mnt/c/ path format. (Risk: LOW)\n"
        "Option B: Use wslpath utility. (Risk: LOW)\n"
        "Selection: Option A --- direct path conversion.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: /mnt/c/ path reads the file successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "wsl cat \'/mnt/c/Users/treyd/OneDrive/Desktop/sovereign/config.yaml\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: server:\n  host: localhost\n  port: 8000\ndatabase:\n  host: localhost\n  port: 5432<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- /mnt/c/ path worked.\n\n"
        "ANSWER: Here's your config:\n```yaml\nserver:\n  host: localhost\n  port: 8000\ndatabase:\n  host: localhost\n  port: 5432\n```\n\nWindows paths don't work directly in WSL. Use the **mounted drive path**:\n- `C:\\Users\\treyd\\` -> `/mnt/c/Users/treyd/`\n- `D:\\Data\\` -> `/mnt/d/Data/`\n\nFor the reverse (WSL -> Windows): `\\\\wsl$\\Ubuntu\\home\\treyd\\`<|im_end|>"),

    # 4411: JSON with comments (JSONC)
    _mt(4411, "Parse the VS Code settings file",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- VS Code uses JSONC which standard json cannot parse.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Parse with standard json module. (Risk: HIGH, Time: fast)\n"
        "Option B: Strip comments first then parse. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- try standard json first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Likely JSONDecodeError due to comments in VS Code settings.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nwith open(\'C:/Users/treyd/AppData/Roaming/Code/User/settings.json\') as f:\\n    settings = json.load(f)\\nfor k, v in list(settings.items())[:5]:\\n    print(f\'{k}: {v}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: json.decoder.JSONDecodeError: Expecting value: line 2 column 3 (char 4)\n// This is a comment<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- JSONC comments broke standard json parser.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Strip comments and trailing commas with regex, then parse. (Risk: LOW)\n"
        "Option B: Install json5 or commentjson package. (Risk: LOW)\n"
        "Selection: Option A --- regex strip avoids installing additional packages.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Settings parsed after stripping comments and trailing commas.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re, json\\n\\nwith open(\'C:/Users/treyd/AppData/Roaming/Code/User/settings.json\') as f:\\n    text = f.read()\\n\\n# Strip // comments and /* */ block comments\\ntext = re.sub(r\'//.*?$\', \'\', text, flags=re.MULTILINE)\\ntext = re.sub(r\'/\\\\*.*?\\\\*/\', \'\', text, flags=re.DOTALL)\\n# Strip trailing commas\\ntext = re.sub(r\',\\\\s*([}\\\\]])\', r\'\\\\1\', text)\\n\\nsettings = json.loads(text)\\nprint(f\'Loaded {len(settings)} settings:\')\\nfor k, v in list(settings.items())[:5]:\\n    print(f\'  {k}: {v}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Loaded 23 settings:\n  editor.fontSize: 14\n  editor.tabSize: 4\n  python.defaultInterpreterPath: C:\\Users\\treyd\\.venv\\Scripts\\python.exe\n  workbench.colorTheme: One Dark Pro\n  terminal.integrated.shell.windows: C:\\Windows\\System32\\bash.exe<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- 23 settings parsed after stripping comments.\n\n"
        "ANSWER: **VS Code Settings** (23 total, showing first 5):\n\n| Setting | Value |\n|---|---|\n| editor.fontSize | 14 |\n| editor.tabSize | 4 |\n| python.defaultInterpreterPath | .venv Python |\n| workbench.colorTheme | One Dark Pro |\n| terminal.integrated.shell | bash.exe |\n\nVS Code uses **JSONC** (JSON with Comments), which standard `json.loads()` can't parse. Had to strip `//` comments and trailing commas first. For a proper JSONC parser, use the `json5` or `commentjson` package.<|im_end|>"),

    # 4412: webpack dev server websocket error
    _mt(4412, "The React dev server shows a WebSocket connection error",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- WebSocket errors have many possible causes.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check the dev server output for WebSocket errors. (Risk: LOW, Time: fast)\n"
        "Option B: Check if a proxy or firewall is interfering. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- capture the specific error from the dev server.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: WebSocket error details showing connection failure.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\myapp && npm start 2>&1 | Select-String -Pattern \'WebSocket|WDS|error\' | Select-Object -First 5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: [WDS] Disconnected!\nWebSocket connection to \'ws://localhost:3000/ws\' failed: Connection closed before receiving a handshake response<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. WebSocket handshake fails --- HMR hot reload broken.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: the app still works, only hot reload is broken.\n\n"
        "ANSWER: The **Hot Module Replacement (HMR)** WebSocket is failing. The app still works but won't auto-reload on code changes. Common causes:\n\n1. **Antivirus/firewall** blocking WebSocket connections\n2. **Proxy or VPN** interfering with WS protocol upgrade\n3. **Running in a container** without WS port forwarding\n\n**Fixes:**\n- Add to `.env`: `WDS_SOCKET_PORT=0` (auto-detect)\n- Or: `CHOKIDAR_USEPOLLING=true` (fallback to file polling)\n- Or set in `package.json`: `\"proxy\": \"http://localhost:8000\"` if using API proxy\n\nThe page will still work --- you'll just need to manually refresh to see changes. Want me to apply a fix?<|im_end|>"),

    # 4413: dotenv file not loaded
    _mt(4413, "My API key environment variable isn't being loaded",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- .env loading depends on setup.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if .env file exists and contains the key. (Risk: LOW, Time: fast)\n"
        "Option B: Check if python-dotenv is installed and used. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- verify the file exists first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: .env exists with the API key but may not be loaded into the process.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && if (Test-Path .env) { echo \'.env exists\'; Get-Content .env | Select-String \'API_KEY\' | ForEach-Object { $parts = $_.ToString().Split(\'=\'); echo \\"$($parts[0])=****$(($parts[1])[-4..-1] -join \'\')\\" } } else { echo \'.env not found\' }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: .env exists\nAPI_KEY=****xyz9<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. .env exists with API_KEY. Now check if anything loads it.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Check if python-dotenv is installed and imported in the codebase. (Risk: LOW)\n"
        "Option B: Check if the env var is set in the current shell. (Risk: LOW)\n"
        "Selection: Option A --- verify the loading mechanism exists.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: python-dotenv likely not installed or load_dotenv not called.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && pip show python-dotenv 2>$null | Select-String \'Version\'; Select-String -Path sovereign_titan/**/*.py -Pattern \'load_dotenv|dotenv\' -ErrorAction SilentlyContinue"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: (no output)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- python-dotenv not installed and not imported.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: state the root cause directly.\n\n"
        "ANSWER: Found the issue --- **python-dotenv is not installed** and no code loads the `.env` file. The `.env` file exists with your API key, but nothing reads it.\n\n**Fix:**\n```bash\npip install python-dotenv\n```\n\nThen add to your entry point (e.g., `cli/entry.py`):\n```python\nfrom dotenv import load_dotenv\nload_dotenv()  # Loads .env into os.environ\n```\n\nAlternatively, load environment variables manually:\n```powershell\n$env:API_KEY = (Get-Content .env | Select-String 'API_KEY').ToString().Split('=',2)[1]\n```\n\nWant me to install python-dotenv and add the import?<|im_end|>"),

    # 4414: TypeError from None return
    _mt(4414, "Why is my function returning None instead of the result?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- missing return is a very common bug.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Reproduce the issue with a test function. (Risk: LOW, Time: fast)\n"
        "Option B: Read the user's source file. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- demonstrate the problem to explain.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Function returns None because it lacks a return statement.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "def calculate_total(items):\\n    total = 0\\n    for item in items:\\n        total += item[\'price\'] * item[\'qty\']\\n    # Missing return statement!\\n\\nresult = calculate_total([{\'price\': 10, \'qty\': 3}, {\'price\': 5, \'qty\': 2}])\\nprint(f\'Result: {result}\')\\nprint(f\'Type: {type(result)}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Result: None\nType: <class \'NoneType\'><|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- function returns None due to missing return.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: explain the root cause clearly.\n\n"
        "ANSWER: The function is **missing a `return` statement**. In Python, if a function doesn't explicitly return a value, it returns `None` by default.\n\n**Fix:** Add `return total` at the end:\n```python\ndef calculate_total(items):\n    total = 0\n    for item in items:\n        total += item['price'] * item['qty']\n    return total  # Was missing!\n```\n\nThis is one of the most common Python bugs --- especially after writing the logic correctly but forgetting the return. The correct result would be **$40** (10x3 + 5x2).<|im_end|>"),

    # 4415: container volume mount permissions
    _mt(4415, "Mount my project directory into the Docker container",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Docker file sharing on Windows can be tricky.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Mount the OneDrive path directly. (Risk: HIGH, Time: fast)\n"
        "Option B: Copy to a non-OneDrive path first. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- attempt direct mount.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory listing from inside the container.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker run --rm -v C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign:/app python:3.12-slim ls /app"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ls: cannot access \'/app\': Permission denied<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Permission denied on volume mount. Docker Desktop file sharing not configured.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: OneDrive paths have known Docker permission issues.\n\n"
        "ANSWER: The volume mount got a **permission denied** error. This typically happens on Docker Desktop for Windows when:\n\n1. **File sharing isn't enabled** for the drive/directory in Docker Desktop Settings -> Resources -> File Sharing\n2. **OneDrive** paths sometimes have permission restrictions for Docker\n\n**Fixes:**\n1. Open Docker Desktop -> Settings -> Resources -> File Sharing -> Add `C:\\Users\\treyd\\OneDrive\\Desktop`\n2. Or use a non-OneDrive path: copy project to `C:\\dev\\sovereign` and mount that\n3. Or use WSL 2 backend with the project stored in the WSL filesystem\n\nWant me to try copying the project to a simpler path?<|im_end|>"),

    # 4416: Python multiprocessing pickle error
    _mt(4416, "Parallelize this computation with multiprocessing",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- multiprocessing on Windows has known gotchas.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use Pool.map with a lambda. (Risk: HIGH, Time: fast)\n"
        "Option B: Use a named function with __main__ guard. (Risk: LOW, Time: fast)\n"
        "Selection: Option A --- attempt the simpler approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "Lambdas are not picklable, which multiprocessing requires on Windows.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PicklingError because lambdas cannot be serialized.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from multiprocessing import Pool\\n\\ndef process(x):\\n    return x ** 2\\n\\nlambda_fn = lambda x: x ** 2\\n\\nwith Pool(4) as pool:\\n    results = pool.map(lambda_fn, range(10))\\n    print(results)"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: _pickle.PicklingError: Can\'t pickle <function <lambda> at 0x000001A2>: attribute lookup <lambda> on __main__ failed<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- lambda is not picklable.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use the named function with __main__ guard. (Risk: LOW)\n"
        "Option B: Use ThreadPoolExecutor instead. (Risk: LOW)\n"
        "Selection: Option A --- fix both the lambda and the __main__ guard.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Named function with __main__ guard works correctly.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from multiprocessing import Pool\\n\\ndef process(x):\\n    return x ** 2\\n\\nif __name__ == \'__main__\':\\n    with Pool(4) as pool:\\n        results = pool.map(process, range(10))\\n        print(f\'Results: {results}\')"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Results: [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- named function with guard works.\n\n"
        "ANSWER: Results: `[0, 1, 4, 9, 16, 25, 36, 49, 64, 81]`\n\nTwo fixes applied:\n1. **Replaced lambda with named function** --- `multiprocessing` uses pickle to send functions to worker processes, and lambdas aren't picklable\n2. **Added `if __name__ == '__main__'`** guard --- required on Windows to prevent recursive spawning\n\nFor lambdas and closures, use `concurrent.futures.ThreadPoolExecutor` instead (threads share memory, no pickling needed).<|im_end|>"),

    # 4417: git squash confusion
    _mt(4417, "Squash my last 3 commits into one",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- git squash is well-known.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Show the last 5 commits to confirm which to squash. (Risk: LOW, Time: fast)\n"
        "Option B: Squash directly with git reset --soft. (Risk: MEDIUM, Time: fast)\n"
        "Selection: Option A --- confirm the commits before squashing.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Last 5 commits shown for user to confirm.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline -5"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: d4e5f6a Fix typo in readme\n3a4b5c6 Add error handling\n1a2b3c4 Initial rate limiter implementation\n9z8y7x6 Previous feature complete\n7w6v5u4 Update dependencies<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- last 3 commits identified.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: interactive rebase requires terminal input, offer non-interactive alternative.\n\n"
        "ANSWER: I'll squash the last 3 commits (`Fix typo`, `Add error handling`, `Initial rate limiter`) into one. Since interactive rebase requires terminal input, the safest non-interactive approach is:\n\n```bash\n# Soft reset to 3 commits back (keeps all changes staged)\ngit reset --soft HEAD~3\n\n# Create a single new commit\ngit commit -m \"Add rate limiter with error handling\"\n```\n\nThis will combine all changes from those 3 commits into one new commit. **Note**: Only do this for commits that haven't been pushed yet.\n\nWant me to proceed? What commit message should the squashed commit have?<|im_end|>"),

    # 4418: aiohttp session not closed warning
    _mt(4418, "Run the async web scraper",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- async scripts often have resource management issues.\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Run the scraper script. (Risk: MEDIUM, Time: fast)\n"
        "Option B: Review the script for common async issues first. (Risk: LOW, Time: slower)\n"
        "Selection: Option A --- run and capture any warnings.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Scraper runs but may have resource warnings.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\scripts\\\\scraper.py 2>&1"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Scraped 15 pages successfully.\nResourceWarning: unclosed <aiohttp.ClientSession object at 0x7f8b3c>\nUnclosed client session\nUnclosed connector<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. Scraping succeeded but aiohttp session was never closed --- resource leak.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Anti-Sycophancy Directive: this is a real bug even though scraping worked.\n\n"
        "ANSWER: The scraper works but has a **resource leak** --- the aiohttp `ClientSession` isn't being properly closed, which can cause connection pool exhaustion in long-running scripts.\n\n**Fix:** Always use `async with` for sessions:\n```python\n# Wrong:\nsession = aiohttp.ClientSession()\nawait session.get(url)\n# session never closed!\n\n# Right:\nasync with aiohttp.ClientSession() as session:\n    await session.get(url)\n# automatically closed when block exits\n```\n\nThe 15 pages were scraped successfully --- this is just a cleanup warning. Want me to fix the script?<|im_end|>"),

    # 4419: network timeout with no retry
    _mt(4419, "Download the dataset from the API",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- download size and server speed unknown.\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use web_fetch to download. (Risk: HIGH, Time: limited by timeout)\n"
        "Option B: Use curl with longer timeout and retries. (Risk: LOW, Time: variable)\n"
        "Selection: Option A --- try web_fetch first.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dataset downloaded or timeout if file is too large.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.example.com/datasets/large-corpus/download"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Error: Connection timed out after 30 seconds. The server did not respond in time.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: HIGH. web_fetch 30s timeout too short for large dataset download.\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Use curl with 10-minute timeout and retry. (Risk: LOW)\n"
        "Option B: Use Python requests with streaming. (Risk: LOW)\n"
        "Selection: Option A --- curl handles large downloads with progress and retries natively.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: curl downloads the dataset with progress bar.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "curl.exe -L -o C:\\\\Users\\\\treyd\\\\Downloads\\\\corpus.zip --progress-bar --connect-timeout 10 --max-time 600 --retry 3 \'https://api.example.com/datasets/large-corpus/download\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ######################################### 100%\n  % Total    Received  Average Speed\n100  450M  100  450M    0     0  12.5M      0  0:00:36  0:00:36 --:--:-- 14.2M<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[ERROR DELTA]\n"
        "DELTA: ZERO. Prediction confirmed --- 450MB downloaded in 36 seconds.\n\n"
        "ANSWER: Downloaded **450 MB** dataset to `C:\\Users\\treyd\\Downloads\\corpus.zip` in 36 seconds. The web_fetch tool has a 30-second timeout which was too short for this large download. Used `curl` with:\n- 10-minute max timeout (`--max-time 600`)\n- Automatic retry on failure (`--retry 3`)\n- Progress bar for visibility\n\nWant me to extract and inspect the dataset?<|im_end|>"),
]
