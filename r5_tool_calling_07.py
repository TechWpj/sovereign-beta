"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 07).

Nums 3120-3139 (20 examples).
Focus: ANSWER responses (reasoning-then-answer), daily tasks, development workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3120: ANSWER — simple factual question (no tool needed)
    _tc(3120, "What does the acronym REST stand for?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- REST is a well-established CS acronym\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for definition. (Risk: Low, unnecessary for stable knowledge)\n"
        "Selection: Option A --- REST is a stable concept that has not changed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: REST stands for **Representational State Transfer**. It's an architectural style for designing networked applications, using standard HTTP methods (GET, POST, PUT, DELETE) to interact with resources identified by URLs."),

    # 3121: ANSWER — explain a concept
    _tc(3121, "What's the difference between TCP and UDP?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- TCP vs UDP is foundational networking knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for comparison. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- core networking protocols are stable knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **TCP** (Transmission Control Protocol) is connection-oriented — it guarantees ordered, reliable delivery via handshakes and acknowledgments. **UDP** (User Datagram Protocol) is connectionless — it sends packets without guarantees, making it faster but less reliable. TCP is used for web browsing and email; UDP is used for streaming, gaming, and DNS lookups."),

    # 3122: shell — check Windows version
    _tc(3122, "What version of Windows am I running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- OS version is runtime system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell OSVersion and registry DisplayVersion. (Risk: Low, Time: Fast)\n"
        "Option B: system_map query. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- registry gives the exact display version (e.g., 24H2).\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Windows version number and display version string.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "[System.Environment]::OSVersion.Version; (Get-ItemProperty \'HKLM:\\\\SOFTWARE\\\\Microsoft\\\\Windows NT\\\\CurrentVersion\').DisplayVersion"}'),

    # 3123: multi-step — git diff then commit
    _mt(3123, "Show me what files I changed and then commit them with the message 'fix: resolve auth timeout'",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- working tree changes are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git diff --stat to see changes, then git add + commit. (Risk: Low, Time: Fast)\n"
        "Option B: shell git status first. (Risk: Low, but diff --stat shows exact file changes)\n"
        "Selection: Option A --- diff --stat gives concise summary of changes per file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: git diff --stat returns list of modified files with insertion/deletion counts.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git diff --stat"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION:  sovereign_titan/agents/react.py | 12 ++++++------\n sovereign_titan/api/server.py    |  3 ++-\n 2 files changed, 8 insertions(+), 7 deletions(-)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- files identified, git add + commit is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: git add the 2 files then commit. (Risk: Low, Time: Fast)\n"
        "Option B: git add -A. (Risk: Medium, may stage unintended files)\n"
        "Selection: Option A --- add specific files to avoid staging unintended changes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 2 files staged and committed with the specified message.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git add sovereign_titan/agents/react.py sovereign_titan/api/server.py && git commit -m \\"fix: resolve auth timeout\\""}'),

    # 3124: web_search — debugging help
    _tc(3124, "Search for how to fix 'CUDA out of memory' errors in PyTorch",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I know common OOM fixes but web has latest solutions\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current solutions. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss newer fixes)\n"
        "Selection: Option A --- web_search provides community-vetted solutions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results with PyTorch CUDA OOM debugging techniques.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PyTorch CUDA out of memory fix solutions", "max_results": 5}'),

    # 3125: code_execute — hash a string
    _tc(3125, "Generate the SHA-256 hash of the string 'sovereign_titan'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- hashlib usage is core Python, but exact hash needs computation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with hashlib.sha256. (Risk: Zero, Time: Instant)\n"
        "Option B: shell certutil. (Risk: Low, more complex)\n"
        "Selection: Option A --- Python hashlib is the simplest path.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints the 64-character hex SHA-256 digest.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\nh = hashlib.sha256(b\\\"sovereign_titan\\\").hexdigest()\\nprint(h)"}'),

    # 3126: file_write — create a Dockerfile
    _tc(3126, "Create a Dockerfile for a Python FastAPI app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- FastAPI Dockerfile patterns are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write a production-ready Dockerfile. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for best practices. (Risk: Low, unnecessary for standard pattern)\n"
        "Selection: Option A --- standard FastAPI Dockerfile pattern is well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Dockerfile created with Python slim base, requirements install, and uvicorn CMD.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "Dockerfile", "content": "FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\nCOPY . .\\n\\nEXPOSE 8000\\n\\nCMD [\\\"uvicorn\\\", \\\"main:app\\\", \\\"--host\\\", \\\"0.0.0.0\\\", \\\"--port\\\", \\\"8000\\\"]\\n"}'),

    # 3127: ANSWER — explain Python concept
    _tc(3127, "What are Python decorators?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- decorators are a core Python language feature\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for explanation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- Python decorators are stable language features.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: A **decorator** in Python is a function that wraps another function to extend its behavior without modifying it. You apply it with the `@` syntax above a function definition. For example, `@staticmethod` or a custom `@timer` that logs execution time. Under the hood, `@decorator` is syntactic sugar for `func = decorator(func)`."),

    # 3128: system_control — open Slack
    _tc(3128, "Open Slack",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Slack is a known application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch slack. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process slack. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Slack application opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "slack"}'),

    # 3129: shell — check Docker status
    _tc(3129, "Is Docker running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- Docker daemon status is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell docker info for server version. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-Process docker*. (Risk: Low, less informative)\n"
        "Selection: Option A --- docker info confirms daemon is responsive and returns version.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Docker server version or error if daemon not running.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "docker info --format \'{{.ServerVersion}}\' 2>&1"}'),

    # 3130: multi-step — search for package, then install it
    _mt(3130, "Find the best Python library for making charts and install it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- I know matplotlib is dominant but user wants confirmation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for best charting library, then pip install. (Risk: Low, Time: Fast)\n"
        "Option B: Install matplotlib directly. (Risk: Low, but user wants research first)\n"
        "Selection: Option A --- search validates the recommendation before installing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: web_search confirms matplotlib as most widely used Python charting library.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python charting visualization library 2025", "max_results": 3}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Top results recommend matplotlib, plotly, and seaborn. Matplotlib is the most widely used for static charts. Plotly for interactive. Seaborn for statistical visualizations built on matplotlib.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- matplotlib confirmed as top choice, pip install is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell pip install matplotlib. (Risk: Low, Time: Seconds)\n"
        "Option B: software_control. (Risk: Low, but pip is standard for Python packages)\n"
        "Selection: Option A --- pip is the standard Python package installer.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: matplotlib installed successfully or already-satisfied message.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "pip install matplotlib"}<|im_end|>'),

    # 3131: screen_capture — capture a specific region
    _tc(3131, "Take a screenshot of just the top-left corner of my screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- screen_capture with region is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_capture with top-left region coordinates. (Risk: Low, Time: Fast)\n"
        "Option B: Full screenshot then crop. (Risk: Low, unnecessary two steps)\n"
        "Selection: Option A --- direct region capture is more efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns screenshot of 960x540 region from top-left corner.\n\n"
        "ACTION: screen_capture\n"
        'ACTION_INPUT: {"region": [0, 0, 960, 540]}'),

    # 3132: ANSWER — git concept
    _tc(3132, "What's the difference between git merge and git rebase?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- merge vs rebase is foundational git knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for explanation. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- git concepts are stable and well-known.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **git merge** creates a merge commit that combines two branches, preserving the full history of both. **git rebase** replays your commits on top of the target branch, creating a linear history. Use merge for shared branches (preserves context), rebase for feature branches (cleaner history). Never rebase commits that have been pushed to a shared remote."),

    # 3133: shell — find a specific file
    _tc(3133, "Find all .json files in my sovereign project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file listing is runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-ChildItem recursive with .json filter. (Risk: Low, Time: Fast)\n"
        "Option B: shell dir /s *.json. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- PowerShell gives clean FullName output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of all .json files in the sovereign project tree.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.json -File | Select-Object FullName"}'),

    # 3134: code_execute — URL encoding
    _tc(3134, "URL-encode this string: 'hello world & goodbye'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- urllib.parse.quote is core Python stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib.parse.quote. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly. (Risk: Medium, may miss edge cases)\n"
        "Selection: Option A --- code_execute gives exact percent-encoded output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints hello%20world%20%26%20goodbye.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from urllib.parse import quote\\nresult = quote(\\\"hello world & goodbye\\\")\\nprint(result)"}'),

    # 3135: calculator — loan payment
    _tc(3135, "What's the monthly payment on a $300,000 mortgage at 6.5% for 30 years?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- mortgage payment formula is a stable financial identity\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with PMT formula. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute. (Risk: Zero, Time: Slightly slower)\n"
        "Selection: Option A --- calculator handles the arithmetic directly. r=0.065/12, n=360.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately $1896.20 per month.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "300000 * (0.065/12 * (1+0.065/12)**360) / ((1+0.065/12)**360 - 1)"}'),

    # 3136: ids_scan — full scan
    _tc(3136, "Run a full intrusion detection scan on my system",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- IDS results depend on current system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: ids_scan full_scan. (Risk: Low, Time: Minutes)\n"
        "Option B: Multiple manual shell security checks. (Risk: Medium, incomplete)\n"
        "Selection: Option A --- ids_scan provides comprehensive automated scanning.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns full scan results with any detected threats or all-clear status.\n\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "full_scan"}'),

    # 3137: shell — check Python version
    _tc(3137, "What Python version do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed Python version is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell python --version. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute sys.version. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- python --version is the standard check.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Python version string, e.g., Python 3.12.x.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version"}'),

    # 3138: ANSWER — explain async/await
    _tc(3138, "Explain async/await in Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- async/await is a core Python language feature\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- async/await is stable Python language knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: `async/await` enables **cooperative multitasking** in Python. Mark a function with `async def` to make it a coroutine. Use `await` inside it to yield control while waiting for I/O (network, disk, sleep). The event loop (typically `asyncio`) schedules other coroutines during the wait. This gives you concurrency without threads — ideal for I/O-bound tasks like web servers and API calls."),

    # 3139: system_control — lock the screen
    _tc(3139, "Lock my screen",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- lock action is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control lock. (Risk: Low, Time: Instant)\n"
        "Option B: shell rundll32 user32.dll LockWorkStation. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the dedicated system power tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Screen locked, user returns to lock screen.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "lock", "target": "system"}'),
]
