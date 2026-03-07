"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 24).

Nums 3460-3479 (20 examples).
Focus: DevOps, monitoring, text processing, package management, system queries.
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

    # 3460: shell — check git commit history
    _tc(3460, "Show me the last 10 commits in the sovereign repo",
        "THOUGHT: G:recent commit history | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline --decorate -10"}'),

    # 3461: code_execute — word frequency analysis
    _tc(3461, "Count the most common words in my essay.txt file",
        "THOUGHT: G:word frequency analysis | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from collections import Counter\\nimport re\\n\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/essay.txt\') as f:\\n    text = f.read().lower()\\nwords = re.findall(r\'\\\\b[a-z]{3,}\\\\b\', text)\\ncounts = Counter(words).most_common(15)\\nprint(f\'Total words: {len(words)}\\\\n\')\\nfor word, count in counts:\\n    bar = \'█\' * (count // 2)\\n    print(f\'{word:15} {count:4}  {bar}\')"}'),

    # 3462: web_fetch — check API response time
    _tc(3462, "How fast is the GitHub API responding?",
        "THOUGHT: G:test GitHub API latency | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Measure-Command { Invoke-WebRequest -Uri \'https://api.github.com/zen\' -UseBasicParsing } | Select-Object @{N=\'Latency_ms\';E={[math]::Round($_.TotalMilliseconds)}}"}'),

    # 3463: file_write — create a Python virtual environment setup script
    _tc(3463, "Create a setup script for my project's virtual environment",
        "THOUGHT: G:create venv setup script | OK | T:file_write\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\setup_env.ps1", "content": "# Setup script for Sovereign Titan development environment\\n$ErrorActionPreference = \'Stop\'\\n\\nWrite-Host \'Creating virtual environment...\' -ForegroundColor Cyan\\npython -m venv .venv\\n\\nWrite-Host \'Activating...\' -ForegroundColor Cyan\\n& .\\\\.venv\\\\Scripts\\\\Activate.ps1\\n\\nWrite-Host \'Installing dependencies...\' -ForegroundColor Cyan\\npip install -r requirements.txt\\n\\nWrite-Host \'Installing dev dependencies...\' -ForegroundColor Cyan\\npip install pytest pytest-asyncio pytest-cov black flake8\\n\\nWrite-Host \'\\nSetup complete! Activate with: .\\\\.venv\\\\Scripts\\\\activate\' -ForegroundColor Green\\n"}'),

    # 3464: shell — find processes listening on specific ports
    _tc(3464, "What's running on ports 3000 through 9000?",
        "THOUGHT: G:processes on port range 3000-9000 | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -ge 3000 -and $_.LocalPort -le 9000 } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}, @{N=\'PID\';E={$_.OwningProcess}} | Sort-Object LocalPort | Format-Table -AutoSize"}'),

    # 3465: calculator — percentage change
    _tc(3465, "What's the percentage change from 1,250 to 1,450?",
        "THOUGHT: G:percentage change | ((new-old)/old)*100 | T:calculator\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "((1450 - 1250) / 1250) * 100"}'),

    # 3466: system_control — launch Notepad++
    _tc(3466, "Open Notepad++",
        "THOUGHT: G:launch Notepad++ | OK | T:system_control\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad++"}'),

    # 3467: code_execute — validate email addresses
    _tc(3467, "Which of these emails are valid? test@, user@example.com, bad@.com, admin@test.co.uk",
        "THOUGHT: G:validate email addresses | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\npattern = r\'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}$\'\\nemails = [\'test@\', \'user@example.com\', \'bad@.com\', \'admin@test.co.uk\']\\nfor email in emails:\\n    valid = bool(re.match(pattern, email))\\n    status = \'✓ Valid\' if valid else \'✗ Invalid\'\\n    print(f\'{email:25} {status}\')"}'),

    # 3468: shell — disk usage by directory
    _tc(3468, "Which folders on my Desktop are taking up the most space?",
        "THOUGHT: G:disk usage by folder | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Folder=$_.Name; SizeMB=[math]::Round($size/1MB,1)} } | Sort-Object SizeMB -Descending | Select-Object -First 10 | Format-Table -AutoSize"}'),

    # 3469: multi-step — set up a new project
    _mt(3469, "Initialize a new Python project called 'data-pipeline'",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create new Python project | N:directory, venv, git, requirements | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop && mkdir data-pipeline && cd data-pipeline && python -m venv .venv && git init && echo \'# Data Pipeline\' > README.md"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Initialized empty Git repository in C:/Users/treyd/OneDrive/Desktop/data-pipeline/.git/<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:created dir, venv, git repo | N:create project structure | T:file_write S:2/2\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\data-pipeline\\\\.gitignore", "content": "__pycache__/\\n*.py[cod]\\n.venv/\\n.env\\ndist/\\n*.egg-info/\\n.pytest_cache/\\n.coverage\\n"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: File written successfully.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:project scaffolded | all set\n"
        "ANSWER: Created **data-pipeline** project at `C:\\Users\\treyd\\OneDrive\\Desktop\\data-pipeline` with:\n\n- Git repository initialized\n- Python virtual environment (`.venv`)\n- README.md\n- .gitignore (Python defaults)\n\nTo get started:\n```powershell\ncd data-pipeline\n.\\.venv\\Scripts\\activate\npip install -r requirements.txt\n```\n\nWant me to create a `src/` directory structure or add a `pyproject.toml`?<|im_end|>"),

    # 3470: shell — check Windows license status
    _tc(3470, "Is my Windows license activated?",
        "THOUGHT: G:check Windows activation | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance SoftwareLicensingProduct | Where-Object { $_.PartialProductKey -and $_.Name -like \'Windows*\' } | Select-Object Name, @{N=\'Status\';E={switch($_.LicenseStatus){0{\'Unlicensed\'};1{\'Licensed\'};2{\'OOBGrace\'};3{\'OOTGrace\'};4{\'NonGenuine\'};5{\'Notification\'}}}} | Format-Table -AutoSize"}'),

    # 3471: code_execute — generate mock data
    _tc(3471, "Generate 10 rows of fake customer data for testing",
        "THOUGHT: G:generate mock customer data | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import random, string, json\\nfirst_names = [\'Alice\',\'Bob\',\'Charlie\',\'Diana\',\'Eve\',\'Frank\',\'Grace\',\'Henry\',\'Iris\',\'Jack\']\\nlast_names = [\'Smith\',\'Johnson\',\'Williams\',\'Brown\',\'Jones\',\'Garcia\',\'Miller\',\'Davis\',\'Wilson\',\'Moore\']\\ndomains = [\'gmail.com\',\'yahoo.com\',\'outlook.com\',\'company.com\']\\n\\ncustomers = []\\nfor i in range(10):\\n    first = random.choice(first_names)\\n    last = random.choice(last_names)\\n    customers.append({\\n        \'id\': i + 1,\\n        \'name\': f\'{first} {last}\',\\n        \'email\': f\'{first.lower()}.{last.lower()}@{random.choice(domains)}\',\\n        \'age\': random.randint(22, 65),\\n        \'balance\': round(random.uniform(100, 50000), 2)\\n    })\\nprint(json.dumps(customers, indent=2))"}'),

    # 3472: ANSWER — explain SOLID principles
    _tc(3472, "What are the SOLID principles in software design?",
        "THOUGHT: G:SOLID principles explanation | conceptual, no tool needed\n"
        "ANSWER: **SOLID** is a set of five design principles for writing maintainable object-oriented code:\n\n"
        "**S — Single Responsibility**: A class should have only one reason to change.\n"
        "- Bad: `UserManager` handles auth, email, and database queries\n"
        "- Good: `Authenticator`, `EmailSender`, `UserRepository` — each does one thing\n\n"
        "**O — Open/Closed**: Open for extension, closed for modification.\n"
        "- Don't modify existing code to add features — extend it\n"
        "- Use interfaces/abstract classes, strategy pattern, plugins\n\n"
        "**L — Liskov Substitution**: Subclasses must be substitutable for their parent class.\n"
        "- If `Square` extends `Rectangle`, setting width shouldn't break height expectations\n"
        "- Subtypes must honor the contract of their supertype\n\n"
        "**I — Interface Segregation**: Don't force classes to implement interfaces they don't use.\n"
        "- Bad: `IWorker` with `work()`, `eat()`, `sleep()` — a robot worker can't eat\n"
        "- Good: `IWorkable`, `IFeedable`, `ISleepable` — compose what you need\n\n"
        "**D — Dependency Inversion**: Depend on abstractions, not concretions.\n"
        "- Bad: `OrderService` directly creates `MySQLDatabase`\n"
        "- Good: `OrderService` depends on `DatabaseInterface`, injected at runtime\n\n"
        "**Practical tip**: Don't apply all five dogmatically. Start with Single Responsibility and Dependency Inversion — they provide the most benefit. Apply others when complexity demands it."),

    # 3473: shell — manage Windows services
    _tc(3473, "Restart the Docker Desktop service",
        "THOUGHT: G:restart Docker service | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service com.docker.service -ErrorAction SilentlyContinue; if (-not $?) { Get-Service *docker* | Select-Object Name, Status, StartType | Format-Table -AutoSize }"}'),

    # 3474: code_execute — convert timestamps
    _tc(3474, "Convert these Unix timestamps to human-readable dates: 1741271445, 1709735445, 1678199445",
        "THOUGHT: G:Unix timestamp conversion | OK | T:code_execute\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime, timezone\\n\\ntimestamps = [1741271445, 1709735445, 1678199445]\\nfor ts in timestamps:\\n    dt = datetime.fromtimestamp(ts, tz=timezone.utc)\\n    print(f\'{ts} → {dt.strftime(\\\"%Y-%m-%d %H:%M:%S UTC\\\")} ({dt.strftime(\\\"%B %d, %Y\\\")})\')"}'),

    # 3475: shell — check npm global packages
    _tc(3475, "What npm packages do I have installed globally?",
        "THOUGHT: G:list global npm packages | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm list -g --depth=0 2>$null"}'),

    # 3476: multi-step — database backup and verify
    _mt(3476, "Back up the SQLite database",
        "<|im_start|>assistant\n"
        "THOUGHT: G:backup SQLite database | N:copy file with timestamp, verify integrity | T:shell S:1/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && $timestamp = Get-Date -Format \'yyyyMMdd_HHmmss\'; Copy-Item tasks.db \\"backups/tasks_$timestamp.db\\"; echo \\"Backed up to backups/tasks_$timestamp.db\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Backed up to backups/tasks_20260306_143045.db<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:backup created | N:verify integrity | T:shell S:2/2\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && python -c \\"import sqlite3; conn = sqlite3.connect(\'backups/tasks_20260306_143045.db\'); print(conn.execute(\'PRAGMA integrity_check\').fetchone()[0]); count = conn.execute(\'SELECT COUNT(*) FROM tasks\').fetchone()[0]; print(f\'Rows: {count}\'); conn.close()\\""}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: ok\nRows: 847<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: G:integrity check passed, 847 rows verified | success\n"
        "ANSWER: Database backed up and verified:\n\n| Detail | Value |\n|---|---|\n| Backup file | `backups/tasks_20260306_143045.db` |\n| Integrity check | Passed |\n| Rows | 847 |\n\nThe backup is a valid SQLite database with all records intact.<|im_end|>"),

    # 3477: dns_intel — SPF record lookup
    _tc(3477, "Check the SPF record for example.com",
        "THOUGHT: G:SPF record for email authentication | OK | T:dns_intel\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "example.com", "record_type": "TXT"}'),

    # 3478: shell — check Python version and packages
    _tc(3478, "What Python version and key packages do I have?",
        "THOUGHT: G:Python environment summary | OK | T:shell\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version; echo \'=== Key Packages ==\'; python -m pip list 2>$null | Select-String \'numpy|pandas|torch|tensorflow|flask|django|fastapi|requests|pillow|scikit|pytest|llama\'"}'),

    # 3479: ANSWER — explain microservices vs monolith
    _tc(3479, "Should I build my app as a monolith or microservices?",
        "THOUGHT: G:monolith vs microservices decision | conceptual, no tool needed\n"
        "ANSWER: **Start with a monolith**, extract microservices when (and if) needed.\n\n"
        "**Monolith advantages:**\n"
        "- Simple deployment (one artifact)\n"
        "- Easy to debug (single process, shared memory)\n"
        "- No network latency between components\n"
        "- Straightforward transactions (one database)\n"
        "- Perfect for small teams (2-10 developers)\n\n"
        "**Microservices advantages:**\n"
        "- Independent deployment and scaling per service\n"
        "- Team autonomy (each team owns a service)\n"
        "- Technology diversity (Python for ML, Go for API, Node for real-time)\n"
        "- Fault isolation (one service fails, others continue)\n\n"
        "**Microservices costs (often underestimated):**\n"
        "- Network complexity (service discovery, load balancing, retries)\n"
        "- Distributed debugging (need tracing, log aggregation)\n"
        "- Data consistency (no easy transactions across services)\n"
        "- Operational overhead (Kubernetes, CI/CD per service, monitoring)\n"
        "- Team coordination for API changes\n\n"
        "**Decision framework:**\n"
        "- **Startup / MVP**: Monolith (move fast, validate idea)\n"
        "- **Growing product (<20 devs)**: Well-structured monolith with clear module boundaries\n"
        "- **Scaling org (>20 devs)**: Extract microservices at natural boundaries where teams need independence\n"
        "- **High-scale production**: Microservices for components that need independent scaling\n\n"
        "**The modular monolith** is often the sweet spot — internal module boundaries without the operational complexity of distributed systems. Extract into a service only when you have a concrete scaling or organizational reason."),
]
