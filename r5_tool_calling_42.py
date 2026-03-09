"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 42).

Nums 3820-3839 (20 examples).
Focus: mixed real-world scenarios --- the kind of tasks users actually ask for.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3820: help with git merge conflict
    _tc(3820, "I have merge conflicts, help me see them",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- merge conflict state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git diff --name-only --diff-filter=U. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git status to show unmerged paths. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- --diff-filter=U directly lists only conflicted files.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of files with unresolved merge conflicts.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git diff --name-only --diff-filter=U\"}"),

    # 3821: check if a Python package exists
    _tc(3821, "Is there a Python package for generating fake data?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- package ecosystem changes frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Python fake data packages. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge about Faker. (Risk: Medium, may miss newer options)\n"
        "Selection: Option A --- web search confirms current availability and version.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Faker as the primary result with install instructions.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python package generate fake data faker\"}"),

    # 3822: watch file for changes
    _tc(3822, "Watch the log file for new errors",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Content -Tail -Wait piped to Select-String. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with watchdog or polling loop. (Risk: Medium, heavier)\n"
        "Selection: Option A --- PowerShell tail-follow with grep is the standard Windows approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent ERROR or CRITICAL lines from the log.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Content logs/app.log -Tail 5 -Wait | Select-String 'ERROR|CRITICAL'\"}"),

    # 3823: explain an error message
    _tc(3823, "What does 'EADDRINUSE' mean?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- EADDRINUSE is a well-established POSIX error code\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for the error code. (Risk: Low, unnecessary for stable knowledge)\n"
        "Selection: Option A --- POSIX error codes are stable, well-known definitions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **EADDRINUSE** = \"Address already in use\"\n\nAnother process is already listening on the port you're trying to bind to. Common when you restart a server too quickly.\n\n**Fix options:**\n1. Kill the process using the port: `Get-NetTCPConnection -LocalPort 8000 | Stop-Process`\n2. Use a different port\n3. Wait a few seconds for the OS to release the port\n4. Set `SO_REUSEADDR` socket option in your server code"),

    # 3824: compare two JSON files
    _tc(3824, "Compare old_config.json and new_config.json",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with JSON parse + recursive diff. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Compare-Object on file contents. (Risk: Low, less structured for JSON)\n"
        "Selection: Option A --- Python recursive diff shows structural changes with paths.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of added, removed, and modified keys with old/new values.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nwith open('old_config.json') as f:\\n    old = json.load(f)\\nwith open('new_config.json') as f:\\n    new = json.load(f)\\ndef diff(a, b, path=''):\\n    changes = []\\n    for k in set(list(a.keys()) + list(b.keys())):\\n        p = f'{path}.{k}' if path else k\\n        if k not in a:\\n            changes.append(f'+ {p}: {b[k]}')\\n        elif k not in b:\\n            changes.append(f'- {p}: {a[k]}')\\n        elif a[k] != b[k]:\\n            if isinstance(a[k], dict) and isinstance(b[k], dict):\\n                changes.extend(diff(a[k], b[k], p))\\n            else:\\n                changes.append(f'~ {p}: {a[k]} → {b[k]}')\\n    return changes\\n'\\\\n'.join(diff(old, new))\"}"),

    # 3825: create a git tag
    _tc(3825, "Tag the current commit as v2.0.0",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current commit state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git tag -a for annotated tag. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git tag (lightweight). (Risk: Low, less metadata)\n"
        "Selection: Option A --- annotated tags store author, date, and message for releases.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates annotated tag v2.0.0 on HEAD and lists it.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git tag -a v2.0.0 -m 'Release v2.0.0: Fine-tuned model with anti-bleed prompts' && git tag -l 'v2*'\"}"),

    # 3826: find TODO comments in code
    _tc(3826, "Find all TODO comments in the codebase",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- codebase contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with grep -rn for TODO/FIXME/HACK/XXX. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with ast walker. (Risk: Medium, only catches comments in valid Python)\n"
        "Selection: Option A --- grep is fastest for text pattern matching across files.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns file:line matches for TODO, FIXME, HACK, and XXX annotations.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'TODO\\\\|FIXME\\\\|HACK\\\\|XXX' sovereign_titan/ --include='*.py' | head -15\"}"),

    # 3827: check npm package vulnerabilities
    _tc(3827, "Check my Node.js project for security vulnerabilities",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- vulnerability state changes constantly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with npm audit --json piped to Python for summary. (Risk: Low, Time: Fast)\n"
        "Option B: shell with npm audit in text mode. (Risk: Low, verbose output)\n"
        "Selection: Option A --- JSON output parsed with Python gives clean severity counts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns vulnerability count by severity level.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"cd frontend && npm audit --json 2>NUL | python -c \\\"import sys,json; d=json.load(sys.stdin); print(f'Vulnerabilities: {d.get(\\\\\\\"metadata\\\\\\\",{}).get(\\\\\\\"vulnerabilities\\\\\\\",{})}')\\\"\"}" ),

    # 3828: check Python import time
    _tc(3828, "Which imports are slowing down my app startup?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- import timings are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python -X importtime. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with timeit on individual imports. (Risk: Medium, Time: Slow)\n"
        "Selection: Option A --- -X importtime is the built-in profiler for import overhead.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns import times sorted by self-time, llama_cpp likely slowest.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -X importtime -c 'import sovereign_titan' 2>&1 | Sort-Object { [int]($_ -replace '.*\\\\|\\\\s*(\\\\d+).*','$1') } -Descending | Select-Object -First 8\"}"),

    # 3829: git stash
    _tc(3829, "Stash my current changes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- working tree state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git stash push -m. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git stash (no message). (Risk: Low, harder to identify later)\n"
        "Selection: Option A --- a descriptive message makes stashes easy to find later.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Stashes changes with a WIP message and reports clean working directory.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git stash push -m 'WIP: anti-bleed prompt improvements'\"}"),

    # 3830: system process tree
    _tc(3830, "Show the process tree for Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- process state is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-CimInstance Win32_Process filtered to python.exe. (Risk: Low, Time: Fast)\n"
        "Option B: shell with tasklist /V. (Risk: Low, less parent-child info)\n"
        "Selection: Option A --- CIM query includes ProcessId, ParentProcessId, and CommandLine.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PID, parent PID, and command line for python.exe processes.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-CimInstance Win32_Process | Where-Object Name -eq 'python.exe' | Select-Object ProcessId, ParentProcessId, CommandLine | Format-List\"}"),

    # 3831: SSH key management
    _tc(3831, "List my SSH keys",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- SSH key inventory is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem on .ssh/*.pub and parse contents. (Risk: Low, Time: Fast)\n"
        "Option B: shell with ssh-add -l to list loaded keys. (Risk: Medium, agent may not be running)\n"
        "Selection: Option A --- directly reading .ssh directory works regardless of agent state.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns public key filenames, key types, and comments.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/.ssh/*.pub | ForEach-Object { $key = Get-Content $_; $type = ($key -split ' ')[0]; $comment = ($key -split ' ')[-1]; [PSCustomObject]@{File=$_.Name; Type=$type; Comment=$comment} } | Format-Table\"}"),

    # 3832: monitor CPU temperature
    _tc(3832, "What's my CPU temperature?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- hardware telemetry is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with WMI MSAcpi_ThermalZoneTemperature. (Risk: Low, Time: Fast)\n"
        "Option B: shell with third-party tool like HWInfo. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- WMI thermal query is built into Windows.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns CPU temperature in Celsius after converting from deciKelvin.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$temp = Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/WMI -ErrorAction SilentlyContinue; if ($temp) { $celsius = ($temp.CurrentTemperature / 10) - 273.15; \\\"CPU: $([math]::Round($celsius,1))°C\\\" } else { 'WMI thermal data unavailable' }\"}"),

    # 3833: pip show package info
    _tc(3833, "Tell me about the llama-cpp-python package I have installed",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed package metadata is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with pip show llama-cpp-python. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute importing the module and checking __version__. (Risk: Low, less metadata)\n"
        "Selection: Option A --- pip show returns version, location, dependencies, and license.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns package name, version, location, and dependencies.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip show llama-cpp-python\"}"),

    # 3834: create a symbolic link
    _tc(3834, "Create a shortcut to the model file on my desktop",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- symlink creation is a standard OS operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with New-Item -ItemType SymbolicLink. (Risk: Low, Time: Fast)\n"
        "Option B: shell with mklink command. (Risk: Low, needs cmd.exe)\n"
        "Selection: Option A --- PowerShell New-Item handles symlinks natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates symbolic link on Desktop pointing to the GGUF model file.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"New-Item -ItemType SymbolicLink -Path ~/Desktop/titan_model.gguf -Target C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\finetuned_models\\\\qwen2.5-14b-instruct-q5_k_m.gguf\"}"),

    # 3835: check git remote
    _tc(3835, "What's my git remote URL?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git remote config is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git remote -v. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git config --get remote.origin.url. (Risk: Low, single remote only)\n"
        "Selection: Option A --- git remote -v shows all remotes with fetch/push URLs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns origin URL for both fetch and push.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git remote -v\"}"),

    # 3836: find largest Python functions
    _tc(3836, "Which functions in react.py are the longest?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with ast.parse to walk function defs and measure lines. (Risk: Low, Time: Fast)\n"
        "Option B: shell with grep for 'def ' and manual counting. (Risk: Medium, imprecise)\n"
        "Selection: Option A --- ast module accurately computes function line spans.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 functions sorted by line count with start lines.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import ast\\nwith open('sovereign_titan/agents/react.py') as f:\\n    tree = ast.parse(f.read())\\nfunctions = []\\nfor node in ast.walk(tree):\\n    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):\\n        lines = node.end_lineno - node.lineno + 1\\n        functions.append((node.name, lines, node.lineno))\\nfunctions.sort(key=lambda x: -x[1])\\nresult = 'Longest functions:\\\\n'\\nfor name, lines, start in functions[:10]:\\n    result += f'  {name}: {lines} lines (line {start})\\\\n'\\nresult\"}"),

    # 3837: create a Python virtual environment with specific packages
    _mt(3837, "Set up a clean environment with just fastapi and uvicorn",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- venv creation and pip install are standard operations\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python -m venv + pip install in one command. (Risk: Low, Time: Medium)\n"
        "Option B: Two separate shell calls for venv then install. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- chaining venv creation with pip install is efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates .venv_api and installs fastapi + uvicorn with dependencies.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -m venv .venv_api && .venv_api\\\\Scripts\\\\pip install fastapi uvicorn -q\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Successfully installed anyio-4.3.0 click-8.1.7 fastapi-0.110.0 h11-0.14.0 httptools-0.6.1 pydantic-2.7.1 sniffio-1.3.1 starlette-0.37.2 uvicorn-0.29.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- packages installed, need to verify they import correctly\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to verify imports and versions in the new venv. (Risk: Low, Time: Fast)\n"
        "Option B: Skip verification and report success. (Risk: Medium, import issues may hide)\n"
        "Selection: Option A --- verifying imports confirms the venv is functional.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns FastAPI and Uvicorn version strings.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \".venv_api\\\\Scripts\\\\python -c 'import fastapi, uvicorn; print(f\\\"FastAPI {fastapi.__version__}, Uvicorn {uvicorn.__version__}\\\")'\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: FastAPI 0.110.0, Uvicorn 0.29.0<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: Clean environment ready at `.venv_api/`:\n- FastAPI 0.110.0\n- Uvicorn 0.29.0\n\nActivate: `.venv_api\\Scripts\\activate`\n"
        "<|im_end|>"),

    # 3838: check GPU utilization
    _tc(3838, "Is my GPU being used right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GPU utilization is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map with gpu query type. (Risk: Low, Time: Fast)\n"
        "Option B: shell with rocm-smi. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_map provides structured GPU metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GPU name, VRAM usage, utilization percentage, and temperature.\n\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"gpu\"}"),

    # 3839: disk I/O monitoring
    _tc(3839, "Check disk I/O performance",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk performance counters are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Counter for disk reads/writes/queue. (Risk: Low, Time: Medium)\n"
        "Option B: shell with diskperf + typeperf. (Risk: Low, less structured)\n"
        "Selection: Option A --- Get-Counter provides clean performance counter sampling.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns reads/sec, writes/sec, and queue length for physical disk.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Counter '\\\\PhysicalDisk(*)\\\\Disk Reads/sec','\\\\PhysicalDisk(*)\\\\Disk Writes/sec','\\\\PhysicalDisk(*)\\\\Avg. Disk Queue Length' -SampleInterval 1 -MaxSamples 1 | Select-Object -ExpandProperty CounterSamples | Select-Object Path, CookedValue | Format-Table\"}"),
]
