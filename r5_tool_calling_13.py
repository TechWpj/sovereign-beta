"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 13).

Nums 3240-3259 (20 examples).
Focus: natural phrasing, everyday user requests, multi-tool workflows.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3240: system_control — open Discord
    _tc(3240, "Open Discord",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Discord is a known application\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch discord. (Risk: Low, Time: Fast)\n"
        "Option B: shell Start-Process discord. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- system_control is purpose-built for app launches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Discord application opens.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "discord"}'),

    # 3241: shell — check GPU utilization
    _tc(3241, "What's my GPU utilization right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- GPU utilization is live hardware telemetry\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell rocm-smi for GPU and memory usage. (Risk: Low, Time: Fast)\n"
        "Option B: system_map gpu. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- rocm-smi gives real-time utilization and memory on AMD GPUs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GPU utilization percentage and VRAM usage.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showuse --showmemuse"}'),

    # 3242: web_search — tech comparison
    _tc(3242, "Compare PostgreSQL vs MySQL for a new web app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- database comparisons evolve with new versions\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current comparison. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss recent changes)\n"
        "Selection: Option A --- web_search gives current benchmarks and community consensus.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 results comparing PostgreSQL and MySQL for web applications.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PostgreSQL vs MySQL comparison 2026 web application pros cons", "max_results": 5}'),

    # 3243: file_write — create a requirements.txt
    _tc(3243, "Create a requirements.txt with FastAPI, SQLAlchemy, and Alembic",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- package names and recent versions are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with pinned minimum versions. (Risk: Low, Time: Instant)\n"
        "Option B: shell pip freeze. (Risk: Low, but user wants specific packages)\n"
        "Selection: Option A --- file_write with curated package list and versions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: requirements.txt created with FastAPI, uvicorn, SQLAlchemy, Alembic, and supporting packages.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "requirements.txt", "content": "fastapi>=0.109.0\\nuvicorn>=0.27.0\\nsqlalchemy>=2.0.25\\nalembic>=1.13.1\\npydantic>=2.6.0\\npython-dotenv>=1.0.0\\n"}'),

    # 3244: multi-step — read config, modify, write back
    _mt(3244, "Change the log level in config.json from INFO to DEBUG",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- config.json contents are runtime project data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read config.json, modify log level, file_write back. (Risk: Low, Time: Fast)\n"
        "Option B: shell sed replacement. (Risk: Medium, JSON formatting issues)\n"
        "Selection: Option A --- read-modify-write preserves JSON structure.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON config with logging.level set to INFO.\n\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"server": {"host": "0.0.0.0", "port": 8000}, "logging": {"level": "INFO", "file": "app.log"}, "database": {"url": "sqlite:///app.db"}}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- config read, INFO->DEBUG replacement is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with level changed to DEBUG. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute json.loads + modify + json.dumps. (Risk: Low, but file_write is simpler)\n"
        "Selection: Option A --- file_write with formatted JSON preserving all fields.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: config.json written with logging.level set to DEBUG.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "config.json", "content": "{\\n  \\"server\\": {\\n    \\"host\\": \\"0.0.0.0\\",\\n    \\"port\\": 8000\\n  },\\n  \\"logging\\": {\\n    \\"level\\": \\"DEBUG\\",\\n    \\"file\\": \\"app.log\\"\\n  },\\n  \\"database\\": {\\n    \\"url\\": \\"sqlite:///app.db\\"\\n  }\\n}"}<|im_end|>'),

    # 3245: audio_control — next track
    _tc(3245, "Skip to the next song",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- media control is a standard system operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: audio_control next_track. (Risk: Low, Time: Instant)\n"
        "Option B: screen_interact media next key. (Risk: Low, requires key simulation)\n"
        "Selection: Option A --- audio_control has a dedicated next_track action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Playback skips to the next track.\n\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "next_track"}'),

    # 3246: shell — count files by extension
    _tc(3246, "How many Python files are in my project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file count is runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-ChildItem count of .py files. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute os.walk. (Risk: Low, slower)\n"
        "Selection: Option A --- PowerShell file count is concise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns integer count of .py files in the project.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.py -File).Count"}'),

    # 3247: ANSWER — explain Docker Compose
    _tc(3247, "What is Docker Compose?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Docker Compose is a well-established DevOps tool\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search. (Risk: Low, unnecessary)\n"
        "Selection: Option A --- Docker Compose is stable, widely documented knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Docker Compose** is a tool for defining and running multi-container Docker applications. You write a `docker-compose.yml` file that describes all your services (web server, database, cache, etc.), their configurations, networks, and volumes. Then `docker compose up` starts everything together. It's essential for local development when your app depends on multiple services — instead of running five `docker run` commands, you run one `docker compose up`."),

    # 3248: screen_interact — double click
    _tc(3248, "Double-click on the file at position 400, 300",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- screen_interact double_click is a well-defined operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: screen_interact double_click at (400, 300). (Risk: Low, Time: Instant)\n"
        "Option B: Two sequential single clicks. (Risk: Medium, timing may be wrong)\n"
        "Selection: Option A --- screen_interact has native double_click action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Double-click performed at (400, 300), opening the file.\n\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "double_click", "x": 400, "y": 300}'),

    # 3249: shell — create a symbolic link
    _tc(3249, "Create a symlink from ~/Desktop/project to ~/code/project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- New-Item SymbolicLink syntax is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell New-Item SymbolicLink. (Risk: Low, may need admin, Time: Instant)\n"
        "Option B: shell mklink. (Risk: Low, cmd syntax, Time: Instant)\n"
        "Selection: Option A --- PowerShell New-Item is the modern approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "Symlink creation may require elevated privileges. User should be aware.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Symbolic link created from Desktop/project pointing to code/project.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType SymbolicLink -Path C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\project -Target C:\\\\Users\\\\treyd\\\\code\\\\project"}'),

    # 3250: code_execute — generate UUID
    _tc(3250, "Generate 5 random UUIDs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- uuid module is core Python stdlib\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with uuid.uuid4 loop. (Risk: Zero, Time: Instant)\n"
        "Option B: shell [guid]::NewGuid(). (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- Python uuid4 generates cryptographically random UUIDs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints 5 unique UUID v4 strings.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nfor i in range(5):\\n    print(uuid.uuid4())"}'),

    # 3251: web_fetch — read documentation
    _tc(3251, "Fetch the FastAPI documentation homepage",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- documentation content may have been updated\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch FastAPI docs URL. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for FastAPI docs. (Risk: Low, but URL is known)\n"
        "Selection: Option A --- URL is known, direct fetch is faster.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns FastAPI homepage content with features and quickstart guide.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://fastapi.tiangolo.com/"}'),

    # 3252: multi-step — check service status then restart
    _mt(3252, "Is my PostgreSQL service running? If not, start it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- service status is live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-Service postgresql, then Start-Service if stopped. (Risk: Low, Time: Fast)\n"
        "Option B: system_map services. (Risk: Low, returns all services, less targeted)\n"
        "Selection: Option A --- targeted service check then conditional start.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns PostgreSQL service status (Running or Stopped).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service postgresql* | Select-Object Name, Status"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name           Status\n----           ------\npostgresql-x64-16 Stopped<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- service is Stopped, Start-Service is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Start-Service postgresql-x64-16. (Risk: Low, Time: Seconds)\n"
        "Option B: system_control restart. (Risk: Low, but Start-Service is direct)\n"
        "Selection: Option A --- Start-Service with exact service name.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: PostgreSQL service starts successfully.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Service postgresql-x64-16"}<|im_end|>'),

    # 3253: clipboard — paste (read clipboard)
    _tc(3253, "What's on my clipboard right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- clipboard contents are live system state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard paste to read current contents. (Risk: Low, Time: Instant)\n"
        "Option B: shell Get-Clipboard. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- clipboard tool is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns whatever text is currently on the clipboard.\n\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}'),

    # 3254: shell — git branch management
    _tc(3254, "Create a new git branch called feature/user-dashboard",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- git checkout -b is standard branch creation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell git checkout -b feature/user-dashboard. (Risk: Low, Time: Instant)\n"
        "Option B: shell git branch then git checkout. (Risk: Low, two commands)\n"
        "Selection: Option A --- checkout -b creates and switches in one command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: New branch feature/user-dashboard created and checked out.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git checkout -b feature/user-dashboard"}'),

    # 3255: system_map — installed software
    _tc(3255, "What software is installed on my computer?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed software is runtime system data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_map installed_software. (Risk: Low, Time: Fast)\n"
        "Option B: shell winget list. (Risk: Low, Time: Seconds)\n"
        "Selection: Option A --- system_map is the dedicated system inventory tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of installed applications with names and versions.\n\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "installed_software"}'),

    # 3256: code_execute — CSV generation
    _tc(3256, "Create a sample CSV file with 5 fake employees",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- CSV generation is standard Python\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with csv module and sample data. (Risk: Low, Time: Instant)\n"
        "Option B: file_write raw CSV string. (Risk: Low, but csv module handles escaping)\n"
        "Selection: Option A --- csv.writer handles proper formatting and escaping.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Prints CSV with header row and 5 employee records.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nimport io\\n\\nemployees = [\\n    [\\"Alice Chen\\", \\"Engineering\\", \\"Senior Developer\\", 95000],\\n    [\\"Bob Martinez\\", \\"Marketing\\", \\"Content Lead\\", 72000],\\n    [\\"Carol Williams\\", \\"Engineering\\", \\"DevOps Engineer\\", 98000],\\n    [\\"David Park\\", \\"Sales\\", \\"Account Manager\\", 68000],\\n    [\\"Eva Johnson\\", \\"Engineering\\", \\"Junior Developer\\", 65000],\\n]\\n\\noutput = io.StringIO()\\nwriter = csv.writer(output)\\nwriter.writerow([\\"Name\\", \\"Department\\", \\"Title\\", \\"Salary\\"])\\nwriter.writerows(employees)\\nprint(output.getvalue())"}'),

    # 3257: window_control — close a window
    _tc(3257, "Close the Notepad window",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- window close is a standard window operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: window_control close Notepad. (Risk: Low, Time: Instant)\n"
        "Option B: system_control kill notepad. (Risk: Medium, may lose unsaved work)\n"
        "Selection: Option A --- window_control close sends graceful close signal.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad window closed. May prompt to save if unsaved.\n\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "close", "window_name": "Notepad"}'),

    # 3258: shell — environment variable set
    _tc(3258, "Set the environment variable NODE_ENV to production",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- SetEnvironmentVariable API is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell SetEnvironmentVariable for User scope. (Risk: Low, Time: Instant)\n"
        "Option B: shell $env:NODE_ENV. (Risk: Low, but only sets for current session)\n"
        "Selection: Option A --- SetEnvironmentVariable persists across sessions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: NODE_ENV set to production at User scope.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "[System.Environment]::SetEnvironmentVariable(\'NODE_ENV\', \'production\', \'User\')"}'),

    # 3259: multi-step — scan ports then check service
    _mt(3259, "Check if port 5432 is open and what's using it",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- port 5432 is commonly PostgreSQL but need live check\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: port_scanner to check 5432, then shell to identify process. (Risk: Low, Time: Fast)\n"
        "Option B: shell Get-NetTCPConnection directly. (Risk: Low, but port_scanner confirms first)\n"
        "Selection: Option A --- port_scanner confirms open/closed, then shell identifies process.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Port 5432 status returned (likely PostgreSQL if open).\n\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "5432"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Port 5432: OPEN (PostgreSQL)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- port is open, Get-NetTCPConnection will identify PID\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell Get-NetTCPConnection with process lookup. (Risk: Low, Time: Fast)\n"
        "Option B: ANSWER that it is PostgreSQL. (Risk: Low, but user wants process details)\n"
        "Selection: Option A --- shell gives exact process ID, name, and path.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns process ID, name, and executable path for port 5432.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 5432 | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName, Path"}<|im_end|>'),
]
