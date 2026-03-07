"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 30).

Nums 3580-3599 (20 examples).
Focus: file operations (read, write, delete), clipboard, document creation.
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

    # 3580: read a config file
    _tc(3580, "Show me the contents of my .gitconfig",
        "THOUGHT: G:read .gitconfig | H:file path | N:file contents | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"~/.gitconfig\"}\n"
        "OBSERVATION: [user]\n    name = Trey D\n    email = trey@example.com\n[core]\n    autocrlf = true\n    editor = code --wait\n[init]\n    defaultBranch = main\n[pull]\n    rebase = true\n[alias]\n    co = checkout\n    br = branch\n    st = status\n    lg = log --oneline --graph --decorate\n"
        "ANSWER: Your `.gitconfig`:\n\n```ini\n[user]\n    name = Trey D\n    email = trey@example.com\n[core]\n    autocrlf = true\n    editor = code --wait\n[init]\n    defaultBranch = main\n[pull]\n    rebase = true\n[alias]\n    co = checkout\n    br = branch\n    st = status\n    lg = log --oneline --graph --decorate\n```\n\nYou have some useful aliases set up (`co`, `br`, `st`, `lg`)."),

    # 3581: write a new file
    _tc(3581, "Create a .env file with database settings",
        "THOUGHT: G:create .env file | H:none | N:write environment config | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".env\", \"content\": \"# Database Configuration\\nDB_HOST=localhost\\nDB_PORT=5432\\nDB_NAME=myapp\\nDB_USER=postgres\\nDB_PASSWORD=changeme\\n\\n# Redis Configuration\\nREDIS_HOST=localhost\\nREDIS_PORT=6379\\n\\n# App Settings\\nDEBUG=true\\nPORT=8000\\nSECRET_KEY=your-secret-key-here\\n\"}\n"
        "OBSERVATION: File written: .env (248 bytes)\n"
        "ANSWER: Created `.env` with database, Redis, and app settings. Make sure to:\n1. Add `.env` to your `.gitignore`\n2. Replace `changeme` and `your-secret-key-here` with real values"),

    # 3582: read a JSON file and extract data
    _tc(3582, "What's in my package.json?",
        "THOUGHT: G:read package.json | H:file | N:contents | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"package.json\"}\n"
        "OBSERVATION: {\n  \"name\": \"my-webapp\",\n  \"version\": \"2.1.0\",\n  \"scripts\": {\n    \"dev\": \"vite\",\n    \"build\": \"vite build\",\n    \"test\": \"vitest\",\n    \"lint\": \"eslint src/\"\n  },\n  \"dependencies\": {\n    \"react\": \"^18.3.1\",\n    \"react-dom\": \"^18.3.1\",\n    \"react-router-dom\": \"^6.22.3\",\n    \"axios\": \"^1.7.2\"\n  },\n  \"devDependencies\": {\n    \"vite\": \"^5.4.0\",\n    \"vitest\": \"^2.0.0\",\n    \"eslint\": \"^9.0.0\",\n    \"@types/react\": \"^18.3.3\"\n  }\n}\n"
        "ANSWER: **my-webapp** v2.1.0 — a React + Vite project:\n\n**Scripts:** `npm run dev` (Vite), `build`, `test` (Vitest), `lint` (ESLint)\n\n**Dependencies:** React 18.3, React Router 6.22, Axios 1.7\n\n**Dev deps:** Vite 5.4, Vitest 2.0, ESLint 9.0"),

    # 3583: delete a file
    _tc(3583, "Delete the old backup.zip file",
        "THOUGHT: G:delete backup.zip | H:file path | N:remove file | T:file_delete\n"
        "ACTION: file_delete\n"
        "ACTION_INPUT: {\"path\": \"backup.zip\", \"recursive\": false}\n"
        "OBSERVATION: Deleted: backup.zip (245 MB freed)\n"
        "ANSWER: Deleted `backup.zip` — freed 245 MB."),

    # 3584: delete a directory recursively
    _tc(3584, "Remove the entire node_modules folder",
        "THOUGHT: G:delete node_modules | H:directory | N:recursive delete | T:file_delete\n"
        "ACTION: file_delete\n"
        "ACTION_INPUT: {\"path\": \"node_modules\", \"recursive\": true}\n"
        "OBSERVATION: Deleted: node_modules/ (1,847 files, 312 MB freed)\n"
        "ANSWER: Deleted `node_modules/` — 1,847 files, **312 MB** freed. Run `npm install` when you need them back."),

    # 3585: copy text to clipboard
    _tc(3585, "Copy my SSH public key to clipboard",
        "THOUGHT: G:copy SSH public key to clipboard | H:SSH key file | N:read then clipboard | T:clipboard\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"copy_file\", \"text\": \"~/.ssh/id_ed25519.pub\"}\n"
        "OBSERVATION: Copied contents of ~/.ssh/id_ed25519.pub to clipboard (92 bytes)\n"
        "ANSWER: Your SSH public key is on the clipboard. Paste it into GitHub/GitLab settings."),

    # 3586: paste from clipboard
    _tc(3586, "What's on my clipboard right now?",
        "THOUGHT: G:read clipboard contents | H:none | N:clipboard paste | T:clipboard\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"paste\"}\n"
        "OBSERVATION: ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGhEX+example+key+data trey@desktop\n"
        "ANSWER: Your clipboard contains your SSH public key:\n```\nssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGhEX+example+key+data trey@desktop\n```"),

    # 3587: copy text to clipboard
    _tc(3587, "Copy this to my clipboard: Hello from Sovereign Titan!",
        "THOUGHT: G:copy text to clipboard | H:text provided | N:clipboard copy | T:clipboard\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"copy\", \"text\": \"Hello from Sovereign Titan!\"}\n"
        "OBSERVATION: Copied to clipboard: Hello from Sovereign Titan! (27 characters)\n"
        "ANSWER: Copied to clipboard."),

    # 3588: create a Word document
    _tc(3588, "Create a Word doc with a project proposal",
        "THOUGHT: G:create Word document | H:none | N:document creation | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_docx\", \"path\": \"Project_Proposal.docx\", \"title\": \"Project Proposal: Sovereign Titan v2\", \"content\": \"## Executive Summary\\nSovereign Titan is a local AI operating system that provides intelligent assistance through natural language interaction.\\n\\n## Objectives\\n1. Achieve 95%+ tool-calling accuracy via fine-tuned Qwen2.5-14B\\n2. Sub-200ms response time for common queries\\n3. Full offline capability\\n\\n## Timeline\\n- Phase 1 (Q1): Fine-tuning pipeline and base model training\\n- Phase 2 (Q2): UI polish and public beta\\n- Phase 3 (Q3): Community plugins and marketplace\\n\\n## Budget\\nCompute: $2,000 (Lambda Labs GPU time)\\nInfrastructure: $500\\nTotal: $2,500\"}\n"
        "OBSERVATION: Created: Project_Proposal.docx (3 pages, 2.1 KB)\n"
        "ANSWER: Created **Project_Proposal.docx** — 3 pages with executive summary, objectives, timeline, and budget sections."),

    # 3589: create an Excel spreadsheet
    _tc(3589, "Create a spreadsheet tracking my monthly expenses",
        "THOUGHT: G:create expense spreadsheet | H:none | N:Excel creation | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_xlsx\", \"path\": \"Monthly_Expenses.xlsx\", \"title\": \"Monthly Expenses 2025\", \"content\": \"Month,Rent,Utilities,Groceries,Transport,Entertainment,Total\\nJanuary,1500,200,400,150,100,2350\\nFebruary,1500,180,380,140,120,2320\\nMarch,1500,190,420,160,80,2350\"}\n"
        "OBSERVATION: Created: Monthly_Expenses.xlsx (1 sheet, 4 rows, 7 columns)\n"
        "ANSWER: Created **Monthly_Expenses.xlsx** with Q1 data:\n\n| Month | Rent | Utils | Groceries | Transport | Fun | Total |\n|-------|------|-------|-----------|-----------|-----|-------|\n| Jan | $1,500 | $200 | $400 | $150 | $100 | $2,350 |\n| Feb | $1,500 | $180 | $380 | $140 | $120 | $2,320 |\n| Mar | $1,500 | $190 | $420 | $160 | $80 | $2,350 |"),

    # 3590: create a PDF
    _tc(3590, "Generate a PDF invoice for a client",
        "THOUGHT: G:create PDF invoice | H:none | N:PDF generation | T:document_create\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_pdf\", \"path\": \"Invoice_2025_003.pdf\", \"title\": \"Invoice #2025-003\", \"content\": \"From: Trey D\\nTo: Acme Corp\\nDate: March 7, 2025\\n\\nServices Rendered:\\n1. AI System Development - 40 hours @ $150/hr = $6,000\\n2. Model Fine-tuning - 20 hours @ $175/hr = $3,500\\n3. Integration Testing - 10 hours @ $125/hr = $1,250\\n\\nSubtotal: $10,750\\nTax (8%): $860\\nTotal Due: $11,610\\n\\nPayment Terms: Net 30\\nBank: Chase (routing: XXXXXX, account: XXXXXX)\"}\n"
        "OBSERVATION: Created: Invoice_2025_003.pdf (1 page, 4.5 KB)\n"
        "ANSWER: Created **Invoice_2025_003.pdf** for Acme Corp — total due: **$11,610** (Net 30)."),

    # 3591: write a Python script file
    _tc(3591, "Create a Python script that monitors CPU temperature",
        "THOUGHT: G:create CPU temp monitor script | H:none | N:write Python file | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"cpu_monitor.py\", \"content\": \"#!/usr/bin/env python3\\n\\\"\\\"\\\"CPU temperature monitor — logs temps every 5 seconds.\\\"\\\"\\\"\\nimport time\\nimport subprocess\\nimport json\\nfrom datetime import datetime\\n\\ndef get_cpu_temp():\\n    \\\"\\\"\\\"Get CPU temperature via WMI.\\\"\\\"\\\"\\n    cmd = 'Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/WMI 2>$null | Select -Expand CurrentTemperature'\\n    result = subprocess.run(['powershell', '-Command', cmd], capture_output=True, text=True)\\n    if result.stdout.strip():\\n        # WMI returns tenths of Kelvin\\n        kelvin = int(result.stdout.strip()) / 10\\n        return round(kelvin - 273.15, 1)\\n    return None\\n\\ndef main():\\n    print(f'CPU Temperature Monitor — started {datetime.now():%Y-%m-%d %H:%M}')\\n    print(f'{\\\"Time\\\":<20} {\\\"Temp (°C)\\\":<12} {\\\"Status\\\":<10}')\\n    print('-' * 42)\\n    while True:\\n        temp = get_cpu_temp()\\n        if temp is not None:\\n            status = 'OK' if temp < 80 else 'WARNING' if temp < 95 else 'CRITICAL'\\n            print(f'{datetime.now():%H:%M:%S}             {temp:>5.1f}°C      {status}')\\n        time.sleep(5)\\n\\nif __name__ == '__main__':\\n    main()\\n\"}\n"
        "OBSERVATION: File written: cpu_monitor.py (891 bytes)\n"
        "ANSWER: Created `cpu_monitor.py` — monitors CPU temperature every 5 seconds. Run with `python cpu_monitor.py`. Alerts at 80°C (WARNING) and 95°C (CRITICAL)."),

    # 3592: append to an existing file
    _tc(3592, "Add a new entry to my TODO.txt",
        "THOUGHT: G:append to TODO file | H:existing file | N:add text | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"TODO.txt\", \"content\": \"\\n- [ ] Review pull request for auth module\\n- [ ] Update API documentation\\n- [ ] Schedule team standup for Monday\\n\"}\n"
        "OBSERVATION: Appended to TODO.txt (98 bytes added)\n"
        "ANSWER: Added 3 items to `TODO.txt`:\n- Review PR for auth module\n- Update API docs\n- Schedule Monday standup"),

    # 3593: create a markdown file
    _tc(3593, "Create a README for my project",
        "THOUGHT: G:create project README | H:none | N:write markdown file | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"README.md\", \"content\": \"# My Web App\\n\\nA modern React web application with Vite.\\n\\n## Quick Start\\n\\n```bash\\nnpm install\\nnpm run dev\\n```\\n\\n## Features\\n\\n- React 18 with TypeScript\\n- Vite for fast HMR\\n- Vitest for testing\\n- ESLint for linting\\n\\n## Project Structure\\n\\n```\\nsrc/\\n  components/  # React components\\n  hooks/       # Custom hooks\\n  pages/       # Route pages\\n  utils/       # Helper functions\\n```\\n\\n## Scripts\\n\\n| Command | Description |\\n|---------|-------------|\\n| `npm run dev` | Start dev server |\\n| `npm run build` | Production build |\\n| `npm run test` | Run tests |\\n| `npm run lint` | Lint code |\\n\\n## License\\n\\nMIT\\n\"}\n"
        "OBSERVATION: File written: README.md (542 bytes)\n"
        "ANSWER: Created `README.md` with quick start, features, project structure, and scripts table."),

    # 3594: read and summarize a log file
    _tc(3594, "Show me the last errors from the app log",
        "THOUGHT: G:read recent errors from log | H:log file | N:filter errors | T:file_read\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"logs/app.log\"}\n"
        "OBSERVATION: 2025-03-07 14:30:12 INFO  Server started on port 8000\n2025-03-07 14:30:15 INFO  Database connected\n2025-03-07 14:45:33 ERROR ConnectionRefusedError: Redis at localhost:6379\n2025-03-07 14:45:33 WARN  Falling back to in-memory cache\n2025-03-07 15:12:08 ERROR TimeoutError: API call to /v1/completions exceeded 30s\n2025-03-07 15:12:08 INFO  Retrying with exponential backoff\n2025-03-07 15:12:11 INFO  Retry successful\n2025-03-07 15:30:00 INFO  Health check OK\n"
        "ANSWER: Found **2 errors** in the app log:\n\n1. **14:45:33** — `ConnectionRefusedError`: Redis is down at localhost:6379 (fell back to in-memory cache)\n2. **15:12:08** — `TimeoutError`: API call to `/v1/completions` exceeded 30s (retry succeeded)\n\nThe Redis connection issue is still active — Redis isn't running."),

    # 3595: multi-step: create project structure
    _mt(3595, "Set up a new Python project called dataflow with proper structure",
        "<|im_start|>assistant\n"
        "THOUGHT: G:create Python project structure | H:none | N:dirs + files | T:shell S:1/3\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mkdir -p dataflow/src/dataflow dataflow/tests dataflow/docs\"}\n"
        "OBSERVATION: \n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: dirs created | S:2/3 write init and config files\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"dataflow/src/dataflow/__init__.py\", \"content\": \"\\\"\\\"\\\"Dataflow — a data processing pipeline library.\\\"\\\"\\\"\\n\\n__version__ = \\\"0.1.0\\\"\\n\"}\n"
        "OBSERVATION: File written: dataflow/src/dataflow/__init__.py (65 bytes)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: init created | S:3/3 write pyproject.toml\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"dataflow/pyproject.toml\", \"content\": \"[build-system]\\nrequires = [\\\"setuptools>=68.0\\\", \\\"wheel\\\"]\\nbuild-backend = \\\"setuptools.backends._legacy:_Backend\\\"\\n\\n[project]\\nname = \\\"dataflow\\\"\\nversion = \\\"0.1.0\\\"\\nrequires-python = \\\">=3.10\\\"\\n\\n[tool.pytest.ini_options]\\ntestpaths = [\\\"tests\\\"]\\n\"}\n"
        "OBSERVATION: File written: dataflow/pyproject.toml (247 bytes)\n"
        "ANSWER: Created **dataflow** project:\n\n```\ndataflow/\n  src/dataflow/\n    __init__.py    # v0.1.0\n  tests/\n  docs/\n  pyproject.toml   # build config + pytest\n```\n\nReady to develop. Next steps: `cd dataflow && pip install -e .`\n"
        "<|im_end|>"),

    # 3596: create a CSV file
    _tc(3596, "Create a CSV of US states and their capitals",
        "THOUGHT: G:create US states CSV | H:none | N:write CSV data | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import csv, io\\nstates = [('Alabama','Montgomery'),('Alaska','Juneau'),('Arizona','Phoenix'),('Arkansas','Little Rock'),('California','Sacramento'),('Colorado','Denver'),('Connecticut','Hartford'),('Delaware','Dover'),('Florida','Tallahassee'),('Georgia','Atlanta')]\\nbuf = io.StringIO()\\nw = csv.writer(buf)\\nw.writerow(['State','Capital'])\\nw.writerows(states)\\nwith open('us_states.csv','w',newline='') as f:\\n    f.write(buf.getvalue())\\nf'Created us_states.csv with {len(states)} entries'\"}\n"
        "OBSERVATION: Created us_states.csv with 10 entries\n"
        "ANSWER: Created `us_states.csv` with 10 states and capitals (A through G). Want me to add all 50?"),

    # 3597: write a config file
    _tc(3597, "Create a nginx config for a reverse proxy to port 8000",
        "THOUGHT: G:create nginx reverse proxy config | H:none | N:write config file | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"nginx.conf\", \"content\": \"server {\\n    listen 80;\\n    server_name mysite.com;\\n\\n    location / {\\n        proxy_pass http://127.0.0.1:8000;\\n        proxy_set_header Host $host;\\n        proxy_set_header X-Real-IP $remote_addr;\\n        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\\n        proxy_set_header X-Forwarded-Proto $scheme;\\n        proxy_read_timeout 90;\\n    }\\n\\n    location /static/ {\\n        alias /var/www/mysite/static/;\\n        expires 30d;\\n    }\\n\\n    error_log /var/log/nginx/mysite_error.log;\\n    access_log /var/log/nginx/mysite_access.log;\\n}\\n\"}\n"
        "OBSERVATION: File written: nginx.conf (485 bytes)\n"
        "ANSWER: Created `nginx.conf` — reverse proxy from port 80 to your app on port 8000. Includes:\n- Proper proxy headers (X-Real-IP, X-Forwarded-For)\n- Static file serving with 30-day cache\n- Separate error/access logs"),

    # 3598: create a Dockerfile
    _tc(3598, "Write a Dockerfile for a Python Flask app",
        "THOUGHT: G:create Dockerfile for Flask | H:none | N:write Dockerfile | T:file_write\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"Dockerfile\", \"content\": \"FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\nCOPY . .\\n\\nEXPOSE 5000\\n\\nCMD [\\\"gunicorn\\\", \\\"--bind\\\", \\\"0.0.0.0:5000\\\", \\\"app:app\\\"]\\n\"}\n"
        "OBSERVATION: File written: Dockerfile (190 bytes)\n"
        "ANSWER: Created `Dockerfile` for Flask:\n- Base: Python 3.12 slim\n- Installs deps from `requirements.txt`\n- Runs Gunicorn on port 5000\n\nBuild: `docker build -t flask-app .`\nRun: `docker run -p 5000:5000 flask-app`"),

    # 3599: read binary file info
    _tc(3599, "How large is the model file?",
        "THOUGHT: G:check model file size | H:model path | N:file info | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Item finetuned_models/*.gguf | Select-Object Name, @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}}, LastWriteTime | Format-Table\"}\n"
        "OBSERVATION: Name                                    SizeGB LastWriteTime\n----                                    ------ -------------\nqwen2.5-14b-instruct-q5_k_m.gguf         10.42 3/1/2025 2:30:00 PM\n"
        "ANSWER: Your model file:\n\n| File | Size | Modified |\n|------|------|----------|\n| qwen2.5-14b-instruct-q5_k_m.gguf | 10.42 GB | March 1, 2025 |"),
]
