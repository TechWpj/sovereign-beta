"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 42).

Nums 3820-3839 (20 examples).
Focus: mixed real-world scenarios — the kind of tasks users actually ask for.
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

    # 3820: help with git merge conflict
    _tc(3820, "I have merge conflicts, help me see them",
        "THOUGHT: G:show merge conflicts | H:git repo in conflict | N:list conflicts | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git diff --name-only --diff-filter=U\"}\n"
        "OBSERVATION: sovereign_titan/agents/react.py\nsovereign_titan/tools/registry.py\n"
        "ANSWER: You have merge conflicts in **2 files**:\n\n1. `agents/react.py`\n2. `tools/registry.py`\n\nOpen them to find the `<<<<<<<` markers, or want me to show the conflict sections?"),

    # 3821: check if a Python package exists
    _tc(3821, "Is there a Python package for generating fake data?",
        "THOUGHT: G:Python fake data package | H:none | N:search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Python package generate fake data faker\"}\n"
        "OBSERVATION: Faker - Python package for generating fake data\nhttps://pypi.org/project/Faker/\nFaker is a Python package that generates fake data. It supports names, addresses, emails, phone numbers, dates, credit cards, and 30+ locales. Install: pip install faker\n"
        "ANSWER: Yes — **Faker** (`pip install faker`):\n\n```python\nfrom faker import Faker\nfake = Faker()\nprint(fake.name())       # 'John Smith'\nprint(fake.email())      # 'john@example.com'\nprint(fake.address())    # '123 Main St...'\nprint(fake.date())       # '2024-03-15'\n```\n\nSupports 30+ locales and dozens of data types."),

    # 3822: watch file for changes
    _tc(3822, "Watch the log file for new errors",
        "THOUGHT: G:tail log file for errors | H:log file | N:live monitoring | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Content logs/app.log -Tail 5 -Wait | Select-String 'ERROR|CRITICAL'\"}\n"
        "OBSERVATION: 2025-03-07 16:02:15 ERROR ConnectionTimeout: Redis at localhost:6379 after 5s\n2025-03-07 16:05:33 ERROR ValueError: Invalid JSON in request body\n"
        "ANSWER: Found 2 new errors:\n\n1. **16:02:15** — `ConnectionTimeout`: Redis at localhost:6379 (5s timeout)\n2. **16:05:33** — `ValueError`: Invalid JSON in request body\n\nRedis is still down — same issue from earlier."),

    # 3823: explain an error message
    _tc(3823, "What does 'EADDRINUSE' mean?",
        "THOUGHT: G:explain EADDRINUSE | H:error code | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **EADDRINUSE** = \"Address already in use\"\n\nAnother process is already listening on the port you're trying to bind to. Common when you restart a server too quickly.\n\n**Fix options:**\n1. Kill the process using the port: `Get-NetTCPConnection -LocalPort 8000 | Stop-Process`\n2. Use a different port\n3. Wait a few seconds for the OS to release the port\n4. Set `SO_REUSEADDR` socket option in your server code"),

    # 3824: compare two JSON files
    _tc(3824, "Compare old_config.json and new_config.json",
        "THOUGHT: G:diff two JSON files | H:two JSON files | N:structural comparison | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nwith open('old_config.json') as f:\\n    old = json.load(f)\\nwith open('new_config.json') as f:\\n    new = json.load(f)\\ndef diff(a, b, path=''):\\n    changes = []\\n    for k in set(list(a.keys()) + list(b.keys())):\\n        p = f'{path}.{k}' if path else k\\n        if k not in a:\\n            changes.append(f'+ {p}: {b[k]}')\\n        elif k not in b:\\n            changes.append(f'- {p}: {a[k]}')\\n        elif a[k] != b[k]:\\n            if isinstance(a[k], dict) and isinstance(b[k], dict):\\n                changes.extend(diff(a[k], b[k], p))\\n            else:\\n                changes.append(f'~ {p}: {a[k]} → {b[k]}')\\n    return changes\\n'\\\\n'.join(diff(old, new))\"}\n"
        "OBSERVATION: ~ server.port: 3000 → 8000\\n~ server.debug: True → False\\n+ server.workers: 4\\n~ model.n_ctx: 4096 → 8192\\n- model.legacy_mode: True\n"
        "ANSWER: Config changes:\n\n| Change | Key | Old → New |\n|--------|-----|----------|\n| Modified | server.port | 3000 → 8000 |\n| Modified | server.debug | true → false |\n| **Added** | server.workers | (new) 4 |\n| Modified | model.n_ctx | 4096 → 8192 |\n| **Removed** | model.legacy_mode | true → (deleted) |"),

    # 3825: create a git tag
    _tc(3825, "Tag the current commit as v2.0.0",
        "THOUGHT: G:create git tag | H:git repo | N:tag | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git tag -a v2.0.0 -m 'Release v2.0.0: Fine-tuned model with anti-bleed prompts' && git tag -l 'v2*'\"}\n"
        "OBSERVATION: v2.0.0\n"
        "ANSWER: Tagged current commit as **v2.0.0**. Push with `git push origin v2.0.0`."),

    # 3826: find TODO comments in code
    _tc(3826, "Find all TODO comments in the codebase",
        "THOUGHT: G:find TODOs | H:project | N:grep search | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"grep -rn 'TODO\\|FIXME\\|HACK\\|XXX' sovereign_titan/ --include='*.py' | head -15\"}\n"
        "OBSERVATION: sovereign_titan/agents/react.py:342:    # TODO: Add timeout for long-running tools\nsovereign_titan/agents/react.py:567:    # FIXME: Race condition with concurrent requests\nsovereign_titan/tools/web_search.py:89:    # TODO: Cache results for repeated queries\nsovereign_titan/cognitive/model_nexus.py:210:    # HACK: Workaround for flash_attn crash on quantized KV\nsovereign_titan/routing/embeddings.py:45:    # TODO: Use GPU for embedding computation\n"
        "ANSWER: Found **5 code annotations**:\n\n| Type | File | Line | Note |\n|------|------|------|------|\n| TODO | react.py | 342 | Add tool timeout |\n| FIXME | react.py | 567 | Race condition |\n| TODO | web_search.py | 89 | Cache results |\n| HACK | model_nexus.py | 210 | flash_attn workaround |\n| TODO | embeddings.py | 45 | GPU embeddings |\n\nThe FIXME in react.py:567 is the highest priority."),

    # 3827: check npm package vulnerabilities
    _tc(3827, "Check my Node.js project for security vulnerabilities",
        "THOUGHT: G:npm security audit | H:Node.js project | N:vulnerability scan | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"cd frontend && npm audit --json 2>NUL | python -c \\\"import sys,json; d=json.load(sys.stdin); print(f'Vulnerabilities: {d.get(\\\\\\\"metadata\\\\\\\",{}).get(\\\\\\\"vulnerabilities\\\\\\\",{})}')\\\"\"}\n"
        "OBSERVATION: Vulnerabilities: {'info': 0, 'low': 2, 'moderate': 1, 'high': 0, 'critical': 0}\n"
        "ANSWER: npm audit found **3 vulnerabilities** (no critical):\n\n| Severity | Count |\n|----------|-------|\n| Low | 2 |\n| Moderate | 1 |\n| High | 0 |\n| Critical | 0 |\n\nFix with `npm audit fix`."),

    # 3828: check Python import time
    _tc(3828, "Which imports are slowing down my app startup?",
        "THOUGHT: G:profile import times | H:Python app | N:import profiling | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -X importtime -c 'import sovereign_titan' 2>&1 | Sort-Object { [int]($_ -replace '.*\\|\\s*(\\d+).*','$1') } -Descending | Select-Object -First 8\"}\n"
        "OBSERVATION: import time:   self [us] | cumulative | imported package\nimport time:    850000 |    2100000 | llama_cpp\nimport time:    420000 |     680000 | torch\nimport time:    310000 |     450000 | sentence_transformers\nimport time:    180000 |     290000 | numpy\nimport time:     95000 |     120000 | PIL\nimport time:     75000 |      88000 | pydantic\nimport time:     42000 |      42000 | sovereign_titan.agents.react\nimport time:     38000 |      38000 | sovereign_titan.tools.registry\n"
        "ANSWER: Slowest imports at startup:\n\n| Package | Self (ms) | Cumulative (ms) |\n|---------|-----------|----------------|\n| llama_cpp | 850 | 2,100 |\n| torch | 420 | 680 |\n| sentence_transformers | 310 | 450 |\n| numpy | 180 | 290 |\n| PIL | 95 | 120 |\n| pydantic | 75 | 88 |\n\n`llama_cpp` dominates at 2.1s cumulative. Consider lazy-loading it only when model inference is needed."),

    # 3829: git stash
    _tc(3829, "Stash my current changes",
        "THOUGHT: G:git stash | H:uncommitted changes | N:stash save | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git stash push -m 'WIP: anti-bleed prompt improvements'\"}\n"
        "OBSERVATION: Saved working directory and index state On master: WIP: anti-bleed prompt improvements\n"
        "ANSWER: Changes stashed as **\"WIP: anti-bleed prompt improvements\"**. Your working directory is clean. Restore with `git stash pop`."),

    # 3830: system process tree
    _tc(3830, "Show the process tree for Python",
        "THOUGHT: G:Python process tree | H:none | N:process hierarchy | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-CimInstance Win32_Process | Where-Object Name -eq 'python.exe' | Select-Object ProcessId, ParentProcessId, CommandLine | Format-List\"}\n"
        "OBSERVATION: ProcessId     : 12456\nParentProcessId: 9800\nCommandLine   : python -m sovereign_titan --api\n\nProcessId     : 8432\nParentProcessId: 12456\nCommandLine   : python -c import multiprocessing...\n"
        "ANSWER: Python process tree:\n\n```\npython -m sovereign_titan --api (PID 12456)\n └── python multiprocessing worker (PID 8432)\n```\n\nMain Titan server spawned one child worker process."),

    # 3831: SSH key management
    _tc(3831, "List my SSH keys",
        "THOUGHT: G:list SSH keys | H:none | N:ls ssh dir | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-ChildItem ~/.ssh/*.pub | ForEach-Object { $key = Get-Content $_; $type = ($key -split ' ')[0]; $comment = ($key -split ' ')[-1]; [PSCustomObject]@{File=$_.Name; Type=$type; Comment=$comment} } | Format-Table\"}\n"
        "OBSERVATION: File                     Type             Comment\n----                     ----             -------\nid_ed25519.pub           ssh-ed25519      trey@desktop\nid_ed25519_github.pub    ssh-ed25519      trey@github\n"
        "ANSWER: Your SSH keys:\n\n| File | Type | Comment |\n|------|------|---------|\n| id_ed25519.pub | ed25519 | trey@desktop |\n| id_ed25519_github.pub | ed25519 | trey@github |\n\nBoth are ed25519 (modern, secure)."),

    # 3832: monitor CPU temperature
    _tc(3832, "What's my CPU temperature?",
        "THOUGHT: G:CPU temperature | H:none | N:thermal sensor | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$temp = Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/WMI -ErrorAction SilentlyContinue; if ($temp) { $celsius = ($temp.CurrentTemperature / 10) - 273.15; \\\"CPU: $([math]::Round($celsius,1))°C\\\" } else { 'WMI thermal data unavailable' }\"}\n"
        "OBSERVATION: CPU: 52.3°C\n"
        "ANSWER: CPU temperature: **52.3°C** — well within normal range (warning at 80°C, critical at 95°C)."),

    # 3833: pip show package info
    _tc(3833, "Tell me about the llama-cpp-python package I have installed",
        "THOUGHT: G:package info for llama-cpp-python | H:pip | N:package details | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"pip show llama-cpp-python\"}\n"
        "OBSERVATION: Name: llama-cpp-python\nVersion: 0.3.4\nSummary: Python bindings for llama.cpp\nHome-page: https://github.com/abetlen/llama-cpp-python\nAuthor: Andrei Betlen\nLicense: MIT\nLocation: C:\\Users\\treyd\\AppData\\Local\\Programs\\Python\\Python310\\Lib\\site-packages\nRequires: diskcache, jinja2, numpy, typing-extensions\n"
        "ANSWER: **llama-cpp-python** v0.3.4:\n\n| Field | Value |\n|-------|-------|\n| Version | 0.3.4 |\n| License | MIT |\n| Author | Andrei Betlen |\n| Dependencies | diskcache, jinja2, numpy, typing-extensions |\n| Location | Python310/site-packages |"),

    # 3834: create a symbolic link
    _tc(3834, "Create a shortcut to the model file on my desktop",
        "THOUGHT: G:create symlink to model | H:model path | N:symbolic link | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"New-Item -ItemType SymbolicLink -Path ~/Desktop/titan_model.gguf -Target C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\finetuned_models\\\\qwen2.5-14b-instruct-q5_k_m.gguf\"}\n"
        "OBSERVATION: Mode                LastWriteTime         Length Name\n----                -------------         ------ ----\nl----          3/7/2025  4:00 PM              0 titan_model.gguf\n"
        "ANSWER: Created symbolic link `titan_model.gguf` on your desktop → the model file."),

    # 3835: check git remote
    _tc(3835, "What's my git remote URL?",
        "THOUGHT: G:check git remote | H:git repo | N:remote info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"git remote -v\"}\n"
        "OBSERVATION: origin\thttps://github.com/TechWpj/sovereign.git (fetch)\norigin\thttps://github.com/TechWpj/sovereign.git (push)\n"
        "ANSWER: Git remote: **origin** → `https://github.com/TechWpj/sovereign.git`"),

    # 3836: find largest Python functions
    _tc(3836, "Which functions in react.py are the longest?",
        "THOUGHT: G:longest functions in react.py | H:Python file | N:function analysis | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import ast\\nwith open('sovereign_titan/agents/react.py') as f:\\n    tree = ast.parse(f.read())\\nfunctions = []\\nfor node in ast.walk(tree):\\n    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):\\n        lines = node.end_lineno - node.lineno + 1\\n        functions.append((node.name, lines, node.lineno))\\nfunctions.sort(key=lambda x: -x[1])\\nresult = 'Longest functions:\\\\n'\\nfor name, lines, start in functions[:10]:\\n    result += f'  {name}: {lines} lines (line {start})\\\\n'\\nresult\"}\n"
        "OBSERVATION: Longest functions:\\n  run: 185 lines (line 320)\\n  run_streaming: 142 lines (line 510)\\n  _parse_response: 98 lines (line 680)\\n  _try_execution_path: 75 lines (line 800)\\n  _try_fast_launch: 62 lines (line 890)\\n  _build_system_prompt: 55 lines (line 120)\\n  _handle_observation: 48 lines (line 950)\\n  _try_dag_execution: 45 lines (line 1010)\\n  _try_fast_answer: 38 lines (line 1100)\\n  _auto_convert_prose_to_action: 35 lines (line 1150)\n"
        "ANSWER: Longest functions in react.py:\n\n| Function | Lines | Start |\n|----------|-------|-------|\n| run() | 185 | line 320 |\n| run_streaming() | 142 | line 510 |\n| _parse_response() | 98 | line 680 |\n| _try_execution_path() | 75 | line 800 |\n| _try_fast_launch() | 62 | line 890 |\n\n`run()` at 185 lines is a candidate for refactoring."),

    # 3837: create a Python virtual environment with specific packages
    _mt(3837, "Set up a clean environment with just fastapi and uvicorn",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create venv with specific packages | H:none | N:venv + install | T:shell S:1/2\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"python -m venv .venv_api && .venv_api\\\\Scripts\\\\pip install fastapi uvicorn -q\"}\n"
        "OBSERVATION: Successfully installed anyio-4.3.0 click-8.1.7 fastapi-0.110.0 h11-0.14.0 httptools-0.6.1 pydantic-2.7.1 sniffio-1.3.1 starlette-0.37.2 uvicorn-0.29.0\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: installed | S:2/2 verify\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \".venv_api\\\\Scripts\\\\python -c 'import fastapi, uvicorn; print(f\\\"FastAPI {fastapi.__version__}, Uvicorn {uvicorn.__version__}\\\")'\"}\n"
        "OBSERVATION: FastAPI 0.110.0, Uvicorn 0.29.0\n"
        "ANSWER: Clean environment ready at `.venv_api/`:\n- FastAPI 0.110.0\n- Uvicorn 0.29.0\n\nActivate: `.venv_api\\Scripts\\activate`\n"
        "<|im_end|>"),

    # 3838: check GPU utilization
    _tc(3838, "Is my GPU being used right now?",
        "THOUGHT: G:check GPU utilization | H:none | N:GPU status | T:system_map\n"
        "ACTION: system_map\n"
        "ACTION_INPUT: {\"query_type\": \"gpu\"}\n"
        "OBSERVATION: GPU: AMD Radeon RX 7900 XT\n  VRAM Total: 20,480 MB\n  VRAM Used: 12,340 MB (60.3%)\n  GPU Utilization: 45%\n  Temperature: 62°C\n  Active processes: python.exe (Sovereign Titan model inference)\n"
        "ANSWER: Yes, your GPU is active:\n\n| Metric | Value |\n|--------|-------|\n| Utilization | 45% |\n| VRAM | 12.3 / 20 GB (60%) |\n| Temperature | 62°C |\n| Active process | Python (Titan inference) |"),

    # 3839: disk I/O monitoring
    _tc(3839, "Check disk I/O performance",
        "THOUGHT: G:disk I/O stats | H:none | N:performance counters | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Counter '\\\\PhysicalDisk(*)\\\\Disk Reads/sec','\\\\PhysicalDisk(*)\\\\Disk Writes/sec','\\\\PhysicalDisk(*)\\\\Avg. Disk Queue Length' -SampleInterval 1 -MaxSamples 1 | Select-Object -ExpandProperty CounterSamples | Select-Object Path, CookedValue | Format-Table\"}\n"
        "OBSERVATION: Path                                           CookedValue\n----                                           -----------\n\\\\desktop\\physicaldisk(0)\\disk reads/sec           125.4\n\\\\desktop\\physicaldisk(0)\\disk writes/sec           45.2\n\\\\desktop\\physicaldisk(0)\\avg. disk queue length      0.02\n"
        "ANSWER: Disk I/O (NVMe):\n\n| Metric | Value |\n|--------|-------|\n| Reads/sec | 125.4 |\n| Writes/sec | 45.2 |\n| Queue Length | 0.02 |\n\nQueue length of 0.02 is excellent — your NVMe is handling I/O effortlessly."),
]
