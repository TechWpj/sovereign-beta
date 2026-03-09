"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 30).

Nums 3580-3599 (20 examples).
Focus: file operations (read, write, delete), clipboard, document creation.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3580: read a config file
    _tc(3580, "Show me the contents of my .gitconfig",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are user-specific runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read ~/.gitconfig. (Risk: Low, Time: Fast)\n"
        "Option B: shell with cat ~/.gitconfig. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_read is the dedicated file reading tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns git configuration with user, core, and alias sections.\n\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"~/.gitconfig\"}"),

    # 3581: write a new file
    _tc(3581, "Create a .env file with database settings",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- .env format is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with standard env var format. (Risk: Low, Time: Fast)\n"
        "Option B: shell with echo/redirect. (Risk: Medium, quoting issues)\n"
        "Selection: Option A --- file_write handles content with special characters cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "User should replace placeholder passwords with real values and add .env to .gitignore.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates .env file with DB, Redis, and app config sections.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \".env\", \"content\": \"# Database Configuration\\nDB_HOST=localhost\\nDB_PORT=5432\\nDB_NAME=myapp\\nDB_USER=postgres\\nDB_PASSWORD=changeme\\n\\n# Redis Configuration\\nREDIS_HOST=localhost\\nREDIS_PORT=6379\\n\\n# App Settings\\nDEBUG=true\\nPORT=8000\\nSECRET_KEY=your-secret-key-here\\n\"}"),

    # 3582: read a JSON file and extract data
    _tc(3582, "What's in my package.json?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are project-specific\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read package.json. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with json.load. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- file_read shows the raw contents directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with name, version, scripts, dependencies, and devDependencies.\n\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"package.json\"}"),

    # 3583: delete a file
    _tc(3583, "Delete the old backup.zip file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- file deletion is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete backup.zip. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Remove-Item. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_delete is the dedicated deletion tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Deletes backup.zip and reports freed space.\n\n"
        "ACTION: file_delete\n"
        "ACTION_INPUT: {\"path\": \"backup.zip\", \"recursive\": false}"),

    # 3584: delete a directory recursively
    _tc(3584, "Remove the entire node_modules folder",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- node_modules deletion is common, recursive flag needed\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_delete node_modules with recursive=true. (Risk: Low, Time: Moderate)\n"
        "Option B: shell with Remove-Item -Recurse. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_delete with recursive flag is the intended approach.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Recursively deletes node_modules and reports file count and freed space.\n\n"
        "ACTION: file_delete\n"
        "ACTION_INPUT: {\"path\": \"node_modules\", \"recursive\": true}"),

    # 3585: copy text to clipboard
    _tc(3585, "Copy my SSH public key to clipboard",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- SSH key path is standard but file must exist\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy_file with SSH key path. (Risk: Low, Time: Fast)\n"
        "Option B: file_read then clipboard copy. (Risk: Low, Time: Two steps)\n"
        "Selection: Option A --- clipboard copy_file handles read + copy in one action.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Copies SSH public key contents to system clipboard.\n\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"copy_file\", \"text\": \"~/.ssh/id_ed25519.pub\"}"),

    # 3586: paste from clipboard
    _tc(3586, "What's on my clipboard right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- clipboard contents are runtime state\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard paste action. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Get-Clipboard. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- clipboard tool is purpose-built for this.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current clipboard text contents.\n\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"paste\"}"),

    # 3587: copy text to clipboard
    _tc(3587, "Copy this to my clipboard: Hello from Sovereign Titan!",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- clipboard copy is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clipboard copy with the provided text. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Set-Clipboard. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- clipboard tool is the dedicated path.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Copies the exact string to system clipboard.\n\n"
        "ACTION: clipboard\n"
        "ACTION_INPUT: {\"action\": \"copy\", \"text\": \"Hello from Sovereign Titan!\"}"),

    # 3588: create a Word document
    _tc(3588, "Create a Word doc with a project proposal",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document_create API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create create_docx with structured content. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with python-docx library. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- document_create is the dedicated document tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates a multi-page DOCX with summary, objectives, timeline, and budget.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_docx\", \"path\": \"Project_Proposal.docx\", \"title\": \"Project Proposal: Sovereign Titan v2\", \"content\": \"## Executive Summary\\nSovereign Titan is a local AI operating system that provides intelligent assistance through natural language interaction.\\n\\n## Objectives\\n1. Achieve 95%+ tool-calling accuracy via fine-tuned Qwen2.5-14B\\n2. Sub-200ms response time for common queries\\n3. Full offline capability\\n\\n## Timeline\\n- Phase 1 (Q1): Fine-tuning pipeline and base model training\\n- Phase 2 (Q2): UI polish and public beta\\n- Phase 3 (Q3): Community plugins and marketplace\\n\\n## Budget\\nCompute: $2,000 (Lambda Labs GPU time)\\nInfrastructure: $500\\nTotal: $2,500\"}"),

    # 3589: create an Excel spreadsheet
    _tc(3589, "Create a spreadsheet tracking my monthly expenses",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document_create xlsx API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create create_xlsx with CSV-style content. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with openpyxl. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- document_create handles xlsx creation natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates spreadsheet with monthly expense rows and category columns.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_xlsx\", \"path\": \"Monthly_Expenses.xlsx\", \"title\": \"Monthly Expenses 2025\", \"content\": \"Month,Rent,Utilities,Groceries,Transport,Entertainment,Total\\nJanuary,1500,200,400,150,100,2350\\nFebruary,1500,180,380,140,120,2320\\nMarch,1500,190,420,160,80,2350\"}"),

    # 3590: create a PDF
    _tc(3590, "Generate a PDF invoice for a client",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- document_create pdf API is well-defined\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: document_create create_pdf with invoice content. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with reportlab. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- document_create generates PDFs directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates a formatted PDF invoice with line items and totals.\n\n"
        "ACTION: document_create\n"
        "ACTION_INPUT: {\"action\": \"create_pdf\", \"path\": \"Invoice_2025_003.pdf\", \"title\": \"Invoice #2025-003\", \"content\": \"From: Trey D\\nTo: Acme Corp\\nDate: March 7, 2025\\n\\nServices Rendered:\\n1. AI System Development - 40 hours @ $150/hr = $6,000\\n2. Model Fine-tuning - 20 hours @ $175/hr = $3,500\\n3. Integration Testing - 10 hours @ $125/hr = $1,250\\n\\nSubtotal: $10,750\\nTax (8%): $860\\nTotal Due: $11,610\\n\\nPayment Terms: Net 30\\nBank: Chase (routing: XXXXXX, account: XXXXXX)\"}"),

    # 3591: write a Python script file
    _tc(3591, "Create a Python script that monitors CPU temperature",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- WMI thermal query pattern is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with complete monitoring script. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute to create the file. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_write is the dedicated file creation tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates cpu_monitor.py with WMI temperature reading and alert thresholds.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"cpu_monitor.py\", \"content\": \"#!/usr/bin/env python3\\n\\\"\\\"\\\"CPU temperature monitor --- logs temps every 5 seconds.\\\"\\\"\\\"\\nimport time\\nimport subprocess\\nimport json\\nfrom datetime import datetime\\n\\ndef get_cpu_temp():\\n    \\\"\\\"\\\"Get CPU temperature via WMI.\\\"\\\"\\\"\\n    cmd = 'Get-CimInstance MSAcpi_ThermalZoneTemperature -Namespace root/WMI 2>$null | Select -Expand CurrentTemperature'\\n    result = subprocess.run(['powershell', '-Command', cmd], capture_output=True, text=True)\\n    if result.stdout.strip():\\n        # WMI returns tenths of Kelvin\\n        kelvin = int(result.stdout.strip()) / 10\\n        return round(kelvin - 273.15, 1)\\n    return None\\n\\ndef main():\\n    print(f'CPU Temperature Monitor --- started {datetime.now():%Y-%m-%d %H:%M}')\\n    print(f'{\\\"Time\\\":<20} {\\\"Temp (\\u00b0C)\\\":<12} {\\\"Status\\\":<10}')\\n    print('-' * 42)\\n    while True:\\n        temp = get_cpu_temp()\\n        if temp is not None:\\n            status = 'OK' if temp < 80 else 'WARNING' if temp < 95 else 'CRITICAL'\\n            print(f'{datetime.now():%H:%M:%S}             {temp:>5.1f}\\u00b0C      {status}')\\n        time.sleep(5)\\n\\nif __name__ == '__main__':\\n    main()\\n\"}"),

    # 3592: append to an existing file
    _tc(3592, "Add a new entry to my TODO.txt",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.75 --- file append is straightforward\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write to append TODO items. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Add-Content. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_write handles append operations.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Appends 3 new checklist items to TODO.txt.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"TODO.txt\", \"content\": \"\\n- [ ] Review pull request for auth module\\n- [ ] Update API documentation\\n- [ ] Schedule team standup for Monday\\n\"}"),

    # 3593: create a markdown file
    _tc(3593, "Create a README for my project",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- README structure is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with standard README template. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute to generate README. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- file_write with pre-formatted markdown.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates README.md with quick start, features, structure, and scripts.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"README.md\", \"content\": \"# My Web App\\n\\nA modern React web application with Vite.\\n\\n## Quick Start\\n\\n```bash\\nnpm install\\nnpm run dev\\n```\\n\\n## Features\\n\\n- React 18 with TypeScript\\n- Vite for fast HMR\\n- Vitest for testing\\n- ESLint for linting\\n\\n## Project Structure\\n\\n```\\nsrc/\\n  components/  # React components\\n  hooks/       # Custom hooks\\n  pages/       # Route pages\\n  utils/       # Helper functions\\n```\\n\\n## Scripts\\n\\n| Command | Description |\\n|---------|-------------|\\n| `npm run dev` | Start dev server |\\n| `npm run build` | Production build |\\n| `npm run test` | Run tests |\\n| `npm run lint` | Lint code |\\n\\n## License\\n\\nMIT\\n\"}"),

    # 3594: read and summarize a log file
    _tc(3594, "Show me the last errors from the app log",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_read logs/app.log. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Select-String ERROR. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- file_read gets the full context around errors.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns log entries including ERROR and CRITICAL level messages.\n\n"
        "ACTION: file_read\n"
        "ACTION_INPUT: {\"path\": \"logs/app.log\"}"),

    # 3595: multi-step: create project structure
    _tc(3595, "Set up a new Python project called dataflow with proper structure",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- Python project structure conventions are well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell to create directories, then file_write for config files. (Risk: Low, Time: Moderate)\n"
        "Option B: code_execute with os.makedirs. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- shell creates dirs, then file_write for init and config.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates dataflow/ with src/dataflow/, tests/, and docs/ directories.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"mkdir -p dataflow/src/dataflow dataflow/tests dataflow/docs\"}"),

    # 3596: create a CSV file
    _tc(3596, "Create a CSV of US states and their capitals",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- US state capitals are stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with csv module to write file. (Risk: Low, Time: Fast)\n"
        "Option B: file_write with raw CSV content. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- csv module handles proper escaping.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates us_states.csv with State and Capital columns.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import csv, io\\nstates = [('Alabama','Montgomery'),('Alaska','Juneau'),('Arizona','Phoenix'),('Arkansas','Little Rock'),('California','Sacramento'),('Colorado','Denver'),('Connecticut','Hartford'),('Delaware','Dover'),('Florida','Tallahassee'),('Georgia','Atlanta')]\\nbuf = io.StringIO()\\nw = csv.writer(buf)\\nw.writerow(['State','Capital'])\\nw.writerows(states)\\nwith open('us_states.csv','w',newline='') as f:\\n    f.write(buf.getvalue())\\nf'Created us_states.csv with {len(states)} entries'\"}"),

    # 3597: write a config file
    _tc(3597, "Create a nginx config for a reverse proxy to port 8000",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- nginx reverse proxy config is well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with nginx server block. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for nginx template. (Risk: Low but unnecessary)\n"
        "Selection: Option A --- standard nginx proxy config from parametric knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates nginx.conf with proxy_pass, headers, and static file serving.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"nginx.conf\", \"content\": \"server {\\n    listen 80;\\n    server_name mysite.com;\\n\\n    location / {\\n        proxy_pass http://127.0.0.1:8000;\\n        proxy_set_header Host $host;\\n        proxy_set_header X-Real-IP $remote_addr;\\n        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\\n        proxy_set_header X-Forwarded-Proto $scheme;\\n        proxy_read_timeout 90;\\n    }\\n\\n    location /static/ {\\n        alias /var/www/mysite/static/;\\n        expires 30d;\\n    }\\n\\n    error_log /var/log/nginx/mysite_error.log;\\n    access_log /var/log/nginx/mysite_access.log;\\n}\\n\"}"),

    # 3598: create a Dockerfile
    _tc(3598, "Write a Dockerfile for a Python Flask app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- Dockerfile for Flask is a well-known pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: file_write with standard Flask Dockerfile. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for Dockerfile template. (Risk: Low but unnecessary)\n"
        "Selection: Option A --- standard Dockerfile pattern from parametric knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates Dockerfile with Python slim base, requirements install, and gunicorn CMD.\n\n"
        "ACTION: file_write\n"
        "ACTION_INPUT: {\"path\": \"Dockerfile\", \"content\": \"FROM python:3.12-slim\\n\\nWORKDIR /app\\n\\nCOPY requirements.txt .\\nRUN pip install --no-cache-dir -r requirements.txt\\n\\nCOPY . .\\n\\nEXPOSE 5000\\n\\nCMD [\\\"gunicorn\\\", \\\"--bind\\\", \\\"0.0.0.0:5000\\\", \\\"app:app\\\"]\\n\"}"),

    # 3599: read binary file info
    _tc(3599, "How large is the model file?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file size is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Get-Item to check GGUF file size. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with os.path.getsize. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- Get-Item gives size and last modified date.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns GGUF filename, size in GB, and last write time.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Get-Item finetuned_models/*.gguf | Select-Object Name, @{N='SizeGB';E={[math]::Round($_.Length/1GB,2)}}, LastWriteTime | Format-Table\"}"),
]
