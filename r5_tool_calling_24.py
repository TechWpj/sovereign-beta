"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 24).

Nums 3460-3479 (20 examples).
Focus: DevOps, monitoring, text processing, package management, system queries.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3460: shell --- check git commit history
    _tc(3460, "Show me the last 10 commits in the sovereign repo",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- git commit history is runtime repository data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with git log --oneline -10. (Risk: Low, Time: Fast)\n"
        "Option B: shell with git log --format. (Risk: Low, Time: Fast but more verbose)\n"
        "Selection: Option A --- oneline format is concise and standard.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 10 commit hashes with short messages and branch decorations.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && git log --oneline --decorate -10"}'),

    # 3461: code_execute --- word frequency analysis
    _tc(3461, "Count the most common words in my essay.txt file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Counter and regex are stable stdlib, but file contents unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Counter and regex word extraction. (Risk: Low, Time: Fast)\n"
        "Option B: shell with PowerShell string split and group. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- Python Counter gives clean frequency analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total word count and top 15 most common words with bar chart.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from collections import Counter\\nimport re\\n\\nwith open(\'C:/Users/treyd/OneDrive/Desktop/essay.txt\') as f:\\n    text = f.read().lower()\\nwords = re.findall(r\'\\\\b[a-z]{3,}\\\\b\', text)\\ncounts = Counter(words).most_common(15)\\nprint(f\'Total words: {len(words)}\\\\n\')\\nfor word, count in counts:\\n    bar = \'█\' * (count // 2)\\n    print(f\'{word:15} {count:4}  {bar}\')"}'),

    # 3462: web_fetch --- check API response time
    _tc(3462, "How fast is the GitHub API responding?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- API latency is real-time network data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Measure-Command and Invoke-WebRequest. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch with timing wrapper. (Risk: Low, Time: Fast but no built-in timing)\n"
        "Selection: Option A --- Measure-Command gives precise millisecond timing.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns response time in milliseconds for GitHub API zen endpoint.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Measure-Command { Invoke-WebRequest -Uri \'https://api.github.com/zen\' -UseBasicParsing } | Select-Object @{N=\'Latency_ms\';E={[math]::Round($_.TotalMilliseconds)}}"}'),

    # 3463: file_write --- create a Python virtual environment setup script
    _tc(3463, "Create a setup script for my project's virtual environment",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- PowerShell script format and venv setup are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with PowerShell venv setup script. (Risk: Low, Time: Fast)\n"
        "Option B: file_write with batch file. (Risk: Low, Time: Fast but less flexible)\n"
        "Selection: Option A --- PowerShell scripts are native to Windows and more capable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: setup_env.ps1 created with venv creation, activation, and pip install steps.\n\n"
        "ACTION: file_write\n"
        'ACTION_INPUT: {"path": "C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign\\\\setup_env.ps1", "content": "# Setup script for Sovereign Titan development environment\\n$ErrorActionPreference = \'Stop\'\\n\\nWrite-Host \'Creating virtual environment...\' -ForegroundColor Cyan\\npython -m venv .venv\\n\\nWrite-Host \'Activating...\' -ForegroundColor Cyan\\n& .\\\\.venv\\\\Scripts\\\\Activate.ps1\\n\\nWrite-Host \'Installing dependencies...\' -ForegroundColor Cyan\\npip install -r requirements.txt\\n\\nWrite-Host \'Installing dev dependencies...\' -ForegroundColor Cyan\\npip install pytest pytest-asyncio pytest-cov black flake8\\n\\nWrite-Host \'\\nSetup complete! Activate with: .\\\\.venv\\\\Scripts\\\\activate\' -ForegroundColor Green\\n"}'),

    # 3464: shell --- find processes listening on specific ports
    _tc(3464, "What's running on ports 3000 through 9000?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- listening ports are real-time network state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-NetTCPConnection Listen filtered by port range. (Risk: Low, Time: Fast)\n"
        "Option B: port_scanner with port range. (Risk: Low, Time: Slower scan)\n"
        "Selection: Option A --- Get-NetTCPConnection is instant for local listening ports.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns listening ports between 3000-9000 with owning process names.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -ge 3000 -and $_.LocalPort -le 9000 } | Select-Object LocalPort, @{N=\'Process\';E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}, @{N=\'PID\';E={$_.OwningProcess}} | Sort-Object LocalPort | Format-Table -AutoSize"}'),

    # 3465: calculator --- percentage change
    _tc(3465, "What's the percentage change from 1,250 to 1,450?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- percentage change formula ((new-old)/old)*100 is constant\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with percentage change expression. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with formatted output. (Risk: Low, Time: Overkill)\n"
        "Selection: Option A --- single expression handles this cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: 16% increase.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "((1450 - 1250) / 1250) * 100"}'),

    # 3466: system_control --- launch Notepad++
    _tc(3466, "Open Notepad++",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Notepad++ is a commonly installed editor\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: system_control launch Notepad++. (Risk: Low, Time: Instant)\n"
        "Option B: shell with Start-Process notepad++.exe. (Risk: Low, Time: Instant)\n"
        "Selection: Option A --- system_control is the canonical launcher.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Notepad++ launches successfully.\n\n"
        "ACTION: system_control\n"
        'ACTION_INPUT: {"action": "launch", "target": "Notepad++"}'),

    # 3467: code_execute --- validate email addresses
    _tc(3467, "Which of these emails are valid? test@, user@example.com, bad@.com, admin@test.co.uk",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- email regex pattern validation is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with regex email validation. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with email.utils.parseaddr. (Risk: Low, Time: Fast but less strict)\n"
        "Selection: Option A --- regex gives explicit pass/fail for each address.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: user@example.com and admin@test.co.uk valid; test@ and bad@.com invalid.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\npattern = r\'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}$\'\\nemails = [\'test@\', \'user@example.com\', \'bad@.com\', \'admin@test.co.uk\']\\nfor email in emails:\\n    valid = bool(re.match(pattern, email))\\n    status = \'Valid\' if valid else \'Invalid\'\\n    print(f\'{email:25} {status}\')"}'),

    # 3468: shell --- disk usage by directory
    _tc(3468, "Which folders on my Desktop are taking up the most space?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- disk usage is runtime filesystem data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-ChildItem directory size aggregation. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with os.walk. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- PowerShell pipeline handles directory enumeration natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 directories sorted by total size in MB.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-ChildItem C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop -Directory | ForEach-Object { $size = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum; [PSCustomObject]@{Folder=$_.Name; SizeMB=[math]::Round($size/1MB,1)} } | Sort-Object SizeMB -Descending | Select-Object -First 10 | Format-Table -AutoSize"}'),

    # 3469: multi-step --- set up a new project
    _tc(3469, "Initialize a new Python project called 'data-pipeline'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- project scaffolding steps are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to create directory, venv, and git init in one command. (Risk: Low, Time: Fast)\n"
        "Option B: Multiple file_write calls for each file. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- shell can scaffold the entire project in one command.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Directory created with .venv, git repo initialized, README written.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop && mkdir data-pipeline && cd data-pipeline && python -m venv .venv && git init && echo \'# Data Pipeline\' > README.md"}'),

    # 3470: shell --- check Windows license status
    _tc(3470, "Is my Windows license activated?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- license activation status is system-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with SoftwareLicensingProduct CIM query. (Risk: Low, Time: Fast)\n"
        "Option B: shell with slmgr /xpr. (Risk: Low, Time: Fast but opens dialog box)\n"
        "Selection: Option A --- CIM query returns structured text output without dialog.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Windows product name and license status (Licensed/Unlicensed).\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Get-CimInstance SoftwareLicensingProduct | Where-Object { $_.PartialProductKey -and $_.Name -like \'Windows*\' } | Select-Object Name, @{N=\'Status\';E={switch($_.LicenseStatus){0{\'Unlicensed\'};1{\'Licensed\'};2{\'OOBGrace\'};3{\'OOTGrace\'};4{\'NonGenuine\'};5{\'Notification\'}}}} | Format-Table -AutoSize"}'),

    # 3471: code_execute --- generate mock data
    _tc(3471, "Generate 10 rows of fake customer data for testing",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- random data generation with stdlib is deterministic code\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with random names, emails, and balances. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with Faker library. (Risk: Low, but adds dependency)\n"
        "Selection: Option A --- stdlib random is sufficient for test data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON array of 10 customer objects with id, name, email, age, balance.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import random, string, json\\nfirst_names = [\'Alice\',\'Bob\',\'Charlie\',\'Diana\',\'Eve\',\'Frank\',\'Grace\',\'Henry\',\'Iris\',\'Jack\']\\nlast_names = [\'Smith\',\'Johnson\',\'Williams\',\'Brown\',\'Jones\',\'Garcia\',\'Miller\',\'Davis\',\'Wilson\',\'Moore\']\\ndomains = [\'gmail.com\',\'yahoo.com\',\'outlook.com\',\'company.com\']\\n\\ncustomers = []\\nfor i in range(10):\\n    first = random.choice(first_names)\\n    last = random.choice(last_names)\\n    customers.append({\\n        \'id\': i + 1,\\n        \'name\': f\'{first} {last}\',\\n        \'email\': f\'{first.lower()}.{last.lower()}@{random.choice(domains)}\',\\n        \'age\': random.randint(22, 65),\\n        \'balance\': round(random.uniform(100, 50000), 2)\\n    })\\nprint(json.dumps(customers, indent=2))"}'),

    # 3472: ANSWER --- explain SOLID principles
    _tc(3472, "What are the SOLID principles in software design?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- SOLID principles are foundational, stable computer science\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for updated SOLID examples. (Risk: Low, unnecessary for fundamentals)\n"
        "Selection: Option A --- SOLID principles are stable, well-documented design patterns.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **SOLID** is a set of five design principles for writing maintainable object-oriented code:\n\n"
        "**S --- Single Responsibility**: A class should have only one reason to change.\n"
        "- Bad: `UserManager` handles auth, email, and database queries\n"
        "- Good: `Authenticator`, `EmailSender`, `UserRepository` --- each does one thing\n\n"
        "**O --- Open/Closed**: Open for extension, closed for modification.\n"
        "- Don't modify existing code to add features --- extend it\n"
        "- Use interfaces/abstract classes, strategy pattern, plugins\n\n"
        "**L --- Liskov Substitution**: Subclasses must be substitutable for their parent class.\n"
        "- If `Square` extends `Rectangle`, setting width shouldn't break height expectations\n"
        "- Subtypes must honor the contract of their supertype\n\n"
        "**I --- Interface Segregation**: Don't force classes to implement interfaces they don't use.\n"
        "- Bad: `IWorker` with `work()`, `eat()`, `sleep()` --- a robot worker can't eat\n"
        "- Good: `IWorkable`, `IFeedable`, `ISleepable` --- compose what you need\n\n"
        "**D --- Dependency Inversion**: Depend on abstractions, not concretions.\n"
        "- Bad: `OrderService` directly creates `MySQLDatabase`\n"
        "- Good: `OrderService` depends on `DatabaseInterface`, injected at runtime\n\n"
        "**Practical tip**: Don't apply all five dogmatically. Start with Single Responsibility and Dependency Inversion --- they provide the most benefit. Apply others when complexity demands it."),

    # 3473: shell --- manage Windows services
    _tc(3473, "Restart the Docker Desktop service",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- Docker service name is known, but current state is unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Restart-Service for Docker. (Risk: Low, Time: Moderate)\n"
        "Option B: system_control with service restart. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- Restart-Service with error handling and status fallback.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Docker service restarts or shows current status if service name differs.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "Restart-Service com.docker.service -ErrorAction SilentlyContinue; if (-not $?) { Get-Service *docker* | Select-Object Name, Status, StartType | Format-Table -AutoSize }"}'),

    # 3474: code_execute --- convert timestamps
    _tc(3474, "Convert these Unix timestamps to human-readable dates: 1741271445, 1709735445, 1678199445",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- Unix timestamp conversion is deterministic math\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with datetime.fromtimestamp. (Risk: Low, Time: Fast)\n"
        "Option B: calculator with manual epoch math. (Risk: High, extremely tedious)\n"
        "Selection: Option A --- Python datetime handles epoch conversion natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns three UTC dates corresponding to the timestamps.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime, timezone\\n\\ntimestamps = [1741271445, 1709735445, 1678199445]\\nfor ts in timestamps:\\n    dt = datetime.fromtimestamp(ts, tz=timezone.utc)\\n    print(f\'{ts} → {dt.strftime(\\\"%Y-%m-%d %H:%M:%S UTC\\\")} ({dt.strftime(\\\"%B %d, %Y\\\")})\')"}'),

    # 3475: shell --- check npm global packages
    _tc(3475, "What npm packages do I have installed globally?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed packages are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with npm list -g --depth=0. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-ChildItem on npm global folder. (Risk: Low, Time: More complex)\n"
        "Selection: Option A --- npm list is the standard way to view global packages.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of globally installed npm packages with versions.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "npm list -g --depth=0 2>$null"}'),

    # 3476: multi-step --- database backup and verify
    _tc(3476, "Back up the SQLite database",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- database file location is known, but current state is unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to copy with timestamp, then verify integrity. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with sqlite3 backup API. (Risk: Low, Time: Moderate)\n"
        "Selection: Option A --- file copy with integrity check is the standard backup approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Backup file created in backups/ with timestamp suffix.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "cd C:\\\\Users\\\\treyd\\\\OneDrive\\\\Desktop\\\\sovereign && $timestamp = Get-Date -Format \'yyyyMMdd_HHmmss\'; Copy-Item tasks.db \\"backups/tasks_$timestamp.db\\"; echo \\"Backed up to backups/tasks_$timestamp.db\\""}'),

    # 3477: dns_intel --- SPF record lookup
    _tc(3477, "Check the SPF record for example.com",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- DNS TXT records are live data that can change\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: dns_intel with TXT record type for SPF. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Resolve-DnsName -Type TXT. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- dns_intel is the purpose-built DNS intelligence tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns TXT records including SPF policy string (v=spf1 ...).\n\n"
        "ACTION: dns_intel\n"
        'ACTION_INPUT: {"domain": "example.com", "record_type": "TXT"}'),

    # 3478: shell --- check Python version and packages
    _tc(3478, "What Python version and key packages do I have?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed Python version and packages are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with python --version and pip list filtered. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with sys.version and importlib. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- combined shell command gives version and key packages at once.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Python version and filtered list of key ML/web/test packages.\n\n"
        "ACTION: shell\n"
        'ACTION_INPUT: {"command": "python --version; echo \'=== Key Packages ==\'; python -m pip list 2>$null | Select-String \'numpy|pandas|torch|tensorflow|flask|django|fastapi|requests|pillow|scikit|pytest|llama\'"}'),

    # 3479: ANSWER --- explain microservices vs monolith
    _tc(3479, "Should I build my app as a monolith or microservices?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- software architecture patterns are well-established\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Direct answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for current architecture trends. (Risk: Low, unnecessary for fundamentals)\n"
        "Selection: Option A --- monolith vs microservices trade-offs are stable, foundational knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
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
        "**The modular monolith** is often the sweet spot --- internal module boundaries without the operational complexity of distributed systems. Extract into a service only when you have a concrete scaling or organizational reason."),
]
