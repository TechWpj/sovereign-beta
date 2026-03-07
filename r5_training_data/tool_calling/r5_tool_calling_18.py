"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 18).

Nums 3340-3359 (20 examples).
Focus: container management, security scanning, document creation, system diagnostics.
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

    # 3340: container_control — start a Redis container
    _tc(3340, "Start a Redis container",
        "THOUGHT: G:start Redis | OK | T:container_control\n"
        "ACTION: container_control\n"
        'ACTION_INPUT: {"action": "run", "image": "redis:latest", "name": "my-redis", "ports": {"6379": "6379"}}'),

    # 3341: shell — check system uptime
    _tc(3341, "How long has my computer been on?",
        "THOUGHT: G:system uptime | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime | Select-Object Days, Hours, Minutes"}'),

    # 3342: ids_scan — scan for suspicious activity
    _tc(3342, "Run a security scan on my system",
        "THOUGHT: G:security scan | OK | T:ids_scan\n"
        "ACTION: ids_scan\n"
        'ACTION_INPUT: {"action": "full_scan"}'),

    # 3343: document_create — generate a project report
    _tc(3343, "Create a PDF report summarizing my project status",
        "THOUGHT: G:create project status PDF | OK | T:document_create\n"
        "ACTION: document_create\n"
        'ACTION_INPUT: {"format": "pdf", "title": "Project Status Report", "content": "# Project Status Report\\n\\n## Overview\\nCurrent sprint progress and key metrics.\\n\\n## Completed\\n- Feature A implementation\\n- Unit test coverage to 85%\\n\\n## In Progress\\n- Feature B development\\n- Performance optimization\\n\\n## Blockers\\n- None currently\\n\\n## Next Steps\\n- Deploy to staging\\n- Begin QA testing"}'),

    # 3344: port_scanner — scan localhost for open ports
    _tc(3344, "What ports are open on my machine?",
        "THOUGHT: G:scan local ports | OK | T:port_scanner\n"
        "ACTION: port_scanner\n"
        'ACTION_INPUT: {"target": "127.0.0.1", "ports": "1-1024"}'),

    # 3345: multi-step — check and fix file permissions
    _mt(3345, "Check if my SSH key permissions are correct",
        "<|im_start|>assistant\n"
        "THOUGHT: G:verify SSH key permissions | N:current permissions | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\.ssh -File | ForEach-Object { $acl = Get-Acl $_.FullName; [PSCustomObject]@{File=$_.Name; Owner=$acl.Owner; AccessRules=$acl.Access.Count} }"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File            Owner              AccessRules\n----            -----              -----------\nid_ed25519      DESKTOP-ABC\\treyd  3\nid_ed25519.pub  DESKTOP-ABC\\treyd  3\nknown_hosts     DESKTOP-ABC\\treyd  2\nconfig          DESKTOP-ABC\\treyd  2<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 access rules on private key is too many | H:should be owner-only | report findings\n"
        "ANSWER: Your SSH key `id_ed25519` has **3 access rules** — it should only have 1 (your user account). Extra permissions can cause SSH to reject the key with \"Permissions too open.\"\n\nTo fix, run:\n```powershell\nicacls C:\\Users\\treyd\\.ssh\\id_ed25519 /inheritance:r /grant:r treyd:F\n```\n\nThis removes inherited permissions and grants only your user full control. Want me to fix it?<|im_end|>"),

    # 3346: encrypted_traffic — analyze network encryption
    _tc(3346, "Check if my network traffic is encrypted",
        "THOUGHT: G:analyze network encryption | OK | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        'ACTION_INPUT: {"action": "analyze"}'),

    # 3347: network_monitor — check active connections
    _tc(3347, "Show me all active network connections",
        "THOUGHT: G:active network connections | OK | T:network_monitor\n"
        "ACTION: network_monitor\n"
        'ACTION_INPUT: {"action": "connections"}'),

    # 3348: shell — find large files
    _tc(3348, "Find files larger than 1GB on my C drive",
        "THOUGHT: G:find large files >1GB | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\ -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Sort-Object Length -Descending | Select-Object -First 20 @{N=\'SizeGB\';E={[math]::Round($_.Length/1GB,2)}}, FullName | Format-Table -AutoSize"}'),

    # 3349: code_execute — generate a random password
    _tc(3349, "Generate a secure random password",
        "THOUGHT: G:generate secure password | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import secrets, string\\nchars = string.ascii_letters + string.digits + string.punctuation\\npassword = \\\"\\\".join(secrets.choice(chars) for _ in range(24))\\nprint(f\\\"Generated password: {password}\\\")\\nprint(f\\\"Length: {len(password)} characters\\\")\\nprint(f\\\"Contains: uppercase, lowercase, digits, symbols\\\")"}'),

    # 3350: software_control — install a package
    _tc(3350, "Install ffmpeg on my system",
        "THOUGHT: G:install ffmpeg | OK | T:software_control\n"
        "ACTION: software_control\n"
        'ACTION_INPUT: {"action": "install", "package": "ffmpeg"}'),

    # 3351: system_map — show system information
    _tc(3351, "Give me a full overview of my system specs",
        "THOUGHT: G:system specs overview | OK | T:system_map\n"
        "ACTION: system_map\n"
        'ACTION_INPUT: {"action": "full_report"}'),

    # 3352: multi-step — create and populate a database
    _mt(3352, "Create a SQLite database for tracking my reading list",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create reading list DB | N:schema + sample data | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import sqlite3\\nconn = sqlite3.connect(\'reading_list.db\')\\nc = conn.cursor()\\nc.execute(\'\'\'CREATE TABLE IF NOT EXISTS books (\\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\\n    title TEXT NOT NULL,\\n    author TEXT NOT NULL,\\n    status TEXT DEFAULT \\\"unread\\\",\\n    rating INTEGER,\\n    date_added TEXT DEFAULT CURRENT_TIMESTAMP\\n)\'\'\')\\nconn.commit()\\nprint(\'Database created with books table.\')\\nconn.close()"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Database created with books table.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:DB created | H:reading_list.db ready | report to user\n"
        "ANSWER: Created `reading_list.db` with a `books` table:\n\n| Column | Type | Description |\n|--------|------|-------------|\n| id | INTEGER | Auto-incrementing primary key |\n| title | TEXT | Book title |\n| author | TEXT | Author name |\n| status | TEXT | \"unread\", \"reading\", \"finished\" |\n| rating | INTEGER | 1-5 star rating |\n| date_added | TEXT | Timestamp |\n\nYou can ask me to add books, mark them as read, or query your list anytime.<|im_end|>"),

    # 3353: ANSWER — explain what a GGUF file is
    _tc(3353, "What is a GGUF model file?",
        "THOUGHT: G:explain GGUF format | conceptual, no tool needed\n"
        "ANSWER: **GGUF** (GPT-Generated Unified Format) is the file format used by `llama.cpp` and `ggml` for storing quantized language models. It replaced the older GGML format.\n\nKey features:\n- **Self-contained**: model weights, tokenizer, and metadata in a single file\n- **Quantization levels**: Q2_K through Q8_0 (smaller = faster but less accurate)\n- **Metadata**: stores model architecture, vocabulary, and training config\n- **Cross-platform**: works on CPU, CUDA, ROCm, Metal, and Vulkan backends\n\nCommon quantizations:\n- **Q4_K_M**: Good balance of speed and quality (~4 bits per weight)\n- **Q8_0**: Near-original quality (~8 bits per weight)\n- **F16**: Full half-precision (largest, highest quality)"),

    # 3354: shell — check Python virtual environments
    _tc(3354, "List all my Python virtual environments",
        "THOUGHT: G:list Python venvs | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd -Recurse -Directory -Filter \'pyvenv.cfg\' -ErrorAction SilentlyContinue | ForEach-Object { $_.Parent.FullName } | Select-Object -First 10"}'),

    # 3355: external_ai — use Claude for a complex task
    _tc(3355, "Use Claude to review this code for security vulnerabilities",
        "THOUGHT: G:security code review | needs advanced analysis | T:external_ai\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review the following code for security vulnerabilities, focusing on injection attacks, authentication bypasses, and data exposure risks. Provide specific line-by-line recommendations."}'),

    # 3356: audio_control — check current audio output
    _tc(3356, "What audio device am I using right now?",
        "THOUGHT: G:current audio output device | OK | T:audio_control\n"
        "ACTION: audio_control\n"
        'ACTION_INPUT: {"action": "get_device"}'),

    # 3357: clock — set a timer
    _tc(3357, "Set a 25-minute Pomodoro timer",
        "THOUGHT: G:set 25-min timer | OK | T:clock\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {"action": "timer", "minutes": 25, "label": "Pomodoro"}'),

    # 3358: multi-step — check git status and create commit
    _mt(3358, "Commit all my current changes with a good message",
        "<|im_start|>assistant\n"
        "THOUGHT: G:git commit | N:see what changed first | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git status --short && echo \'---\' && git diff --stat"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: M  sovereign_titan/agents/react.py\nM  sovereign_titan/tools/shell_tool.py\nA  tests/test_shell_tool.py\n---\n sovereign_titan/agents/react.py     | 15 ++++++---------\n sovereign_titan/tools/shell_tool.py |  8 ++++++++\n tests/test_shell_tool.py            | 45 ++++++++++++++++++++++++++++++++++++\n 3 files changed, 59 insertions(+), 9 deletions(+)<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:3 files changed — react refactor, shell tool enhancement, new tests | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git add -A && git commit -m \\"feat: enhance shell tool with output streaming and add test coverage\\"" }<|im_end|>'),

    # 3359: memory_search — recall previous conversation
    _tc(3359, "What did we discuss about the training pipeline yesterday?",
        "THOUGHT: G:recall training pipeline discussion | OK | T:memory_search\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "training pipeline discussion", "time_filter": "yesterday"}'),
]
