"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 13).

Nums 3240-3259 (20 examples).
Focus: natural phrasing, everyday user requests, multi-tool workflows.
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

    # 3240: system_control — open Discord
    _tc(3240, "Open Discord",
        "THOUGHT: G:launch Discord | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "discord"}'),

    # 3241: shell — check GPU utilization
    _tc(3241, "What's my GPU utilization right now?",
        "THOUGHT: G:GPU utilization | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "rocm-smi --showuse --showmemuse"}'),

    # 3242: web_search — tech comparison
    _tc(3242, "Compare PostgreSQL vs MySQL for a new web app",
        "THOUGHT: G:PostgreSQL vs MySQL comparison | OK | T:web_search\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "PostgreSQL vs MySQL comparison 2026 web application pros cons", "max_results": 5}'),

    # 3243: file_write — create a requirements.txt
    _tc(3243, "Create a requirements.txt with FastAPI, SQLAlchemy, and Alembic",
        "THOUGHT: G:write requirements.txt | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "requirements.txt", "content": "fastapi>=0.109.0\\nuvicorn>=0.27.0\\nsqlalchemy>=2.0.25\\nalembic>=1.13.1\\npydantic>=2.6.0\\npython-dotenv>=1.0.0\\n"}'),

    # 3244: multi-step — read config, modify, write back
    _mt(3244, "Change the log level in config.json from INFO to DEBUG",
        "<|im_start|>assistant\n"
        "THOUGHT: G:change log level to DEBUG | N:current config | T:file_read S:1/2\n"
        "ACTION: file_read\n"
        'ACTION_INPUT: {"path": "config.json"}<|im_end|>\n'
        "<|im_start|>user\n"
        'OBSERVATION: {"server": {"host": "0.0.0.0", "port": 8000}, "logging": {"level": "INFO", "file": "app.log"}, "database": {"url": "sqlite:///app.db"}}<|im_end|>\n'
        "<|im_start|>assistant\n"
        "THOUGHT: G:write updated config | H:change INFO→DEBUG | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "config.json", "content": "{\\n  \\"server\\": {\\n    \\"host\\": \\"0.0.0.0\\",\\n    \\"port\\": 8000\\n  },\\n  \\"logging\\": {\\n    \\"level\\": \\"DEBUG\\",\\n    \\"file\\": \\"app.log\\"\\n  },\\n  \\"database\\": {\\n    \\"url\\": \\"sqlite:///app.db\\"\\n  }\\n}"}<|im_end|>'),

    # 3245: audio_control — next track
    _tc(3245, "Skip to the next song",
        "THOUGHT: G:next track | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "next_track"}'),

    # 3246: shell — count files by extension
    _tc(3246, "How many Python files are in my project?",
        "THOUGHT: G:count .py files in project | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign -Recurse -Filter *.py -File).Count"}'),

    # 3247: ANSWER — explain Docker Compose
    _tc(3247, "What is Docker Compose?",
        "THOUGHT: G:explain Docker Compose | conceptual, no tool needed\n"
        "ANSWER: **Docker Compose** is a tool for defining and running multi-container Docker applications. You write a `docker-compose.yml` file that describes all your services (web server, database, cache, etc.), their configurations, networks, and volumes. Then `docker compose up` starts everything together. It's essential for local development when your app depends on multiple services — instead of running five `docker run` commands, you run one `docker compose up`."),

    # 3248: screen_interact — double click
    _tc(3248, "Double-click on the file at position 400, 300",
        "THOUGHT: G:double-click at (400,300) | OK | T:screen_interact\n"
        "ACTION: screen_interact\n"
        'ACTION_INPUT: {"action": "double_click", "x": 400, "y": 300}'),

    # 3249: shell — create a symbolic link
    _tc(3249, "Create a symlink from ~/Desktop/project to ~/code/project",
        "THOUGHT: G:create symlink | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "New-Item -ItemType SymbolicLink -Path C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\project -Target C:\\\\Users\\\\treyd\\\\code\\\\project"}'),

    # 3250: code_execute — generate UUID
    _tc(3250, "Generate 5 random UUIDs",
        "THOUGHT: G:generate 5 UUIDs | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nfor i in range(5):\\n    print(uuid.uuid4())"}'),

    # 3251: web_fetch — read documentation
    _tc(3251, "Fetch the FastAPI documentation homepage",
        "THOUGHT: G:fetch FastAPI docs | OK | T:web_fetch\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://fastapi.tiangolo.com/"}'),

    # 3252: multi-step — check service status then restart
    _mt(3252, "Is my PostgreSQL service running? If not, start it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check PostgreSQL service | N:current status | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-Service postgresql* | Select-Object Name, Status"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Name           Status\n----           ------\npostgresql-x64-16 Stopped<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:start PostgreSQL | H:service is Stopped | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Start-Service postgresql-x64-16"}<|im_end|>'),

    # 3253: clipboard — paste (read clipboard)
    _tc(3253, "What's on my clipboard right now?",
        "THOUGHT: G:read clipboard | OK | T:clipboard\n"
        "ACTION: clipboard\n"
        'ACTION_INPUT: {"action": "paste"}'),

    # 3254: shell — git branch management
    _tc(3254, "Create a new git branch called feature/user-dashboard",
        "THOUGHT: G:create git branch | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "git checkout -b feature/user-dashboard"}'),

    # 3255: system_map — installed software
    _tc(3255, "What software is installed on my computer?",
        "THOUGHT: G:list installed software | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"query_type": "installed_software"}'),

    # 3256: code_execute — CSV generation
    _tc(3256, "Create a sample CSV file with 5 fake employees",
        "THOUGHT: G:generate fake employee CSV | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import csv\\nimport io\\n\\nemployees = [\\n    [\\"Alice Chen\\", \\"Engineering\\", \\"Senior Developer\\", 95000],\\n    [\\"Bob Martinez\\", \\"Marketing\\", \\"Content Lead\\", 72000],\\n    [\\"Carol Williams\\", \\"Engineering\\", \\"DevOps Engineer\\", 98000],\\n    [\\"David Park\\", \\"Sales\\", \\"Account Manager\\", 68000],\\n    [\\"Eva Johnson\\", \\"Engineering\\", \\"Junior Developer\\", 65000],\\n]\\n\\noutput = io.StringIO()\\nwriter = csv.writer(output)\\nwriter.writerow([\\"Name\\", \\"Department\\", \\"Title\\", \\"Salary\\"])\\nwriter.writerows(employees)\\nprint(output.getvalue())"}'),

    # 3257: window_control — close a window
    _tc(3257, "Close the Notepad window",
        "THOUGHT: G:close Notepad | OK | T:window_control\n"
        "ACTION: window_control\n"
        'ACTION_INPUT: {"action": "close", "window_name": "Notepad"}'),

    # 3258: shell — environment variable set
    _tc(3258, "Set the environment variable NODE_ENV to production",
        "THOUGHT: G:set NODE_ENV=production | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "[System.Environment]::SetEnvironmentVariable(\'NODE_ENV\', \'production\', \'User\')"}'),

    # 3259: multi-step — scan ports then check service
    _mt(3259, "Check if port 5432 is open and what's using it",
        "<|im_start|>assistant\n"
        "THOUGHT: G:check port 5432 | N:port status | T:port_scanner S:1/2\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "5432"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Port 5432: OPEN (PostgreSQL)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:identify process on 5432 | H:port is open | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -LocalPort 5432 | ForEach-Object { Get-Process -Id $_.OwningProcess } | Select-Object Id, ProcessName, Path"}<|im_end|>'),
]
